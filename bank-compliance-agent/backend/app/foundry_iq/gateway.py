from __future__ import annotations

from uuid import uuid4

from .config import FoundryIqConfig, build_default_foundry_iq_config


class FoundryIqGateway:
    def __init__(self, config: FoundryIqConfig | None = None, control_plane=None) -> None:
        self._config = config or build_default_foundry_iq_config()
        self._control_plane = control_plane

    @property
    def config(self) -> FoundryIqConfig:
        return self._config

    def resolve_knowledge_base(self, jurisdiction: str, *, confidential: bool = True) -> dict[str, str]:
        for partition in self._config.partitions:
            if jurisdiction in partition.jurisdictions:
                retrieval_mode = (
                    self._control_plane.resolve_retrieval_mode(confidential=confidential)
                    if self._control_plane is not None
                    else "gateway"
                )
                return {
                    "knowledge_base_id": partition.knowledge_base,
                    "region": partition.region,
                    "scope": jurisdiction,
                    "retrieval_mode": retrieval_mode,
                    "data_classification": partition.data_classification,
                    "identity_mode": partition.identity_mode,
                }
        return {
            "knowledge_base_id": self._config.partitions[0].knowledge_base,
            "region": self._config.partitions[0].region,
            "scope": "Global Overlay",
            "retrieval_mode": self._config.fallback_retrieval.mode,
            "data_classification": "public-regulatory",
            "identity_mode": "managed-identity",
        }

    def build_retrieval_trace(
        self,
        *,
        workflow_run_id: str,
        candidate_rule_id: str,
        jurisdiction: str,
        query: str,
        citations: list[str],
    ) -> dict[str, object]:
        kb = self.resolve_knowledge_base(jurisdiction)
        return {
            "trace_id": f"trace_{uuid4().hex[:10]}",
            "workflow_run_id": workflow_run_id,
            "candidate_rule_id": candidate_rule_id,
            "knowledge_base_id": kb["knowledge_base_id"],
            "region": kb["region"],
            "scope": kb["scope"],
            "query": query,
            "mode": kb["retrieval_mode"],
            "permissions_mode": "jurisdiction-scope",
            "returned_citations": citations,
            "identity_propagation": kb["identity_mode"],
            "data_classification": kb["data_classification"],
        }

    def build_assessment_trace(
        self,
        *,
        workflow_run_id: str,
        assessment_id: str,
        case_id: str,
        jurisdiction: str,
        query: str,
        citations: list[str],
    ) -> dict[str, object]:
        kb = self.resolve_knowledge_base(jurisdiction)
        return {
            "trace_id": f"trace_{uuid4().hex[:10]}",
            "workflow_run_id": workflow_run_id,
            "assessment_id": assessment_id,
            "case_id": case_id,
            "knowledge_base_id": kb["knowledge_base_id"],
            "region": kb["region"],
            "scope": kb["scope"],
            "query": query,
            "mode": kb["retrieval_mode"],
            "permissions_mode": "case-jurisdiction-scope",
            "returned_citations": citations,
            "identity_propagation": kb["identity_mode"],
            "data_classification": kb["data_classification"],
        }

    def build_impact_trace(
        self,
        *,
        workflow_run_id: str,
        impact_result_id: str,
        rule_version_id: str,
        jurisdiction: str,
        query: str,
        citations: list[str],
        alert_id: str | None = None,
    ) -> dict[str, object]:
        kb = self.resolve_knowledge_base(jurisdiction)
        return {
            "trace_id": f"trace_{uuid4().hex[:10]}",
            "workflow_run_id": workflow_run_id,
            "impact_result_id": impact_result_id,
            "rule_version_id": rule_version_id,
            "alert_id": alert_id,
            "knowledge_base_id": kb["knowledge_base_id"],
            "region": kb["region"],
            "scope": kb["scope"],
            "query": query,
            "mode": kb["retrieval_mode"],
            "permissions_mode": "impact-jurisdiction-scope",
            "returned_citations": citations,
            "identity_propagation": kb["identity_mode"],
            "data_classification": kb["data_classification"],
        }
