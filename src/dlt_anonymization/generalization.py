"""Option 3: generalization.

Replace exact values with ranges or prefixes. This lowers the risk of singling
someone out, but it doesn't measure it: the script counts how many rows are still
unique on the generalized columns after the load.
"""

from __future__ import annotations

from typing import Any

import dlt

from .common.example_data import example_users_resource
from .common.generalize import age_band, postcode_prefix
from .common.settings import DUCKDB_PATH

DATASET = "o3_generalization"
COLUMNS = ["gender", "age_band", "country", "postcode_prefix", "registered_year"]


def generalize_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "gender": user["gender"],
        "age_band": age_band(user["dob"]["age"]),
        "country": user["location"]["country"],
        "postcode_prefix": postcode_prefix(user["location"]["postcode"]),
        "registered_year": int(user["registered"]["date"][:4]),
    }


def run() -> dlt.Pipeline:
    pipeline = dlt.pipeline(
        pipeline_name=f"dlt_anon_{DATASET}",
        destination=dlt.destinations.duckdb(DUCKDB_PATH),
        dataset_name=DATASET,
    )
    users = example_users_resource().add_map(generalize_user)
    pipeline.run(users, write_disposition="replace")
    return pipeline


def unique_rows(pipeline: dlt.Pipeline, columns: list[str]) -> tuple[int, int]:
    """Return (rows whose column combination appears only once, total rows)."""
    group = ", ".join(columns)
    sizes = pipeline.dataset()(f"select count(*) as n from users group by {group}").fetchall()
    return sum(1 for (n,) in sizes if n == 1), sum(n for (n,) in sizes)


def main() -> None:
    pipeline = run()
    unique, total = unique_rows(pipeline, COLUMNS)
    print(f"{DATASET}: {unique} of {total} rows are still unique on {COLUMNS}")


if __name__ == "__main__":
    main()
