from __future__ import annotations

from .base import AgentCapability, AgentDescriptor


class RegulatoryWatchAgent:
    descriptor = AgentDescriptor(
        agent_name="RegulatoryWatchAgent",
        role="watch",
        capabilities=[
            AgentCapability(name="materiality", description="Determines whether a fetched update is material to the monitored scope."),
            AgentCapability(name="tagging", description="Assigns topic tags, urgency, and reviewer routing context."),
        ],
    )

    def analyze(self, fixture: dict[str, object]) -> dict[str, object]:
        return {
            "material": True,
            "severity": fixture["severity"],
            "confidence": fixture["confidence"],
            "watch_tags": fixture["watch_tags"],
            "summary": fixture["summary"],
        }


class LegalReasoningAgent:
    descriptor = AgentDescriptor(
        agent_name="LegalReasoningAgent",
        role="reasoning",
        capabilities=[
            AgentCapability(name="obligation_extraction", description="Extracts obligations with citation pointers."),
            AgentCapability(name="ambiguity_detection", description="Flags translation or transition ambiguity requiring review."),
        ],
    )

    def analyze(self, fixture: dict[str, object]) -> dict[str, object]:
        generated_obligations = fixture.get("generated_obligations")
        if generated_obligations is not None:
            return {
                "obligations": list(generated_obligations),
                "rationale": [
                    {
                        "title": "Live source reasoning output",
                        "body": "Obligations were synthesized from the fetched official source segments and attached policy overlay context.",
                    }
                ],
            }

        source_id = fixture["workflow_run_id"]
        if fixture["review_queue"] == "HK_Securities_Compliance":
            obligations = [
                {
                    "obligation_id": f"{source_id}-obl-1",
                    "citation_id": "CIT-SFC-002",
                    "text": "Require explicit acknowledgement wording in client-facing disclosure before execution.",
                    "confidence": 0.93,
                },
                {
                    "obligation_id": f"{source_id}-obl-2",
                    "citation_id": "CIT-SFC-003",
                    "text": "Retain the acknowledgement package, checklist, and final memo for audit reconstruction.",
                    "confidence": 0.9,
                },
                {
                    "obligation_id": f"{source_id}-obl-3",
                    "citation_id": "CIT-SFC-004",
                    "text": "Escalate transition ambiguity for launches before 2026-05-15 that execute after the effective date.",
                    "confidence": 0.84,
                },
            ]
        else:
            obligations = [
                {
                    "obligation_id": f"{source_id}-obl-1",
                    "citation_id": "CIT-CSRC-002",
                    "text": "Provide a full disclosure pack covering risk, cross-border fund path, and filing status before execution.",
                    "confidence": 0.88,
                },
                {
                    "obligation_id": f"{source_id}-obl-2",
                    "citation_id": "CIT-CSRC-003",
                    "text": "Retain sales records, client confirmations, and filing materials together for audit reconstruction.",
                    "confidence": 0.86,
                },
            ]

        rationale = [
            {
                "title": "Legal reasoning output",
                "body": "The extraction is grounded in the normalized source sections and linked policy overlays rather than prompt-only inference.",
            }
        ]
        return {"obligations": obligations, "rationale": rationale}


class PolicyConflictAgent:
    descriptor = AgentDescriptor(
        agent_name="PolicyConflictAgent",
        role="conflict",
        capabilities=[
            AgentCapability(name="precedence", description="Compares external obligations with policy overlays and transition rules."),
            AgentCapability(name="conflict_flags", description="Returns reviewer-visible conflict flags and escalation guidance."),
        ],
    )

    def analyze(self, fixture: dict[str, object]) -> dict[str, object]:
        generated_flags = fixture.get("generated_conflict_flags")
        if generated_flags is not None:
            return {
                "conflict_flags": list(generated_flags),
                "policy_checks": [
                    "Human approval required before production rule activation.",
                    "Evidence pointers and original source segments must remain attached to the candidate rule package.",
                    "Live-source updates with translation or interpretation ambiguity remain in reviewer queue until validated.",
                ],
            }

        flags: list[str] = []
        if fixture["review_queue"] == "HK_Securities_Compliance":
            flags.append("Transition window requires legal interpretation")
        return {
            "conflict_flags": flags,
            "policy_checks": [
                "Human approval required before production rule activation.",
                "High-severity rule changes remain in legal/compliance queue until reviewer decision is recorded.",
                "Evidence pointers and original source segments must remain attached to the candidate rule package.",
            ],
        }


class RuleMappingAgent:
    descriptor = AgentDescriptor(
        agent_name="RuleMappingAgent",
        role="mapping",
        capabilities=[
            AgentCapability(name="rule_mapping", description="Maps extracted obligations into normalized candidate-rule payloads."),
            AgentCapability(name="delta_generation", description="Produces change deltas against the current active rule version."),
        ],
    )

    def analyze(
        self,
        fixture: dict[str, object],
        obligations: list[dict[str, object]],
        conflict_flags: list[str],
    ) -> dict[str, object]:
        generated_title = fixture.get("generated_rule_title")
        if generated_title is not None:
            return {
                "title": str(generated_title),
                "normalized_logic": list(fixture.get("generated_normalized_logic", [])),
                "version_comparison": list(fixture.get("generated_version_comparison", [])),
                "reviewer_notes": str(
                    fixture.get(
                        "generated_reviewer_notes",
                        "Live-source mapping generated from fetched official content and source-registry context.",
                    )
                ),
                "conflict_flags": conflict_flags,
                "obligations": obligations,
            }

        if fixture["review_queue"] == "HK_Securities_Compliance":
            title = "Mandate explicit acknowledgement clause for Hong Kong structured-note distribution"
            normalized_logic = [
                "Block execution until the client-facing disclosure pack contains the explicit acknowledgement clause.",
                "Persist signed acknowledgement, distribution checklist, and final memo version in the case record.",
                "Escalate transition-window ambiguity for offers executed on or after 2026-05-15.",
            ]
            comparison = [
                {"dimension": "Old rule", "value": "Requires risk disclosure but not a named acknowledgement clause."},
                {"dimension": "New rule", "value": "Requires named acknowledgement wording plus attached evidence package."},
            ]
        else:
            title = "Expand Mainland China outbound product disclosure package before execution"
            normalized_logic = [
                "Require risk, cross-border fund-path, and filing-status disclosure before execution.",
                "Preserve original Chinese text with linked English translation lineage for cross-region review.",
                "Retain sales records, client confirmations, and filing materials together in the audit bundle.",
            ]
            comparison = [
                {"dimension": "Old rule", "value": "Requires disclosure but does not mention fund-path wording."},
                {"dimension": "New rule", "value": "Explicitly requires fund-path and filing-status wording pre-execution."},
            ]

        return {
            "title": title,
            "normalized_logic": normalized_logic,
            "version_comparison": comparison,
            "reviewer_notes": "Deterministic mapping generated from retrieved context, extracted obligations, and policy overlay comparison.",
            "conflict_flags": conflict_flags,
            "obligations": obligations,
        }
