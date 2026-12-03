"""The three dlt hooks that run your code before anything is written.

The same policy is attached in three ways. A fourth run shows what happens when a
transformer is added to a source and the parent resource isn't deselected: the raw
table is loaded too.
"""

from __future__ import annotations

from typing import Any

import dlt
from dlt.sources.rest_api import rest_api_resources, rest_api_source

from .common.example_data import example_users_config, example_users_resource
from .common.generalize import age_band
from .common.settings import DUCKDB_PATH

DESTINATION = dlt.destinations.duckdb(DUCKDB_PATH)


def anonymize_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "gender": user["gender"],
        "age_band": age_band(user["dob"]["age"]),
        "country": user["location"]["country"],
    }


def is_adult(user: dict[str, Any]) -> bool:
    return user["dob"]["age"] >= 18


@dlt.transformer(table_name="users_anonymized")
def anonymize_page(page: list[dict[str, Any]]):
    # a rest_api resource yields pages (lists), not single records
    for user in page:
        yield anonymize_user(user)


def with_add_map() -> dlt.Pipeline:
    pipeline = dlt.pipeline("dlt_anon_hooks_add_map", destination=DESTINATION, dataset_name="hooks_add_map")
    users = example_users_resource().add_map(anonymize_user)
    pipeline.run(users, write_disposition="replace")
    return pipeline


def with_processing_steps() -> dlt.Pipeline:
    pipeline = dlt.pipeline(
        "dlt_anon_hooks_processing_steps", destination=DESTINATION, dataset_name="hooks_processing_steps"
    )
    config = example_users_config(processing_steps=[{"filter": is_adult}, {"map": anonymize_user}])
    (users,) = rest_api_resources(config)
    pipeline.run(users, write_disposition="replace")
    return pipeline


def with_transformer() -> dlt.Pipeline:
    pipeline = dlt.pipeline(
        "dlt_anon_hooks_transformer", destination=DESTINATION, dataset_name="hooks_transformer"
    )
    source = rest_api_source(example_users_config())
    source.resources.add(source.resources["users"] | anonymize_page)
    source.resources["users"].selected = False  # otherwise the raw users table is loaded too
    pipeline.run(source, write_disposition="replace")
    return pipeline


def with_transformer_parent_selected() -> dlt.Pipeline:
    pipeline = dlt.pipeline(
        "dlt_anon_hooks_transformer_leak", destination=DESTINATION, dataset_name="hooks_transformer_leak"
    )
    source = rest_api_source(example_users_config())
    source.resources.add(source.resources["users"] | anonymize_page)
    pipeline.run(source, write_disposition="replace")
    return pipeline


def loaded_tables(pipeline: dlt.Pipeline) -> list[str]:
    with pipeline.sql_client() as client:
        rows = client.execute_sql(
            "select table_name from information_schema.tables "
            f"where table_schema = '{pipeline.dataset_name}' and table_name not like '\\_dlt%' escape '\\'"
        )
    return sorted(name for (name,) in rows)


def main() -> None:
    for build in (with_add_map, with_processing_steps, with_transformer, with_transformer_parent_selected):
        pipeline = build()
        print(f"{pipeline.dataset_name}: tables {loaded_tables(pipeline)}")


if __name__ == "__main__":
    main()
