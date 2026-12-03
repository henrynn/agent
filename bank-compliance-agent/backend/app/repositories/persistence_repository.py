from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable
from uuid import uuid4

from ..ag_ui.models import AgUiEvent, AgUiSession
from ..database import connect, initialize_database
from ..models import (
    AssessmentInterruptSummary,
    AuditEvent,
    AuditPayload,
    ImpactAlertDecisionResponse,
    ImpactAlertRow,
    ImpactPortfolioRow,
    NotificationDeliverySummary,
    PortfolioImpactRunResponse,
    CaseAssessmentDecisionResponse,
    CandidateRuleDecisionResponse,
    CandidateRuleListItem,
    CandidateRuleReviewPayload,
    CaseQueueItem,
    CaseWorkspacePayload,
    DecisionHistoryEntry,
    ImpactPayload,
    RemediationItem,
    RegulatoryUpdateDetail,
    RegulatoryUpdateListItem,
    ScheduledJobRunSummary,
    ScheduledJobSummary,
    SlaAlarmSummary,
    WorkflowInterruptSummary,
    WorkflowSummary,
)


class PersistenceRepository:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = initialize_database(db_path)
        from ..agents.proposal_assessment import DocumentGenerationAgent

        self._document_agent = DocumentGenerationAgent()

    def clear_wave2_runtime(self) -> None:
        with connect(self._db_path) as connection:
            for statement in [
                "DELETE FROM workflow_event",
                "DELETE FROM workflow_interrupt",
                "DELETE FROM ui_thread_session",
                "DELETE FROM retrieval_trace",
                "DELETE FROM foundry_iq_sync_run",
                "DELETE FROM foundry_iq_knowledge_base",
                "DELETE FROM translation_artifact",
                "DELETE FROM extracted_obligation",
                "DELETE FROM document_segment",
                "DELETE FROM document_lineage",
                "DELETE FROM document_record",
                "DELETE FROM ingestion_run",
                "DELETE FROM candidate_rule_review",
                "DELETE FROM candidate_rule",
                "DELETE FROM regulatory_update",
                "DELETE FROM workflow_run WHERE workflow_name = 'RegulatoryUpdateWorkflow'",
                "DELETE FROM audit_event WHERE entity_type IN ('workflow', 'regulatory-update', 'candidate-rule')",
            ]:
                connection.execute(statement)

    def clear_wave3_runtime(self) -> None:
        with connect(self._db_path) as connection:
            for statement in [
                "DELETE FROM assessment_interrupt",
                "DELETE FROM workflow_event WHERE workflow_run_id IN (SELECT workflow_run_id FROM workflow_run WHERE workflow_name = 'ProposalAssessmentWorkflow')",
                "DELETE FROM ui_thread_session WHERE workflow_run_id IN (SELECT workflow_run_id FROM workflow_run WHERE workflow_name = 'ProposalAssessmentWorkflow')",
                "DELETE FROM retrieval_trace WHERE assessment_id IS NOT NULL OR case_id IS NOT NULL",
                "DELETE FROM case_evidence",
                "DELETE FROM case_intake",
                "DELETE FROM policy_overlay",
                "DELETE FROM assessment WHERE workflow_run_id IN (SELECT workflow_run_id FROM workflow_run WHERE workflow_name = 'ProposalAssessmentWorkflow')",
                "DELETE FROM case_workspace",
                "DELETE FROM case_record",
                "DELETE FROM workflow_run WHERE workflow_name = 'ProposalAssessmentWorkflow'",
                "DELETE FROM audit_event WHERE entity_type IN ('case', 'assessment')",
            ]:
                connection.execute(statement)

    def clear_wave4_runtime(self) -> None:
        with connect(self._db_path) as connection:
            for statement in [
                "DELETE FROM ops_alarm",
                "DELETE FROM notification_delivery",
                "DELETE FROM remediation_task",
                "DELETE FROM impact_entity_link",
                "DELETE FROM impact_alert",
                "DELETE FROM impact_result",
                "DELETE FROM impact_snapshot WHERE snapshot_id = 'current'",
                "DELETE FROM retrieval_trace WHERE impact_result_id IS NOT NULL OR rule_version_id IS NOT NULL OR alert_id IS NOT NULL",
                "DELETE FROM workflow_event WHERE workflow_run_id IN (SELECT workflow_run_id FROM workflow_run WHERE workflow_name = 'PortfolioImpactWorkflow')",
                "DELETE FROM ui_thread_session WHERE workflow_run_id IN (SELECT workflow_run_id FROM workflow_run WHERE workflow_name = 'PortfolioImpactWorkflow')",
                "DELETE FROM workflow_run WHERE workflow_name = 'PortfolioImpactWorkflow'",
                "DELETE FROM audit_event WHERE entity_type IN ('impact-result', 'alert') OR event_type IN ('wave4_pipeline', 'impact_alert_action')",
                "DELETE FROM rule_version WHERE rule_version_id = 'rv_seed_hk_disclosure_20260505'",
            ]:
                connection.execute(statement)

    def seed_demo_data(
        self,
        *,
        workflows: Iterable[WorkflowSummary],
        regulatory_updates: Iterable[RegulatoryUpdateDetail],
        cases: Iterable[CaseQueueItem],
        case_workspaces: Iterable[CaseWorkspacePayload],
        candidate_rules: Iterable[CandidateRuleListItem],
        rule_reviews: Iterable[CandidateRuleReviewPayload],
        impact_snapshot: ImpactPayload,
        audit_events: Iterable[AuditEvent],
    ) -> None:
        with connect(self._db_path) as connection:
            for workflow in workflows:
                self._upsert_workflow(connection, workflow)

            for item in regulatory_updates:
                self._upsert_regulatory_update(connection, item)

            for item in cases:
                connection.execute(
                    """
                    INSERT INTO case_record (
                        case_id, client, product, status, owner, risk_score, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(case_id) DO UPDATE SET
                        client = excluded.client,
                        product = excluded.product,
                        status = excluded.status,
                        owner = excluded.owner,
                        risk_score = excluded.risk_score,
                        payload_json = excluded.payload_json,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (
                        item.id,
                        item.client,
                        item.product,
                        item.stage,
                        item.owner,
                        item.risk_score,
                        self._dump_payload(item),
                    ),
                )

            for item in case_workspaces:
                connection.execute(
                    """
                    INSERT INTO case_workspace (case_id, workflow_run_id, payload_json)
                    VALUES (?, ?, ?)
                    ON CONFLICT(case_id) DO UPDATE SET
                        workflow_run_id = excluded.workflow_run_id,
                        payload_json = excluded.payload_json,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (item.case.id, item.linked_workflow_run_id, self._dump_payload(item)),
                )
                connection.execute(
                    """
                    INSERT INTO assessment (
                        assessment_id, case_id, workflow_run_id, recommendation, status, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(assessment_id) DO UPDATE SET
                        workflow_run_id = excluded.workflow_run_id,
                        recommendation = excluded.recommendation,
                        status = excluded.status,
                        payload_json = excluded.payload_json,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (
                        f"asm_{item.case.id}",
                        item.case.id,
                        item.linked_workflow_run_id,
                        item.recommendation_title,
                        item.status,
                        self._dump_payload(item),
                    ),
                )

            for item in candidate_rules:
                self._upsert_candidate_rule(connection, item)

            for item in rule_reviews:
                self._upsert_candidate_rule_review(connection, item)

            connection.execute(
                """
                INSERT INTO impact_snapshot (snapshot_id, payload_json)
                VALUES ('current', ?)
                ON CONFLICT(snapshot_id) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (self._dump_payload(impact_snapshot),),
            )

            for item in audit_events:
                self._insert_audit_event(connection, item, replace=True)

    def _dump_payload(self, payload: Any) -> str:
        if hasattr(payload, "model_dump_json"):
            return payload.model_dump_json()
        return json.dumps(payload, ensure_ascii=False)

    def _now(self) -> str:
        return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _upsert_workflow(self, connection, workflow: WorkflowSummary) -> None:
        connection.execute(
            """
            INSERT INTO workflow_run (
                workflow_run_id, workflow_name, business_key, status, current_stage, percent_complete, payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(workflow_run_id) DO UPDATE SET
                workflow_name = excluded.workflow_name,
                business_key = excluded.business_key,
                status = excluded.status,
                current_stage = excluded.current_stage,
                percent_complete = excluded.percent_complete,
                payload_json = excluded.payload_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                workflow.workflow_run_id,
                workflow.workflow_name,
                workflow.business_key,
                workflow.status,
                workflow.current_stage,
                workflow.percent_complete,
                self._dump_payload(workflow),
            ),
        )

    def save_workflow(self, workflow: WorkflowSummary) -> None:
        with connect(self._db_path) as connection:
            self._upsert_workflow(connection, workflow)

    def save_case_record(self, item: CaseQueueItem) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO case_record (
                    case_id, client, product, status, owner, risk_score, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(case_id) DO UPDATE SET
                    client = excluded.client,
                    product = excluded.product,
                    status = excluded.status,
                    owner = excluded.owner,
                    risk_score = excluded.risk_score,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    item.id,
                    item.client,
                    item.product,
                    item.stage,
                    item.owner,
                    item.risk_score,
                    self._dump_payload(item),
                ),
            )

    def save_case_workspace(self, item: CaseWorkspacePayload) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO case_workspace (case_id, workflow_run_id, payload_json)
                VALUES (?, ?, ?)
                ON CONFLICT(case_id) DO UPDATE SET
                    workflow_run_id = excluded.workflow_run_id,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (item.case.id, item.linked_workflow_run_id, self._dump_payload(item)),
            )

    def save_assessment(self, item: CaseWorkspacePayload) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO assessment (
                    assessment_id, case_id, workflow_run_id, recommendation, status, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(assessment_id) DO UPDATE SET
                    workflow_run_id = excluded.workflow_run_id,
                    recommendation = excluded.recommendation,
                    status = excluded.status,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    item.linked_assessment_id,
                    item.case.id,
                    item.linked_workflow_run_id,
                    item.recommendation_title,
                    item.status,
                    self._dump_payload(item),
                ),
            )

    def save_case_intake(self, case_id: str, payload: dict[str, Any]) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO case_intake (case_id, advisor_submission, required_evidence_json, payload_json)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(case_id) DO UPDATE SET
                    advisor_submission = excluded.advisor_submission,
                    required_evidence_json = excluded.required_evidence_json,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    case_id,
                    payload["advisor_submission"],
                    json.dumps(payload["required_evidence"]),
                    self._dump_payload(payload["payload"]),
                ),
            )

    def replace_case_evidence(self, case_id: str, evidence: list[dict[str, Any]]) -> None:
        with connect(self._db_path) as connection:
            connection.execute("DELETE FROM case_evidence WHERE case_id = ?", (case_id,))
            if evidence:
                connection.executemany(
                    """
                    INSERT INTO case_evidence (
                        evidence_id, case_id, evidence_type, title, status, storage_uri, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            item["evidence_id"],
                            case_id,
                            item["evidence_type"],
                            item["title"],
                            item["status"],
                            item.get("storage_uri"),
                            self._dump_payload(item),
                        )
                        for item in evidence
                    ],
                )

    def save_policy_overlay(self, payload: dict[str, Any]) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO policy_overlay (
                    overlay_id, jurisdiction, title, overlay_type, precedence_rank, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(overlay_id) DO UPDATE SET
                    jurisdiction = excluded.jurisdiction,
                    title = excluded.title,
                    overlay_type = excluded.overlay_type,
                    precedence_rank = excluded.precedence_rank,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    payload["overlay_id"],
                    payload["jurisdiction"],
                    payload["title"],
                    payload["overlay_type"],
                    payload["precedence_rank"],
                    self._dump_payload(payload),
                ),
            )

    def _upsert_regulatory_update(self, connection, item: RegulatoryUpdateDetail) -> None:
        connection.execute(
            """
            INSERT INTO regulatory_update (
                update_id, workflow_run_id, regulator, jurisdiction, title, severity, confidence, effective_date, payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(update_id) DO UPDATE SET
                workflow_run_id = excluded.workflow_run_id,
                regulator = excluded.regulator,
                jurisdiction = excluded.jurisdiction,
                title = excluded.title,
                severity = excluded.severity,
                confidence = excluded.confidence,
                effective_date = excluded.effective_date,
                payload_json = excluded.payload_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                item.id,
                item.workflow_run_id,
                item.regulator,
                item.jurisdiction,
                item.title,
                item.severity,
                item.confidence,
                item.effective_date,
                self._dump_payload(item),
            ),
        )

    def save_regulatory_update(self, item: RegulatoryUpdateDetail) -> None:
        with connect(self._db_path) as connection:
            self._upsert_regulatory_update(connection, item)

    def _upsert_candidate_rule(self, connection, item: CandidateRuleListItem) -> None:
        connection.execute(
            """
            INSERT INTO candidate_rule (
                candidate_rule_id, title, jurisdiction, severity, status, confidence, effective_date, review_queue, payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(candidate_rule_id) DO UPDATE SET
                title = excluded.title,
                jurisdiction = excluded.jurisdiction,
                severity = excluded.severity,
                status = excluded.status,
                confidence = excluded.confidence,
                effective_date = excluded.effective_date,
                review_queue = excluded.review_queue,
                payload_json = excluded.payload_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                item.id,
                item.title,
                item.jurisdiction,
                item.severity,
                item.status,
                item.confidence,
                item.effective_date,
                item.review_queue,
                self._dump_payload(item),
            ),
        )

    def save_candidate_rule(self, item: CandidateRuleListItem) -> None:
        with connect(self._db_path) as connection:
            self._upsert_candidate_rule(connection, item)

    def _upsert_candidate_rule_review(self, connection, item: CandidateRuleReviewPayload) -> None:
        connection.execute(
            """
            INSERT INTO candidate_rule_review (candidate_rule_id, payload_json)
            VALUES (?, ?)
            ON CONFLICT(candidate_rule_id) DO UPDATE SET
                payload_json = excluded.payload_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (item.rule.id, self._dump_payload(item)),
        )

    def save_candidate_rule_review(self, item: CandidateRuleReviewPayload) -> None:
        with connect(self._db_path) as connection:
            self._upsert_candidate_rule_review(connection, item)

    def save_ingestion_run(self, run_id: str, payload: dict[str, Any]) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO ingestion_run (
                    ingestion_run_id, source_id, workflow_run_id, status, retry_count, fingerprint, document_id, started_at, completed_at, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(ingestion_run_id) DO UPDATE SET
                    status = excluded.status,
                    retry_count = excluded.retry_count,
                    fingerprint = excluded.fingerprint,
                    document_id = excluded.document_id,
                    started_at = excluded.started_at,
                    completed_at = excluded.completed_at,
                    payload_json = excluded.payload_json
                """,
                (
                    run_id,
                    payload["source_id"],
                    payload["workflow_run_id"],
                    payload["status"],
                    payload["retry_count"],
                    payload["fingerprint"],
                    payload["document_id"],
                    payload["started_at"],
                    payload.get("completed_at"),
                    self._dump_payload(payload),
                ),
            )

    def save_document_record(self, payload: dict[str, Any]) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO document_record (
                    document_id, source_id, source_uri, title, jurisdiction, language, storage_uri, normalized_storage_uri, fingerprint, status, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(document_id) DO UPDATE SET
                    source_id = excluded.source_id,
                    source_uri = excluded.source_uri,
                    title = excluded.title,
                    jurisdiction = excluded.jurisdiction,
                    language = excluded.language,
                    storage_uri = excluded.storage_uri,
                    normalized_storage_uri = excluded.normalized_storage_uri,
                    fingerprint = excluded.fingerprint,
                    status = excluded.status,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    payload["document_id"],
                    payload["source_id"],
                    payload["source_uri"],
                    payload["title"],
                    payload["jurisdiction"],
                    payload["language"],
                    payload["storage_uri"],
                    payload["normalized_storage_uri"],
                    payload["fingerprint"],
                    payload["status"],
                    self._dump_payload(payload),
                ),
            )

    def save_document_lineage(self, lineage_id: str, payload: dict[str, Any]) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO document_lineage (lineage_id, document_id, parent_document_id, relation_type, payload_json)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(lineage_id) DO UPDATE SET
                    document_id = excluded.document_id,
                    parent_document_id = excluded.parent_document_id,
                    relation_type = excluded.relation_type,
                    payload_json = excluded.payload_json
                """,
                (
                    lineage_id,
                    payload["document_id"],
                    payload.get("parent_document_id"),
                    payload["relation_type"],
                    self._dump_payload(payload),
                ),
            )

    def replace_document_segments(self, document_id: str, segments: list[dict[str, Any]]) -> None:
        with connect(self._db_path) as connection:
            connection.execute("DELETE FROM document_segment WHERE document_id = ?", (document_id,))
            connection.executemany(
                """
                INSERT INTO document_segment (
                    segment_id, document_id, ordinal, heading, source_offset, citation_id, text_content, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        segment["segment_id"],
                        document_id,
                        segment["ordinal"],
                        segment["heading"],
                        segment["source_offset"],
                        segment["citation_id"],
                        segment["text_content"],
                        self._dump_payload(segment),
                    )
                    for segment in segments
                ],
            )

    def replace_translation_artifacts(self, document_id: str, artifacts: list[dict[str, Any]]) -> None:
        with connect(self._db_path) as connection:
            connection.execute("DELETE FROM translation_artifact WHERE document_id = ?", (document_id,))
            if artifacts:
                connection.executemany(
                    """
                    INSERT INTO translation_artifact (
                        artifact_id, document_id, source_language, target_language, engine_version, confidence, storage_uri, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            artifact["artifact_id"],
                            document_id,
                            artifact["source_language"],
                            artifact["target_language"],
                            artifact["engine_version"],
                            artifact["confidence"],
                            artifact["storage_uri"],
                            self._dump_payload(artifact),
                        )
                        for artifact in artifacts
                    ],
                )

    def save_knowledge_base(self, payload: dict[str, Any]) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO foundry_iq_knowledge_base (
                    knowledge_base_id, region, scope, connected_sources_json, retrieval_mode, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(knowledge_base_id) DO UPDATE SET
                    region = excluded.region,
                    scope = excluded.scope,
                    connected_sources_json = excluded.connected_sources_json,
                    retrieval_mode = excluded.retrieval_mode,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    payload["knowledge_base_id"],
                    payload["region"],
                    payload["scope"],
                    json.dumps(payload["connected_sources"]),
                    payload["retrieval_mode"],
                    self._dump_payload(payload),
                ),
            )

    def save_sync_run(self, sync_run_id: str, payload: dict[str, Any]) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO foundry_iq_sync_run (
                    sync_run_id, knowledge_base_id, document_id, workflow_run_id, status, indexed_document_count, started_at, completed_at, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(sync_run_id) DO UPDATE SET
                    status = excluded.status,
                    indexed_document_count = excluded.indexed_document_count,
                    started_at = excluded.started_at,
                    completed_at = excluded.completed_at,
                    payload_json = excluded.payload_json
                """,
                (
                    sync_run_id,
                    payload["knowledge_base_id"],
                    payload["document_id"],
                    payload["workflow_run_id"],
                    payload["status"],
                    payload["indexed_document_count"],
                    payload["started_at"],
                    payload.get("completed_at"),
                    self._dump_payload(payload),
                ),
            )

    def replace_retrieval_traces(
        self,
        workflow_run_id: str,
        candidate_rule_id: str,
        traces: list[dict[str, Any]],
    ) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                "DELETE FROM retrieval_trace WHERE workflow_run_id = ? AND candidate_rule_id = ?",
                (workflow_run_id, candidate_rule_id),
            )
            connection.executemany(
                """
                INSERT INTO retrieval_trace (
                    trace_id, workflow_run_id, candidate_rule_id, query, knowledge_base_id, permissions_mode, mode, citations_json, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        trace["trace_id"],
                        workflow_run_id,
                        candidate_rule_id,
                        trace["query"],
                        trace["knowledge_base_id"],
                        trace["permissions_mode"],
                        trace["mode"],
                        json.dumps(trace["returned_citations"]),
                        self._dump_payload(trace),
                    )
                    for trace in traces
                ],
            )

    def replace_assessment_retrieval_traces(
        self,
        workflow_run_id: str,
        assessment_id: str,
        case_id: str,
        traces: list[dict[str, Any]],
    ) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                "DELETE FROM retrieval_trace WHERE workflow_run_id = ? AND assessment_id = ?",
                (workflow_run_id, assessment_id),
            )
            connection.executemany(
                """
                INSERT INTO retrieval_trace (
                    trace_id, workflow_run_id, candidate_rule_id, query, knowledge_base_id, permissions_mode, mode, citations_json, payload_json, case_id, assessment_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        trace["trace_id"],
                        workflow_run_id,
                        None,
                        trace["query"],
                        trace["knowledge_base_id"],
                        trace["permissions_mode"],
                        trace["mode"],
                        json.dumps(trace["returned_citations"]),
                        self._dump_payload(trace),
                        case_id,
                        assessment_id,
                    )
                    for trace in traces
                ],
            )

    def replace_extracted_obligations(
        self,
        workflow_run_id: str,
        document_id: str,
        obligations: list[dict[str, Any]],
    ) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                "DELETE FROM extracted_obligation WHERE workflow_run_id = ? AND document_id = ?",
                (workflow_run_id, document_id),
            )
            connection.executemany(
                """
                INSERT INTO extracted_obligation (
                    obligation_id, workflow_run_id, document_id, citation_id, jurisdiction, obligation_text, confidence, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        obligation["obligation_id"],
                        workflow_run_id,
                        document_id,
                        obligation["citation_id"],
                        obligation["jurisdiction"],
                        obligation["text"],
                        obligation["confidence"],
                        self._dump_payload(obligation),
                    )
                    for obligation in obligations
                ],
            )

    def save_session(self, session: AgUiSession) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO ui_thread_session (
                    session_id, workflow_run_id, channel, transport, fallback_mode, status, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    workflow_run_id = excluded.workflow_run_id,
                    channel = excluded.channel,
                    transport = excluded.transport,
                    fallback_mode = excluded.fallback_mode,
                    status = excluded.status,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    session.session_id,
                    session.workflow_run_id,
                    session.channel,
                    session.transport,
                    session.fallback_mode,
                    session.status,
                    self._dump_payload(session),
                ),
            )

    def replace_session_events(self, session_id: str, workflow_run_id: str, events: list[AgUiEvent]) -> None:
        with connect(self._db_path) as connection:
            connection.execute("DELETE FROM workflow_event WHERE session_id = ?", (session_id,))
            connection.executemany(
                """
                INSERT INTO workflow_event (
                    workflow_event_id, session_id, workflow_run_id, kind, status, title, detail, event_ref, timestamp, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        event.event_id,
                        session_id,
                        workflow_run_id,
                        event.kind,
                        event.status,
                        event.title,
                        event.detail,
                        event.event_ref,
                        event.timestamp,
                        self._dump_payload(event),
                    )
                    for event in events
                ],
            )

    def append_session_event(self, session_id: str, workflow_run_id: str, event: AgUiEvent) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO workflow_event (
                    workflow_event_id, session_id, workflow_run_id, kind, status, title, detail, event_ref, timestamp, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(workflow_event_id) DO UPDATE SET
                    session_id = excluded.session_id,
                    workflow_run_id = excluded.workflow_run_id,
                    kind = excluded.kind,
                    status = excluded.status,
                    title = excluded.title,
                    detail = excluded.detail,
                    event_ref = excluded.event_ref,
                    timestamp = excluded.timestamp,
                    payload_json = excluded.payload_json
                """,
                (
                    event.event_id,
                    session_id,
                    workflow_run_id,
                    event.kind,
                    event.status,
                    event.title,
                    event.detail,
                    event.event_ref,
                    event.timestamp,
                    self._dump_payload(event),
                ),
            )

    def save_interrupt(self, interrupt: WorkflowInterruptSummary, workflow_run_id: str) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO workflow_interrupt (
                    interrupt_id, workflow_run_id, candidate_rule_id, queue, status, resume_token, resolved_at, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(interrupt_id) DO UPDATE SET
                    status = excluded.status,
                    resume_token = excluded.resume_token,
                    resolved_at = excluded.resolved_at,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    interrupt.interrupt_id,
                    workflow_run_id,
                    interrupt.candidate_rule_id,
                    interrupt.queue,
                    interrupt.status,
                    interrupt.resume_token,
                    interrupt.resolved_at,
                    self._dump_payload(interrupt),
                ),
            )

    def save_assessment_interrupt(self, interrupt: AssessmentInterruptSummary, workflow_run_id: str) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO assessment_interrupt (
                    interrupt_id, workflow_run_id, case_id, queue, status, resume_token, resolved_at, request_id, checkpoint_id, interrupt_type, reviewer_response, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(interrupt_id) DO UPDATE SET
                    status = excluded.status,
                    resume_token = excluded.resume_token,
                    resolved_at = excluded.resolved_at,
                    request_id = excluded.request_id,
                    checkpoint_id = excluded.checkpoint_id,
                    interrupt_type = excluded.interrupt_type,
                    reviewer_response = excluded.reviewer_response,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    interrupt.interrupt_id,
                    workflow_run_id,
                    interrupt.case_id,
                    interrupt.queue,
                    interrupt.status,
                    interrupt.resume_token,
                    interrupt.resolved_at,
                    interrupt.request_id,
                    interrupt.checkpoint_id,
                    interrupt.interrupt_type,
                    interrupt.reviewer_response,
                    self._dump_payload(interrupt),
                ),
            )

    def save_rule_version(
        self,
        *,
        rule_version_id: str,
        candidate_rule_id: str | None,
        rule_code: str,
        version_label: str,
        status: str,
        effective_from: str,
        payload: dict[str, Any],
    ) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO rule_version (
                    rule_version_id, candidate_rule_id, rule_code, version_label, status, effective_from, effective_to, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(rule_version_id) DO UPDATE SET
                    candidate_rule_id = excluded.candidate_rule_id,
                    rule_code = excluded.rule_code,
                    version_label = excluded.version_label,
                    status = excluded.status,
                    effective_from = excluded.effective_from,
                    effective_to = excluded.effective_to,
                    payload_json = excluded.payload_json
                """,
                (
                    rule_version_id,
                    candidate_rule_id,
                    rule_code,
                    version_label,
                    status,
                    effective_from,
                    None,
                    self._dump_payload(payload),
                ),
            )

    def list_due_rule_versions(self, as_of: str) -> list[dict[str, Any]]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                """
                SELECT rule_version_id, candidate_rule_id, status, effective_from, payload_json
                FROM rule_version
                WHERE status = 'scheduled' AND effective_from IS NOT NULL AND effective_from <= ?
                ORDER BY effective_from ASC, rule_version_id ASC
                """,
                (as_of,),
            ).fetchall()
        return [
            {
                "rule_version_id": row["rule_version_id"],
                "candidate_rule_id": row["candidate_rule_id"],
                "status": row["status"],
                "effective_from": row["effective_from"],
                "payload": json.loads(row["payload_json"]),
            }
            for row in rows
        ]

    def list_active_rule_versions_missing_impact(self) -> list[str]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                """
                SELECT rv.rule_version_id
                FROM rule_version rv
                LEFT JOIN impact_result ir ON ir.rule_version_id = rv.rule_version_id
                WHERE rv.status = 'active' AND ir.rule_version_id IS NULL
                ORDER BY rv.created_at DESC, rv.rule_version_id DESC
                """
            ).fetchall()
        return [row["rule_version_id"] for row in rows]

    def activate_rule_version(self, rule_version_id: str, activated_at: str) -> dict[str, Any]:
        with connect(self._db_path) as connection:
            row = connection.execute(
                """
                SELECT rule_version_id, candidate_rule_id, status, effective_from, payload_json
                FROM rule_version
                WHERE rule_version_id = ?
                """,
                (rule_version_id,),
            ).fetchone()
            if row is None:
                raise KeyError(rule_version_id)

            payload = json.loads(row["payload_json"])
            current_status = row["status"]
            if current_status != "scheduled":
                return {
                    "rule_version_id": row["rule_version_id"],
                    "candidate_rule_id": row["candidate_rule_id"],
                    "status": current_status,
                    "effective_from": row["effective_from"],
                    "activated_at": payload.get("activated_at"),
                }

            payload["status"] = "active"
            payload["activated_at"] = activated_at
            connection.execute(
                """
                UPDATE rule_version
                SET status = 'active', payload_json = ?, effective_from = ?
                WHERE rule_version_id = ?
                """,
                (self._dump_payload(payload), row["effective_from"], rule_version_id),
            )

            candidate_rule_id = row["candidate_rule_id"]
            if candidate_rule_id:
                candidate_row = connection.execute(
                    "SELECT payload_json FROM candidate_rule WHERE candidate_rule_id = ?",
                    (candidate_rule_id,),
                ).fetchone()
                if candidate_row is not None:
                    candidate = CandidateRuleListItem.model_validate_json(candidate_row["payload_json"])
                    candidate.status = "active"
                    if row["effective_from"]:
                        candidate.effective_date = row["effective_from"]
                    self._upsert_candidate_rule(connection, candidate)

                review_row = connection.execute(
                    "SELECT payload_json FROM candidate_rule_review WHERE candidate_rule_id = ?",
                    (candidate_rule_id,),
                ).fetchone()
                if review_row is not None:
                    review = CandidateRuleReviewPayload.model_validate_json(review_row["payload_json"])
                    review.rule.status = "active"
                    if row["effective_from"]:
                        review.rule.effective_date = row["effective_from"]
                    self._upsert_candidate_rule_review(connection, review)

        return {
            "rule_version_id": row["rule_version_id"],
            "candidate_rule_id": row["candidate_rule_id"],
            "status": "active",
            "effective_from": row["effective_from"],
            "activated_at": activated_at,
        }

    def get_rule_version(self, rule_version_id: str) -> dict[str, Any]:
        with connect(self._db_path) as connection:
            row = connection.execute(
                "SELECT payload_json FROM rule_version WHERE rule_version_id = ?",
                (rule_version_id,),
            ).fetchone()
        if row is None:
            raise KeyError(rule_version_id)
        return json.loads(row["payload_json"])

    def save_impact_result(
        self,
        *,
        impact_result_id: str,
        rule_version_id: str,
        workflow_run_id: str,
        severity: str,
        status: str,
        payload: ImpactPayload,
    ) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO impact_result (
                    impact_result_id, rule_version_id, workflow_run_id, severity, status, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(impact_result_id) DO UPDATE SET
                    rule_version_id = excluded.rule_version_id,
                    workflow_run_id = excluded.workflow_run_id,
                    severity = excluded.severity,
                    status = excluded.status,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    impact_result_id,
                    rule_version_id,
                    workflow_run_id,
                    severity,
                    status,
                    self._dump_payload(payload),
                ),
            )

    def save_impact_snapshot(self, payload: ImpactPayload) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO impact_snapshot (snapshot_id, payload_json)
                VALUES ('current', ?)
                ON CONFLICT(snapshot_id) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (self._dump_payload(payload),),
            )

    def replace_impact_alerts(
        self,
        *,
        impact_result_id: str,
        rule_version_id: str,
        workflow_run_id: str,
        alerts: list[ImpactAlertRow],
    ) -> None:
        with connect(self._db_path) as connection:
            connection.execute("DELETE FROM impact_alert WHERE impact_result_id = ?", (impact_result_id,))
            if alerts:
                connection.executemany(
                    """
                    INSERT INTO impact_alert (
                        alert_id, impact_result_id, rule_version_id, workflow_run_id, title, severity, status, owner, jurisdiction, domain, due_date, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            alert.alert_id,
                            impact_result_id,
                            rule_version_id,
                            workflow_run_id,
                            alert.title,
                            alert.severity,
                            alert.status,
                            alert.owner,
                            alert.jurisdiction,
                            alert.domain,
                            alert.due_date,
                            self._dump_payload(alert),
                        )
                        for alert in alerts
                    ],
                )

    def replace_impact_entity_links(
        self,
        *,
        impact_result_id: str,
        links: list[dict[str, Any]],
    ) -> None:
        with connect(self._db_path) as connection:
            connection.execute("DELETE FROM impact_entity_link WHERE impact_result_id = ?", (impact_result_id,))
            if links:
                connection.executemany(
                    """
                    INSERT INTO impact_entity_link (
                        link_id, impact_result_id, alert_id, entity_type, entity_id, severity, owner, status, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            link["link_id"],
                            impact_result_id,
                            link["alert_id"],
                            link["entity_type"],
                            link["entity_id"],
                            link["severity"],
                            link["owner"],
                            link["status"],
                            self._dump_payload(link),
                        )
                        for link in links
                    ],
                )

    def replace_remediation_tasks(self, tasks: list[RemediationItem]) -> None:
        alert_ids = sorted({task.related_alert_id for task in tasks if task.related_alert_id})
        with connect(self._db_path) as connection:
            if alert_ids:
                placeholders = ",".join("?" for _ in alert_ids)
                connection.execute(
                    f"DELETE FROM remediation_task WHERE alert_id IN ({placeholders})",
                    alert_ids,
                )
            if tasks:
                connection.executemany(
                    """
                    INSERT INTO remediation_task (
                        task_id, alert_id, entity_type, entity_id, owner, due_date, status, payload_json, escalation_status, last_notified_at, escalated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            task.task_id,
                            task.related_alert_id,
                            task.related_entity_type,
                            task.related_entity_id,
                            task.owner,
                            task.due_date,
                            task.status,
                            self._dump_payload(task),
                            task.escalation_status,
                            task.last_notified_at,
                            task.escalated_at,
                        )
                        for task in tasks
                    ],
                )

    def replace_notification_deliveries(self, deliveries: list[NotificationDeliverySummary]) -> None:
        alert_ids = sorted({delivery.alert_id for delivery in deliveries if delivery.alert_id})
        with connect(self._db_path) as connection:
            if alert_ids:
                placeholders = ",".join("?" for _ in alert_ids)
                connection.execute(
                    f"DELETE FROM notification_delivery WHERE alert_id IN ({placeholders})",
                    alert_ids,
                )
            if deliveries:
                connection.executemany(
                    """
                    INSERT INTO notification_delivery (
                        notification_id, alert_id, channel, recipient, status, sent_at, payload_json, attempt_count, last_attempt_at, next_attempt_at, purpose, reminder_round, error_message
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            delivery.notification_id,
                            delivery.alert_id,
                            delivery.channel,
                            delivery.recipient,
                            delivery.status,
                            delivery.sent_at,
                            self._dump_payload(delivery),
                            delivery.attempt_count,
                            delivery.last_attempt_at,
                            delivery.next_attempt_at,
                            delivery.purpose,
                            delivery.reminder_round,
                            delivery.error_message,
                        )
                        for delivery in deliveries
                    ],
                )

    def list_notification_deliveries(self) -> list[NotificationDeliverySummary]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                "SELECT payload_json FROM notification_delivery ORDER BY sent_at DESC, notification_id DESC"
            ).fetchall()
        return [NotificationDeliverySummary.model_validate_json(row["payload_json"]) for row in rows]

    def list_due_notification_retries(self, as_of: str) -> list[NotificationDeliverySummary]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                """
                SELECT payload_json
                FROM notification_delivery
                WHERE status IN ('failed', 'retry_pending')
                  AND (next_attempt_at IS NULL OR next_attempt_at <= ?)
                ORDER BY COALESCE(next_attempt_at, sent_at) ASC, notification_id ASC
                """,
                (as_of,),
            ).fetchall()
        return [NotificationDeliverySummary.model_validate_json(row["payload_json"]) for row in rows]

    def update_notification_delivery(self, delivery: NotificationDeliverySummary) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                UPDATE notification_delivery
                SET status = ?, sent_at = ?, payload_json = ?, attempt_count = ?, last_attempt_at = ?, next_attempt_at = ?,
                    purpose = ?, reminder_round = ?, error_message = ?
                WHERE notification_id = ?
                """,
                (
                    delivery.status,
                    delivery.sent_at,
                    self._dump_payload(delivery),
                    delivery.attempt_count,
                    delivery.last_attempt_at,
                    delivery.next_attempt_at,
                    delivery.purpose,
                    delivery.reminder_round,
                    delivery.error_message,
                    delivery.notification_id,
                ),
            )

    def create_notification_delivery(self, delivery: NotificationDeliverySummary) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO notification_delivery (
                    notification_id, alert_id, channel, recipient, status, sent_at, payload_json, attempt_count, last_attempt_at, next_attempt_at, purpose, reminder_round, error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    delivery.notification_id,
                    delivery.alert_id,
                    delivery.channel,
                    delivery.recipient,
                    delivery.status,
                    delivery.sent_at,
                    self._dump_payload(delivery),
                    delivery.attempt_count,
                    delivery.last_attempt_at,
                    delivery.next_attempt_at,
                    delivery.purpose,
                    delivery.reminder_round,
                    delivery.error_message,
                ),
            )

    def list_overdue_remediation_tasks(self, as_of_date: str) -> list[RemediationItem]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                """
                SELECT payload_json
                FROM remediation_task
                WHERE status != 'Closed' AND due_date <= ?
                ORDER BY due_date ASC, task_id ASC
                """,
                (as_of_date,),
            ).fetchall()
        return [RemediationItem.model_validate_json(row["payload_json"]) for row in rows]

    def update_remediation_task(self, task: RemediationItem) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                UPDATE remediation_task
                SET owner = ?, due_date = ?, status = ?, payload_json = ?, escalation_status = ?, last_notified_at = ?, escalated_at = ?, updated_at = CURRENT_TIMESTAMP
                WHERE task_id = ?
                """,
                (
                    task.owner,
                    task.due_date,
                    task.status,
                    self._dump_payload(task),
                    task.escalation_status,
                    task.last_notified_at,
                    task.escalated_at,
                    task.task_id,
                ),
            )

    def save_ops_alarms(self, alarms: list[SlaAlarmSummary]) -> None:
        with connect(self._db_path) as connection:
            connection.execute("DELETE FROM ops_alarm")
            if alarms:
                connection.executemany(
                    """
                    INSERT INTO ops_alarm (
                        alarm_id, scope, severity, status, summary, owner, due_by, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            alarm.alarm_id,
                            alarm.scope,
                            alarm.severity,
                            alarm.status,
                            alarm.summary,
                            alarm.owner,
                            alarm.due_by,
                            self._dump_payload(alarm),
                        )
                        for alarm in alarms
                    ],
                )

    def list_ops_alarms(self) -> list[SlaAlarmSummary]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                "SELECT payload_json FROM ops_alarm ORDER BY severity DESC, updated_at DESC, alarm_id ASC"
            ).fetchall()
        return [SlaAlarmSummary.model_validate_json(row["payload_json"]) for row in rows]

    def replace_impact_retrieval_traces(
        self,
        *,
        workflow_run_id: str,
        impact_result_id: str,
        rule_version_id: str,
        traces: list[dict[str, Any]],
    ) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                "DELETE FROM retrieval_trace WHERE workflow_run_id = ? AND impact_result_id = ?",
                (workflow_run_id, impact_result_id),
            )
            connection.executemany(
                """
                INSERT INTO retrieval_trace (
                    trace_id, workflow_run_id, candidate_rule_id, query, knowledge_base_id, permissions_mode, mode, citations_json, payload_json, rule_version_id, impact_result_id, alert_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        trace["trace_id"],
                        workflow_run_id,
                        None,
                        trace["query"],
                        trace["knowledge_base_id"],
                        trace["permissions_mode"],
                        trace["mode"],
                        json.dumps(trace["returned_citations"]),
                        self._dump_payload(trace),
                        rule_version_id,
                        impact_result_id,
                        trace.get("alert_id"),
                    )
                    for trace in traces
                ],
            )

    def get_impact_alert(self, alert_id: str) -> ImpactAlertRow:
        with connect(self._db_path) as connection:
            row = connection.execute(
                "SELECT payload_json FROM impact_alert WHERE alert_id = ?",
                (alert_id,),
            ).fetchone()
        if row is None:
            raise KeyError(alert_id)
        return ImpactAlertRow.model_validate_json(row["payload_json"])

    def get_session(self, session_id: str) -> AgUiSession:
        with connect(self._db_path) as connection:
            row = connection.execute(
                "SELECT payload_json FROM ui_thread_session WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        if row is None:
            raise KeyError(session_id)
        return AgUiSession.model_validate_json(row["payload_json"])

    def list_workflow_sessions(self, workflow_run_id: str) -> list[AgUiSession]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                "SELECT payload_json FROM ui_thread_session WHERE workflow_run_id = ? ORDER BY updated_at DESC",
                (workflow_run_id,),
            ).fetchall()
        return [AgUiSession.model_validate_json(row["payload_json"]) for row in rows]

    def list_workflow_events(self, session_id: str) -> list[AgUiEvent]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                "SELECT payload_json FROM workflow_event WHERE session_id = ? ORDER BY timestamp ASC, workflow_event_id ASC",
                (session_id,),
            ).fetchall()
        return [AgUiEvent.model_validate_json(row["payload_json"]) for row in rows]

    def list_workflow_interrupts(self, workflow_run_id: str) -> list[WorkflowInterruptSummary]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                "SELECT payload_json FROM workflow_interrupt WHERE workflow_run_id = ? ORDER BY updated_at DESC",
                (workflow_run_id,),
            ).fetchall()
        return [WorkflowInterruptSummary.model_validate_json(row["payload_json"]) for row in rows]

    def list_assessment_interrupts(self, workflow_run_id: str) -> list[AssessmentInterruptSummary]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                "SELECT payload_json FROM assessment_interrupt WHERE workflow_run_id = ? ORDER BY updated_at DESC",
                (workflow_run_id,),
            ).fetchall()
        return [AssessmentInterruptSummary.model_validate_json(row["payload_json"]) for row in rows]

    def list_workflows(self) -> list[WorkflowSummary]:
        with connect(self._db_path) as connection:
            rows = connection.execute("SELECT payload_json FROM workflow_run ORDER BY workflow_run_id").fetchall()
        return [WorkflowSummary.model_validate_json(row["payload_json"]) for row in rows]

    def get_workflow(self, workflow_run_id: str) -> WorkflowSummary:
        with connect(self._db_path) as connection:
            row = connection.execute(
                "SELECT payload_json FROM workflow_run WHERE workflow_run_id = ?",
                (workflow_run_id,),
            ).fetchone()
        if row is None:
            raise KeyError(workflow_run_id)
        return WorkflowSummary.model_validate_json(row["payload_json"])

    def list_regulatory_updates(self) -> list[RegulatoryUpdateListItem]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                "SELECT payload_json FROM regulatory_update ORDER BY updated_at DESC, confidence DESC, update_id"
            ).fetchall()
        return [
            RegulatoryUpdateListItem(
                id=item.id,
                source_id=item.source_id,
                regulator=item.regulator,
                jurisdiction=item.jurisdiction,
                title=item.title,
                severity=item.severity,
                status=item.status,
                confidence=item.confidence,
                attachments=item.attachments,
                detected_at=item.detected_at,
                effective_date=item.effective_date,
                workflow_run_id=item.workflow_run_id,
                conflict_count=len(item.conflict_flags),
            )
            for item in (RegulatoryUpdateDetail.model_validate_json(row["payload_json"]) for row in rows)
        ]

    def get_regulatory_update(self, update_id: str) -> RegulatoryUpdateDetail:
        with connect(self._db_path) as connection:
            row = connection.execute(
                "SELECT payload_json FROM regulatory_update WHERE update_id = ?",
                (update_id,),
            ).fetchone()
        if row is None:
            raise KeyError(update_id)
        return RegulatoryUpdateDetail.model_validate_json(row["payload_json"])

    def list_cases(self) -> list[CaseQueueItem]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                "SELECT payload_json FROM case_record ORDER BY risk_score DESC, case_id"
            ).fetchall()
        return [CaseQueueItem.model_validate_json(row["payload_json"]) for row in rows]

    def get_case_workspace(self, case_id: str) -> CaseWorkspacePayload:
        with connect(self._db_path) as connection:
            row = connection.execute(
                "SELECT payload_json FROM case_workspace WHERE case_id = ?",
                (case_id,),
            ).fetchone()
        if row is None:
            raise KeyError(case_id)
        return CaseWorkspacePayload.model_validate_json(row["payload_json"])

    def list_candidate_rules(self) -> list[CandidateRuleListItem]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                "SELECT payload_json FROM candidate_rule ORDER BY updated_at DESC, confidence DESC, candidate_rule_id"
            ).fetchall()
        return [CandidateRuleListItem.model_validate_json(row["payload_json"]) for row in rows]

    def get_candidate_rule_review(self, candidate_rule_id: str) -> CandidateRuleReviewPayload:
        with connect(self._db_path) as connection:
            row = connection.execute(
                "SELECT payload_json FROM candidate_rule_review WHERE candidate_rule_id = ?",
                (candidate_rule_id,),
            ).fetchone()
        if row is None:
            raise KeyError(candidate_rule_id)
        return CandidateRuleReviewPayload.model_validate_json(row["payload_json"])

    def record_candidate_rule_decision(
        self,
        candidate_rule_id: str,
        decision: str,
        comment: str,
        effective_from: str | None,
    ) -> CandidateRuleDecisionResponse:
        review = self.get_candidate_rule_review(candidate_rule_id)
        rule = review.rule
        status_map = {
            "approve": "approved",
            "reject": "rejected",
            "request_changes": "changes_requested",
            "approve_as_draft": "draft_approved",
            "schedule_activation": "scheduled",
        }
        decided_at = self._now()
        rule.status = status_map[decision]
        if effective_from:
            rule.effective_date = effective_from
        review.decision_history.append(
            DecisionHistoryEntry(
                decision=decision,
                actor="human-reviewer",
                decided_at=decided_at,
                comment=comment,
            )
        )
        if review.interrupt is not None:
            review.interrupt.status = "resolved"
            review.interrupt.reviewer_response = decision
            review.interrupt.resolved_at = decided_at

        session = self.get_session(review.live_session_id)
        session.status = "completed"
        if review.interrupt is not None:
            session.interrupts = [review.interrupt]
        approval_event = AgUiEvent(
            event_id=f"{session.session_id}-approval-{uuid4().hex[:8]}",
            kind="approval",
            status="completed",
            title=f"Reviewer decision recorded: {decision}",
            detail=comment,
            timestamp=decided_at,
            event_ref=candidate_rule_id,
        )
        session.events.append(approval_event)

        with connect(self._db_path) as connection:
            self._upsert_candidate_rule(connection, rule)
            self._upsert_candidate_rule_review(connection, review)
            connection.execute(
                """
                INSERT INTO ui_thread_session (
                    session_id, workflow_run_id, channel, transport, fallback_mode, status, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    workflow_run_id = excluded.workflow_run_id,
                    channel = excluded.channel,
                    transport = excluded.transport,
                    fallback_mode = excluded.fallback_mode,
                    status = excluded.status,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    session.session_id,
                    session.workflow_run_id,
                    session.channel,
                    session.transport,
                    session.fallback_mode,
                    session.status,
                    self._dump_payload(session),
                ),
            )
            connection.execute(
                """
                INSERT INTO workflow_event (
                    workflow_event_id, session_id, workflow_run_id, kind, status, title, detail, event_ref, timestamp, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(workflow_event_id) DO UPDATE SET
                    session_id = excluded.session_id,
                    workflow_run_id = excluded.workflow_run_id,
                    kind = excluded.kind,
                    status = excluded.status,
                    title = excluded.title,
                    detail = excluded.detail,
                    event_ref = excluded.event_ref,
                    timestamp = excluded.timestamp,
                    payload_json = excluded.payload_json
                """,
                (
                    approval_event.event_id,
                    session.session_id,
                    session.workflow_run_id,
                    approval_event.kind,
                    approval_event.status,
                    approval_event.title,
                    approval_event.detail,
                    approval_event.event_ref,
                    approval_event.timestamp,
                    self._dump_payload(approval_event),
                ),
            )
            if review.interrupt is not None:
                connection.execute(
                    """
                    INSERT INTO workflow_interrupt (
                        interrupt_id, workflow_run_id, candidate_rule_id, queue, status, resume_token, resolved_at, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(interrupt_id) DO UPDATE SET
                        status = excluded.status,
                        resume_token = excluded.resume_token,
                        resolved_at = excluded.resolved_at,
                        payload_json = excluded.payload_json,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (
                        review.interrupt.interrupt_id,
                        session.workflow_run_id,
                        review.interrupt.candidate_rule_id,
                        review.interrupt.queue,
                        review.interrupt.status,
                        review.interrupt.resume_token,
                        review.interrupt.resolved_at,
                        self._dump_payload(review.interrupt),
                    ),
                )
            if decision in {"approve", "schedule_activation", "approve_as_draft"}:
                connection.execute(
                    """
                    INSERT INTO rule_version (
                        rule_version_id, candidate_rule_id, rule_code, version_label, status, effective_from, effective_to, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(rule_version_id) DO UPDATE SET
                        candidate_rule_id = excluded.candidate_rule_id,
                        rule_code = excluded.rule_code,
                        version_label = excluded.version_label,
                        status = excluded.status,
                        effective_from = excluded.effective_from,
                        effective_to = excluded.effective_to,
                        payload_json = excluded.payload_json
                    """,
                    (
                        f"rv_{candidate_rule_id}",
                        candidate_rule_id,
                        candidate_rule_id.upper(),
                        "vNext",
                        rule.status,
                        rule.effective_date,
                        None,
                        self._dump_payload(
                            {
                                "candidate_rule_id": candidate_rule_id,
                                "status": rule.status,
                                "effective_from": rule.effective_date,
                                "decided_at": decided_at,
                            }
                        ),
                    ),
                )

        self.append_audit_event(
            AuditEvent(
                id=f"evt_{uuid4().hex}",
                event_type="review_decision",
                timestamp=decided_at,
                actor="human-reviewer",
                summary=f"Decision `{decision}` recorded for {candidate_rule_id}: {comment}",
                entity_type="candidate-rule",
                entity_id=candidate_rule_id,
                evidence_refs=[candidate_rule_id, review.live_session_id],
            )
        )
        return CandidateRuleDecisionResponse(
            candidate_rule_id=candidate_rule_id,
            decision=decision,
            status=rule.status,
            comment=comment,
            decided_at=decided_at,
        )

    def record_case_assessment_decision(
        self,
        case_id: str,
        action: str,
        comment: str,
    ) -> CaseAssessmentDecisionResponse:
        workspace = self.get_case_workspace(case_id)
        workflow = self.get_workflow(workspace.linked_workflow_run_id)
        session = self.get_session(workspace.live_session_id)
        decided_at = self._now()

        status_map = {
            "provide_information": (
                "Awaiting Advisor Input",
                "Collect additional evidence from advisor",
                "Evidence Requested Before Final Decision",
                "The reviewer requested additional information before the case can proceed.",
                "awaiting_information",
                "interrupted",
            ),
            "approve_with_conditions": (
                "Approved with Conditions",
                "Proceed with conditions",
                "Approved with Conditions",
                "The reviewer approved the case with recorded conditions and finalized the generated document package.",
                "approved_with_conditions",
                "completed",
            ),
            "escalate_to_legal": (
                "Escalated to Legal",
                "Escalated for legal review",
                "Escalated for Additional Legal Review",
                "The reviewer escalated the case for additional legal consideration before release.",
                "escalated",
                "completed",
            ),
            "reject_case": (
                "Rejected",
                "Reject proposal",
                "Proposal Rejected",
                "The reviewer rejected the case and closed the approval workflow.",
                "rejected",
                "completed",
            ),
        }
        (
            workspace.status,
            workspace.case.recommendation,
            workspace.recommendation_title,
            workspace.recommendation_body,
            response_status,
            session_status,
        ) = status_map[action]
        workspace.case.stage = workspace.status
        workspace.footer_actions = []
        if workspace.approval_summary is not None:
            prior_mode = workspace.approval_summary.approval_mode
            workspace.approval_summary.decided_by = "human-reviewer"
            workspace.approval_summary.approval_mode = {
                "provide_information": "evidence_hold",
                "approve_with_conditions": "manual_approved",
                "escalate_to_legal": "escalated",
                "reject_case": "rejected",
            }[action]
            workspace.approval_summary.requires_human_review = action != "approve_with_conditions"
            workspace.approval_summary.routing_reason = (
                f"Reviewer action `{action}` recorded after initial {prior_mode} routing."
            )
        if workspace.recommendation_package is not None:
            workspace.recommendation_package.approval_mode = {
                "provide_information": "evidence_hold",
                "approve_with_conditions": "manual_approved",
                "escalate_to_legal": "escalated",
                "reject_case": "rejected",
            }[action]
            workspace.recommendation_package.recommended_action = action
            workspace.recommendation_package.recommended_title = workspace.recommendation_title
            workspace.recommendation_package.recommended_body = workspace.recommendation_body
            if comment:
                workspace.recommendation_package.conditions = [
                    *workspace.recommendation_package.conditions,
                    f"Reviewer note: {comment}",
                ]
        workspace.decision_history.append(
            DecisionHistoryEntry(
                decision=action,
                actor="human-reviewer",
                decided_at=decided_at,
                comment=comment,
                decision_basis=workspace.approval_summary.approval_mode if workspace.approval_summary is not None else None,
                interrupt_id=workspace.review_interrupt.interrupt_id if workspace.review_interrupt is not None else None,
            )
        )
        workspace.generated_documents = self._document_agent.finalize(workspace, action, comment)
        if workspace.review_interrupt is not None:
            workspace.review_interrupt.status = "resolved"
            workspace.review_interrupt.reviewer_response = action
            workspace.review_interrupt.resolved_at = decided_at
        if action != "provide_information":
            workspace.open_questions = []

        session.status = session_status
        session.interrupts = [workspace.review_interrupt] if workspace.review_interrupt is not None else []
        session_event = AgUiEvent(
            event_id=f"{session.session_id}-case-{uuid4().hex[:8]}",
            kind="approval",
            status="completed" if session_status == "completed" else "pending",
            title=f"Reviewer action recorded: {action}",
            detail=comment,
            timestamp=decided_at,
            event_ref=case_id,
        )
        session.events.append(session_event)

        workflow.status = "completed" if action in {"approve_with_conditions", "escalate_to_legal", "reject_case"} else "paused"
        workflow.current_stage = "completed" if workflow.status == "completed" else "awaiting_information"
        workflow.percent_complete = 100 if workflow.status == "completed" else 88
        workflow.ended_at = decided_at if workflow.status == "completed" else None
        workflow.latest_request_id = workspace.review_interrupt.request_id if workspace.review_interrupt is not None else workflow.latest_request_id
        workflow.pending_checkpoint_id = None if workflow.status == "completed" else workflow.pending_checkpoint_id
        for step in workflow.steps:
            if step.name == "RequestEscalationApprovalIfNeeded":
                step.status = "completed"
                step.ended_at = decided_at
            if step.name == "PersistRecommendation":
                step.status = "completed" if workflow.status == "completed" else "running"
                step.ended_at = decided_at if workflow.status == "completed" else None
        if action == "provide_information":
            workflow.errors = ["Additional advisor evidence requested before recommendation can be finalized."]
        else:
            workflow.errors = []
        self._apply_case_workflow_graph_transition(
            workflow=workflow,
            action=action,
            decided_at=decided_at,
        )

        with connect(self._db_path) as connection:
            self._upsert_workflow(connection, workflow)
            connection.execute(
                """
                INSERT INTO case_record (
                    case_id, client, product, status, owner, risk_score, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(case_id) DO UPDATE SET
                    client = excluded.client,
                    product = excluded.product,
                    status = excluded.status,
                    owner = excluded.owner,
                    risk_score = excluded.risk_score,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    workspace.case.id,
                    workspace.case.client,
                    workspace.case.product,
                    workspace.case.stage,
                    workspace.case.owner,
                    workspace.case.risk_score,
                    self._dump_payload(workspace.case),
                ),
            )
            connection.execute(
                """
                INSERT INTO case_workspace (case_id, workflow_run_id, payload_json)
                VALUES (?, ?, ?)
                ON CONFLICT(case_id) DO UPDATE SET
                    workflow_run_id = excluded.workflow_run_id,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (workspace.case.id, workspace.linked_workflow_run_id, self._dump_payload(workspace)),
            )
            connection.execute(
                """
                INSERT INTO assessment (
                    assessment_id, case_id, workflow_run_id, recommendation, status, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(assessment_id) DO UPDATE SET
                    workflow_run_id = excluded.workflow_run_id,
                    recommendation = excluded.recommendation,
                    status = excluded.status,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    workspace.linked_assessment_id,
                    workspace.case.id,
                    workspace.linked_workflow_run_id,
                    workspace.recommendation_title,
                    workspace.status,
                    self._dump_payload(workspace),
                ),
            )
            connection.execute(
                """
                INSERT INTO ui_thread_session (
                    session_id, workflow_run_id, channel, transport, fallback_mode, status, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    workflow_run_id = excluded.workflow_run_id,
                    channel = excluded.channel,
                    transport = excluded.transport,
                    fallback_mode = excluded.fallback_mode,
                    status = excluded.status,
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    session.session_id,
                    session.workflow_run_id,
                    session.channel,
                    session.transport,
                    session.fallback_mode,
                    session.status,
                    self._dump_payload(session),
                ),
            )
            connection.execute(
                """
                INSERT INTO workflow_event (
                    workflow_event_id, session_id, workflow_run_id, kind, status, title, detail, event_ref, timestamp, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(workflow_event_id) DO UPDATE SET
                    session_id = excluded.session_id,
                    workflow_run_id = excluded.workflow_run_id,
                    kind = excluded.kind,
                    status = excluded.status,
                    title = excluded.title,
                    detail = excluded.detail,
                    event_ref = excluded.event_ref,
                    timestamp = excluded.timestamp,
                    payload_json = excluded.payload_json
                """,
                (
                    session_event.event_id,
                    session.session_id,
                    session.workflow_run_id,
                    session_event.kind,
                    session_event.status,
                    session_event.title,
                    session_event.detail,
                    session_event.event_ref,
                    session_event.timestamp,
                    self._dump_payload(session_event),
                ),
            )
            if workspace.review_interrupt is not None:
                connection.execute(
                    """
                    INSERT INTO assessment_interrupt (
                        interrupt_id, workflow_run_id, case_id, queue, status, resume_token, resolved_at, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(interrupt_id) DO UPDATE SET
                        status = excluded.status,
                        resume_token = excluded.resume_token,
                        resolved_at = excluded.resolved_at,
                        payload_json = excluded.payload_json,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (
                        workspace.review_interrupt.interrupt_id,
                        workspace.linked_workflow_run_id,
                        workspace.review_interrupt.case_id,
                        workspace.review_interrupt.queue,
                        workspace.review_interrupt.status,
                        workspace.review_interrupt.resume_token,
                        workspace.review_interrupt.resolved_at,
                        self._dump_payload(workspace.review_interrupt),
                    ),
                )

        self.append_audit_event(
            AuditEvent(
                id=f"evt_{uuid4().hex}",
                event_type="assessment_decision",
                timestamp=decided_at,
                actor="human-reviewer",
                summary=f"Decision `{action}` recorded for {case_id}: {comment}",
                entity_type="case",
                entity_id=case_id,
                evidence_refs=[case_id, workspace.live_session_id],
            )
        )
        self.append_audit_event(
            AuditEvent(
                id=f"evt_{uuid4().hex}",
                event_type="assessment_decision",
                timestamp=decided_at,
                actor="human-reviewer",
                summary=f"Assessment `{workspace.linked_assessment_id}` advanced with action `{action}`.",
                entity_type="assessment",
                entity_id=workspace.linked_assessment_id,
                evidence_refs=[workspace.linked_assessment_id, workspace.live_session_id],
            )
        )
        return CaseAssessmentDecisionResponse(
            case_id=case_id,
            action=action,
            status=response_status,
            resumed_at=decided_at,
        )

    def _apply_case_workflow_graph_transition(
        self,
        *,
        workflow: WorkflowSummary,
        action: str,
        decided_at: str,
    ) -> None:
        status_map = {
            "provide_information": {
                "review_gateway": "completed",
                "analyst_review": "completed",
                "persist_recommendation": "paused",
            },
            "approve_with_conditions": {
                "review_gateway": "completed",
                "analyst_review": "completed",
                "persist_recommendation": "completed",
            },
            "escalate_to_legal": {
                "review_gateway": "completed",
                "analyst_review": "completed",
                "persist_recommendation": "completed",
            },
            "reject_case": {
                "review_gateway": "completed",
                "analyst_review": "completed",
                "persist_recommendation": "completed",
            },
        }
        edge_status = {
            "provide_information": "paused",
            "approve_with_conditions": "completed",
            "escalate_to_legal": "completed",
            "reject_case": "completed",
        }[action]

        for node in workflow.graph_nodes:
            if node.node_id in status_map[action]:
                node.status = status_map[action][node.node_id]
            if node.node_id == "persist_recommendation":
                node.detail = (
                    "Workflow is waiting for the advisor to supply additional evidence before persistence can finalize."
                    if action == "provide_information"
                    else "Reviewer decision resumed the workflow and persisted refreshed read models."
                )

        for edge in workflow.graph_edges:
            if edge.edge_id == "analyst_to_persist":
                edge.status = edge_status
            if edge.edge_id == "review_to_analyst":
                edge.status = "completed"

        workflow.active_path = [
            "load_case_facts",
            "resolve_jurisdictions",
            "policy_conflict_agent",
            "evidence_sufficiency_agent",
            "risk_assessment_agent",
            "recommendation_aggregator",
            "generate_draft_memo",
            "approval_policy_gate",
            "review_gateway",
            "analyst_review",
        ]
        if action != "provide_information":
            workflow.active_path.append("persist_recommendation")
            workflow.agent_outputs.append(f"Reviewer decision persisted at {decided_at}: {action}.")
        else:
            workflow.agent_outputs.append(f"Reviewer requested additional information at {decided_at}.")

    def record_impact_alert_decision(
        self,
        *,
        alert_id: str,
        action: str,
        owner: str | None,
        comment: str,
    ) -> ImpactAlertDecisionResponse:
        payload = self.get_impact()
        alert = self.get_impact_alert(alert_id)
        acted_at = self._now()

        status_map = {
            "acknowledge": "acknowledged",
            "assign_owner": "owned",
            "close": "closed",
        }
        new_status = status_map[action]
        new_owner = owner or alert.owner

        for item in payload.alert_feed:
            if item.alert_id == alert_id:
                item.status = new_status
                item.owner = new_owner
        for item in payload.impacted_cases:
            if item.alert_id == alert_id:
                item.owner = new_owner
        for item in payload.impacted_portfolios:
            if item.alert_id == alert_id:
                item.owner = new_owner
        for task in payload.remediation_items:
            if task.related_alert_id == alert_id:
                task.owner = new_owner
                task.status = "Closed" if action == "close" else "In Progress" if action == "acknowledge" else "Assigned"

        with connect(self._db_path) as connection:
            metadata = connection.execute(
                """
                SELECT impact_result_id, workflow_run_id, rule_version_id
                FROM impact_alert
                WHERE alert_id = ?
                """,
                (alert_id,),
            ).fetchone()
            if metadata is None:
                raise KeyError(alert_id)
            connection.execute(
                """
                UPDATE impact_alert
                SET status = ?, owner = ?, payload_json = ?, updated_at = CURRENT_TIMESTAMP
                WHERE alert_id = ?
                """,
                (
                    new_status,
                    new_owner,
                    self._dump_payload(
                        alert.model_copy(update={"status": new_status, "owner": new_owner})
                    ),
                    alert_id,
                ),
            )
            connection.execute(
                """
                UPDATE impact_entity_link
                SET owner = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE alert_id = ?
                """,
                (new_owner, new_status, alert_id),
            )
            connection.execute(
                """
                UPDATE remediation_task
                SET owner = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE alert_id = ?
                """,
                (
                    new_owner,
                    "Closed" if action == "close" else "In Progress" if action == "acknowledge" else "Assigned",
                    alert_id,
                ),
            )
            connection.execute(
                """
                INSERT INTO impact_snapshot (snapshot_id, payload_json)
                VALUES ('current', ?)
                ON CONFLICT(snapshot_id) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (self._dump_payload(payload),),
            )
            connection.execute(
                """
                UPDATE impact_result
                SET payload_json = ?, updated_at = CURRENT_TIMESTAMP
                WHERE impact_result_id = ?
                """,
                (self._dump_payload(payload), metadata["impact_result_id"]),
            )

        session = self.get_session(payload.live_session_id)
        event = AgUiEvent(
            event_id=f"{session.session_id}-alert-{uuid4().hex[:8]}",
            kind="approval",
            status="completed",
            title=f"Alert action recorded: {action}",
            detail=comment,
            timestamp=acted_at,
            event_ref=alert_id,
        )
        session.events.append(event)
        self.save_session(session)
        self.append_session_event(session.session_id, session.workflow_run_id, event)

        self.append_audit_event(
            AuditEvent(
                id=f"evt_{uuid4().hex}",
                event_type="impact_alert_action",
                timestamp=acted_at,
                actor="human-reviewer",
                summary=f"Alert {alert_id} moved to {new_status} by {new_owner}: {comment}",
                entity_type="alert",
                entity_id=alert_id,
                evidence_refs=[alert_id, metadata["rule_version_id"], payload.live_session_id],
            )
        )
        for case in payload.impacted_cases:
            if case.alert_id == alert_id:
                self.append_audit_event(
                    AuditEvent(
                        id=f"evt_{uuid4().hex}",
                        event_type="impact_alert_action",
                        timestamp=acted_at,
                        actor="human-reviewer",
                        summary=f"Rule-version-linked alert {alert_id} updated for case {case.case_id}.",
                        entity_type="case",
                        entity_id=case.case_id,
                        evidence_refs=[alert_id, metadata["rule_version_id"]],
                    )
                )

        return ImpactAlertDecisionResponse(
            alert_id=alert_id,
            action=action,
            status=new_status,
            owner=new_owner,
            acted_at=acted_at,
        )

    def get_impact(self) -> ImpactPayload:
        with connect(self._db_path) as connection:
            row = connection.execute(
                "SELECT payload_json FROM impact_snapshot WHERE snapshot_id = 'current'"
            ).fetchone()
        if row is None:
            raise KeyError("current")
        return ImpactPayload.model_validate_json(row["payload_json"])

    def _insert_audit_event(self, connection, event: AuditEvent, replace: bool = False) -> None:
        if replace:
            connection.execute(
                """
                INSERT INTO audit_event (
                    audit_event_id, event_type, timestamp, actor, summary, entity_type, entity_id, evidence_refs_json, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(audit_event_id) DO UPDATE SET
                    event_type = excluded.event_type,
                    timestamp = excluded.timestamp,
                    actor = excluded.actor,
                    summary = excluded.summary,
                    entity_type = excluded.entity_type,
                    entity_id = excluded.entity_id,
                    evidence_refs_json = excluded.evidence_refs_json,
                    payload_json = excluded.payload_json
                """,
                (
                    event.id,
                    event.event_type,
                    event.timestamp,
                    event.actor,
                    event.summary,
                    event.entity_type,
                    event.entity_id,
                    json.dumps(event.evidence_refs),
                    self._dump_payload(event),
                ),
            )
            return

        connection.execute(
            """
            INSERT INTO audit_event (
                audit_event_id, event_type, timestamp, actor, summary, entity_type, entity_id, evidence_refs_json, payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event.id,
                event.event_type,
                event.timestamp,
                event.actor,
                event.summary,
                event.entity_type,
                event.entity_id,
                json.dumps(event.evidence_refs),
                self._dump_payload(event),
            ),
        )

    def append_audit_event(self, event: AuditEvent) -> None:
        with connect(self._db_path) as connection:
            self._insert_audit_event(connection, event, replace=False)

    def save_scheduled_job(self, job: ScheduledJobSummary) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO scheduled_job (
                    job_id, job_type, enabled, schedule_policy, default_interval_minutes, owner,
                    last_dispatched_at, next_dispatch_at, last_success_at, last_status, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(job_id) DO UPDATE SET
                    job_type = excluded.job_type,
                    enabled = excluded.enabled,
                    schedule_policy = excluded.schedule_policy,
                    default_interval_minutes = excluded.default_interval_minutes,
                    owner = excluded.owner,
                    last_dispatched_at = COALESCE(excluded.last_dispatched_at, scheduled_job.last_dispatched_at),
                    next_dispatch_at = COALESCE(excluded.next_dispatch_at, scheduled_job.next_dispatch_at),
                    last_success_at = COALESCE(excluded.last_success_at, scheduled_job.last_success_at),
                    last_status = COALESCE(excluded.last_status, scheduled_job.last_status),
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    job.job_id,
                    job.job_type,
                    int(job.enabled),
                    job.schedule_policy,
                    job.default_interval_minutes,
                    job.owner,
                    job.last_dispatched_at,
                    job.next_dispatch_at,
                    job.last_success_at,
                    job.last_status,
                    "{}",
                ),
            )

    def list_scheduled_jobs(self) -> list[ScheduledJobSummary]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                """
                SELECT job_id, job_type, enabled, schedule_policy, default_interval_minutes, owner,
                       last_dispatched_at, next_dispatch_at, last_success_at, last_status
                FROM scheduled_job
                ORDER BY job_type ASC
                """
            ).fetchall()
        return [
            ScheduledJobSummary(
                job_id=row["job_id"],
                job_type=row["job_type"],
                enabled=bool(row["enabled"]),
                schedule_policy=row["schedule_policy"],
                default_interval_minutes=row["default_interval_minutes"],
                owner=row["owner"],
                last_dispatched_at=row["last_dispatched_at"],
                next_dispatch_at=row["next_dispatch_at"],
                last_success_at=row["last_success_at"],
                last_status=row["last_status"],
            )
            for row in rows
        ]

    def list_due_scheduled_jobs(self, *, as_of: str, job_types: list[str] | None = None) -> list[ScheduledJobSummary]:
        query = (
            "SELECT job_id, job_type, enabled, schedule_policy, default_interval_minutes, owner, "
            "last_dispatched_at, next_dispatch_at, last_success_at, last_status "
            "FROM scheduled_job WHERE enabled = 1 AND (next_dispatch_at IS NULL OR next_dispatch_at <= ?)"
        )
        params: list[object] = [as_of]
        if job_types:
            placeholders = ",".join("?" for _ in job_types)
            query += f" AND job_type IN ({placeholders})"
            params.extend(job_types)
        query += " ORDER BY next_dispatch_at ASC, job_type ASC"
        with connect(self._db_path) as connection:
            rows = connection.execute(query, tuple(params)).fetchall()
        return [
            ScheduledJobSummary(
                job_id=row["job_id"],
                job_type=row["job_type"],
                enabled=bool(row["enabled"]),
                schedule_policy=row["schedule_policy"],
                default_interval_minutes=row["default_interval_minutes"],
                owner=row["owner"],
                last_dispatched_at=row["last_dispatched_at"],
                next_dispatch_at=row["next_dispatch_at"],
                last_success_at=row["last_success_at"],
                last_status=row["last_status"],
            )
            for row in rows
        ]

    def set_scheduled_job_next_dispatch(self, *, job_type: str, next_dispatch_at: str) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                "UPDATE scheduled_job SET next_dispatch_at = ?, updated_at = CURRENT_TIMESTAMP WHERE job_type = ?",
                (next_dispatch_at, job_type),
            )

    def update_scheduled_job_dispatch(
        self,
        *,
        job_type: str,
        last_dispatched_at: str,
        next_dispatch_at: str,
        last_status: str,
        last_success_at: str | None,
    ) -> None:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                UPDATE scheduled_job
                SET last_dispatched_at = ?,
                    next_dispatch_at = ?,
                    last_status = ?,
                    last_success_at = COALESCE(?, last_success_at),
                    updated_at = CURRENT_TIMESTAMP
                WHERE job_type = ?
                """,
                (last_dispatched_at, next_dispatch_at, last_status, last_success_at, job_type),
            )

    def record_scheduled_job_run_start(
        self,
        *,
        job_run_id: str,
        job_type: str,
        business_key: str,
        trigger_mode: str,
        started_at: str,
        idempotency_key: str,
    ) -> ScheduledJobRunSummary:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                INSERT INTO scheduled_job_run (
                    job_run_id, job_type, business_key, status, attempt, trigger_mode,
                    started_at, ended_at, idempotency_key, error_message, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_run_id,
                    job_type,
                    business_key,
                    "running",
                    1,
                    trigger_mode,
                    started_at,
                    None,
                    idempotency_key,
                    None,
                    "{}",
                ),
            )
        return ScheduledJobRunSummary(
            job_run_id=job_run_id,
            job_type=job_type,
            business_key=business_key,
            status="running",
            trigger_mode=trigger_mode,
            started_at=started_at,
            idempotency_key=idempotency_key,
        )

    def finish_scheduled_job_run(
        self,
        *,
        job_run_id: str,
        status: str,
        ended_at: str,
        error_message: str | None = None,
    ) -> ScheduledJobRunSummary:
        with connect(self._db_path) as connection:
            connection.execute(
                """
                UPDATE scheduled_job_run
                SET status = ?, ended_at = ?, error_message = ?, payload_json = ?, created_at = created_at
                WHERE job_run_id = ?
                """,
                (status, ended_at, error_message, self._dump_payload({"status": status, "error_message": error_message}), job_run_id),
            )
            row = connection.execute(
                """
                SELECT job_run_id, job_type, business_key, status, trigger_mode, started_at, ended_at, idempotency_key, error_message
                FROM scheduled_job_run
                WHERE job_run_id = ?
                """,
                (job_run_id,),
            ).fetchone()
        return ScheduledJobRunSummary(
            job_run_id=row["job_run_id"],
            job_type=row["job_type"],
            business_key=row["business_key"],
            status=row["status"],
            trigger_mode=row["trigger_mode"],
            started_at=row["started_at"],
            ended_at=row["ended_at"],
            idempotency_key=row["idempotency_key"],
            error_message=row["error_message"],
        )

    def list_scheduled_job_runs(self, *, job_type: str | None = None, limit: int = 25) -> list[ScheduledJobRunSummary]:
        query = (
            "SELECT job_run_id, job_type, business_key, status, trigger_mode, started_at, ended_at, idempotency_key, error_message "
            "FROM scheduled_job_run"
        )
        params: tuple[object, ...]
        if job_type is None:
            query += " ORDER BY started_at DESC, job_run_id DESC LIMIT ?"
            params = (limit,)
        else:
            query += " WHERE job_type = ? ORDER BY started_at DESC, job_run_id DESC LIMIT ?"
            params = (job_type, limit)
        with connect(self._db_path) as connection:
            rows = connection.execute(query, params).fetchall()
        return [
            ScheduledJobRunSummary(
                job_run_id=row["job_run_id"],
                job_type=row["job_type"],
                business_key=row["business_key"],
                status=row["status"],
                trigger_mode=row["trigger_mode"],
                started_at=row["started_at"],
                ended_at=row["ended_at"],
                idempotency_key=row["idempotency_key"],
                error_message=row["error_message"],
            )
            for row in rows
        ]

    def list_audit_events(self, entity_type: str, entity_id: str) -> list[AuditEvent]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                """
                SELECT payload_json
                FROM audit_event
                WHERE entity_type = ? AND entity_id = ?
                ORDER BY timestamp DESC, audit_event_id DESC
                """,
                (entity_type, entity_id),
            ).fetchall()
        return [AuditEvent.model_validate_json(row["payload_json"]) for row in rows]

    def get_audit(self, entity_type: str, entity_id: str) -> AuditPayload:
        timeline = self.list_audit_events(entity_type, entity_id)
        with connect(self._db_path) as connection:
            if entity_type == "candidate-rule":
                rows = connection.execute(
                    "SELECT rule_version_id FROM rule_version WHERE candidate_rule_id = ? ORDER BY created_at DESC",
                    (entity_id,),
                ).fetchall()
            else:
                rows = []
        related_rule_versions = [row["rule_version_id"] for row in rows]
        for ref in [ref for event in timeline for ref in event.evidence_refs]:
            if ref.startswith("rv_") and ref not in related_rule_versions:
                related_rule_versions.append(ref)
        return AuditPayload(
            entity_type=entity_type,
            entity_id=entity_id,
            timeline=timeline,
            related_rule_versions=related_rule_versions,
            evidence_uris=[ref for event in timeline for ref in event.evidence_refs],
        )

    def list_source_run_statuses(self) -> dict[str, dict[str, Any]]:
        with connect(self._db_path) as connection:
            rows = connection.execute(
                """
                SELECT source_id, payload_json
                FROM ingestion_run
                WHERE ingestion_run_id IN (
                    SELECT ingestion_run_id
                    FROM (
                        SELECT ingestion_run_id, source_id, ROW_NUMBER() OVER (
                            PARTITION BY source_id ORDER BY started_at DESC, ingestion_run_id DESC
                        ) AS row_num
                        FROM ingestion_run
                    )
                    WHERE row_num = 1
                )
                """
            ).fetchall()
        return {row["source_id"]: json.loads(row["payload_json"]) for row in rows}
