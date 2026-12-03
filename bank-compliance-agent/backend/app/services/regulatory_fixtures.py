from __future__ import annotations

WAVE2_REFERENCE_DATE = "2026-05-05T09:00:00Z"


LIVE_REGULATORY_SOURCE_IDS: set[str] = {
    "sfc-codes",
    "mas-regulations",
    "mas-notices",
    "jfsa-news",
    "sebi-circulars",
}


REGULATORY_FIXTURES: dict[str, dict[str, object]] = {
    "sfc-circulars": {
        "document_id": "doc_sfc_circulars_20260503_disclosure",
        "workflow_run_id": "wrk_w2_sfc_20260503",
        "session_id": "sess_w2_sfc_20260503",
        "published_at": "2026-05-03T08:15:00Z",
        "effective_date": "2026-05-15",
        "title": "SFC revises client acknowledgement wording for cross-border structured note distribution",
        "summary": "Retail distribution packs must include explicit acknowledgement wording before execution and retain evidence for audit reconstruction.",
        "raw_body": """
Section 1 - Scope
This circular applies to cross-border structured note distribution to retail and professional investors where client-facing disclosure packs are issued from Hong Kong.

Section 2 - Acknowledgement wording
Before execution, firms must provide client-facing disclosure wording that contains an explicit acknowledgement clause confirming product risk, booking route, and distribution capacity.

Section 3 - Evidence retention
The signed acknowledgement, distribution checklist, and final memo version must be retained in a reconstructable case record.

Section 4 - Transition
For offers launched before the effective date but executed after it, firms should assess whether the new acknowledgement wording is required and escalate ambiguity to legal review.
""".strip(),
        "attachments": [
            "Annex A - model acknowledgement clause",
            "Annex B - transition timeline by product family",
        ],
        "segments": [
            {
                "heading": "Scope",
                "citation_id": "CIT-SFC-001",
                "source_offset": "Section 1",
                "text": "The circular applies to cross-border structured note distribution to retail and professional investors from Hong Kong.",
            },
            {
                "heading": "Acknowledgement wording",
                "citation_id": "CIT-SFC-002",
                "source_offset": "Section 2",
                "text": "Before execution, firms must provide client-facing disclosure wording with an explicit acknowledgement clause covering product risk, booking route, and distribution capacity.",
            },
            {
                "heading": "Evidence retention",
                "citation_id": "CIT-SFC-003",
                "source_offset": "Section 3",
                "text": "The signed acknowledgement, distribution checklist, and final memo version must be retained in a reconstructable case record.",
            },
            {
                "heading": "Transition ambiguity",
                "citation_id": "CIT-SFC-004",
                "source_offset": "Section 4",
                "text": "Offers launched before the effective date but executed after it require legal escalation if the acknowledgement wording is ambiguous.",
            },
        ],
        "policy_overlay": {
            "title": "Structured-note distribution control standard",
            "citation_id": "POL-HK-201",
            "text": "Legacy memo wording can remain active only until superseded by regulator-mandated acknowledgement language. Ambiguous effective-date transitions require legal sign-off.",
        },
        "prior_rule": {
            "rule_version_id": "RULE-HK-DISC-7-v3.2",
            "rule_code": "RULE-HK-DISC-7",
            "version_label": "v3.2",
            "summary": "Legacy distribution memo requires risk disclosure but does not require a named acknowledgement clause.",
        },
        "impacted_products": ["Structured notes", "Retail memo templates", "Distribution checklists"],
        "review_queue": "HK_Securities_Compliance",
        "severity": "high",
        "confidence": 0.91,
        "watch_tags": ["distribution", "documentation", "investor-protection"],
    },
    "csrc-rules": {
        "document_id": "doc_csrc_rules_20260502_disclosure",
        "workflow_run_id": "wrk_w2_csrc_20260502",
        "session_id": "sess_w2_csrc_20260502",
        "published_at": "2026-05-02T06:00:00Z",
        "effective_date": "2026-05-20",
        "title": "CSRC updates outbound investment product disclosure filing expectations",
        "summary": "Chinese-language filing rules expand outbound disclosure and evidence packaging for cross-border private credit products.",
        "raw_body": """
第一条 适用范围
本通知适用于境内机构面向跨境投资产品开展销售、推介和备案管理。

第二条 披露要求
机构在产品执行前，应当向客户提供包含风险揭示、跨境资金路径和备案状态的完整披露材料。

第三条 留痕要求
销售记录、客户确认和备案材料应当一并保存，以便审计重建和监管抽查。
""".strip(),
        "attachments": ["附件一 - 披露模板", "附件二 - 备案材料清单"],
        "segments": [
            {
                "heading": "适用范围",
                "citation_id": "CIT-CSRC-001",
                "source_offset": "第一条",
                "text": "本通知适用于境内机构面向跨境投资产品开展销售、推介和备案管理。",
            },
            {
                "heading": "披露要求",
                "citation_id": "CIT-CSRC-002",
                "source_offset": "第二条",
                "text": "机构在产品执行前，应当向客户提供包含风险揭示、跨境资金路径和备案状态的完整披露材料。",
            },
            {
                "heading": "留痕要求",
                "citation_id": "CIT-CSRC-003",
                "source_offset": "第三条",
                "text": "销售记录、客户确认和备案材料应当一并保存，以便审计重建和监管抽查。",
            },
        ],
        "translation_segments": [
            {
                "citation_id": "CIT-CSRC-001-EN",
                "text": "The notice applies to domestic institutions selling, marketing, and filing cross-border investment products.",
            },
            {
                "citation_id": "CIT-CSRC-002-EN",
                "text": "Before execution, firms must provide a disclosure pack covering risk, cross-border fund flow, and filing status.",
            },
            {
                "citation_id": "CIT-CSRC-003-EN",
                "text": "Sales records, client confirmations, and filing materials must be retained together for audit reconstruction and regulatory inspection.",
            },
        ],
        "policy_overlay": {
            "title": "Mainland outbound product filing baseline",
            "citation_id": "POL-CN-101",
            "text": "Outbound product files must preserve the Chinese source text and English translation lineage whenever reviewer workflows operate cross-region.",
        },
        "prior_rule": {
            "rule_version_id": "RULE-CN-DISC-2-v1.4",
            "rule_code": "RULE-CN-DISC-2",
            "version_label": "v1.4",
            "summary": "Current filing controls cover risk disclosure but do not explicitly require cross-border fund-path wording in the client pack.",
        },
        "impacted_products": ["Private credit notes", "Outbound filing packs"],
        "review_queue": "CN_CrossBorder_Legal",
        "severity": "medium",
        "confidence": 0.84,
        "watch_tags": ["disclosure", "cross-border-booking", "documentation"],
    },
}


WAVE2_GOLD_SET: list[dict[str, object]] = [
    {
        "example_id": "gold-sfc-ack-clause",
        "source_id": "sfc-circulars",
        "expected_rule_title": "Mandate explicit acknowledgement clause for Hong Kong structured-note distribution",
        "expected_citations": ["CIT-SFC-002", "CIT-SFC-003"],
        "expected_conflict_flags": ["Transition window requires legal interpretation"],
    },
    {
        "example_id": "gold-sfc-retention",
        "source_id": "sfc-circulars",
        "expected_rule_title": "Retain acknowledgement package with reconstructable audit evidence",
        "expected_citations": ["CIT-SFC-003"],
        "expected_conflict_flags": [],
    },
    {
        "example_id": "gold-csrc-disclosure",
        "source_id": "csrc-rules",
        "expected_rule_title": "Expand Mainland China outbound product disclosure package before execution",
        "expected_citations": ["CIT-CSRC-002", "CIT-CSRC-003"],
        "expected_conflict_flags": [],
    },
    {
        "example_id": "gold-csrc-translation",
        "source_id": "csrc-rules",
        "expected_rule_title": "Preserve original Chinese text with translation lineage for cross-region review",
        "expected_citations": ["CIT-CSRC-003", "POL-CN-101"],
        "expected_conflict_flags": [],
    },
    {
        "example_id": "gold-sfc-transition",
        "source_id": "sfc-circulars",
        "expected_rule_title": "Escalate pre-effective-date launches executed after 2026-05-15 when wording applicability is ambiguous",
        "expected_citations": ["CIT-SFC-004", "POL-HK-201"],
        "expected_conflict_flags": ["Transition window requires legal interpretation"],
    },
]
