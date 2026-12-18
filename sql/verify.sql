-- Useful post-run inspection queries.

-- Staged rows versus unique cases and published rows.
SELECT
    (SELECT count(*) FROM stg_support_case) AS staged_rows,
    (SELECT count(DISTINCT case_id) FROM stg_support_case) AS staged_cases,
    (SELECT count(*) FROM fact_support_case) AS published_cases;

-- Published case details, including resolved agent attributes.
SELECT
    f.case_id,
    f.status,
    f.priority,
    f.source_agent_id,
    f.agent_key,
    a.agent_name,
    a.team,
    f.source_updated_at
FROM fact_support_case AS f
JOIN dim_agent AS a
    ON a.agent_key = f.agent_key
ORDER BY f.case_id;

-- These queries should return no rows.
SELECT case_id, count(*)
FROM fact_support_case
GROUP BY case_id
HAVING count(*) > 1;

SELECT f.*
FROM fact_support_case AS f
LEFT JOIN dim_agent AS a
    ON a.agent_key = f.agent_key
WHERE a.agent_key IS NULL;

-- Most recent pipeline executions.
SELECT run_id, run_started, run_ended, status, detail
FROM pipeline_run
ORDER BY run_id DESC
LIMIT 10;
