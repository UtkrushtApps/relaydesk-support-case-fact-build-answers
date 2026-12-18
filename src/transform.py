"""Build the candidate support-case fact data from staging."""
from pathlib import Path

from src.db import read_sql_file


SQL_DIR = Path(__file__).resolve().parents[1] / "sql"


def build_fact(conn):
    """Create the target model and build a transaction-local candidate table.

    The reporting table is not modified here. This allows quality checks to
    reject the candidate while leaving the previous published table intact.
    """
    target_sql = read_sql_file(SQL_DIR / "01_target_model.sql")
    transform_sql = read_sql_file(SQL_DIR / "02_transform_fact.sql")

    with conn.cursor() as cur:
        cur.execute(target_sql)
        cur.execute(transform_sql)
        cur.execute("SELECT count(*) FROM fact_support_case_build")
        candidate_rows = cur.fetchone()[0]

    return {"candidate_rows": candidate_rows}
