"""Offline tests for the CI guardrails: a clean pipeline passes, leaky ones fail."""

import dlt
import pytest

from dlt_anonymization.guardrails import assert_never_stored, assert_only_approved

CANARY = b"canary@example.com"
APPROVED = {"users_anonymized": {"id", "age_band"}}
TEST_DATA = [
    {"id": 1, "email": CANARY.decode(), "age": 31, "phones": [{"number": "+49 30 1234"}]},
    {"id": 2, "email": "someone@example.org", "age": 47, "phones": [{"number": "+33 6 5555"}]},
]


@dlt.transformer(table_name="users_anonymized")
def anonymize_page(page):
    for user in page:
        yield {"id": user["id"], "age_band": f"{user['age'] // 10 * 10}s"}


def run_pipeline(tmp_path, monkeypatch, *, parent_selected: bool, keep_completed_jobs: bool):
    monkeypatch.setenv("LOAD__DELETE_COMPLETED_JOBS", "false" if keep_completed_jobs else "true")

    @dlt.resource(name="users")
    def users():
        yield TEST_DATA

    @dlt.source(name="test_source")
    def source():
        return [users(), users() | anonymize_page]

    src = source()
    src.resources["users"].selected = parent_selected
    pipeline = dlt.pipeline(
        "guardrails_test",
        destination=dlt.destinations.duckdb(str(tmp_path / "test.duckdb")),
        pipelines_dir=str(tmp_path / "pipelines"),
        dataset_name="test_data",
    )
    pipeline.run(src)
    return pipeline


def test_clean_pipeline_passes(tmp_path, monkeypatch):
    pipeline = run_pipeline(tmp_path, monkeypatch, parent_selected=False, keep_completed_jobs=False)
    assert_only_approved(pipeline, APPROVED)
    assert_never_stored(pipeline, [CANARY])


def test_raw_parent_and_child_tables_fail(tmp_path, monkeypatch):
    pipeline = run_pipeline(tmp_path, monkeypatch, parent_selected=True, keep_completed_jobs=False)
    with pytest.raises(AssertionError, match=r"unapproved tables: \['users', 'users__phones'\]"):
        assert_only_approved(pipeline, APPROVED)


def test_unapproved_column_fails(tmp_path, monkeypatch):
    pipeline = run_pipeline(tmp_path, monkeypatch, parent_selected=False, keep_completed_jobs=False)
    with pytest.raises(AssertionError, match="users_anonymized: unapproved columns"):
        assert_only_approved(pipeline, {"users_anonymized": {"id"}})


def test_canary_left_on_disk_fails_without_printing_it(tmp_path, monkeypatch):
    pipeline = run_pipeline(tmp_path, monkeypatch, parent_selected=True, keep_completed_jobs=True)
    with pytest.raises(AssertionError) as error:
        assert_never_stored(pipeline, [CANARY])
    assert "raw value found in" in str(error.value)
    assert CANARY.decode() not in str(error.value)


def test_wrong_destination_fails_clearly(tmp_path, monkeypatch):
    pipeline = run_pipeline(tmp_path, monkeypatch, parent_selected=False, keep_completed_jobs=False)
    pipeline.dataset_name = "no_such_dataset"
    with pytest.raises(AssertionError, match="no tables found"):
        assert_only_approved(pipeline, APPROVED)
