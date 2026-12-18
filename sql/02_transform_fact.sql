-- Build a candidate fact relation without changing the published table.
-- stg_id is the final deterministic tie-breaker when source and ingestion
-- timestamps are equal.

DROP TABLE IF EXISTS fact_support_case_build;

CREATE TEMPORARY TABLE fact_support_case_build (
    case_id            TEXT PRIMARY KEY,
    subject            TEXT,
    channel            TEXT,
    status             TEXT,
    priority           TEXT,
    source_agent_id    TEXT,
    agent_key          INTEGER NOT NULL,
    opened_at          TIMESTAMP,
    source_updated_at  TIMESTAMP NOT NULL
);

WITH ranked_cases AS (
    SELECT
        s.*,
        row_number() OVER (
            PARTITION BY s.case_id
            ORDER BY
                s.source_updated_at DESC,
                s.ingested_at DESC,
                s.stg_id DESC
        ) AS version_rank
    FROM stg_support_case AS s
), latest_cases AS (
    SELECT *
    FROM ranked_cases
    WHERE version_rank = 1
)
INSERT INTO fact_support_case_build (
    case_id,
    subject,
    channel,
    status,
    priority,
    source_agent_id,
    agent_key,
    opened_at,
    source_updated_at
)
SELECT
    s.case_id,
    s.subject,
    s.channel,
    s.status,
    s.priority,
    NULLIF(BTRIM(s.agent_id), '') AS source_agent_id,
    COALESCE(a.agent_key, 0) AS agent_key,
    s.opened_at,
    s.source_updated_at
FROM latest_cases AS s
LEFT JOIN dim_agent AS a
    ON a.agent_id = NULLIF(BTRIM(s.agent_id), '');
