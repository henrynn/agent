CREATE TABLE IF NOT EXISTS case_intake (
    case_id TEXT PRIMARY KEY,
    advisor_submission TEXT NOT NULL,
    required_evidence_json TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (case_id) REFERENCES case_record(case_id)
);

CREATE TABLE IF NOT EXISTS case_evidence (
    evidence_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    evidence_type TEXT NOT NULL,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    storage_uri TEXT,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (case_id) REFERENCES case_record(case_id)
);

CREATE TABLE IF NOT EXISTS policy_overlay (
    overlay_id TEXT PRIMARY KEY,
    jurisdiction TEXT NOT NULL,
    title TEXT NOT NULL,
    overlay_type TEXT NOT NULL,
    precedence_rank INTEGER NOT NULL,
    payload_json TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE retrieval_trace ADD COLUMN case_id TEXT;
ALTER TABLE retrieval_trace ADD COLUMN assessment_id TEXT;

CREATE INDEX IF NOT EXISTS idx_retrieval_trace_case ON retrieval_trace(case_id, created_at DESC);

CREATE TABLE IF NOT EXISTS assessment_interrupt (
    interrupt_id TEXT PRIMARY KEY,
    workflow_run_id TEXT NOT NULL,
    case_id TEXT NOT NULL,
    queue TEXT NOT NULL,
    status TEXT NOT NULL,
    resume_token TEXT NOT NULL,
    resolved_at TEXT,
    payload_json TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (workflow_run_id) REFERENCES workflow_run(workflow_run_id),
    FOREIGN KEY (case_id) REFERENCES case_record(case_id)
);

CREATE INDEX IF NOT EXISTS idx_assessment_interrupt_case ON assessment_interrupt(case_id, updated_at DESC);
