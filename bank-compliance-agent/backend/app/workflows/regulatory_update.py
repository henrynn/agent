from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import UTC, datetime, timedelta
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from uuid import uuid4

from ..ag_ui.models import AgUiEvent, AgUiSession
from ..agents import LegalReasoningAgent, PolicyConflictAgent, RegulatoryWatchAgent, RuleMappingAgent
from ..foundry_iq import FoundryIqGateway
from ..models import (
    AuditEvent,
    CandidateRuleListItem,
    CandidateRuleReviewPayload,
    DetailSection,
    EvidenceItem,
    RegSource,
    RegulatoryUpdateDetail,
    RetrievalTraceSummary,
    SourceScheduleStatus,
    TranslationArtifactSummary,
    WorkflowInterruptSummary,
    WorkflowStep,
    WorkflowSummary,
)
from ..repositories import PersistenceRepository
from ..services.object_storage import LocalObjectStorage
from ..services.regulatory_fixtures import LIVE_REGULATORY_SOURCE_IDS, REGULATORY_FIXTURES, WAVE2_REFERENCE_DATE
from ..source_registry import SourceRegistryRepository


def _parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class _HtmlTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []
        self._title: list[str] = []
        self._skip_depth = 0
        self._in_title = False

    @property
    def title(self) -> str:
        return " ".join(part.strip() for part in self._title if part.strip()).strip()

    def text_content(self) -> str:
        lines = [re.sub(r"\s+", " ", part).strip() for part in self._parts]
        return "\n".join(line for line in lines if line)

    def handle_starttag(self, tag: str, attrs) -> None:
        lowered = tag.lower()
        if lowered in {"script", "style", "noscript"}:
            self._skip_depth += 1
            return
        if lowered == "title":
            self._in_title = True
        if lowered in {"p", "br", "li", "section", "article", "div", "h1", "h2", "h3", "h4"}:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        lowered = tag.lower()
        if lowered in {"script", "style", "noscript"} and self._skip_depth:
            self._skip_depth -= 1
            return
        if lowered == "title":
            self._in_title = False
        if lowered in {"p", "li", "section", "article", "div"}:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._in_title:
            self._title.append(data)
            return
        if data.strip():
            self._parts.append(data)


class RegulatoryUpdateWorkflow:
    def __init__(
        self,
        repository: PersistenceRepository,
        source_registry_repo: SourceRegistryRepository,
        object_storage: LocalObjectStorage | None = None,
        foundry_gateway: FoundryIqGateway | None = None,
    ) -> None:
        self._repository = repository
        self._source_registry_repo = source_registry_repo
        self._object_storage = object_storage or LocalObjectStorage()
        self._foundry_gateway = foundry_gateway or FoundryIqGateway()
        self._watch_agent = RegulatoryWatchAgent()
        self._reasoning_agent = LegalReasoningAgent()
        self._conflict_agent = PolicyConflictAgent()
        self._mapping_agent = RuleMappingAgent()
        configured_live_sources = os.getenv("BANK_COMPLIANCE_LIVE_REGULATORY_SOURCE_IDS")
        self._live_source_ids = {
            item.strip() for item in configured_live_sources.split(",") if item.strip()
        } if configured_live_sources else set(LIVE_REGULATORY_SOURCE_IDS)
        configured_live_mode = os.getenv("BANK_COMPLIANCE_ENABLE_LIVE_REGULATORY_SOURCES")
        if configured_live_mode is None:
            configured_live_mode = "true" if (os.getenv("BANK_COMPLIANCE_DATABASE_URL") or os.getenv("DATABASE_URL")) else "false"
        self._enable_live_regulatory_sources = configured_live_mode.strip().lower() in {"1", "true", "yes", "on"}

    def bootstrap(self) -> None:
        for source_id in REGULATORY_FIXTURES:
            self.run_for_source(source_id)

    def supports_source(self, source_id: str) -> bool:
        if source_id in REGULATORY_FIXTURES:
            return True
        source = self._find_source(source_id)
        return source is not None and self._is_live_source_supported(source)

    def run_for_source(self, source_id: str, force: bool = False) -> dict[str, str]:
        source = self._find_source(source_id)
        if source is None:
            raise KeyError(source_id)
        fixture = self._resolve_fixture(source)
        fingerprint = self._compute_fingerprint(fixture)
        latest_statuses = self._repository.list_source_run_statuses()
        latest = latest_statuses.get(source_id)
        workflow_run_id = str(fixture["workflow_run_id"])
        update_id = f"upd_{source_id.replace('-', '_')}_001"
        candidate_rule_id = f"cr_{source_id.replace('-', '_')}_001"
        if latest and latest["fingerprint"] == fingerprint and not force:
            return {
                "workflow_run_id": workflow_run_id,
                "update_id": update_id,
                "candidate_rule_id": candidate_rule_id,
                "status": "unchanged",
            }

        published_at = str(fixture["published_at"])
        completed_at = self._completion_time(published_at, minutes=23)
        raw_uri = f"raw://{source_id}/{fixture['document_id']}.txt"
        normalized_uri = f"normalized://{source_id}/{fixture['document_id']}.json"
        raw_path = self._object_storage.write_text(raw_uri, str(fixture["raw_body"]))

        normalized_segments = []
        for index, segment in enumerate(fixture["segments"], start=1):
            normalized_segments.append(
                {
                    "segment_id": f"{fixture['document_id']}-seg-{index}",
                    "ordinal": index,
                    "heading": segment["heading"],
                    "source_offset": segment["source_offset"],
                    "citation_id": segment["citation_id"],
                    "text_content": segment["text"],
                }
            )
        normalized_path = self._object_storage.write_text(normalized_uri, json.dumps(normalized_segments, ensure_ascii=False, indent=2))

        translation_artifacts = self._build_translation_artifacts(source_id, fixture)

        watch = self._watch_agent.analyze(fixture)
        reasoning = self._reasoning_agent.analyze(fixture)
        conflicts = self._conflict_agent.analyze(fixture)
        mapping = self._mapping_agent.analyze(fixture, reasoning["obligations"], conflicts["conflict_flags"])

        kb = self._foundry_gateway.resolve_knowledge_base(source.jurisdiction)
        self._repository.save_knowledge_base(
            {
                "knowledge_base_id": kb["knowledge_base_id"],
                "region": kb["region"],
                "scope": kb["scope"],
                "connected_sources": [source_id],
                "retrieval_mode": kb["retrieval_mode"],
            }
        )

        retrieval_traces = [
            self._foundry_gateway.build_retrieval_trace(
                workflow_run_id=workflow_run_id,
                candidate_rule_id=candidate_rule_id,
                jurisdiction=source.jurisdiction,
                query=f"{source.regulator} prior rule and delta for {fixture['title']}",
                citations=[segment["citation_id"] for segment in fixture["segments"][:2]] + [fixture["policy_overlay"]["citation_id"]],
            ),
            self._foundry_gateway.build_retrieval_trace(
                workflow_run_id=workflow_run_id,
                candidate_rule_id=candidate_rule_id,
                jurisdiction=source.jurisdiction,
                query=f"policy overlay conflict evaluation for {fixture['title']}",
                citations=[fixture["policy_overlay"]["citation_id"], fixture["prior_rule"]["rule_version_id"]],
            ),
        ]
        for trace in retrieval_traces:
            trace["trace_id"] = f"trace_{uuid4().hex[:12]}"

        workflow = WorkflowSummary(
            workflow_run_id=workflow_run_id,
            workflow_name="RegulatoryUpdateWorkflow",
            business_key=source_id,
            status="paused" if conflicts["conflict_flags"] else "running",
            current_stage="awaiting_reviewer" if conflicts["conflict_flags"] or fixture["review_queue"] else "completed",
            percent_complete=88 if fixture["review_queue"] else 100,
            started_at=published_at,
            ended_at=None if fixture["review_queue"] else completed_at,
            steps=[
                WorkflowStep(
                    name="FetchSourceContent",
                    executor_type="service",
                    executor_name="ingestion-worker",
                    status="completed",
                    started_at=published_at,
                    ended_at=self._completion_time(published_at, minutes=2),
                    output_ref=raw_uri,
                ),
                WorkflowStep(
                    name="NormalizeDocument",
                    executor_type="service",
                    executor_name="document-worker",
                    status="completed",
                    started_at=self._completion_time(published_at, minutes=2),
                    ended_at=self._completion_time(published_at, minutes=5),
                    output_ref=normalized_uri,
                ),
                WorkflowStep(
                    name="SyncFoundryIQKnowledge",
                    executor_type="service",
                    executor_name="foundry-iq-gateway",
                    status="completed",
                    started_at=self._completion_time(published_at, minutes=5),
                    ended_at=self._completion_time(published_at, minutes=7),
                    output_ref=kb["knowledge_base_id"],
                ),
                WorkflowStep(
                    name="RetrieveGroundingContext",
                    executor_type="service",
                    executor_name="foundry-iq-gateway",
                    status="completed",
                    started_at=self._completion_time(published_at, minutes=7),
                    ended_at=self._completion_time(published_at, minutes=10),
                    output_ref=retrieval_traces[0]["trace_id"],
                ),
                WorkflowStep(
                    name="ExtractLegalObligations",
                    executor_type="agent",
                    executor_name="LegalReasoningAgent",
                    status="completed",
                    started_at=self._completion_time(published_at, minutes=10),
                    ended_at=self._completion_time(published_at, minutes=14),
                    output_ref=reasoning["obligations"][0]["obligation_id"],
                ),
                WorkflowStep(
                    name="ResolvePolicyConflicts",
                    executor_type="agent",
                    executor_name="PolicyConflictAgent",
                    status="completed",
                    started_at=self._completion_time(published_at, minutes=14),
                    ended_at=self._completion_time(published_at, minutes=17),
                    output_ref="policy-conflict-clear" if not conflicts["conflict_flags"] else "policy-conflict-flagged",
                ),
                WorkflowStep(
                    name="MapCandidateRules",
                    executor_type="agent",
                    executor_name="RuleMappingAgent",
                    status="completed",
                    started_at=self._completion_time(published_at, minutes=17),
                    ended_at=self._completion_time(published_at, minutes=20),
                    output_ref=candidate_rule_id,
                ),
                WorkflowStep(
                    name="RequestRuleApproval",
                    executor_type="approval",
                    executor_name=str(fixture["review_queue"]),
                    status="running",
                    started_at=self._completion_time(published_at, minutes=20),
                ),
            ],
            agent_outputs=[
                str(watch["summary"]),
                *[obligation["text"] for obligation in reasoning["obligations"]],
            ],
        )

        source_status = SourceScheduleStatus(
            source_id=source_id,
            source_name=f"{source.regulator} / {source.section_name}",
            cadence=source.fetch_frequency,
            retry_state="stable",
            last_run_at=completed_at,
            next_run_at=self._next_run_at(completed_at, source.fetch_interval_hours),
            latest_fingerprint=fingerprint[:12],
            last_document_id=str(fixture["document_id"]),
        )
        update_detail = RegulatoryUpdateDetail(
            id=update_id,
            source_id=source_id,
            regulator=source.regulator,
            jurisdiction=source.jurisdiction,
            title=str(fixture["title"]),
            severity=watch["severity"],
            status="candidate_rule_created",
            confidence=watch["confidence"],
            detected_at=completed_at,
            effective_date=str(fixture["effective_date"]),
            attachments=len(fixture["attachments"]),
            summary_sections=[
                DetailSection(title="AI Summary", body=str(fixture["summary"])),
                DetailSection(title="Materiality Assessment", body="The update changes client-facing obligations and therefore routes directly into candidate-rule review."),
                DetailSection(title="Potential Obligation Changes", body="New disclosure wording, evidence-retention controls, and transition handling are materially different from the active rule."),
                DetailSection(title="Grounded Context", body="Foundry IQ retrieval included the prior rule version plus the jurisdiction-scoped policy overlay before mapping the candidate rule."),
            ],
            evidence_sections=self._build_evidence_sections(fixture, retrieval_traces),
            retrieval_traces=[self._to_trace_summary(trace) for trace in retrieval_traces],
            translation_artifacts=translation_artifacts,
            conflict_flags=conflicts["conflict_flags"],
            source_status=source_status,
            candidate_rule_ids=[candidate_rule_id],
            live_session_id=str(fixture["session_id"]),
            actions=["Open AG-UI Session", "Create Candidate Rule", "Compare Versions", "Review Citations"],
            workflow_run_id=workflow_run_id,
        )

        interrupt = WorkflowInterruptSummary(
            interrupt_id=f"int_{candidate_rule_id}",
            queue=str(fixture["review_queue"]),
            status="pending",
            message="Reviewer decision is required to publish or reject this candidate rule.",
            candidate_rule_id=candidate_rule_id,
            resume_token=f"resume::{candidate_rule_id}",
        )
        candidate_rule = CandidateRuleListItem(
            id=candidate_rule_id,
            update_id=update_id,
            workflow_run_id=workflow_run_id,
            title=str(mapping["title"]),
            jurisdiction=source.jurisdiction,
            severity=watch["severity"],
            status="awaiting_review",
            confidence=watch["confidence"],
            effective_date=str(fixture["effective_date"]),
            review_queue=str(fixture["review_queue"]),
            impacted_products=list(fixture["impacted_products"]),
            conflict_flags=conflicts["conflict_flags"],
            retrieval_trace_count=len(retrieval_traces),
        )
        review_payload = CandidateRuleReviewPayload(
            rule=candidate_rule,
            policy_checks=list(conflicts["policy_checks"]),
            reviewer_notes=str(mapping["reviewer_notes"]),
            source_citations=self._build_source_citations(fixture),
            retrieval_evidence=[self._to_trace_summary(trace) for trace in retrieval_traces],
            translation_artifacts=translation_artifacts,
            conflict_flags=conflicts["conflict_flags"],
            normalized_logic=list(mapping["normalized_logic"]),
            version_comparison=list(mapping["version_comparison"]),
            agent_rationale=[DetailSection.model_validate(item) for item in reasoning["rationale"]],
            decision_history=[],
            interrupt=interrupt,
            live_session_id=str(fixture["session_id"]),
            available_decisions=["approve", "reject", "request_changes", "approve_as_draft", "schedule_activation"],
        )

        session = AgUiSession(
            session_id=str(fixture["session_id"]),
            workflow_run_id=workflow_run_id,
            channel="candidate-rule-review",
            transport="ag-ui-live",
            fallback_mode="rest-snapshot",
            status="awaiting_reviewer",
            events=self._build_session_events(
                fixture=fixture,
                workflow=workflow,
                retrieval_traces=retrieval_traces,
                conflict_flags=conflicts["conflict_flags"],
                translation_artifacts=translation_artifacts,
                candidate_rule_id=candidate_rule_id,
            ),
            interrupts=[interrupt],
        )

        ingestion_run_id = f"ing_{source_id.replace('-', '_')}"
        self._repository.save_workflow(workflow)
        self._repository.save_ingestion_run(
            ingestion_run_id,
            {
                "source_id": source_id,
                "workflow_run_id": workflow_run_id,
                "status": "completed",
                "retry_count": 0,
                "fingerprint": fingerprint,
                "document_id": fixture["document_id"],
                "started_at": published_at,
                "completed_at": completed_at,
            },
        )
        self._repository.save_document_record(
            {
                "document_id": fixture["document_id"],
                "source_id": source_id,
                "source_uri": f"https://{source.official_domain}/{source.section_locator}",
                "title": fixture["title"],
                "jurisdiction": source.jurisdiction,
                "language": source.language,
                "storage_uri": raw_path,
                "normalized_storage_uri": normalized_path,
                "fingerprint": fingerprint,
                "status": "normalized",
            }
        )
        self._repository.save_document_lineage(
            f"lin_{fixture['document_id']}_normalized",
            {
                "document_id": fixture["document_id"],
                "parent_document_id": None,
                "relation_type": "raw_to_normalized",
            },
        )
        if translation_artifacts:
            self._repository.save_document_lineage(
                f"lin_{fixture['document_id']}_translated",
                {
                    "document_id": fixture["document_id"],
                    "parent_document_id": fixture["document_id"],
                    "relation_type": "normalized_to_translation",
                },
            )
        self._repository.replace_document_segments(str(fixture["document_id"]), normalized_segments)
        self._repository.replace_translation_artifacts(
            str(fixture["document_id"]),
            [
                {
                    "artifact_id": artifact.artifact_id,
                    "source_language": artifact.source_language,
                    "target_language": artifact.target_language,
                    "engine_version": artifact.engine_version,
                    "confidence": artifact.confidence,
                    "storage_uri": artifact.storage_uri,
                }
                for artifact in translation_artifacts
            ],
        )
        self._repository.save_sync_run(
            f"sync_{source_id.replace('-', '_')}",
            {
                "knowledge_base_id": kb["knowledge_base_id"],
                "document_id": fixture["document_id"],
                "workflow_run_id": workflow_run_id,
                "status": "completed",
                "indexed_document_count": len(normalized_segments),
                "started_at": self._completion_time(published_at, minutes=5),
                "completed_at": self._completion_time(published_at, minutes=7),
            },
        )
        self._repository.replace_extracted_obligations(
            workflow_run_id,
            str(fixture["document_id"]),
            [
                {
                    **obligation,
                    "jurisdiction": source.jurisdiction,
                }
                for obligation in reasoning["obligations"]
            ],
        )
        self._repository.save_regulatory_update(update_detail)
        self._repository.save_candidate_rule(candidate_rule)
        self._repository.save_candidate_rule_review(review_payload)
        self._repository.replace_retrieval_traces(workflow_run_id, candidate_rule_id, retrieval_traces)
        self._repository.save_session(session)
        self._repository.replace_session_events(session.session_id, workflow_run_id, session.events)
        self._repository.save_interrupt(interrupt, workflow_run_id)

        for entity_type, entity_id, summary in [
            ("workflow", workflow_run_id, f"Wave 2 workflow persisted for source {source_id}."),
            ("regulatory-update", update_id, f"Regulatory update {update_id} completed fetch -> normalize -> retrieval -> candidate rule."),
            ("candidate-rule", candidate_rule_id, f"Candidate rule {candidate_rule_id} is awaiting reviewer approval."),
        ]:
            self._repository.append_audit_event(
                AuditEvent(
                    id=f"evt_{uuid4().hex}",
                    event_type="wave2_pipeline",
                    timestamp=completed_at,
                    actor="regulatory-update-workflow",
                    summary=summary,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    evidence_refs=[workflow_run_id, candidate_rule_id, str(fixture["document_id"])],
                )
            )

        return {
            "workflow_run_id": workflow_run_id,
            "update_id": update_id,
            "candidate_rule_id": candidate_rule_id,
            "status": "completed",
        }

    def _find_source(self, source_id: str) -> RegSource | None:
        return next((item for item in self._source_registry_repo.list_sources() if item.source_id == source_id), None)

    def _is_live_source_supported(self, source: RegSource) -> bool:
        return (
            self._enable_live_regulatory_sources
            and source.is_active
            and source.tier == "Asia Core"
            and source.source_id in self._live_source_ids
        )

    def _resolve_fixture(self, source: RegSource) -> dict[str, object]:
        if source.source_id in REGULATORY_FIXTURES:
            return REGULATORY_FIXTURES[source.source_id]
        if self._is_live_source_supported(source):
            return self._build_live_fixture(source)
        raise KeyError(source.source_id)

    def _build_live_fixture(self, source: RegSource) -> dict[str, object]:
        material = self._fetch_live_source_material(source)
        fetched_at = str(material["fetched_at"])
        document_slug = source.source_id.replace("-", "_")
        document_id = f"doc_live_{document_slug}"
        workflow_run_id = f"wrk_live_{document_slug}"
        session_id = f"sess_live_{document_slug}"
        segments = self._build_live_segments(source, str(material["text"]))
        summary = self._build_live_summary(str(material["text"]))
        review_queue = self._default_review_queue(source)
        generated_obligations = [
            {
                "obligation_id": f"{workflow_run_id}-obl-{index}",
                "citation_id": str(segment["citation_id"]),
                "text": str(segment["text"]),
                "confidence": 0.67,
            }
            for index, segment in enumerate(segments[:3], start=1)
        ]
        comparison = [
            {"dimension": "Old rule", "value": f"Current baseline relies on the previously active {source.regulator} guidance set for {source.jurisdiction}."},
            {"dimension": "New rule", "value": f"Latest live source capture from {source.regulator} requires reviewer validation against the current operating rule set."},
        ]
        conflict_flags = []
        if source.language != "en":
            conflict_flags.append("Original-language validation required before production activation")
        return {
            "document_id": document_id,
            "workflow_run_id": workflow_run_id,
            "session_id": session_id,
            "published_at": fetched_at,
            "effective_date": fetched_at[:10],
            "title": str(material["title"]),
            "summary": summary,
            "raw_body": str(material["text"]),
            "attachments": [],
            "segments": segments,
            "policy_overlay": {
                "title": f"{source.regulator} operating overlay",
                "citation_id": f"POL-{source.source_id.upper().replace('-', '-')}",
                "text": source.notes,
            },
            "prior_rule": {
                "rule_version_id": f"RULE-{document_slug.upper()}-BASELINE",
                "rule_code": f"RULE-{document_slug.upper()}",
                "version_label": "current",
                "summary": f"Current baseline rule set for {source.jurisdiction} before applying the latest live source capture.",
            },
            "impacted_products": source.impact_tags[:3] or [source.domain],
            "review_queue": review_queue,
            "severity": "high" if source.priority == "P1" else "medium",
            "confidence": 0.67,
            "watch_tags": source.impact_tags[:3] or [source.domain.lower()],
            "generated_obligations": generated_obligations,
            "generated_rule_title": self._build_live_rule_title(source, str(material["title"])),
            "generated_normalized_logic": [
                f"Review and operationalize the latest {source.regulator} update captured from the official {source.section_name} source.",
                *[f"Control requirement: {item['text']}" for item in generated_obligations[:2]],
            ],
            "generated_version_comparison": comparison,
            "generated_reviewer_notes": f"Live-source mapping generated from https://{source.official_domain}/{source.section_locator.lstrip('/')} and source-registry metadata.",
            "generated_conflict_flags": conflict_flags,
        }

    def _fetch_live_source_material(self, source: RegSource) -> dict[str, str]:
        url = self._source_url(source)
        request = Request(url, headers={"User-Agent": "BankComplianceBot/0.1 (+regulatory-ingestion)"})
        with urlopen(request, timeout=20) as response:
            content_type = response.headers.get_content_charset() or "utf-8"
            payload = response.read().decode(content_type, errors="replace")
        parser = _HtmlTextExtractor()
        parser.feed(payload)
        text = parser.text_content()
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        compact_lines = [line.strip() for line in text.splitlines() if len(line.strip()) > 40]
        body = "\n".join(compact_lines[:24]).strip()
        if not body:
            raise ValueError(f"No usable text extracted from {url}")
        return {
            "title": parser.title or f"{source.regulator} {source.section_name}",
            "text": body,
            "fetched_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

    def _source_url(self, source: RegSource) -> str:
        locator = source.section_locator.lstrip("/")
        return f"https://{source.official_domain}/{locator}" if locator else f"https://{source.official_domain}"

    def _build_live_segments(self, source: RegSource, text: str) -> list[dict[str, str]]:
        paragraphs = [line.strip() for line in text.splitlines() if len(line.strip()) > 40]
        segments = []
        for index, paragraph in enumerate(paragraphs[:4], start=1):
            heading = f"Live section {index}"
            if ":" in paragraph[:80]:
                heading = paragraph.split(":", 1)[0][:72]
            segments.append(
                {
                    "heading": heading,
                    "citation_id": f"CIT-{source.source_id.upper().replace('-', '_')}-{index:03d}",
                    "source_offset": f"live:{index}",
                    "text": paragraph[:500],
                }
            )
        if not segments:
            raise ValueError(f"No usable segments synthesized for {source.source_id}")
        return segments

    def _build_live_summary(self, text: str) -> str:
        first_chunk = text.splitlines()[0] if text.splitlines() else text
        return first_chunk[:280]

    def _default_review_queue(self, source: RegSource) -> str:
        mapping = {
            "Hong Kong": "HK_Securities_Compliance",
            "Singapore": "SG_Regulatory_Compliance",
            "Japan": "JP_Regulatory_Compliance",
            "Mainland China": "CN_CrossBorder_Legal",
            "Australia": "AU_Regulatory_Compliance",
            "UAE DIFC": "DIFC_Regulatory_Compliance",
            "UAE ADGM": "ADGM_Regulatory_Compliance",
        }
        return mapping.get(source.jurisdiction, "APAC_Regulatory_Compliance")

    def _build_live_rule_title(self, source: RegSource, title: str) -> str:
        compact_title = re.sub(r"\s+", " ", title).strip()
        return f"Review {source.jurisdiction} {source.regulator} update: {compact_title[:88]}"

    def _compute_fingerprint(self, fixture: dict[str, object]) -> str:
        content = f"{fixture['title']}::{fixture['raw_body']}::{json.dumps(fixture['attachments'], ensure_ascii=False)}"
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    def _completion_time(self, timestamp: str, minutes: int) -> str:
        value = _parse_timestamp(timestamp) + timedelta(minutes=minutes)
        return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _next_run_at(self, timestamp: str, interval_hours: int) -> str:
        value = _parse_timestamp(timestamp) + timedelta(hours=interval_hours)
        return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _build_translation_artifacts(
        self,
        source_id: str,
        fixture: dict[str, object],
    ) -> list[TranslationArtifactSummary]:
        if "translation_segments" not in fixture:
            return []
        uri = f"translation://{source_id}/{fixture['document_id']}.json"
        path = self._object_storage.write_text(uri, json.dumps(fixture["translation_segments"], ensure_ascii=False, indent=2))
        return [
            TranslationArtifactSummary(
                artifact_id=f"tr_{source_id.replace('-', '_')}_001",
                source_language="zh",
                target_language="en",
                engine_version="deterministic-wave2-v1",
                confidence=0.89,
                storage_uri=path,
            )
        ]

    def _to_trace_summary(self, trace: dict[str, object]) -> RetrievalTraceSummary:
        return RetrievalTraceSummary(
            trace_id=str(trace["trace_id"]),
            query=str(trace["query"]),
            knowledge_base=str(trace["knowledge_base_id"]),
            mode=str(trace["mode"]),
            permissions_mode=str(trace["permissions_mode"]),
            returned_citations=[str(item) for item in trace["returned_citations"]],
            linked_workflow_run_id=str(trace["workflow_run_id"]),
        )

    def _build_evidence_sections(
        self,
        fixture: dict[str, object],
        retrieval_traces: list[dict[str, object]],
    ) -> list[EvidenceItem]:
        evidence = [
            EvidenceItem(id=str(segment["citation_id"]), title=str(segment["heading"]), body=str(segment["text"]))
            for segment in fixture["segments"]
        ]
        evidence.append(
            EvidenceItem(
                id=str(fixture["policy_overlay"]["citation_id"]),
                title=str(fixture["policy_overlay"]["title"]),
                body=str(fixture["policy_overlay"]["text"]),
            )
        )
        for trace in retrieval_traces:
            evidence.append(
                EvidenceItem(
                    id=str(trace["trace_id"]),
                    title="Retrieval Trace",
                    body=f"Foundry IQ query `{trace['query']}` returned citations: {', '.join(trace['returned_citations'])}.",
                )
            )
        return evidence

    def _build_source_citations(self, fixture: dict[str, object]) -> list[EvidenceItem]:
        items = [
            EvidenceItem(id=str(segment["citation_id"]), title=str(segment["heading"]), body=str(segment["text"]))
            for segment in fixture["segments"]
        ]
        items.append(
            EvidenceItem(
                id=str(fixture["policy_overlay"]["citation_id"]),
                title="Policy Overlay",
                body=str(fixture["policy_overlay"]["text"]),
            )
        )
        return items

    def _build_session_events(
        self,
        *,
        fixture: dict[str, object],
        workflow: WorkflowSummary,
        retrieval_traces: list[dict[str, object]],
        conflict_flags: list[str],
        translation_artifacts: list[TranslationArtifactSummary],
        candidate_rule_id: str,
    ) -> list[AgUiEvent]:
        published_at = str(fixture["published_at"])
        events = [
            AgUiEvent(
                event_id=f"{fixture['session_id']}-1",
                kind="workflow",
                status="completed",
                title="Fetch and fingerprint completed",
                detail="Source content was fetched, fingerprinted, and persisted to raw evidence storage.",
                timestamp=self._completion_time(published_at, minutes=2),
                event_ref=str(fixture["document_id"]),
            ),
            AgUiEvent(
                event_id=f"{fixture['session_id']}-2",
                kind="workflow",
                status="completed",
                title="Normalization and segmentation completed",
                detail="Document sections were normalized with citation offsets for reviewer-visible evidence.",
                timestamp=self._completion_time(published_at, minutes=5),
                event_ref=str(fixture["document_id"]),
            ),
            AgUiEvent(
                event_id=f"{fixture['session_id']}-3",
                kind="workflow",
                status="completed",
                title="Foundry IQ sync completed",
                detail=f"Knowledge base sync indexed the normalized source into {retrieval_traces[0]['knowledge_base_id']}.",
                timestamp=self._completion_time(published_at, minutes=7),
                event_ref=str(retrieval_traces[0]["knowledge_base_id"]),
            ),
            AgUiEvent(
                event_id=f"{fixture['session_id']}-4",
                kind="agent",
                status="completed",
                title="LegalReasoningAgent extracted obligations",
                detail=f"{len(workflow.agent_outputs) - 1} grounded obligation deltas were attached to the candidate rule package.",
                timestamp=self._completion_time(published_at, minutes=14),
                event_ref=candidate_rule_id,
            ),
        ]
        if translation_artifacts:
            events.append(
                AgUiEvent(
                    event_id=f"{fixture['session_id']}-translation",
                    kind="workflow",
                    status="completed",
                    title="Translation lineage persisted",
                    detail="Original-language evidence and English translation artifacts are linked for cross-region reviewer use.",
                    timestamp=self._completion_time(published_at, minutes=6),
                    event_ref=translation_artifacts[0].artifact_id,
                )
            )
        events.append(
            AgUiEvent(
                event_id=f"{fixture['session_id']}-5",
                kind="agent",
                status="completed",
                title="PolicyConflictAgent evaluated overlays",
                detail="No blocking conflict found." if not conflict_flags else "; ".join(conflict_flags),
                timestamp=self._completion_time(published_at, minutes=17),
                event_ref=candidate_rule_id,
            )
        )
        events.append(
            AgUiEvent(
                event_id=f"{fixture['session_id']}-6",
                kind="approval",
                status="pending",
                title="Approval interrupt opened",
                detail="Reviewer decision will resume the same AG-UI thread and update the persisted candidate rule status.",
                timestamp=self._completion_time(published_at, minutes=20),
                event_ref=candidate_rule_id,
            )
        )
        return events
