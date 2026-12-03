CREATE TABLE IF NOT EXISTS scheduled_job (
    job_id TEXT PRIMARY KEY,
    job_type TEXT NOT NULL UNIQUE,
    enabled INTEGER NOT NULL DEFAULT 1,
    schedule_policy TEXT NOT NULL,
    default_interval_minutes INTEGER NOT NULL,
    owner TEXT NOT NULL,
    last_dispatched_at TEXT,
    next_dispatch_at TEXT,
    last_success_at TEXT,
    last_status TEXT,
    payload_json TEXT NOT NULL DEFAULT '{}',
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS scheduled_job_run (
    job_run_id TEXT PRIMARY KEY,
    job_type TEXT NOT NULL,
    business_key TEXT NOT NULL,
    status TEXT NOT NULL,
    attempt INTEGER NOT NULL DEFAULT 1,
    trigger_mode TEXT NOT NULL,
    started_at TEXT NOT NULL,
    ended_at TEXT,
    idempotency_key TEXT NOT NULL,
    error_message TEXT,
    payload_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_scheduled_job_type ON scheduled_job(job_type);
CREATE INDEX IF NOT EXISTS idx_scheduled_job_run_type_started ON scheduled_job_run(job_type, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_scheduled_job_run_business_key ON scheduled_job_run(business_key, started_at DESC);