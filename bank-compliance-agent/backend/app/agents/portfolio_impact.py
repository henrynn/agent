from __future__ import annotations

from .base import AgentCapability, AgentDescriptor


class AlertAgent:
    descriptor = AgentDescriptor(
        agent_name="AlertAgent",
        role="alerting",
        capabilities=[
            AgentCapability(name="impact_narrative", description="Converts rule-change impact into reviewer-facing alert summaries."),
            AgentCapability(name="remediation_drafting", description="Drafts remediation tasks and ownership prompts for impacted entities."),
        ],
    )

    def analyze(
        self,
        *,
        rule_fixture: dict[str, object],
        severity: str,
        matched_case_count: int,
        matched_portfolio_count: int,
        remediation_context: list[str],
    ) -> dict[str, str]:
        return {
            "title": f"{rule_fixture['title']} requires immediate reviewer action",
            "summary": (
                f"{rule_fixture['title']} affects {matched_case_count} active cases and "
                f"{matched_portfolio_count} portfolios. Severity is {severity} because the rule "
                f"touches fast-path domains and active cross-border distribution workflows."
            ),
            "task_summary": " / ".join(remediation_context[:2]),
        }
