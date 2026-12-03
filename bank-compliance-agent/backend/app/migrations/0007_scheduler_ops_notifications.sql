CREATE TABLE IF NOT EXISTS ops_alarm (
    alarm_id TEXT PRIMARY KEY,
    scope TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL,
    summary TEXT NOT NULL,
    owner TEXT NOT NULL,
    due_by TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE notification_delivery ADD COLUMN attempt_count INTEGER NOT NULL DEFAULT 1;
ALTER TABLE notification_delivery ADD COLUMN last_attempt_at TEXT;
ALTER TABLE notification_delivery ADD COLUMN next_attempt_at TEXT;
ALTER TABLE notification_delivery ADD COLUMN purpose TEXT NOT NULL DEFAULT 'initial';
ALTER TABLE notification_delivery ADD COLUMN reminder_round INTEGER NOT NULL DEFAULT 0;
ALTER TABLE notification_delivery ADD COLUMN error_message TEXT;

ALTER TABLE remediation_task ADD COLUMN escalation_status TEXT NOT NULL DEFAULT 'normal';
ALTER TABLE remediation_task ADD COLUMN last_notified_at TEXT;
ALTER TABLE remediation_task ADD COLUMN escalated_at TEXT;

CREATE INDEX IF NOT EXISTS idx_ops_alarm_status ON ops_alarm(status, severity, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_notification_retry_due ON notification_delivery(status, next_attempt_at, sent_at DESC);
CREATE INDEX IF NOT EXISTS idx_remediation_due_status ON remediation_task(status, due_date, updated_at DESC);