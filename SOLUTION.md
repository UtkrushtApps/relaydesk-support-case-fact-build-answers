# Solution Steps

1. Define `fact_support_case` with `case_id` as its primary key and a foreign key from `agent_key` to `dim_agent`, ensuring duplicate cases and dangling agent references cannot be published.

2. Prepare staging by acquiring transaction-scoped SHARE locks, counting staged and distinct cases, and confirming that the required unknown-agent row with `agent_key = 0` exists.

3. Build a temporary candidate table instead of modifying the reporting table directly. Rank staging rows by `source_updated_at`, then `ingested_at`, then `stg_id` to deterministically select the latest row for each `case_id`.

4. Resolve agents using a left join to `dim_agent`. Normalize blank IDs with `NULLIF(BTRIM(agent_id), '')` and use `COALESCE(agent_key, 0)` for blank, null, or unmatched agents.

5. Run candidate quality checks for row-count equality, duplicate case IDs, null agent keys, dangling references, and null case IDs. Raise `DataQualityError` if any check fails.

6. Publish by deleting and reinserting the reporting table contents inside the same database transaction. PostgreSQL MVCC keeps the operation atomic for reporting readers and makes repeated runs idempotent.

7. Validate the actual published table again before committing. If either candidate or post-publication checks fail, roll back the transaction so the previous good output remains unchanged.

8. Create and commit a `pipeline_run` record before processing, then mark it succeeded in the publication transaction or failed after rollback. Add structured logging and re-raise failures so the command exits nonzero.

9. Run `python -m src.pipeline`, inspect `sql/verify.sql`, and run `pytest` to confirm deduplication, unknown-agent handling, valid foreign keys, complete case coverage, and idempotent reruns.

