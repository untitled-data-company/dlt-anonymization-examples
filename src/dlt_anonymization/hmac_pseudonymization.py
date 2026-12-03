"""Option 4: keyed pseudonymization (HMAC).

Replace the email with HMAC-SHA256(secret_key, email). The same email always gives
the same token, so records stay joinable, but nobody without the key can recompute
or verify a token. The output is still personal data while the key exists.
"""

from __future__ import annotations

import hashlib
import hmac
from typing import Any

import dlt

from .common.example_data import example_users_resource
from .common.generalize import age_band
from .common.inspection import as_dicts
from .common.keys import hmac_key
from .common.settings import DUCKDB_PATH

DATASET = "o4_hmac"


def token(value: str) -> str:
    return hmac.new(hmac_key(), value.strip().lower().encode(), hashlib.sha256).hexdigest()


def pseudonymize_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "user_key": token(user["email"]),
        "gender": user["gender"],
        "age_band": age_band(user["dob"]["age"]),
        "country": user["location"]["country"],
    }


def run() -> dlt.Pipeline:
    pipeline = dlt.pipeline(
        pipeline_name=f"dlt_anon_{DATASET}",
        destination=dlt.destinations.duckdb(DUCKDB_PATH),
        dataset_name=DATASET,
    )
    users = example_users_resource().add_map(pseudonymize_user)
    pipeline.run(users, write_disposition="replace")
    return pipeline


def main() -> None:
    pipeline = run()
    print(f"{DATASET}: first row {as_dicts(pipeline.dataset().table('users').limit(1))[0]}")


if __name__ == "__main__":
    main()
