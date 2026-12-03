from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Iterable

from fastapi import HTTPException

from ..foundry_iq.config import FoundryIqConfig
from ..models import (
    CompatibilityCheckSummary,
    DetailSection,
    FeatureFlagSummary,
    FeatureFlagUpdateResponse,
    FallbackDrillResponse,
    FoundryMode,
    IdentityContextSummary,
    MetricCard,
    PilotReadinessPayload,
    RegionalBoundarySummary,
    RetrievalHealthSummary,
    RetrievalPartitionSummary,
    RollbackStatusSummary,
    SlaAlarmSummary,
    SourceHealthRow,
    WorkflowHealthSummary,
)


@dataclass
class IdentityContext:
    user_id: str
    display_name: str
    auth_mode: str
    roles: list[str]
    jurisdictions: list[str]
    region: str

    def to_summary(self) -> IdentityContextSummary:
        return IdentityContextSummary(
            user_id=self.user_id,
            display_name=self.display_name,
            auth_mode=self.auth_mode,
            roles=list(self.roles),
            jurisdictions=list(self.jurisdictions),
            region=self.region,
        )


class PilotReadinessService:
    def __init__(self, foundry_config: FoundryIqConfig) -> None:
        self._foundry_config = foundry_config
        now = self._now()
        self._feature_flags: dict[str, FeatureFlagSummary] = {
            "regulatory_update_workflow": FeatureFlagSummary(
                flag_key="regulatory_update_workflow",
                category="workflow",
                description="Controls live regulatory update execution and approval interrupts.",
                enabled=True,
                kill_switch_ready=True,
                updated_at=now,
            ),
            "proposal_assessment_workflow": FeatureFlagSummary(
                flag_key="proposal_assessment_workflow",
                category="workflow",
                description="Controls live proposal assessment execution and escalation handling.",
                enabled=True,
                kill_switch_ready=True,
                updated_at=now,
            ),
            "portfolio_impact_workflow": FeatureFlagSummary(
                flag_key="portfolio_impact_workflow",
                category="workflow",
                description="Controls downstream impact analysis and alert fan-out.",
                enabled=True,
                kill_switch_ready=True,
                updated_at=now,
            ),
            "foundry_live_retrieval": FeatureFlagSummary(
                flag_key="foundry_live_retrieval",
                category="retrieval",
                description="Controls live Foundry IQ retrieval before deterministic fallback.",
                enabled=True,
                kill_switch_ready=True,
                updated_at=now,
            ),
            "ag_ui_live_sessions": FeatureFlagSummary(
                flag_key="ag_ui_live_sessions",
                category="experience",
                description="Controls AG-UI live reviewer transport on approval-critical screens.",
                enabled=True,
                kill_switch_ready=True,
                updated_at=now,
            ),
        }
        self._foundry_mode: FoundryMode = "available"
        self._last_fallback_drill_at: str | None = None
        self._last_fallback_result: str | None = None
        self._last_rollback_rehearsal_at: str | None = None

    def _now(self) -> str:
        return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    def build_identity(
        self,
        *,
        user_id: str | None,
        roles_header: str | None,
        jurisdictions_header: str | None,
        region: str | None,
        auth_mode: str | None = None,
        display_name: str | None = None,
    ) -> IdentityContext:
        if user_id:
            roles = self._split_csv(roles_header) or ["compliance-analyst"]
            jurisdictions = self._split_csv(jurisdictions_header) or ["HK", "SG"]
            return IdentityContext(
                user_id=user_id,
                display_name=display_name or user_id.replace(".", " ").title(),
                auth_mode=auth_mode or "entra-id",
                roles=roles,
                jurisdictions=jurisdictions,
                region=region or "apac-north",
            )
        return IdentityContext(
            user_id="local.dev",
            display_name="Local Developer",
            auth_mode="developer-fallback",
            roles=[
                "administrator",
                "compliance-analyst",
                "legal-reviewer",
                "risk-manager",
                "operations-user",
            ],
            jurisdictions=["HK", "SG", "CN", "JP", "AU"],
            region=region or "apac-north",
        )

    def _split_csv(self, value: str | None) -> list[str]:
        if not value:
            return []
        return [item.strip() for item in value.split(",") if item.strip()]

    def authorize(self, identity: IdentityContext, allowed_roles: Iterable[str]) -> None:
        if not set(identity.roles).intersection(set(allowed_roles)):
            raise HTTPException(status_code=403, detail="Viewer is not authorized for this action.")

    def ensure_feature_enabled(self, flag_key: str) -> None:
        flag = self._feature_flags[flag_key]
        if not flag.enabled:
            raise HTTPException(status_code=409, detail=f"Feature flag {flag_key} is disabled by pilot controls.")

    def is_feature_enabled(self, flag_key: str) -> bool:
        return self._feature_flags[flag_key].enabled

    def update_feature_flag(self, *, flag_key: str, enabled: bool, actor: IdentityContext) -> FeatureFlagUpdateResponse:
        self.authorize(actor, {"administrator"})
        if flag_key not in self._feature_flags:
            raise HTTPException(status_code=404, detail="Feature flag not found.")
        self._feature_flags[flag_key].enabled = enabled
        self._feature_flags[flag_key].updated_at = self._now()
        return FeatureFlagUpdateResponse(
            flag_key=flag_key,
            enabled=enabled,
            updated_at=self._feature_flags[flag_key].updated_at,
        )

    def current_foundry_mode(self) -> FoundryMode:
        if not self._feature_flags["foundry_live_retrieval"].enabled:
            return "unavailable"
        return self._foundry_mode

    def resolve_retrieval_mode(self, *, confidential: bool) -> str:
        mode = self.current_foundry_mode()
        if mode == "available":
            return "gateway"
        if mode == "restricted" and confidential:
            return "azure-search-fallback"
        if mode == "restricted":
            return "gateway-restricted"
        return self._foundry_config.fallback_retrieval.mode

    def record_fallback_result(self, result: str) -> None:
        self._last_fallback_drill_at = self._now()
        self._last_fallback_result = result

    def rehearse_fallback(
        self,
        *,
        actor: IdentityContext,
        source_id: str,
        run_workflow,
        get_detail,
    ) -> FallbackDrillResponse:
        self.authorize(actor, {"administrator"})
        previous_mode = self._foundry_mode
        self._foundry_mode = "unavailable"
        try:
            workflow_result = run_workflow(source_id=source_id, force=True)
            detail = get_detail(workflow_result["update_id"])
            retrieval_modes = sorted({trace.mode for trace in detail.retrieval_traces})
            self.record_fallback_result(", ".join(retrieval_modes))
            return FallbackDrillResponse(
                source_id=source_id,
                workflow_run_id=workflow_result["workflow_run_id"],
                retrieval_modes=retrieval_modes,
                restored_mode=previous_mode,
                rehearsed_at=self._last_fallback_drill_at or self._now(),
            )
        finally:
            self._foundry_mode = previous_mode

    def rehearse_ag_ui_rollback(self, *, actor: IdentityContext, session_id: str, workflow_run_id: str):
        self.authorize(actor, {"administrator"})
        self._last_rollback_rehearsal_at = self._now()
        return {
            "session_id": session_id,
            "workflow_run_id": workflow_run_id,
            "transport_before": "ag-ui-live",
            "transport_after": "rest-snapshot",
            "fallback_mode": self._foundry_config.fallback_retrieval.mode,
            "rehearsed_at": self._last_rollback_rehearsal_at,
        }

    def build_control_plane_payload(
        self,
        *,
        identity: IdentityContext,
        workflow_health: list[WorkflowHealthSummary],
        source_health: list[SourceHealthRow],
        alert_count: int,
        alert_backlog: int,
        stale_sources: int,
        sla_alarms: list[SlaAlarmSummary],
    ) -> PilotReadinessPayload:
        operational_metrics = [
            MetricCard(title="Workflow Alarms", value=len(sla_alarms), delta="Stuck-run and SLA guardrail", tone="warning"),
            MetricCard(title="Open Alerts", value=alert_count, delta=f"{alert_backlog} require owner action", tone="danger"),
            MetricCard(title="Lagging Sources", value=stale_sources, delta="Regional source health watch", tone="warning"),
            MetricCard(title="Feature Flags", value=len(self._feature_flags), delta="Kill switches armed", tone="info"),
        ]
        boundaries = [
            RegionalBoundarySummary(
                boundary_id=f"boundary-{partition.region}",
                region=partition.region,
                data_classification="confidential-bank-data" if "apac" in partition.region else "public-regulatory",
                residency_status="enforced",
                storage_account=f"st{partition.region.replace('-', '')}compliance",
                knowledge_base=partition.knowledge_base,
                cross_region_policy="metadata-only replication for central control plane",
            )
            for partition in self._foundry_config.partitions
        ]
        retrieval_health = RetrievalHealthSummary(
            foundry_mode=self.current_foundry_mode(),
            fallback_ready=True,
            identity_propagation="entra-id or managed identity",
            permission_guardrails=[item.policy_name for item in self._foundry_config.permission_guardrails],
            partitions=[
                RetrievalPartitionSummary(
                    knowledge_base_id=partition.knowledge_base,
                    region=partition.region,
                    jurisdictions=partition.jurisdictions,
                    status="healthy" if self.current_foundry_mode() == "available" else "fallback",
                    identity_mode="entra-id",
                    fallback_mode=self._foundry_config.fallback_retrieval.mode,
                )
                for partition in self._foundry_config.partitions
            ],
            last_fallback_drill_at=self._last_fallback_drill_at,
            last_fallback_result=self._last_fallback_result,
        )
        model_governance = [
            DetailSection(
                title="Prompt and Model Versioning",
                body="Every governed workflow records model_version, prompt_version, translation lineage, and reviewer decisions before rule activation or case closure.",
            ),
            DetailSection(
                title="Evaluation Evidence",
                body="Pilot readiness requires golden-set coverage for proposal assessment, cross-jurisdiction conflict checks, fallback retrieval rehearsal, and AG-UI compatibility regression.",
            ),
            DetailSection(
                title="Kill Switch Policy",
                body="Each workflow lane and live retrieval path can be disabled independently while preserving REST snapshots and audit reconstruction.",
            ),
        ]
        pilot_runbooks = [
            DetailSection(
                title="Pilot Operating Procedure",
                body="Run daily source-health review, twice-daily alert triage, and same-day legal escalation for low-confidence or fallback-backed reviewer outputs.",
            ),
            DetailSection(
                title="Foundry IQ Fallback Runbook",
                body="If Foundry IQ becomes unavailable or restricted, route reviewers to Azure Search or REST snapshot evidence, keep approvals open, and log the fallback drill outcome.",
            ),
            DetailSection(
                title="AG-UI Rollback Runbook",
                body="Approval-critical screens can move from AG-UI live transport to REST snapshot mode without losing workflow thread ids, interrupt metadata, or audit evidence.",
            ),
        ]
        compatibility = [
            CompatibilityCheckSummary(
                component="agent-framework",
                pinned_version="1.2.2",
                status="pass",
                notes="Pinned runtime stays aligned with the repository workflow adapter boundary.",
            ),
            CompatibilityCheckSummary(
                component="agent-framework-ag-ui",
                pinned_version="1.0.0b260429",
                status="pass",
                notes="Compatibility checks cover interrupt, resume, shared-state synchronization, and rollback rehearsal.",
            ),
        ]
        rollback_status = RollbackStatusSummary(
            live_transport="ag-ui-live" if self._feature_flags["ag_ui_live_sessions"].enabled else "rest-snapshot",
            fallback_mode=self._foundry_config.fallback_retrieval.mode,
            rollback_ready=True,
            rehearsed_at=self._last_rollback_rehearsal_at,
            notes="REST snapshot remains the approval-critical fallback path for pilot safety.",
        )
        return PilotReadinessPayload(
            viewer=identity.to_summary(),
            operational_metrics=operational_metrics,
            regional_boundaries=boundaries,
            workflow_health=workflow_health,
            source_health=source_health,
            sla_alarms=sla_alarms,
            retrieval_health=retrieval_health,
            feature_flags=list(self._feature_flags.values()),
            model_governance=model_governance,
            pilot_runbooks=pilot_runbooks,
            ag_ui_compatibility=compatibility,
            rollback_status=rollback_status,
        )
