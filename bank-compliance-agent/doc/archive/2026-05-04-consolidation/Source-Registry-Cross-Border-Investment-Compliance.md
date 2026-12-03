# Executable Source Registry

## Project
Autonomous Cross-Border Investment Compliance Agent

## Purpose
This registry converts the regulatory watchlist into an execution-ready source inventory for continuous monitoring, rule extraction, and compliance impact analysis.

## Priority Legend
- `P1`: Must monitor in production from day 1
- `P2`: Strongly recommended for early expansion
- `P3`: Horizon scanning or lower-frequency intelligence

## Parse Type Legend
- `list+detail`: list page plus article/detail page extraction
- `detail-html`: article/detail page HTML parsing
- `pdf-doc`: PDF or downloadable document parsing
- `qa-structured`: FAQ or Q&A parsing
- `legal-text`: legislative or consolidated legal text parsing
- `sanctions-data`: sanctions list or designation feed parsing
- `mixed`: HTML, PDF, and attachment handling

## Impact Tag Legend
- `licensing`
- `distribution`
- `investor-protection`
- `suitability`
- `product-governance`
- `offering`
- `disclosure`
- `reporting`
- `aml-cft`
- `sanctions`
- `prudential`
- `capital-control`
- `fx-control`
- `enforcement`
- `documentation`
- `cross-border-booking`

## Registry Table

| Tier | Jurisdiction | Domain | Regulator | Section / Page to Monitor | Official Domain | Fetch Frequency | Priority | Parse Type | Impact Tags | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| Tier 1 | Global | AML/CFT | FATF | High-Risk and Other Monitored Jurisdictions | `fatf-gafi.org` | Every 6 hours | P1 | list+detail | `aml-cft`, `sanctions`, `cross-border-booking` | Immediate impact on country risk and enhanced due diligence |
| Tier 1 | Global | AML/CFT | FATF | Publications and Guidance | `fatf-gafi.org` | Daily | P1 | list+detail | `aml-cft`, `documentation`, `reporting` | Monitor standards, guidance, mutual evaluation outputs |
| Tier 1 | Global | Securities | IOSCO | Publications / Reports / Consultation Papers | `iosco.org` | Daily | P2 | list+detail | `investor-protection`, `distribution`, `disclosure` | Horizon setting for securities and market conduct |
| Tier 1 | Global | Banking | BCBS / BIS | BCBS Publications / Consultative Documents | `bis.org` | Daily | P2 | list+detail | `prudential`, `cross-border-booking`, `reporting` | Important for internationally active banks |
| Tier 1 | Global | Tax transparency | OECD | Tax Transparency / CRS / CARF Updates | `oecd.org` | Daily | P2 | list+detail | `reporting`, `documentation` | Relevant for cross-border investment reporting obligations |
| Tier 1 | US | Securities | SEC | Rulemaking Activity | `sec.gov` | Every 4 hours | P1 | mixed | `offering`, `disclosure`, `distribution`, `product-governance` | Must capture proposed and final rules plus effective dates |
| Tier 1 | US | Securities | SEC | Press Releases | `sec.gov` | Every 4 hours | P1 | list+detail | `enforcement`, `disclosure`, `investor-protection` | Includes policy signals and enforcement-linked interpretation |
| Tier 1 | US | Securities | SEC | Staff Guidance / Statements / Risk Alerts | `sec.gov` | Daily | P1 | mixed | `documentation`, `disclosure`, `investor-protection` | Use for interpretive and supervisory expectations |
| Tier 1 | US | Broker-dealer conduct | FINRA | Rule Filings / Rulebook Updates | `finra.org` | Every 6 hours | P1 | mixed | `distribution`, `suitability`, `documentation`, `reporting` | Core for broker-dealer and distribution controls |
| Tier 1 | US | Broker-dealer conduct | FINRA | Notices / Guidance / Regulatory Notices | `finra.org` | Daily | P1 | list+detail | `distribution`, `investor-protection`, `enforcement` | Monitor notices that clarify operational expectations |
| Tier 1 | US | Derivatives | CFTC | Proposed Rules / Final Rules | `cftc.gov` | Every 6 hours | P1 | mixed | `offering`, `reporting`, `prudential`, `cross-border-booking` | Relevant for derivative-linked investment products |
| Tier 1 | US | Derivatives | CFTC | Press Releases / Advisories | `cftc.gov` | Daily | P2 | list+detail | `enforcement`, `reporting`, `prudential` | Policy and enforcement direction |
| Tier 1 | US | AML/CFT | FinCEN | Advisories / Newsroom / Rulemakings | `fincen.gov` | Every 6 hours | P1 | mixed | `aml-cft`, `reporting`, `documentation` | High-value source for AML priorities and typologies |
| Tier 1 | US | Sanctions | OFAC / Treasury | Recent Actions / Press Releases | `home.treasury.gov` | Every 2 hours | P1 | list+detail | `sanctions`, `distribution`, `cross-border-booking` | Critical for immediate counterparty and jurisdiction blocking |
| Tier 1 | US | Sanctions | OFAC / Treasury | FAQs / General Licenses | `home.treasury.gov` | Every 6 hours | P1 | qa-structured | `sanctions`, `documentation`, `reporting` | Needed to interpret scope and exceptions |
| Tier 1 | US | Sanctions | OFAC | Sanctions Lists / SDN-related data | `ofac.treasury.gov` | Every 2 hours | P1 | sanctions-data | `sanctions`, `aml-cft` | Direct screening and rule impact dependency |
| Tier 1 | US | Banking | Federal Reserve | Supervision and Regulation | `federalreserve.gov` | Daily | P1 | mixed | `prudential`, `cross-border-booking`, `reporting` | Includes supervisory and policy material affecting banks |
| Tier 1 | US | Banking | Federal Reserve | SR Letters / Supervisory Guidance | `federalreserve.gov` | Daily | P1 | list+detail | `prudential`, `documentation`, `reporting` | Important for implementation expectations |
| Tier 1 | EU | Securities / markets | ESMA | Publications / News / Statements | `esma.europa.eu` | Every 6 hours | P1 | mixed | `distribution`, `investor-protection`, `disclosure`, `offering` | EU-wide conduct and market requirements |
| Tier 1 | EU | Securities / markets | ESMA | Q&A / Guidelines / Technical Standards | `esma.europa.eu` | Daily | P1 | mixed | `documentation`, `suitability`, `reporting` | High-value interpretive content |
| Tier 1 | EU | Banking | EBA | Publications and Media / Press Releases | `eba.europa.eu` | Daily | P1 | list+detail | `prudential`, `reporting`, `aml-cft` | Monitor guidance and supervisory developments |
| Tier 1 | EU | Banking | EBA | Consultation Papers / Guidelines / RTS / ITS | `eba.europa.eu` | Daily | P1 | mixed | `prudential`, `reporting`, `documentation` | Watch draft and final technical standards |
| Tier 1 | EU | Banking supervision | ECB Banking Supervision | Supervisory Priorities / Guides / News | `bankingsupervision.europa.eu` | Daily | P2 | mixed | `prudential`, `cross-border-booking`, `documentation` | Priorities can reshape review thresholds |
| Tier 1 | EU | Law / sanctions | European Commission | Financial Sanctions / Restrictive Measures Guidance | `finance.ec.europa.eu` | Daily | P1 | mixed | `sanctions`, `reporting`, `documentation` | Needed for implementation guidance and FAQs |
| Tier 1 | EU | Law / legal text | EUR-Lex | Consolidated Texts / Official EU Legal Texts | `eur-lex.europa.eu` | Daily | P1 | legal-text | `offering`, `disclosure`, `reporting`, `sanctions` | Source of authoritative legal text and amendment history |
| Tier 1 | UK | Conduct / investment | FCA | Handbook Changes / Policy Statements / Consultation Papers | `fca.org.uk` | Every 6 hours | P1 | mixed | `distribution`, `investor-protection`, `suitability`, `disclosure` | Core UK source for final rules and consultations |
| Tier 1 | UK | Conduct / investment | FCA | What We Publish / News / Dear CEO / Finalized Guidance | `fca.org.uk` | Daily | P1 | mixed | `enforcement`, `documentation`, `product-governance` | Includes supervisory expectations beyond black-letter rules |
| Tier 1 | UK | Prudential / banking | PRA | Consultation Papers / Policy Statements / Supervisory Statements | `bankofengland.co.uk` | Daily | P1 | mixed | `prudential`, `reporting`, `cross-border-booking` | Prudential and supervisory implementation rules |
| Tier 1 | UK | Sanctions | OFSI | Financial Sanctions Notices / Guidance / FAQs | `gov.uk` | Every 4 hours | P1 | mixed | `sanctions`, `documentation`, `reporting` | Immediate sanctions impact and implementation detail |
| Tier 1 | Hong Kong | Securities / funds | SFC | Circulars | `sfc.hk` | Every 6 hours | P1 | list+detail | `distribution`, `investor-protection`, `documentation`, `licensing` | Circulars often drive practical compliance change |
| Tier 1 | Hong Kong | Securities / funds | SFC | Codes and Guidelines | `sfc.hk` | Daily | P1 | mixed | `offering`, `disclosure`, `product-governance`, `distribution` | Monitor formal handbook-style requirements |
| Tier 1 | Hong Kong | Securities / funds | SFC | Consultations / Conclusions | `sfc.hk` | Daily | P2 | mixed | `offering`, `investor-protection`, `documentation` | Important for regulatory horizon scanning |
| Tier 1 | Hong Kong | Banking / AML | HKMA | Circulars / Supervisory Policy Manual / Guidance | `hkma.gov.hk` | Daily | P1 | mixed | `prudential`, `aml-cft`, `cross-border-booking`, `reporting` | Banking institution obligations and supervisory controls |
| Tier 1 | Singapore | Integrated financial regulation | MAS | Regulations and Guidance | `mas.gov.sg` | Every 6 hours | P1 | mixed | `licensing`, `distribution`, `aml-cft`, `prudential`, `reporting` | Primary rule source for banking and capital markets |
| Tier 1 | Singapore | Integrated financial regulation | MAS | Notices and Guidelines | `mas.gov.sg` | Every 6 hours | P1 | mixed | `aml-cft`, `documentation`, `reporting`, `investor-protection` | Key for binding notices and supervisory guidance |
| Tier 1 | Singapore | Integrated financial regulation | MAS | Consultation Papers / Media Releases | `mas.gov.sg` | Daily | P2 | mixed | `product-governance`, `prudential`, `documentation` | Forward-looking and interpretive signal source |
| Tier 1 | Japan | Banking / securities | JFSA | Press Releases / News | `fsa.go.jp` | Daily | P1 | list+detail | `licensing`, `prudential`, `enforcement`, `documentation` | Use English site plus original-language source where needed |
| Tier 1 | Japan | Banking / securities | JFSA | Supervisory Guidelines / Public Notices | `fsa.go.jp` | Daily | P1 | mixed | `prudential`, `distribution`, `reporting`, `investor-protection` | Track formal implementation guidance |
| Tier 1 | Mainland China | Securities | CSRC | Announcements / Rules / Press Releases | `csrc.gov.cn` | Daily | P2 | mixed | `offering`, `disclosure`, `distribution`, `investor-protection` | Prefer Chinese original text as authority |
| Tier 1 | Mainland China | FX / capital controls | SAFE | Rules and Regulations / Interpretations / Notices | `safe.gov.cn` | Every 6 hours | P1 | mixed | `fx-control`, `capital-control`, `documentation`, `reporting` | Critical for cross-border remittance and registration controls |
| Tier 1 | Mainland China | Central bank / macro-financial | PBOC | Announcements / Policy Notices | `pbc.gov.cn` | Daily | P1 | mixed | `aml-cft`, `reporting`, `cross-border-booking`, `capital-control` | Monitor macro and cross-border policy direction |
| Tier 1 | Mainland China | Banking regulation | NFRA | Rules and Regulations / Notices / Circulars | `nfra.gov.cn` | Daily | P1 | mixed | `prudential`, `aml-cft`, `reporting`, `licensing` | English site may lag; Chinese text should be source of record |
| Tier 2 | Australia | Securities / conduct | ASIC | Regulatory Guides / Consultation Papers / Media Releases | `asic.gov.au` | Daily | P2 | mixed | `distribution`, `product-governance`, `licensing`, `enforcement` | Recommended when Australia is in market scope |
| Tier 2 | Australia | Prudential | APRA | Prudential Standards / Consultations / Letters | `apra.gov.au` | Daily | P2 | mixed | `prudential`, `reporting`, `cross-border-booking` | Relevant for bank operating model impacts |
| Tier 2 | Australia | AML/CFT | AUSTRAC | Guidance / Reporting Obligations / Updates | `austrac.gov.au` | Daily | P2 | mixed | `aml-cft`, `reporting`, `documentation` | AML and reporting obligations |
| Tier 2 | Switzerland | Banking / markets | FINMA | Circulars / Guidance / Enforcement / News | `finma.ch` | Daily | P2 | mixed | `prudential`, `aml-cft`, `distribution`, `enforcement` | Relevant for Swiss distribution or booking models |
| Tier 2 | UAE DIFC | Financial regulation | DFSA | Rulebook Changes / Consultation Papers / Notices | `dfsa.ae` | Daily | P2 | mixed | `licensing`, `distribution`, `aml-cft`, `prudential` | Relevant if DIFC entities are in scope |
| Tier 2 | UAE ADGM | Financial regulation | FSRA | Guidance / Consultations / Framework Updates | `fsrao.abudhabi` | Daily | P2 | mixed | `licensing`, `distribution`, `aml-cft`, `prudential` | Relevant if ADGM entities are in scope |

## Recommended Tagging Standard

### Mandatory Metadata Per Source
- `source_id`
- `jurisdiction`
- `regulator`
- `domain`
- `section_name`
- `section_url`
- `language`
- `priority`
- `fetch_frequency`
- `parse_type`
- `is_authoritative`
- `effective_date_supported`
- `attachment_expected`

### Mandatory Metadata Per Document
- `document_id`
- `source_id`
- `title`
- `publish_date`
- `effective_date`
- `document_type`
- `document_url`
- `content_hash`
- `supersedes_document_id`
- `impact_tags`
- `extracted_obligations`
- `confidence_score`

## Operational Notes
- P1 sources should be connected to alerting and impact analysis immediately after ingestion.
- For sanctions and high-risk jurisdiction sources, change detection should bypass slow batch jobs and trigger fast-path evaluation.
- Chinese and Japanese sources should store both original text and translated working text.
- PDF-heavy sources should use OCR only as fallback; native text extraction should be preferred first.
- Every source should support content hashing and document-version lineage.
