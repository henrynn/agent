from __future__ import annotations

import logging
import threading

from ..agents.proposal_assessment import (
    DocumentGenerationAgent,
    EvidenceSufficiencyAgent,
    PolicyConflictAgent,
    RecommendationAggregatorAgent,
    RiskAssessmentAgent,
)
from ..foundry_iq import FoundryIqGateway
from ..repositories import PersistenceRepository
from ..services import AzureOpenAIJsonClient, JurisdictionResolver, LocalObjectStorage, PolicyOverlayEvaluator
from ..services.proposal_fixtures import PROPOSAL_FIXTURES
from .proposal_assessment_af import ProposalAssessmentAfRuntime


LOGGER = logging.getLogger(__name__)


class ProposalAssessmentWorkflow:
    def __init__(
        self,
        repository: PersistenceRepository,
        foundry_gateway: FoundryIqGateway | None = None,
        object_storage: LocalObjectStorage | None = None,
    ) -> None:
        self._repository = repository
        self._foundry_gateway = foundry_gateway or FoundryIqGateway()
        self._object_storage = object_storage or LocalObjectStorage()
        self._jurisdiction_resolver = JurisdictionResolver()
        self._overlay_evaluator = PolicyOverlayEvaluator()
        self._llm_client = AzureOpenAIJsonClient()
        self._policy_conflict_agent = PolicyConflictAgent(self._llm_client)
        self._evidence_sufficiency_agent = EvidenceSufficiencyAgent(self._llm_client)
        self._risk_agent = RiskAssessmentAgent(self._llm_client)
        self._recommendation_aggregator_agent = RecommendationAggregatorAgent(self._llm_client)
        self._document_agent = DocumentGenerationAgent(self._llm_client)
        self._dynamic_fixtures: dict[str, dict[str, object]] = {}
        self._runtime = ProposalAssessmentAfRuntime(
            repository=self._repository,
            foundry_gateway=self._foundry_gateway,
            object_storage=self._object_storage,
            resolver=self._jurisdiction_resolver,
            evaluator=self._overlay_evaluator,
            policy_conflict_agent=self._policy_conflict_agent,
            evidence_sufficiency_agent=self._evidence_sufficiency_agent,
            risk_agent=self._risk_agent,
            recommendation_aggregator_agent=self._recommendation_aggregator_agent,
            document_agent=self._document_agent,
        )

    def bootstrap(self) -> None:
        for case_id in PROPOSAL_FIXTURES:
            self.run_for_case(case_id)

    def register_fixture(self, fixture: dict[str, object]) -> str:
        case_id = str(fixture["case_id"])
        self._dynamic_fixtures[case_id] = fixture
        return case_id

    def _get_fixture(self, case_id: str) -> dict[str, object]:
        if case_id in self._dynamic_fixtures:
            return self._dynamic_fixtures[case_id]
        return PROPOSAL_FIXTURES[case_id]

    def run_for_case(self, case_id: str, force: bool = False) -> dict[str, str]:
        fixture = self._get_fixture(case_id)
        if not force:
            try:
                existing = self._repository.get_case_workspace(case_id)
            except KeyError:
                existing = None
            if existing is not None:
                return {
                    "workflow_run_id": existing.linked_workflow_run_id,
                    "case_id": case_id,
                    "assessment_id": existing.linked_assessment_id,
                    "status": "unchanged",
                }
        return self._runtime.run_for_case(fixture)

    def initialize_case_snapshot(self, case_id: str) -> dict[str, str]:
        fixture = self._get_fixture(case_id)
        return self._runtime.initialize_case_snapshot(fixture)

    def run_for_case_async(self, case_id: str) -> dict[str, str]:
        fixture = self._get_fixture(case_id)

        def runner() -> None:
            try:
                self._runtime.run_for_case(fixture)
            except Exception:
                LOGGER.exception("Proposal assessment background run failed for %s", case_id)

        thread = threading.Thread(target=runner, name=f"proposal-assessment-{case_id}", daemon=True)
        thread.start()

        return {
            "workflow_run_id": str(fixture["workflow_run_id"]),
            "case_id": str(fixture["case_id"]),
            "assessment_id": str(fixture["assessment_id"]),
            "status": "running",
        }

    def resume_case(self, case_id: str, *, action: str, comment: str) -> dict[str, str]:
        fixture = self._get_fixture(case_id)
        return self._runtime.resume_case(fixture, action=action, comment=comment)
