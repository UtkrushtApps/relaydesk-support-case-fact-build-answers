-- Reusable quality metrics for the candidate fact output.
-- The Python quality stage may substitute fact_support_case for the candidate
-- relation to validate the final published table in the same transaction.

SELECT
    (SELECT count(DISTINCT case_id) FROM stg_support_case) AS expected_rows,
    (SELECT count(*) FROM fact_support_case_build) AS actual_rows,
    (
        SELECT count(*)
        FROM (
            SELECT case_id
            FROM fact_support_case_build
            GROUP BY case_id
            HAVING count(*) > 1
        ) AS duplicate_cases
    ) AS duplicate_case_groups,
    (
        SELECT count(*)
        FROM fact_support_case_build
        WHERE agent_key IS NULL
    ) AS null_agent_keys,
    (
        SELECT count(*)
        FROM fact_support_case_build AS f
        LEFT JOIN dim_agent AS a
            ON a.agent_key = f.agent_key
        WHERE a.agent_key IS NULL
    ) AS dangling_agent_keys,
    (
        SELECT count(*)
        FROM fact_support_case_build
        WHERE case_id IS NULL
    ) AS null_case_ids;
