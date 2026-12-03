CREATE TABLE IF NOT EXISTS reg_source (
    source_id TEXT PRIMARY KEY,
    tier TEXT NOT NULL,
    jurisdiction TEXT NOT NULL,
    domain TEXT NOT NULL,
    regulator TEXT NOT NULL,
    section_name TEXT NOT NULL,
    official_domain TEXT NOT NULL,
    section_locator TEXT NOT NULL,
    fetch_frequency TEXT NOT NULL,
    fetch_interval_hours INTEGER NOT NULL,
    priority TEXT NOT NULL,
    parse_type TEXT NOT NULL,
    language TEXT NOT NULL,
    is_authoritative INTEGER NOT NULL,
    effective_date_supported INTEGER NOT NULL,
    attachment_expected INTEGER NOT NULL,
    impact_tags TEXT NOT NULL,
    notes TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    seeded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS document_record (
    document_id TEXT PRIMARY KEY,
    source_id TEXT,
    source_uri TEXT NOT NULL,
    title TEXT NOT NULL,
    jurisdiction TEXT NOT NULL,
    language TEXT NOT NULL,
    storage_uri TEXT,
    normalized_storage_uri TEXT,
    fingerprint TEXT,
    status TEXT NOT NULL DEFAULT 'seeded',
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (source_id) REFERENCES reg_source(source_id)
);

CREATE TABLE IF NOT EXISTS candidate_rule (
    candidate_rule_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    jurisdiction TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL,
    confidence REAL NOT NULL,
    effective_date TEXT NOT NULL,
    review_queue TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS rule_version (
    rule_version_id TEXT PRIMARY KEY,
    candidate_rule_id TEXT,
    rule_code TEXT NOT NULL,
    version_label TEXT NOT NULL,
    status TEXT NOT NULL,
    effective_from TEXT,
    effective_to TEXT,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (candidate_rule_id) REFERENCES candidate_rule(candidate_rule_id)
);

CREATE TABLE IF NOT EXISTS case_record (
    case_id TEXT PRIMARY KEY,
    client TEXT NOT NULL,
    product TEXT NOT NULL,
    status TEXT NOT NULL,
    owner TEXT NOT NULL,
    risk_score INTEGER NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS assessment (
    assessment_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    workflow_run_id TEXT,
    recommendation TEXT NOT NULL,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (case_id) REFERENCES case_record(case_id)
);

CREATE TABLE IF NOT EXISTS workflow_run (
    workflow_run_id TEXT PRIMARY KEY,
    workflow_name TEXT NOT NULL,
    business_key TEXT NOT NULL,
    status TEXT NOT NULL,
    current_stage TEXT NOT NULL,
    percent_complete INTEGER NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS regulatory_update (
    update_id TEXT PRIMARY KEY,
    workflow_run_id TEXT NOT NULL,
    regulator TEXT NOT NULL,
    jurisdiction TEXT NOT NULL,
    title TEXT NOT NULL,
    severity TEXT NOT NULL,
    confidence REAL NOT NULL,
    effective_date TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (workflow_run_id) REFERENCES workflow_run(workflow_run_id)
);

CREATE TABLE IF NOT EXISTS candidate_rule_review (
    candidate_rule_id TEXT PRIMARY KEY,
    payload_json TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (candidate_rule_id) REFERENCES candidate_rule(candidate_rule_id)
);

CREATE TABLE IF NOT EXISTS case_workspace (
    case_id TEXT PRIMARY KEY,
    workflow_run_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (case_id) REFERENCES case_record(case_id),
    FOREIGN KEY (workflow_run_id) REFERENCES workflow_run(workflow_run_id)
);

CREATE TABLE IF NOT EXISTS impact_snapshot (
    snapshot_id TEXT PRIMARY KEY,
    payload_json TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_event (
    audit_event_id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    actor TEXT NOT NULL,
    summary TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    evidence_refs_json TEXT NOT NULL,
    payload_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_event(entity_type, entity_id, timestamp DESC);
