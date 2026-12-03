"""Option 7: post-load masking.

The raw data is loaded first and a masked view is created afterwards with SQL, as a
dbt model would do. The view looks clean, but the script shows the raw PII is still
in the destination and in dlt's local load packages on the machine that ran it.
"""

from __future__ import annotations

import gzip
from pathlib import Path

from .common import query, run, users_resource

DATASET = "o7_post_load_raw"
MASKED_SCHEMA = "o7_post_load_masked"


def create_masked_view(p) -> None:
    with p.sql_client() as client:
        raw = client.make_qualified_table_name("users")
        client.execute_sql(f"create schema if not exists {MASKED_SCHEMA}")
        client.execute_sql(
            f"""create or replace view {MASKED_SCHEMA}.users as
            select sha256(lower(email)) as email_sha256,
                   gender,
                   location__country as country,
                   (dob__age // 10 * 10)::varchar || '-' || (dob__age // 10 * 10 + 9)::varchar as age_band
            from {raw}"""
        )


def files_containing(directory: str, needle: str) -> list[Path]:
    hits = []
    for path in Path(directory).rglob("*"):
        if not path.is_file():
            continue
        opener = gzip.open if path.suffix == ".gz" else open
        try:
            with opener(path, "rt", errors="ignore") as f:
                if needle in f.read():
                    hits.append(path)
        except OSError:
            continue
    return hits


def main() -> None:
    p = run(DATASET, users_resource())
    create_masked_view(p)
    email = query(p, f"select email from {DATASET}.users limit 1")[0]["email"]
    leaked_files = files_containing(p.working_dir, email)
    print(f"{DATASET}: masked view {MASKED_SCHEMA}.users created")
    print(f"{DATASET}: raw email {email} is still in {DATASET}.users")
    print(f"{DATASET}: and in {len(leaked_files)} local file(s) under {p.working_dir}")


if __name__ == "__main__":
    main()
