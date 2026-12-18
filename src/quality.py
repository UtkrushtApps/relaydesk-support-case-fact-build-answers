"""Data-quality validation for candidate and published fact data."""
from pathlib import Path

from src.db import read_sql_file


SQL_DIR = Path(__file__).resolve().parents[1] / "sql"
_ALLOWED_RELATIONS = {"fact_support_case_build", "fact_support_case"}


class DataQualityError(Exception):
    """Raised when a data-quality check fails."""


def _relation_exists(conn, relation_name):
    """Return whether a normal or session-local relation exists."""
    lookup_name = (
        f"pg_temp.{relation_name}"
        if relation_name == "fact_support_case_build"
        else relation_name
    )
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s) IS NOT NULL", (lookup_name,))
        return cur.fetchone()[0]


def run_quality_checks(conn, relation_name=None):
    """Validate a candidate or published support-case fact relation.

    Checks enforce one output row per distinct staged case, uniqueness of
    case IDs, non-null agent keys, and valid references to ``dim_agent``.
    ``relation_name`` is restricted to known internal table names so the SQL
    substitution cannot introduce arbitrary identifiers.
    """
    if relation_name is None:
        if _relation_exists(conn, "fact_support_case_build"):
            relation_name = "fact_support_case_build"
        elif _relation_exists(conn, "fact_support_case"):
            relation_name = "fact_support_case"
        else:
            raise DataQualityError("No support-case fact output exists to validate")

    if relation_name not in _ALLOWED_RELATIONS:
        raise ValueError(f"Unsupported quality-check relation: {relation_name}")
    if not _relation_exists(conn, relation_name):
        raise DataQualityError(f"Required relation {relation_name} does not exist")

    check_sql = read_sql_file(SQL_DIR / "03_quality_checks.sql")
    check_sql = check_sql.replace("fact_support_case_build", relation_name)

    with conn.cursor() as cur:
        cur.execute(check_sql)
        result = cur.fetchone()

    columns = (
        "expected_rows",
        "actual_rows",
        "duplicate_case_groups",
        "null_agent_keys",
        "dangling_agent_keys",
        "null_case_ids",
    )
    checks = dict(zip(columns, result))

    failures = []
    if checks["actual_rows"] != checks["expected_rows"]:
        failures.append(
            "row count mismatch "
            f"(expected {checks['expected_rows']}, got {checks['actual_rows']})"
        )
    if checks["duplicate_case_groups"]:
        failures.append(
            f"{checks['duplicate_case_groups']} duplicate case_id group(s)"
        )
    if checks["null_agent_keys"]:
        failures.append(f"{checks['null_agent_keys']} null agent key(s)")
    if checks["dangling_agent_keys"]:
        failures.append(f"{checks['dangling_agent_keys']} dangling agent key(s)")
    if checks["null_case_ids"]:
        failures.append(f"{checks['null_case_ids']} null case_id(s)")

    if failures:
        raise DataQualityError(
            f"Quality checks failed for {relation_name}: " + "; ".join(failures)
        )

    return checks
