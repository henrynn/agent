from __future__ import annotations

from datetime import UTC, datetime, timedelta

from ..models import CaseQueueItem
from .portfolio_impact_fixtures import PORTFOLIO_FIXTURES, PORTFOLIO_IMPACT_RULE_FIXTURES


class ImpactSeverityPolicy:
    FAST_PATH_DOMAINS = ["sanctions", "client-disclosure", "cross-border-transfer", "data-sovereignty"]
    REMEDIATION_SLA_HOURS = {
        "critical": 4,
        "high": 24,
        "medium": 72,
        "low": 120,
    }
    TAXONOMY = [
        {
            "title": "Critical",
            "body": "Blocking rule, immediate remediation, or sanctions-like impact. Target acknowledgement within 4 hours.",
        },
        {
            "title": "High",
            "body": "Near-term effective date or hard reviewer dependency. Target remediation within 1 business day.",
        },
        {
            "title": "Medium",
            "body": "Review required but not yet blocking. Target remediation within 3 business days.",
        },
        {
            "title": "Low",
            "body": "Informational or horizon-scanning change. Target remediation within 5 business days.",
        },
    ]

    def taxonomy(self) -> list[dict[str, str]]:
        return list(self.TAXONOMY)

    def fast_path_domains(self) -> list[str]:
        return list(self.FAST_PATH_DOMAINS)

    def severity_for_case(self, rule_fixture: dict[str, object], case: CaseQueueItem) -> str:
        domains = set(rule_fixture["domains"])
        if domains.intersection(self.FAST_PATH_DOMAINS) and case.risk_score >= 80:
            return "critical"
        if case.risk_score >= 75 or case.stage in {"Awaiting Legal", "Approved with Conditions"}:
            return "high"
        if case.risk_score >= 65:
            return "medium"
        return "low"

    def severity_for_portfolio(self, rule_fixture: dict[str, object], portfolio: dict[str, object]) -> str:
        domains = set(rule_fixture["domains"])
        if portfolio["jurisdiction"] in rule_fixture["jurisdictions"] and domains.intersection(self.FAST_PATH_DOMAINS):
            return "high"
        return "medium"

    def remediation_due_date(self, severity: str, anchor_timestamp: str) -> str:
        base = datetime.fromisoformat(anchor_timestamp.replace("Z", "+00:00"))
        target = base + timedelta(hours=self.REMEDIATION_SLA_HOURS[severity])
        return target.astimezone(UTC).strftime("%Y-%m-%d")

    def remediation_label(self, severity: str) -> str:
        hours = self.REMEDIATION_SLA_HOURS[severity]
        return f"SLA {hours}h" if hours < 48 else f"SLA {hours // 24}d"


class ImpactedEntityMatcher:
    def __init__(self, portfolios: list[dict[str, object]] | None = None) -> None:
        self._portfolios = portfolios or PORTFOLIO_FIXTURES

    def resolve_rule_fixture(self, rule_version_id: str) -> dict[str, object]:
        return PORTFOLIO_IMPACT_RULE_FIXTURES.get(
            rule_version_id,
            {
                "rule_version_id": rule_version_id,
                "rule_code": rule_version_id.upper(),
                "title": "Published rule version impact analysis",
                "jurisdictions": ["HK"],
                "domains": ["client-disclosure"],
                "affected_products": ["Structured Note"],
                "effective_from": "2026-05-15T00:00:00Z",
                "published_at": "2026-05-05T06:00:00Z",
                "citations": ["GENERIC-IMPACT-001"],
                "prior_alerts": ["No prior alerts were stored for this rule version."],
                "remediation_context": ["Review impacted entities and assign remediation ownership."],
            },
        )

    def match_cases(
        self,
        *,
        rule_fixture: dict[str, object],
        cases: list[CaseQueueItem],
    ) -> list[CaseQueueItem]:
        matched: list[CaseQueueItem] = []
        rule_jurisdictions = set(rule_fixture["jurisdictions"])
        affected_products = set(rule_fixture["affected_products"])
        for case in cases:
            case_jurisdictions = set(case.jurisdictions)
            if case.product in affected_products and case_jurisdictions.intersection(rule_jurisdictions):
                matched.append(case)
        return matched

    def match_portfolios(self, *, rule_fixture: dict[str, object]) -> list[dict[str, object]]:
        rule_jurisdictions = set(rule_fixture["jurisdictions"])
        affected_products = set(rule_fixture["affected_products"])
        return [
            item
            for item in self._portfolios
            if item["jurisdiction"] in rule_jurisdictions and item["product"] in affected_products
        ]


class NotificationWorker:
    def dispatch(
        self,
        *,
        alert_id: str,
        severity: str,
        owner: str,
        workflow_run_id: str,
        sent_at: str,
    ) -> list[dict[str, str]]:
        recipients = [owner, "Regional compliance lead"]
        channels = ["ui", "email"] if severity in {"critical", "high"} else ["ui"]
        deliveries: list[dict[str, str]] = []
        ordinal = 1
        for recipient in recipients:
            for channel in channels:
                deliveries.append(
                    {
                        "notification_id": f"ntf_{workflow_run_id.lower()}_{alert_id.lower()}_{ordinal}",
                        "alert_id": alert_id,
                        "channel": channel,
                        "recipient": recipient,
                        "status": "sent",
                        "sent_at": sent_at,
                    }
                )
                ordinal += 1
        return deliveries
