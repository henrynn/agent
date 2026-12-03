from __future__ import annotations

from pydantic import BaseModel


class RegionPartition(BaseModel):
    region: str
    jurisdictions: list[str]
    knowledge_base: str
    data_classification: str
    identity_mode: str


class PermissionGuardrail(BaseModel):
    policy_name: str
    description: str
    enforcement: str


class FallbackRetrievalPlan(BaseModel):
    mode: str
    description: str
    target: str


class FoundryIqConfig(BaseModel):
    partitions: list[RegionPartition]
    permission_guardrails: list[PermissionGuardrail]
    fallback_retrieval: FallbackRetrievalPlan


def build_default_foundry_iq_config() -> FoundryIqConfig:
    return FoundryIqConfig(
        partitions=[
            RegionPartition(
                region="apac-north",
                jurisdictions=["Hong Kong", "Mainland China", "Japan"],
                knowledge_base="kb-bank-compliance-apac-north",
                data_classification="confidential-bank-data",
                identity_mode="entra-id",
            ),
            RegionPartition(
                region="apac-south",
                jurisdictions=["Singapore", "Australia", "UAE DIFC", "UAE ADGM"],
                knowledge_base="kb-bank-compliance-apac-south",
                data_classification="confidential-bank-data",
                identity_mode="entra-id",
            ),
        ],
        permission_guardrails=[
            PermissionGuardrail(
                policy_name="jurisdiction-scope",
                description="Retrieval requests must be filtered to the reviewer jurisdiction and approved product scope.",
                enforcement="deny-by-default",
            ),
            PermissionGuardrail(
                policy_name="confidential-overlay",
                description="Internal overlays require explicit reviewer identity propagation and deny-by-default access.",
                enforcement="managed-identity-plus-role-check",
            ),
        ],
        fallback_retrieval=FallbackRetrievalPlan(
            mode="rest-snapshot",
            description="Use deterministic REST-backed snapshots and persisted evidence bundles when Foundry IQ is unavailable.",
            target="azure-ai-search-or-rest-snapshot",
        ),
    )
