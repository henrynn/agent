from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4


PROPOSAL_FIXTURES: dict[str, dict[str, object]] = {
    "CASE-CBI-20481": {
        "case_id": "CASE-CBI-20481",
        "assessment_id": "asm_case_cbi_20481",
        "workflow_run_id": "wrk_w3_case_cbi_20481",
        "session_id": "sess_w3_case_cbi_20481",
        "submitted_at": "2026-05-05T01:10:00Z",
        "manual_review_threshold": 75,
        "client": "NorthBridge Family Office",
        "product": "Structured Note",
        "jurisdictions": ["HK", "SG", "LU"],
        "risk_score": 86,
        "stage": "Awaiting Manual Approval",
        "sla": "3h 25m",
        "owner": "A. Chen",
        "recommendation": "Manual review required",
        "recommendation_title": "Manual Approval Required Above Compliance Threshold",
        "recommendation_body": "Proceed only after Hong Kong disclosure wording is refreshed, Singapore suitability evidence is attached, and the data-transfer carve-out is validated by legal.",
        "status": "Awaiting Manual Approval",
        "review_queue": "Legal and Compliance Queue",
        "escalation_targets": ["Legal reviewer", "Regional compliance lead"],
        "advisor_submission": {
            "advisor": "L. Chow",
            "booking_entity": "Hong Kong private bank",
            "distribution_route": "advisor-assisted discretionary recommendation",
            "target_launch_window": "2026-05-07",
        },
        "required_evidence": [
            {"evidence_id": "ev_case_20481_term_sheet", "title": "Draft term sheet", "evidence_type": "term-sheet", "status": "received", "citation_id": "CASE-20481-EV-1", "body": "Draft term sheet with cross-border note economics and launch schedule."},
            {"evidence_id": "ev_case_20481_pi", "title": "Professional-investor attestation", "evidence_type": "investor-classification", "status": "missing", "citation_id": "CASE-20481-EV-2", "body": "Latest signed attestation has not been attached to the case package."},
            {"evidence_id": "ev_case_20481_transfer", "title": "Cross-border data-transfer map", "evidence_type": "data-transfer", "status": "received", "citation_id": "CASE-20481-EV-3", "body": "Advisor workflow sends client notes to Singapore operations and Luxembourg archive systems."},
        ],
        "jurisdiction_inputs": [
            {"jurisdiction": "HK", "applicability": "Primary booking and disclosure regime", "precedence": "Stricter-rule-wins", "rationale": "Client execution occurs through the Hong Kong booking entity."},
            {"jurisdiction": "SG", "applicability": "Suitability and evidence-retention overlay", "precedence": "Supplementary internal overlay", "rationale": "Operations and advisor tooling rely on Singapore review operations."},
            {"jurisdiction": "LU", "applicability": "Archive and cross-border record-retention overlay", "precedence": "Supplementary recordkeeping control", "rationale": "Final records are retained in the Luxembourg archive service."},
        ],
        "policy_overlays": [
            {"overlay_id": "pol_hk_disclosure", "jurisdiction": "HK", "title": "HK structured-product disclosure escalation", "overlay_type": "product-control", "precedence_rank": 1, "text": "Any disclosure wording change within ten days of launch requires legal sign-off."},
            {"overlay_id": "pol_sg_transfer", "jurisdiction": "SG", "title": "SG cross-border reviewer evidence retention", "overlay_type": "data-sovereignty", "precedence_rank": 2, "text": "Client evidence moved into Singapore review systems must retain explicit transfer purpose mapping."},
        ],
        "policy_checks": [
            "The strictest client-disclosure obligation across booking and review jurisdictions wins.",
            "Missing investor classification evidence blocks unconditional approval.",
            "Cross-border transfer controls must be evaluated alongside financial-regulation rules.",
        ],
        "retrieval_bundle": [
            {"jurisdiction": "HK", "query": "active Hong Kong structured note disclosure obligations and transition wording", "citations": ["CIT-SFC-002", "CIT-SFC-004", "POL-HK-DISC-001"]},
            {"jurisdiction": "SG", "query": "Singapore investor suitability evidence retention overlay for cross-border note review", "citations": ["MAS-SUIT-018", "POL-SG-RET-003"]},
            {"jurisdiction": "HK", "query": "data sovereignty and transfer controls for HK client documents routed through Singapore operations", "citations": ["DATA-HKSG-001", "POL-SG-TRANSFER-004"]},
        ],
        "compliance_metrics": [
            {"metric_id": "disclosure-readiness", "title": "Disclosure Readiness", "category": "regulatory", "score": 92, "weight": 30, "rationale": "Hong Kong wording changed inside the launch window and still requires legal sign-off."},
            {"metric_id": "investor-evidence", "title": "Investor Evidence Completeness", "category": "documentation", "score": 88, "weight": 25, "rationale": "Professional-investor attestation is stale and currently missing from the case package."},
            {"metric_id": "data-transfer", "title": "Cross-Border Data Transfer Exposure", "category": "data-sovereignty", "score": 76, "weight": 20, "rationale": "Client notes route through Singapore review systems and Luxembourg archiving."},
            {"metric_id": "policy-conflict", "title": "Policy Conflict Complexity", "category": "jurisdiction", "score": 84, "weight": 25, "rationale": "The proposal spans three jurisdictions with stricter-rule precedence and transition wording ambiguity."},
        ],
        "risk_factors": [
            "High: Hong Kong disclosure wording changed within the launch window.",
            "High: professional-investor attestation is stale and currently missing.",
            "Medium: client notes leave Hong Kong for Singapore review and Luxembourg archiving.",
        ],
        "missing_evidence": [
            "Attach refreshed professional-investor attestation signed within the last 12 months.",
            "Confirm whether transition wording applies to offers marketed before 2026-05-15 but executed after that date.",
        ],
        "generated_documents": {
            "memo": {
                "title": "Draft compliance memo",
                "body": "Draft only. The proposal can proceed only after legal validates the Hong Kong transition wording, advisor operations attach refreshed investor-classification evidence, and the transfer map is appended to the final file.",
            },
            "checklist": {
                "title": "Draft execution checklist",
                "body": "Draft only. Replace disclosure text, attach investor attestation, confirm transfer mapping, and obtain legal release before execution.",
            },
            "advisor_summary": {
                "title": "Advisor-facing summary",
                "body": "Do not distribute the note until the updated disclosure pack and refreshed investor evidence are attached and legal clears the transition issue.",
            },
        },
    },
    "CASE-CBI-20482": {
        "case_id": "CASE-CBI-20482",
        "assessment_id": "asm_case_cbi_20482",
        "workflow_run_id": "wrk_w3_case_cbi_20482",
        "session_id": "sess_w3_case_cbi_20482",
        "submitted_at": "2026-05-05T02:20:00Z",
        "manual_review_threshold": 75,
        "client": "Aurora Capital",
        "product": "Fund Distribution",
        "jurisdictions": ["CN", "HK"],
        "risk_score": 44,
        "stage": "Auto Approved",
        "sla": "4h 10m",
        "owner": "M. Lin",
        "recommendation": "Auto-approved",
        "recommendation_title": "Auto Approved Within Policy Threshold",
        "recommendation_body": "The case can proceed automatically because the filing appendix, acknowledgement wording, and evidence package are already complete.",
        "status": "Auto Approved",
        "review_queue": "Advisor Controls",
        "escalation_targets": [],
        "advisor_submission": {
            "advisor": "M. Lin",
            "booking_entity": "Hong Kong distribution desk",
            "distribution_route": "advisor-led fund distribution",
            "target_launch_window": "2026-05-09",
        },
        "required_evidence": [
            {"evidence_id": "ev_case_20482_offering", "title": "Offering memorandum", "evidence_type": "offering-pack", "status": "received", "citation_id": "CASE-20482-EV-1", "body": "Offering memorandum including target investor scope and outbound sales note."},
            {"evidence_id": "ev_case_20482_filing", "title": "Mainland filing appendix", "evidence_type": "filing-status", "status": "received", "citation_id": "CASE-20482-EV-2", "body": "Filing appendix confirms the current outbound distribution path."},
        ],
        "jurisdiction_inputs": [
            {"jurisdiction": "CN", "applicability": "Outbound product disclosure", "precedence": "Primary product-specific control", "rationale": "Product filing and outbound wording originate in Mainland China."},
            {"jurisdiction": "HK", "applicability": "Client-facing distribution controls", "precedence": "Supplementary execution control", "rationale": "Distribution occurs through the Hong Kong desk."},
        ],
        "policy_overlays": [
            {"overlay_id": "pol_cn_fund_path", "jurisdiction": "CN", "title": "Outbound fund-path disclosure overlay", "overlay_type": "product-control", "precedence_rank": 1, "text": "Outbound products must attach filing-status wording and escalation contact details."},
        ],
        "policy_checks": [
            "Product-origin disclosure obligations apply before local distribution workflow shortcuts.",
            "Client-facing acknowledgement wording must match the latest Hong Kong release.",
        ],
        "retrieval_bundle": [
            {"jurisdiction": "CN", "query": "Mainland outbound product disclosure and filing-status wording", "citations": ["CIT-CSRC-002", "CIT-CSRC-003", "POL-CN-FUND-001"]},
            {"jurisdiction": "HK", "query": "Hong Kong client acknowledgement clause for distributed fund products", "citations": ["CIT-SFC-002", "POL-HK-DISC-001"]},
        ],
        "compliance_metrics": [
            {"metric_id": "filing-readiness", "title": "Filing and Disclosure Readiness", "category": "regulatory", "score": 38, "weight": 35, "rationale": "The mainland filing appendix and Hong Kong acknowledgement clause are already attached."},
            {"metric_id": "product-structure", "title": "Product Structure Complexity", "category": "product", "score": 34, "weight": 20, "rationale": "Fund distribution is governed but materially simpler than structured-note or derivative products."},
            {"metric_id": "evidence-package", "title": "Evidence Package Completeness", "category": "documentation", "score": 22, "weight": 20, "rationale": "All mandatory evidence items are present in the case package."},
            {"metric_id": "jurisdiction-overlap", "title": "Jurisdiction Overlap", "category": "jurisdiction", "score": 48, "weight": 15, "rationale": "The case spans mainland disclosure origin and Hong Kong distribution controls."},
            {"metric_id": "data-transfer", "title": "Cross-Border Data Transfer Exposure", "category": "data-sovereignty", "score": 28, "weight": 10, "rationale": "No additional reviewer or archive transfer route was declared beyond the distribution path."},
        ],
        "risk_factors": [
            "Low: filing-status appendix is attached and consistent with the outbound route.",
            "Low: Hong Kong acknowledgement clause already matches the latest approved wording.",
        ],
        "missing_evidence": [],
        "generated_documents": {
            "memo": {
                "title": "Auto-approval memo",
                "body": "Generated automatically. The case remains under the policy threshold and can proceed with the recorded evidence package.",
            },
            "checklist": {
                "title": "Auto-approval checklist",
                "body": "Generated automatically. Archive the filing appendix, acknowledgement clause, and final client pack upload.",
            },
            "advisor_summary": {
                "title": "Advisor-facing summary",
                "body": "The case is auto-approved because the filing appendix and Hong Kong acknowledgement clause are already attached to the final pack.",
            },
        },
    },
    "CASE-CBI-20490": {
        "case_id": "CASE-CBI-20490",
        "assessment_id": "asm_case_cbi_20490",
        "workflow_run_id": "wrk_w3_case_cbi_20490",
        "session_id": "sess_w3_case_cbi_20490",
        "submitted_at": "2026-05-05T03:30:00Z",
        "manual_review_threshold": 75,
        "decision_mode": "hold",
        "client": "Harbor Peak",
        "product": "Private Credit Note",
        "jurisdictions": ["SG", "UK"],
        "risk_score": 71,
        "stage": "Awaiting Documents",
        "sla": "6h 00m",
        "owner": "J. Wong",
        "recommendation": "Collect missing documents",
        "recommendation_title": "Pause Until Evidence Package Is Complete",
        "recommendation_body": "The proposal cannot be assessed to completion until the product committee waiver and outbound suitability memo are attached.",
        "status": "Awaiting Evidence",
        "review_queue": "Advisor Controls",
        "escalation_targets": [],
        "advisor_submission": {
            "advisor": "J. Wong",
            "booking_entity": "Singapore platform",
            "distribution_route": "advisor-led private credit note",
            "target_launch_window": "2026-05-12",
        },
        "required_evidence": [
            {"evidence_id": "ev_case_20490_note", "title": "Draft product note", "evidence_type": "product-note", "status": "received", "citation_id": "CASE-20490-EV-1", "body": "Draft private credit note summary with indicative distribution route."},
            {"evidence_id": "ev_case_20490_waiver", "title": "Product committee waiver", "evidence_type": "approval", "status": "missing", "citation_id": "CASE-20490-EV-2", "body": "Committee waiver has not been attached."},
        ],
        "jurisdiction_inputs": [
            {"jurisdiction": "SG", "applicability": "Primary suitability and recordkeeping control", "precedence": "Primary platform control", "rationale": "Product is booked and reviewed in Singapore."},
            {"jurisdiction": "UK", "applicability": "Supplementary investor communications control", "precedence": "Secondary marketing control", "rationale": "Supporting communications reference a UK affiliate."},
        ],
        "policy_overlays": [
            {"overlay_id": "pol_sg_private_credit", "jurisdiction": "SG", "title": "Private credit pre-launch evidence completeness", "overlay_type": "approval-control", "precedence_rank": 1, "text": "Product committee waiver must be attached before risk assessment may conclude."},
        ],
        "policy_checks": [
            "Missing mandatory pre-launch approvals suspend the assessment before recommendation finalization."
        ],
        "retrieval_bundle": [
            {"jurisdiction": "SG", "query": "Singapore private credit note suitability and pre-launch evidence controls", "citations": ["SG-CR-021", "POL-SG-PC-002"]},
        ],
        "compliance_metrics": [
            {"metric_id": "evidence-completeness", "title": "Evidence Completeness", "category": "documentation", "score": 86, "weight": 35, "rationale": "Mandatory committee waiver and suitability memo are still missing."},
            {"metric_id": "product-complexity", "title": "Product Complexity", "category": "product", "score": 72, "weight": 25, "rationale": "Private credit notes require stricter pre-launch review."},
            {"metric_id": "jurisdiction-overlap", "title": "Jurisdiction Overlap", "category": "jurisdiction", "score": 58, "weight": 20, "rationale": "The proposal spans Singapore booking controls with UK communications references."},
            {"metric_id": "approval-gating", "title": "Pre-Launch Approval Gating", "category": "governance", "score": 79, "weight": 20, "rationale": "Assessment cannot finish until the committee waiver is uploaded."},
        ],
        "risk_factors": [
            "Medium: product committee waiver is missing.",
            "Medium: outbound suitability memo is not attached.",
        ],
        "missing_evidence": [
            "Upload product committee waiver.",
            "Attach outbound suitability memo.",
        ],
        "generated_documents": {
            "memo": {
                "title": "Draft compliance memo",
                "body": "Draft only. Evidence is incomplete, so the workflow remains paused pending mandatory pre-launch approvals.",
            },
            "checklist": {
                "title": "Draft execution checklist",
                "body": "Draft only. Upload committee waiver and suitability memo before the workflow can continue.",
            },
            "advisor_summary": {
                "title": "Advisor-facing summary",
                "body": "The case is paused because mandatory approval documents are still missing.",
            },
        },
    },
}


def build_dynamic_proposal_fixture(payload: dict[str, object]) -> dict[str, object]:
    now = datetime.now(UTC).replace(microsecond=0)
    case_suffix = now.strftime("%m%d") + uuid4().hex[:4].upper()
    case_id = f"CASE-CBI-{case_suffix}"
    manual_review_threshold = 75
    normalized_jurisdictions = _normalize_codes(payload["jurisdictions"])
    transfer_regions = _normalize_codes(payload.get("transfer_regions", [])) if payload.get("transfer_regions") else []
    attached_term_sheet = bool(payload.get("term_sheet_attached", True))
    attached_investor_classification = bool(payload.get("investor_classification_attached", False))
    attached_transfer_map = bool(payload.get("data_transfer_map_attached", False))
    cross_border = len(normalized_jurisdictions) > 1 or bool(transfer_regions)

    missing_evidence: list[str] = []
    if not attached_term_sheet:
        missing_evidence.append("Attach the current draft term sheet before assessment can complete.")
    if not attached_investor_classification:
        missing_evidence.append("Attach the latest investor-classification or accreditation evidence.")
    if transfer_regions and not attached_transfer_map:
        missing_evidence.append("Provide the cross-border data-transfer map covering reviewer and archive regions.")

    compliance_metrics = _build_dynamic_compliance_metrics(
        jurisdictions=normalized_jurisdictions,
        transfer_regions=transfer_regions,
        product=str(payload["product"]),
        missing_evidence=missing_evidence,
    )
    risk_score = _aggregate_metric_score(compliance_metrics)
    complex_cross_border_case = (
        cross_border
        and _product_requires_escalation(str(payload["product"]))
        and (len(normalized_jurisdictions) >= 3 or len(transfer_regions) >= 2)
    )
    requires_manual_review = not missing_evidence and (
        risk_score >= manual_review_threshold or complex_cross_border_case
    )
    if missing_evidence:
        decision_mode = "hold"
    elif requires_manual_review:
        decision_mode = "manual_review"
    else:
        decision_mode = "score"
    escalation_targets = ["Legal reviewer", "Regional compliance lead"]
    if missing_evidence:
        stage = "Awaiting Evidence"
        status = stage
        recommendation = "Collect missing documents"
        review_queue = "Advisor Controls"
        recommendation_title = "Pause Until Evidence Package Is Complete"
    elif requires_manual_review:
        stage = "Awaiting Manual Approval"
        status = stage
        recommendation = "Manual review required"
        review_queue = "Legal and Compliance Queue"
        recommendation_title = "Manual Approval Required Before Release"
    else:
        stage = "Auto Approved"
        status = stage
        recommendation = "Auto-approved"
        review_queue = "System Auto Approval"
        recommendation_title = "Auto Approved Within Policy Threshold"

    lead_jurisdiction = normalized_jurisdictions[0] if normalized_jurisdictions else "Cross-border"
    recommendation_body = _build_recommendation_body(
        client=str(payload["client"]),
        product=str(payload["product"]),
        lead_jurisdiction=lead_jurisdiction,
        missing_evidence=missing_evidence,
        cross_border=cross_border,
        transfer_regions=transfer_regions,
    )

    evidence_items = [
        {
            "evidence_id": f"ev_{case_id.lower().replace('-', '_')}_term_sheet",
            "title": "Draft term sheet",
            "evidence_type": "term-sheet",
            "status": "received" if attached_term_sheet else "missing",
            "citation_id": f"{case_id}-EV-1",
            "body": str(payload["proposal_summary"]),
        },
        {
            "evidence_id": f"ev_{case_id.lower().replace('-', '_')}_investor",
            "title": "Investor classification evidence",
            "evidence_type": "investor-classification",
            "status": "received" if attached_investor_classification else "missing",
            "citation_id": f"{case_id}-EV-2",
            "body": f"Advisor attests client classification handling for {payload['client']}.",
        },
        {
            "evidence_id": f"ev_{case_id.lower().replace('-', '_')}_transfer",
            "title": "Cross-border transfer map",
            "evidence_type": "data-transfer",
            "status": "received" if attached_transfer_map or not transfer_regions else "missing",
            "citation_id": f"{case_id}-EV-3",
            "body": _transfer_map_body(transfer_regions),
        },
    ]

    jurisdiction_inputs = [
        {
            "jurisdiction": code,
            "applicability": _jurisdiction_applicability(code, index == 0),
            "precedence": "Primary booking control" if index == 0 else "Supplementary cross-border overlay",
            "rationale": _jurisdiction_rationale(code, payload, transfer_regions, index == 0),
        }
        for index, code in enumerate(normalized_jurisdictions)
    ]

    policy_overlays = [
        {
            "overlay_id": f"pol_{case_id.lower().replace('-', '_')}_{code.lower()}",
            "jurisdiction": code,
            "title": f"{code} cross-border proposal control overlay",
            "overlay_type": "product-control" if index == 0 else "cross-border-review",
            "precedence_rank": index + 1,
            "text": _overlay_text(code, payload, transfer_regions, missing_evidence),
        }
        for index, code in enumerate(normalized_jurisdictions)
    ]

    retrieval_bundle = [
        {
            "jurisdiction": code,
            "query": f"{code} cross-border {payload['product']} distribution and evidence controls for {payload['booking_entity']}",
            "citations": [
                f"{code}-RULE-001",
                f"{code}-DISC-002",
                f"POL-{code}-XBD-001",
            ],
        }
        for code in normalized_jurisdictions
    ]
    if transfer_regions:
        retrieval_bundle.append(
            {
                "jurisdiction": lead_jurisdiction,
                "query": f"cross-border transfer controls for {', '.join(transfer_regions)} reviewer and archive routing",
                "citations": [
                    "DATA-XB-001",
                    "DATA-XB-002",
                ],
            }
        )

    risk_factors = [
        f"High: {len(normalized_jurisdictions)} jurisdictions are involved in the booking and review path."
        if len(normalized_jurisdictions) >= 3
        else f"Medium: assessment spans {', '.join(normalized_jurisdictions)}.",
        f"Medium: product type `{payload['product']}` requires cross-border suitability review.",
    ]
    if transfer_regions:
        risk_factors.append(f"Medium: client materials route across {', '.join(transfer_regions)}.")
    if missing_evidence:
        risk_factors.extend(
            f"High: {item.replace('Attach ', '').replace('Provide ', '').rstrip('.') }."
            for item in missing_evidence
        )

    submitted_at = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    launch_window = payload["target_launch_window"]
    generated_documents = {
        "memo": {
            "title": "Draft compliance memo",
            "body": f"Draft only. Review {payload['product']} for {payload['client']} across {', '.join(normalized_jurisdictions)}. {recommendation_body}",
        },
        "checklist": {
            "title": "Draft execution checklist",
            "body": _checklist_body(missing_evidence, cross_border, transfer_regions),
        },
        "advisor_summary": {
            "title": "Advisor-facing summary",
            "body": f"Case {case_id} is in {stage}. Proposed launch window is {launch_window}. {recommendation_body}",
        },
    }

    return {
        "case_id": case_id,
        "assessment_id": f"asm_{case_id.lower().replace('-', '_')}",
        "workflow_run_id": f"wrk_w3_{case_id.lower().replace('-', '_')}",
        "session_id": f"sess_w3_{case_id.lower().replace('-', '_')}",
        "submitted_at": submitted_at,
        "manual_review_threshold": manual_review_threshold,
        "decision_mode": decision_mode,
        "client": payload["client"],
        "product": payload["product"],
        "jurisdictions": normalized_jurisdictions,
        "risk_score": risk_score,
        "stage": stage,
        "sla": _build_sla(now + timedelta(hours=4)),
        "owner": payload["owner"],
        "recommendation": recommendation,
        "recommendation_title": recommendation_title,
        "recommendation_body": recommendation_body,
        "status": status,
        "review_queue": review_queue,
        "escalation_targets": escalation_targets,
        "advisor_submission": {
            "advisor": payload["advisor"],
            "booking_entity": payload["booking_entity"],
            "distribution_route": payload["distribution_route"],
            "target_launch_window": payload["target_launch_window"],
        },
        "required_evidence": evidence_items,
        "jurisdiction_inputs": jurisdiction_inputs,
        "policy_overlays": policy_overlays,
        "policy_checks": _policy_checks(normalized_jurisdictions, cross_border, transfer_regions),
        "retrieval_bundle": retrieval_bundle,
        "compliance_metrics": compliance_metrics,
        "risk_factors": risk_factors,
        "missing_evidence": missing_evidence,
        "generated_documents": generated_documents,
    }


def _normalize_codes(values: object) -> list[str]:
    normalized: list[str] = []
    for raw in values if isinstance(values, list) else []:
        value = str(raw).strip().upper()
        if value and value not in normalized:
            normalized.append(value)
    return normalized or ["HK"]


def _product_requires_escalation(product: str) -> bool:
    lowered = product.lower()
    return any(keyword in lowered for keyword in ("note", "structured", "private credit", "derivative"))


def _build_recommendation_body(
    *,
    client: str,
    product: str,
    lead_jurisdiction: str,
    missing_evidence: list[str],
    cross_border: bool,
    transfer_regions: list[str],
) -> str:
    actions = []
    if missing_evidence:
        actions.append("required evidence is still incomplete")
    if cross_border:
        actions.append(f"{lead_jurisdiction} booking controls must be aligned with cross-border review obligations")
    if transfer_regions:
        actions.append(f"transfer routing across {', '.join(transfer_regions)} must be documented")
    if not actions:
        actions.append("reviewers should confirm final disclosure wording before execution")
    return f"For {client}'s {product}, " + ", ".join(actions) + "."


def _build_dynamic_compliance_metrics(
    *,
    jurisdictions: list[str],
    transfer_regions: list[str],
    product: str,
    missing_evidence: list[str],
) -> list[dict[str, object]]:
    cross_border = len(jurisdictions) > 1 or bool(transfer_regions)
    evidence_score = min(36 + len(missing_evidence) * 34 + (8 if cross_border else 0), 96) if missing_evidence else 18
    jurisdiction_score = min(24 + len(jurisdictions) * 16 + (10 if cross_border else 0), 92)
    product_score = 78 if _product_requires_escalation(product) else 36
    transfer_score = 72 if transfer_regions else 20
    policy_score = 68 if cross_border else 30

    return [
        {
            "metric_id": "jurisdiction-overlap",
            "title": "Jurisdiction Overlap",
            "category": "jurisdiction",
            "score": jurisdiction_score,
            "weight": 25,
            "rationale": f"The case spans {', '.join(jurisdictions)} and requires aligned reviewer coverage.",
        },
        {
            "metric_id": "product-complexity",
            "title": "Product Complexity",
            "category": "product",
            "score": product_score,
            "weight": 20,
            "rationale": f"The product type `{product}` {'does' if _product_requires_escalation(product) else 'does not'} trigger enhanced complexity controls.",
        },
        {
            "metric_id": "evidence-completeness",
            "title": "Evidence Completeness",
            "category": "documentation",
            "score": evidence_score,
            "weight": 25,
            "rationale": "Missing evidence raises the approval burden because the package cannot be reconstructed cleanly."
            if missing_evidence
            else "All required evidence items are present in the intake package.",
        },
        {
            "metric_id": "transfer-exposure",
            "title": "Cross-Border Transfer Exposure",
            "category": "data-sovereignty",
            "score": transfer_score,
            "weight": 15,
            "rationale": (
                f"Reviewer or archive routing touches {', '.join(transfer_regions)}."
                if transfer_regions
                else "No separate reviewer or archive transfer route was declared."
            ),
        },
        {
            "metric_id": "policy-readiness",
            "title": "Policy Readiness",
            "category": "regulatory",
            "score": policy_score,
            "weight": 15,
            "rationale": (
                "Cross-border policy overlays must be reconciled before launch."
                if cross_border
                else "The case is largely contained within one booking jurisdiction."
            ),
        },
    ]


def _aggregate_metric_score(metrics: list[dict[str, object]]) -> int:
    total_weight = sum(int(item["weight"]) for item in metrics)
    if total_weight == 0:
        return 0
    return round(sum(int(item["score"]) * int(item["weight"]) for item in metrics) / total_weight)


def _transfer_map_body(transfer_regions: list[str]) -> str:
    if not transfer_regions:
        return "No separate cross-border reviewer or archive transfer path was declared."
    return f"Materials are expected to route across {', '.join(transfer_regions)} review or archive functions."


def _jurisdiction_applicability(code: str, is_primary: bool) -> str:
    if is_primary:
        return "Primary booking and client-facing control"
    return "Supplementary cross-border review and record-retention control"


def _jurisdiction_rationale(code: str, payload: dict[str, object], transfer_regions: list[str], is_primary: bool) -> str:
    if is_primary:
        return f"The booking entity `{payload['booking_entity']}` anchors the lead review in {code}."
    if code in transfer_regions:
        return f"Reviewer or archive routing explicitly references {code}."
    return f"The proposal is marketed or reviewed across {code}, so local overlays remain in scope."


def _overlay_text(code: str, payload: dict[str, object], transfer_regions: list[str], missing_evidence: list[str]) -> str:
    if code in transfer_regions:
        return f"{code} transfer controls require evidence lineage for cross-border reviewer access."
    if missing_evidence:
        return f"{code} review cannot close until the required evidence package for {payload['product']} is complete."
    return f"{code} client-facing wording and execution controls must be confirmed before launch."


def _policy_checks(jurisdictions: list[str], cross_border: bool, transfer_regions: list[str]) -> list[str]:
    checks = [
        "The strictest booking-jurisdiction obligation wins when product wording differs across markets.",
        "Reviewer-visible evidence must be attached before recommendation finalization.",
    ]
    if cross_border:
        checks.append(f"Cross-border distribution across {', '.join(jurisdictions)} requires documented reviewer rationale.")
    if transfer_regions:
        checks.append(f"Transfer routing into {', '.join(transfer_regions)} must preserve purpose mapping and evidence lineage.")
    return checks


def _checklist_body(missing_evidence: list[str], cross_border: bool, transfer_regions: list[str]) -> str:
    items = ["Confirm client-facing disclosure pack is the latest approved version"]
    items.extend(item.rstrip(".") for item in missing_evidence)
    if cross_border:
        items.append("Confirm cross-border reviewer rationale is attached to the case file")
    if transfer_regions:
        items.append(f"Attach transfer map for {', '.join(transfer_regions)} reviewer or archive flows")
    return "Draft only. " + "; ".join(items) + "."


def _build_sla(_: datetime) -> str:
    return "4h 00m"
