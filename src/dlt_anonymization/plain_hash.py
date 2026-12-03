"""Option 5: plain hashing, and why it isn't enough.

The email is replaced with an unkeyed SHA-256 hash. Anyone can hash a list of
candidate emails and compare, so the script runs a dictionary attack against the
loaded table. The candidate list is made-up example data (see
`example_candidate_emails`); in practice it would come from a breach, a marketing
list or name patterns.
"""

from __future__ import annotations

import hashlib
from typing import Any

import dlt

from .common.example_data import example_candidate_emails, example_users_resource
from .common.generalize import age_band
from .common.inspection import as_dicts
from .common.settings import DUCKDB_PATH

DATASET = "o5_plain_hash"


def sha256(value: str) -> str:
    return hashlib.sha256(value.strip().lower().encode()).hexdigest()


def hash_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "email_sha256": sha256(user["email"]),
        "gender": user["gender"],
        "age_band": age_band(user["dob"]["age"]),
        "country": user["location"]["country"],
    }


def run(users: list[dict[str, Any]] | None = None) -> dlt.Pipeline:
    pipeline = dlt.pipeline(
        pipeline_name=f"dlt_anon_{DATASET}",
        destination=dlt.destinations.duckdb(DUCKDB_PATH),
        dataset_name=DATASET,
    )
    users = users if users is not None else list(example_users_resource())
    pipeline.run(dlt.resource(users, name="users").add_map(hash_user), write_disposition="replace")
    return pipeline


def dictionary_attack(rows: list[dict[str, Any]], candidates: list[str]) -> dict[str, str]:
    lookup = {sha256(email): email for email in candidates}
    return {r["email_sha256"]: lookup[r["email_sha256"]] for r in rows if r["email_sha256"] in lookup}


def main() -> None:
    users = list(example_users_resource())
    pipeline = run(users)
    candidates = example_candidate_emails(users)
    hits = dictionary_attack(as_dicts(pipeline.dataset().table("users")), candidates)
    print(
        f"{DATASET}: a list of {len(candidates)} candidate emails re-identified {len(hits)} "
        f"of {len(users)} rows, e.g. {next(iter(hits.values()), '-')}"
    )


if __name__ == "__main__":
    main()
