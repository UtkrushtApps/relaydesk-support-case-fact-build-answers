"""Staging preparation and validation for support-case data."""


def prepare_staging(conn):
    """Validate and lock the source tables for a consistent pipeline run.

    The source export already exists in ``stg_support_case``. Holding SHARE
    locks until the transaction completes prevents the source and agent
    dimension from changing between transformation and quality validation.
    """
    with conn.cursor() as cur:
        cur.execute("LOCK TABLE stg_support_case IN SHARE MODE")
        cur.execute("LOCK TABLE dim_agent IN SHARE MODE")

        cur.execute(
            """
            SELECT count(*) AS staged_rows,
                   count(DISTINCT case_id) AS distinct_cases
            FROM stg_support_case
            """
        )
        staged_rows, distinct_cases = cur.fetchone()

        cur.execute(
            """
            SELECT EXISTS (
                SELECT 1
                FROM dim_agent
                WHERE agent_key = 0
            )
            """
        )
        unknown_agent_exists = cur.fetchone()[0]

    if not unknown_agent_exists:
        raise RuntimeError(
            "dim_agent must contain the pre-seeded unknown agent with agent_key = 0"
        )

    return {
        "staged_rows": staged_rows,
        "distinct_cases": distinct_cases,
    }
