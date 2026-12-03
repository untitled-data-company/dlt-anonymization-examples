"""Option 5: plain hashing, and why it isn't enough.

The email is replaced with an unkeyed SHA-256 hash. Anyone can hash a list of
candidate emails and compare, so the script runs a dictionary attack against the
loaded table. Here the candidate list is built from a sample of the source plus
decoys; in practice it would come from a breach, a marketing list or name patterns.
"""

from __future__ import annotations

import hashlib
from typing import Any

import dlt

from .common import run, table, users_resource
from .generalization import generalize_user

DATASET = "o5_plain_hash"


def sha256(value: str) -> str:
    return hashlib.sha256(value.strip().lower().encode()).hexdigest()


def hash_user(user: dict[str, Any]) -> dict[str, Any]:
    return {"email_sha256": sha256(user["email"]), **generalize_user(user)}


def dictionary_attack(rows: list[dict[str, Any]], candidates: list[str]) -> dict[str, str]:
    lookup = {sha256(email): email for email in candidates}
    return {r["email_sha256"]: lookup[r["email_sha256"]] for r in rows if r["email_sha256"] in lookup}


def main() -> None:
    users = list(users_resource())
    p = run(DATASET, dlt.resource(users, name="users").add_map(hash_user))
    leaked = [u["email"] for u in users[:25]] + [f"decoy{i}@example.com" for i in range(1000)]
    hits = dictionary_attack(table(p), leaked)
    print(
        f"{DATASET}: a list of {len(leaked)} candidate emails re-identified {len(hits)} "
        f"of {len(users)} rows, e.g. {next(iter(hits.values()), '-')}"
    )


if __name__ == "__main__":
    main()
