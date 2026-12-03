from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from backend.app.foundry_iq import FoundryIqGateway
from backend.app.repositories import PersistenceRepository
from backend.app.services.object_storage import LocalObjectStorage
from backend.app.source_registry import SourceRegistryRepository
from backend.app.workflows.regulatory_update import RegulatoryUpdateWorkflow


class RegulatoryLiveRuntimeTests(unittest.TestCase):
    def test_live_asia_source_generates_update_and_candidate_rule(self) -> None:
        temp_dir = tempfile.mkdtemp()
        try:
            root = Path(temp_dir)
            db_path = root / "runtime.db"
            object_root = root / "objects"
            source_repo = SourceRegistryRepository(db_path=db_path)
            source_repo.initialize()
            repository = PersistenceRepository(db_path=db_path)
            workflow = RegulatoryUpdateWorkflow(
                repository=repository,
                source_registry_repo=source_repo,
                object_storage=LocalObjectStorage(root=object_root),
                foundry_gateway=FoundryIqGateway(),
            )
            workflow._enable_live_regulatory_sources = True
            workflow._live_source_ids = {"mas-regulations"}
            workflow._fetch_live_source_material = lambda source: {
                "title": "MAS Regulation update on operational resilience and payments controls",
                "text": "Operational resilience expectations now require firms to document incident communications and recovery sequencing.\n\nPayments guidance clarifies control evidence retention for cross-border transaction monitoring.\n\nFinancial institutions must keep supervisory submissions and remediation evidence together for reviewer inspection.",
                "fetched_at": "2026-05-13T08:00:00Z",
            }

            result = workflow.run_for_source("mas-regulations", force=True)

            self.assertEqual(result["status"], "completed")
            updates = repository.list_regulatory_updates()
            self.assertTrue(any(item.source_id == "mas-regulations" for item in updates))
            candidate_rules = repository.list_candidate_rules()
            self.assertTrue(any(item.workflow_run_id == "wrk_live_mas_regulations" for item in candidate_rules))
            review = repository.get_candidate_rule_review("cr_mas_regulations_001")
            self.assertIn("Live source reasoning output", review.agent_rationale[0].title)
            self.assertTrue(review.rule.title.startswith("Review Singapore MAS update:"))
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
