from __future__ import annotations


PORTFOLIO_FIXTURES: list[dict[str, object]] = [
    {
        "portfolio_id": "PORT-HK-ALPHA",
        "portfolio_name": "North Asia Structured Yield",
        "jurisdiction": "HK",
        "product": "Structured Note",
        "owner": "A. Chen",
        "exposure_amount": "USD 128M",
    },
    {
        "portfolio_id": "PORT-SG-BETA",
        "portfolio_name": "ASEAN Cross-Border Income",
        "jurisdiction": "SG",
        "product": "Structured Note",
        "owner": "M. Lin",
        "exposure_amount": "USD 84M",
    },
    {
        "portfolio_id": "PORT-HK-GAMMA",
        "portfolio_name": "Greater China Distribution",
        "jurisdiction": "HK",
        "product": "Fund Distribution",
        "owner": "M. Lin",
        "exposure_amount": "USD 66M",
    },
]


PORTFOLIO_IMPACT_RULE_FIXTURES: dict[str, dict[str, object]] = {
    "rv_seed_hk_disclosure_20260505": {
        "rule_version_id": "rv_seed_hk_disclosure_20260505",
        "rule_code": "HK-DISC-2026-05",
        "title": "Hong Kong disclosure acknowledgement refresh",
        "jurisdictions": ["HK", "SG"],
        "domains": ["client-disclosure", "cross-border-transfer"],
        "affected_products": ["Structured Note", "Fund Distribution"],
        "effective_from": "2026-05-06T00:00:00Z",
        "published_at": "2026-05-05T05:10:00Z",
        "citations": [
            "CIT-SFC-002",
            "CIT-SFC-004",
            "POL-HK-DISC-001",
            "ALERT-HK-DISC-PRIOR-001",
        ],
        "prior_alerts": [
            "Prior Hong Kong disclosure alert backlog remained open in the structured-note book for more than 24 hours.",
            "Two Singapore review queues previously required manual client acknowledgement refresh.",
        ],
        "remediation_context": [
            "Replace legacy acknowledgement wording in client-facing packs before execution.",
            "Reconfirm data-transfer mapping when client notes leave Hong Kong for Singapore review.",
        ],
    },
    "rv_cr_sfc_circulars_001": {
        "rule_version_id": "rv_cr_sfc_circulars_001",
        "rule_code": "CR-SFC-CIRCULARS-001",
        "title": "SFC circular disclosure transition requirements",
        "jurisdictions": ["HK", "SG"],
        "domains": ["client-disclosure", "cross-border-transfer"],
        "affected_products": ["Structured Note", "Fund Distribution"],
        "effective_from": "2026-05-15T00:00:00Z",
        "published_at": "2026-05-05T06:00:00Z",
        "citations": [
            "CIT-SFC-002",
            "CIT-SFC-004",
            "POL-HK-DISC-001",
            "ALERT-HK-DISC-PRIOR-001",
        ],
        "prior_alerts": [
            "Structured-note disclosure fixes previously breached the same-day remediation target.",
            "Cross-border acknowledgement wording has been reopened twice across Singapore operations.",
        ],
        "remediation_context": [
            "Block execution until the new acknowledgement clause is published to advisor tooling.",
            "Link approved rule version to impacted open cases and live portfolios for audit reconstruction.",
        ],
    },
}
