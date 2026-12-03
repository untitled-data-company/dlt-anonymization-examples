"""Option 1: allowlist (data minimization).

Emit only approved fields. Everything else, including fields the API adds in the
future, is dropped in memory before dlt writes anything.
"""

from __future__ import annotations

from typing import Any

import dlt

from .common.example_data import example_users_resource
from .common.inspection import as_dicts
from .common.settings import DUCKDB_PATH

DATASET = "o1_allowlist"

# output column -> path in the source record
ALLOWED = {
    "gender": ("gender",),
    "nationality": ("nat",),
    "country": ("location", "country"),
}


def _get(record: dict[str, Any], path: tuple[str, ...]) -> Any:
    for key in path:
        record = record[key]
    return record


def keep_allowed(user: dict[str, Any]) -> dict[str, Any]:
    return {name: _get(user, path) for name, path in ALLOWED.items()}


def run() -> dlt.Pipeline:
    pipeline = dlt.pipeline(
        pipeline_name=f"dlt_anon_{DATASET}",
        destination=dlt.destinations.duckdb(DUCKDB_PATH),
        dataset_name=DATASET,
    )
    users = example_users_resource().add_map(keep_allowed)
    pipeline.run(users, write_disposition="replace")
    return pipeline


def main() -> None:
    pipeline = run()
    first = as_dicts(pipeline.dataset().table("users").limit(1))[0]
    print(f"{DATASET}: loaded columns {list(first)}")


if __name__ == "__main__":
    main()
