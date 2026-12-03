from __future__ import annotations


class JurisdictionResolver:
    def resolve(self, fixture: dict[str, object]) -> list[dict[str, str]]:
        resolved: list[dict[str, str]] = []
        for item in fixture["jurisdiction_inputs"]:
            resolved.append(
                {
                    "jurisdiction": item["jurisdiction"],
                    "applicability": item["applicability"],
                    "precedence": item["precedence"],
                    "rationale": item["rationale"],
                }
            )
        return resolved


class PolicyOverlayEvaluator:
    def evaluate(
        self,
        fixture: dict[str, object],
        jurisdictions: list[dict[str, str]],
    ) -> dict[str, list[str]]:
        precedence_summary = [
            f"{item['jurisdiction']}: {item['precedence']} because {item['rationale']}"
            for item in jurisdictions
        ]
        overlays = [
            f"{overlay['title']} ({overlay['overlay_type']}) rank {overlay['precedence_rank']}"
            for overlay in fixture["policy_overlays"]
        ]
        return {
            "policy_checks": list(fixture["policy_checks"]),
            "precedence_summary": precedence_summary,
            "overlay_titles": overlays,
        }
