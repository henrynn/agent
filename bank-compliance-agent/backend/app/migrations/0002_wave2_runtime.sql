CREATE TABLE IF NOT EXISTS ingestion_run (
    ingestion_run_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    workflow_run_id TEXT NOT NULL,
    status TEXT NOT NULL,
    retry_count INTEGER NOT NULL DEFAULT 0,
    fingerprint TEXT NOT NULL,
    document_id TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    payload_json TEXT NOT NULL,
    FOREIGN KEY (source_id) REFERENCES reg_source(source_id),
    FOREIGN KEY (workflow_run_id) REFERENCES workflow_run(workflow_run_id)
);

CREATE TABLE IF NOT EXISTS document_lineage (
    lineage_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    parent_document_id TEXT,
    relation_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES document_record(document_id),
    FOREIGN KEY (parent_document_id) REFERENCES document_record(document_id)
);

CREATE TABLE IF NOT EXISTS document_segment (
    segment_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    heading TEXT NOT NULL,
    source_offset TEXT NOT NULL,
    citation_id TEXT NOT NULL,
    text_content TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES document_record(document_id)
);

CREATE TABLE IF NOT EXISTS translation_artifact (
    artifact_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    source_language TEXT NOT NULL,
    target_language TEXT NOT NULL,
    engine_version TEXT NOT NULL,
    confidence REAL NOT NULL,
    storage_uri TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES document_record(document_id)
);

CREATE TABLE IF NOT EXISTS foundry_iq_knowledge_base (
    knowledge_base_id TEXT PRIMARY KEY,
    region TEXT NOT NULL,
    scope TEXT NOT NULL,
    connected_sources_json TEXT NOT NULL,
    retrieval_mode TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS foundry_iq_sync_run (
    sync_run_id TEXT PRIMARY KEY,
    knowledge_base_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    workflow_run_id TEXT NOT NULL,
    status TEXT NOT NULL,
    indexed_document_count INTEGER NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    payload_json TEXT NOT NULL,
    FOREIGN KEY (knowledge_base_id) REFERENCES foundry_iq_knowledge_base(knowledge_base_id),
    FOREIGN KEY (document_id) REFERENCES document_record(document_id),
    FOREIGN KEY (workflow_run_id) REFERENCES workflow_run(workflow_run_id)
);

CREATE TABLE IF NOT EXISTS retrieval_trace (
    trace_id TEXT PRIMARY KEY,
    workflow_run_id TEXT NOT NULL,
    candidate_rule_id TEXT,
    query TEXT NOT NULL,
    knowledge_base_id TEXT NOT NULL,
    permissions_mode TEXT NOT NULL,
    mode TEXT NOT NULL,
    citations_json TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (workflow_run_id) REFERENCES workflow_run(workflow_run_id),
    FOREIGN KEY (candidate_rule_id) REFERENCES candidate_rule(candidate_rule_id),
    FOREIGN KEY (knowledge_base_id) REFERENCES foundry_iq_knowledge_base(knowledge_base_id)
);

CREATE TABLE IF NOT EXISTS ui_thread_session (
    session_id TEXT PRIMARY KEY,
    workflow_run_id TEXT NOT NULL,
    channel TEXT NOT NULL,
    transport TEXT NOT NULL,
    fallback_mode TEXT NOT NULL,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (workflow_run_id) REFERENCES workflow_run(workflow_run_id)
);

CREATE TABLE IF NOT EXISTS workflow_interrupt (
    interrupt_id TEXT PRIMARY KEY,
    workflow_run_id TEXT NOT NULL,
    candidate_rule_id TEXT NOT NULL,
    queue TEXT NOT NULL,
    status TEXT NOT NULL,
    resume_token TEXT NOT NULL,
    resolved_at TEXT,
    payload_json TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (workflow_run_id) REFERENCES workflow_run(workflow_run_id),
    FOREIGN KEY (candidate_rule_id) REFERENCES candidate_rule(candidate_rule_id)
);

CREATE TABLE IF NOT EXISTS extracted_obligation (
    obligation_id TEXT PRIMARY KEY,
    workflow_run_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    citation_id TEXT NOT NULL,
    jurisdiction TEXT NOT NULL,
    obligation_text TEXT NOT NULL,
    confidence REAL NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (workflow_run_id) REFERENCES workflow_run(workflow_run_id),
    FOREIGN KEY (document_id) REFERENCES document_record(document_id)
);

CREATE TABLE IF NOT EXISTS workflow_event (
    workflow_event_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    workflow_run_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    status TEXT NOT NULL,
    title TEXT NOT NULL,
    detail TEXT NOT NULL,
    event_ref TEXT,
    timestamp TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES ui_thread_session(session_id),
    FOREIGN KEY (workflow_run_id) REFERENCES workflow_run(workflow_run_id)
);

CREATE INDEX IF NOT EXISTS idx_ingestion_source_status ON ingestion_run(source_id, status, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_session_workflow ON ui_thread_session(workflow_run_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_trace_workflow ON retrieval_trace(workflow_run_id, created_at DESC);
