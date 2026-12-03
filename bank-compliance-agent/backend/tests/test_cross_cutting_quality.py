from __future__ import annotations

import json
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.tests.test_support import login_test_client
from backend.app.database import connect, default_db_path
from backend.app.main import app


ROOT = Path(__file__).resolve().parents[2]
DOC_ROOT = ROOT / "doc"


class CrossCuttingQualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)
        login_test_client(cls.client)
        cls.db_path = default_db_path()

    def setUp(self) -> None:
        self.client.post("/api/regulatory/workflows/run/sfc-circulars?force=true")
        self.client.post("/api/regulatory/workflows/run/csrc-rules?force=true")
        for case_id in ["CASE-CBI-20481", "CASE-CBI-20482", "CASE-CBI-20490"]:
            self.client.post("/api/workflows/proposal-assessments", json={"case_id": case_id, "force": True})

    def test_wave2_legal_extraction_gold_set_matches_runtime_outputs(self) -> None:
        gold_set = json.loads((DOC_ROOT / "wave2-gold-set.json").read_text(encoding="utf-8"))

        for example in gold_set["examples"]:
            source_id = example["source_id"]
            update_id = f"upd_{source_id.replace('-', '_')}_001"
            candidate_rule_id = f"cr_{source_id.replace('-', '_')}_001"

            update = self.client.get(f"/api/regulatory/updates/{update_id}").json()
            review = self.client.get(f"/api/reviews/candidate-rules/{candidate_rule_id}").json()

            self.assertEqual(review["rule"]["title"], example["expected_rule_title"])
            self.assertIn(
                example["expected_obligation_citation"],
                [item["id"] for item in review["source_citations"]],
                msg=example["example_id"],
            )
            self.assertTrue(
                set(example["expected_supporting_citations"]).issubset(
                    {item["id"] for item in update["evidence_sections"]}
                ),
                msg=example["example_id"],
            )
            self.assertEqual(review["conflict_flags"], example["expected_conflict_flags"])
            if example["requires_translation_lineage"]:
                self.assertGreaterEqual(len(update["translation_artifacts"]), 1, msg=example["example_id"])

    def test_cross_jurisdiction_conflict_gold_set_matches_case_workspaces(self) -> None:
        gold_set = json.loads((DOC_ROOT / "cross-jurisdiction-conflict-gold-set.json").read_text(encoding="utf-8"))

        for example in gold_set["examples"]:
            workspace = self.client.get(f"/api/cases/{example['case_id']}").json()
            self.assertEqual(workspace["status"], example["expected_status"], msg=example["example_id"])
            self.assertEqual(
                workspace["recommendation_title"],
                example["expected_recommendation"],
                msg=example["example_id"],
            )
            self.assertEqual(
                [item["jurisdiction"] for item in workspace["jurisdiction_applicability"]],
                example["expected_jurisdictions"],
                msg=example["example_id"],
            )
            self.assertEqual(
                len(workspace["missing_evidence"]),
                example["expected_missing_evidence_count"],
                msg=example["example_id"],
            )
            self.assertTrue(
                set(example["expected_precedence_markers"]).issubset(
                    {item["precedence"] for item in workspace["jurisdiction_applicability"]}
                ),
                msg=example["example_id"],
            )
            trace_citations = {
                citation
                for trace in workspace["retrieval_traces"]
                for citation in trace["returned_citations"]
            }
            self.assertTrue(
                set(example["expected_trace_citations"]).issubset(trace_citations),
                msg=example["example_id"],
            )
            if example["requires_review_interrupt"]:
                self.assertIsNotNone(workspace["review_interrupt"], msg=example["example_id"])
                self.assertEqual(workspace["review_interrupt"]["status"], "pending", msg=example["example_id"])
            else:
                self.assertIsNone(workspace["review_interrupt"], msg=example["example_id"])

    def test_non_english_source_retains_original_language_evidence_and_translation_lineage(self) -> None:
        with connect(self.db_path) as connection:
            document = connection.execute(
                """
                SELECT document_id, language, storage_uri, normalized_storage_uri
                FROM document_record
                WHERE document_id = 'doc_csrc_rules_20260502_disclosure'
                """
            ).fetchone()
            self.assertIsNotNone(document)
            self.assertEqual(document["language"], "zh")

            segments = connection.execute(
                """
                SELECT citation_id, text_content
                FROM document_segment
                WHERE document_id = ?
                ORDER BY ordinal
                """,
                (document["document_id"],),
            ).fetchall()
            self.assertGreaterEqual(len(segments), 3)

            translation = connection.execute(
                """
                SELECT source_language, target_language, engine_version, confidence, storage_uri
                FROM translation_artifact
                WHERE document_id = ?
                """,
                (document["document_id"],),
            ).fetchone()
            self.assertIsNotNone(translation)
            self.assertEqual(translation["source_language"], "zh")
            self.assertEqual(translation["target_language"], "en")
            self.assertGreaterEqual(translation["confidence"], 0.85)

            lineage_rows = connection.execute(
                """
                SELECT relation_type
                FROM document_lineage
                WHERE document_id = ?
                """,
                (document["document_id"],),
            ).fetchall()

        raw_text = Path(document["storage_uri"]).read_text(encoding="utf-8")
        normalized_text = Path(document["normalized_storage_uri"]).read_text(encoding="utf-8")
        translation_text = Path(translation["storage_uri"]).read_text(encoding="utf-8")

        self.assertIn("披露要求", raw_text)
        self.assertIn("留痕要求", normalized_text)
        self.assertIn("audit reconstruction", translation_text)
        self.assertIn("normalized_to_translation", {row["relation_type"] for row in lineage_rows})

    def test_retrieval_traces_reconstruct_query_citation_and_workflow_linkage(self) -> None:
        with connect(self.db_path) as connection:
            regulatory_traces = connection.execute(
                """
                SELECT trace_id, workflow_run_id, candidate_rule_id, query, citations_json
                FROM retrieval_trace
                WHERE workflow_run_id = 'wrk_w2_sfc_20260503'
                ORDER BY trace_id
                """
            ).fetchall()
            case_traces = connection.execute(
                """
                SELECT trace_id, workflow_run_id, assessment_id, case_id, query, citations_json
                FROM retrieval_trace
                WHERE workflow_run_id = 'wrk_w3_case_cbi_20481'
                ORDER BY trace_id
                """
            ).fetchall()

        self.assertGreaterEqual(len(regulatory_traces), 2)
        self.assertTrue(all(row["candidate_rule_id"] == "cr_sfc_circulars_001" for row in regulatory_traces))
        self.assertTrue(any("CIT-SFC-002" in json.loads(row["citations_json"]) for row in regulatory_traces))
        self.assertTrue(any("policy overlay conflict evaluation" in row["query"] for row in regulatory_traces))

        self.assertGreaterEqual(len(case_traces), 3)
        self.assertTrue(all(row["assessment_id"] == "asm_case_cbi_20481" for row in case_traces))
        self.assertTrue(all(row["case_id"] == "CASE-CBI-20481" for row in case_traces))
        self.assertTrue(any("POL-SG-TRANSFER-004" in json.loads(row["citations_json"]) for row in case_traces))
        self.assertTrue(any("data sovereignty" in row["query"] for row in case_traces))


if __name__ == "__main__":
    unittest.main()
