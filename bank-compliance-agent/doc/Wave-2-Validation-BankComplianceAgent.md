# Wave 2 Validation Baseline

## Scope
This validation note records the repository-level acceptance evidence for the Wave 2 regulatory update workflow implementation.

Covered scope:
- source fetch scheduling, retry metadata, and fingerprint persistence
- raw document storage plus normalized segmentation and lineage
- translation artifact tracking for non-English sources
- Foundry IQ sync metadata and grounded retrieval traces
- candidate-rule generation, AG-UI approval interrupt, and reviewer decision resume

## Representative Sources
- `sfc-circulars`
  - English-language Hong Kong structured-note disclosure update
  - Exercises conflict flagging and approval interrupt flow
- `csrc-rules`
  - Chinese-language Mainland China disclosure filing update
  - Exercises translation lineage and retrieval-backed rule mapping

## Gold Set
The legal-extraction and candidate-rule gold set is stored in [`wave2-gold-set.json`](C:\work\microsoft\tmp\ai\agents\AMA\BankCompliance\doc\wave2-gold-set.json).

The set currently covers five representative expectations:
- acknowledgement-clause extraction
- evidence-retention extraction
- outbound disclosure-package extraction
- translation-lineage preservation
- transition-window conflict escalation

## Verification
Repository verification commands:

```bash
python -m unittest backend.tests.test_wave2_runtime
cd frontend && npm run build
```

Expected outcomes:
- `sfc-circulars` completes fetch -> normalize -> Foundry IQ sync -> retrieval -> candidate rule
- `csrc-rules` produces a translation artifact and keeps source-language lineage
- reviewer decision on `cr_sfc_circulars_001` resolves the AG-UI interrupt and completes the live session

## Reviewer Readiness
The reviewer payload now includes:
- source citations with stable citation ids
- retrieval traces with knowledge-base ids and query text
- conflict flags
- translation artifact metadata where applicable
- decision history and interrupt state

This is the repository-level readiness package for compliance review of the candidate-rule payload shape.
