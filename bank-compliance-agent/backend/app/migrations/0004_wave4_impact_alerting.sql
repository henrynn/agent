CREATE TABLE IF NOT EXISTS impact_result (
    impact_result_id TEXT PRIMARY KEY,
    rule_version_id TEXT NOT NULL,
    workflow_run_id TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (workflow_run_id) REFERENCES workflow_run(workflow_run_id),
    FOREIGN KEY (rule_version_id) REFERENCES rule_version(rule_version_id)
);

CREATE TABLE IF NOT EXISTS impact_alert (
    alert_id TEXT PRIMARY KEY,
    impact_result_id TEXT NOT NULL,
    rule_version_id TEXT NOT NULL,
    workflow_run_id TEXT NOT NULL,
    title TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL,
    owner TEXT NOT NULL,
    jurisdiction TEXT NOT NULL,
    domain TEXT NOT NULL,
    due_date TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (impact_result_id) REFERENCES impact_result(impact_result_id),
    FOREIGN KEY (workflow_run_id) REFERENCES workflow_run(workflow_run_id),
    FOREIGN KEY (rule_version_id) REFERENCES rule_version(rule_version_id)
);

CREATE TABLE IF NOT EXISTS impact_entity_link (
    link_id TEXT PRIMARY KEY,
    impact_result_id TEXT NOT NULL,
    alert_id TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    severity TEXT NOT NULL,
    owner TEXT NOT NULL,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (impact_result_id) REFERENCES impact_result(impact_result_id),
    FOREIGN KEY (alert_id) REFERENCES impact_alert(alert_id)
);

CREATE TABLE IF NOT EXISTS remediation_task (
    task_id TEXT PRIMARY KEY,
    alert_id TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    owner TEXT NOT NULL,
    due_date TEXT NOT NULL,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (alert_id) REFERENCES impact_alert(alert_id)
);

CREATE TABLE IF NOT EXISTS notification_delivery (
    notification_id TEXT PRIMARY KEY,
    alert_id TEXT NOT NULL,
    channel TEXT NOT NULL,
    recipient TEXT NOT NULL,
    status TEXT NOT NULL,
    sent_at TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (alert_id) REFERENCES impact_alert(alert_id)
);

ALTER TABLE retrieval_trace ADD COLUMN rule_version_id TEXT;
ALTER TABLE retrieval_trace ADD COLUMN impact_result_id TEXT;
ALTER TABLE retrieval_trace ADD COLUMN alert_id TEXT;

CREATE INDEX IF NOT EXISTS idx_impact_result_rule_version ON impact_result(rule_version_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_impact_alert_status ON impact_alert(status, severity, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_impact_entity_link_entity ON impact_entity_link(entity_type, entity_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_remediation_task_alert ON remediation_task(alert_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_notification_delivery_alert ON notification_delivery(alert_id, sent_at DESC);
