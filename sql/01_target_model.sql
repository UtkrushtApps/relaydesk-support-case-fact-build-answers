-- Reporting model for one current row per RelayDesk support case.
-- This statement is idempotent and does not modify existing published rows.

CREATE TABLE IF NOT EXISTS fact_support_case (
    case_id            TEXT PRIMARY KEY,
    subject            TEXT,
    channel            TEXT,
    status             TEXT,
    priority           TEXT,
    source_agent_id    TEXT,
    agent_key          INTEGER NOT NULL,
    opened_at          TIMESTAMP,
    source_updated_at  TIMESTAMP NOT NULL,
    CONSTRAINT fact_support_case_agent_fk
        FOREIGN KEY (agent_key) REFERENCES dim_agent (agent_key)
);

CREATE INDEX IF NOT EXISTS idx_fact_support_case_agent_key
    ON fact_support_case (agent_key);

CREATE INDEX IF NOT EXISTS idx_fact_support_case_status_priority
    ON fact_support_case (status, priority);
