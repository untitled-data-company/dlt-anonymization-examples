"""Guardrails to run in CI after a pipeline run on test data.

Copy this file into your project and call the two checks from your own tests:

    import dlt
    from guardrails import assert_never_stored, assert_only_approved

    APPROVED = {"users_anonymized": {"id", "age_band"}}  # table -> allowed columns
    NEVER_STORED = [b"canary@example.com"]  # values from your canary record

    def test_anonymization_guardrails():
        pipeline = dlt.attach("my_pipeline")  # credentials come from your dlt config
        assert_only_approved(pipeline, APPROVED)
        assert_never_stored(pipeline, NEVER_STORED)

`assert_only_approved` fails when the destination holds a table or column that isn't approved,
including child tables that dlt creates for nested lists. `assert_never_stored` fails when a raw
value is found in the pipeline's working directory. Neither prints the values themselves, so they
don't end up in CI logs.

Tested on DuckDB. Other destinations may need upper-case names in the information_schema query.
"""

from __future__ import annotations

import gzip
from pathlib import Path

import dlt

_COLUMNS_SQL = (
    "select table_name, column_name from information_schema.columns "
    "where table_schema = %s and table_name not like '\\_dlt%%' escape '\\'"
)


def destination_columns(pipeline: dlt.Pipeline) -> dict[str, set[str]]:
    """Return {table: columns} for every data table in the destination, without dlt's own columns."""
    with pipeline.sql_client() as client:
        rows = client.execute_sql(_COLUMNS_SQL, pipeline.dataset_name)
    columns: dict[str, set[str]] = {}
    for table, column in rows:
        if not column.startswith("_dlt"):
            columns.setdefault(table, set()).add(column)
    return columns


def assert_only_approved(pipeline: dlt.Pipeline, approved: dict[str, set[str]]) -> None:
    columns = destination_columns(pipeline)
    assert columns, "no tables found: is the test connected to the pipeline's destination?"
    unapproved_tables = set(columns) - set(approved)
    assert not unapproved_tables, f"unapproved tables: {sorted(unapproved_tables)}"
    for table, cols in columns.items():
        extra = cols - approved[table]
        assert not extra, f"{table}: unapproved columns {sorted(extra)}"


def assert_never_stored(pipeline: dlt.Pipeline, values: list[bytes]) -> None:
    for path in (Path(pipeline.working_dir) / "load").rglob("*"):
        if not path.is_file():
            continue
        data = path.read_bytes()
        if data[:2] == b"\x1f\x8b":
            data = gzip.decompress(data)
        found = any(value in data for value in values)
        assert not found, f"raw value found in {path}"  # never print the value itself
