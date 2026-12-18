"""Atomic publication of validated support-case fact data."""


def publish_fact(conn):
    """Replace the reporting contents with the validated candidate contents.

    This function must run in the same transaction as transformation and
    quality validation. PostgreSQL MVCC ensures readers see either the old
    committed contents or the complete new contents, never a partial load.
    """
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM fact_support_case_build")
        candidate_rows = cur.fetchone()[0]

        cur.execute("DELETE FROM fact_support_case")
        cur.execute(
            """
            INSERT INTO fact_support_case (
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
                case_id,
                subject,
                channel,
                status,
                priority,
                source_agent_id,
                agent_key,
                opened_at,
                source_updated_at
            FROM fact_support_case_build
            ORDER BY case_id
            """
        )
        inserted_rows = cur.rowcount

    if inserted_rows != candidate_rows:
        raise RuntimeError(
            "Publication inserted an unexpected number of rows: "
            f"expected {candidate_rows}, inserted {inserted_rows}"
        )

    return {"published_rows": inserted_rows}
