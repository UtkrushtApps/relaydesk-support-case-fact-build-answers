"""Transactional orchestration for the RelayDesk support-case fact pipeline."""
import logging
import sys

from src.db import connection_scope
from src.load import publish_fact
from src.quality import run_quality_checks
from src.staging import prepare_staging
from src.transform import build_fact


LOGGER = logging.getLogger(__name__)


def _start_run(conn):
    """Create and commit a run record so failures can subsequently update it."""
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO pipeline_run (status, detail) VALUES ('started', %s) "
            "RETURNING run_id",
            ("Support-case SLA fact pipeline started",),
        )
        run_id = cur.fetchone()[0]
    conn.commit()
    return run_id


def _finish_run(conn, run_id, status, detail):
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE pipeline_run
            SET status = %s,
                detail = %s,
                run_ended = now()
            WHERE run_id = %s
            """,
            (status, detail, run_id),
        )


def run_pipeline():
    """Run all stages and atomically publish a quality-checked fact table.

    Transformation, validation, publication, and the success status update
    share one transaction. Any exception rolls the transaction back, which
    preserves the previous committed reporting output. The already-committed
    run record is then marked failed in a separate transaction.
    """
    with connection_scope() as conn:
        conn.autocommit = False
        run_id = _start_run(conn)
        LOGGER.info("Started support-case pipeline run %s", run_id)

        try:
            staging_result = prepare_staging(conn)
            transform_result = build_fact(conn)

            candidate_quality = run_quality_checks(
                conn, "fact_support_case_build"
            )
            load_result = publish_fact(conn)

            # Validate the actual reporting relation too. If publication was
            # changed by a trigger or another database-side behavior, this
            # check still rolls the entire replacement back.
            published_quality = run_quality_checks(conn, "fact_support_case")

            summary = {
                "run_id": run_id,
                **staging_result,
                **transform_result,
                **load_result,
                "quality": candidate_quality,
                "published_quality": published_quality,
            }
            _finish_run(conn, run_id, "succeeded", str(summary))
            conn.commit()
            LOGGER.info("Completed support-case pipeline run %s", run_id)
            return summary
        except Exception as exc:
            conn.rollback()
            LOGGER.exception("Support-case pipeline run %s failed", run_id)
            try:
                _finish_run(conn, run_id, "failed", str(exc))
                conn.commit()
            except Exception:
                conn.rollback()
                LOGGER.exception("Could not record failure for run %s", run_id)
            raise


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        summary = run_pipeline()
        print(f"Pipeline run complete: {summary}")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"Pipeline run failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
