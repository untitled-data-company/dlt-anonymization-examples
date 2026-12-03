"""Shared source, destination and helpers used by every example.

The source is the Random User Generator API (https://randomuser.me), which returns
synthetic people with names, emails, phone numbers, addresses and login data.
A fixed seed makes every run return the same users.
"""

from __future__ import annotations

import os
import secrets
import warnings
from typing import Any

import dlt
from dlt.sources.rest_api import RESTAPIConfig, rest_api_resources

BASE_URL = "https://randomuser.me/"
SEED = "dlt-anonymization"
DEFAULT_RESULTS = 200
DB_PATH = os.environ.get("DLT_ANON_DB", "anonymization.duckdb")


def users_config(
    results: int = DEFAULT_RESULTS, nat: str | None = None, **resource_extras: Any
) -> RESTAPIConfig:
    params: dict[str, Any] = {"results": results, "seed": SEED}
    if nat:
        params["nat"] = nat
    return {
        "client": {"base_url": BASE_URL},
        "resources": [
            {
                "name": "users",
                "endpoint": {
                    "path": "api/",
                    "params": params,
                    "data_selector": "results",
                    "paginator": "single_page",
                },
                **resource_extras,
            }
        ],
    }


def users_resource(
    results: int = DEFAULT_RESULTS, nat: str | None = None, **resource_extras: Any
):
    (users,) = rest_api_resources(users_config(results, nat, **resource_extras))
    return users


def pipeline(dataset: str) -> dlt.Pipeline:
    return dlt.pipeline(
        pipeline_name=f"dlt_anon_{dataset}",
        destination=dlt.destinations.duckdb(DB_PATH),
        dataset_name=dataset,
    )


def run(dataset: str, data: Any) -> dlt.Pipeline:
    p = pipeline(dataset)
    p.run(data, write_disposition="replace")
    return p


def query(p: dlt.Pipeline, sql: str) -> list[dict[str, Any]]:
    with p.sql_client() as client:
        with client.execute_query(sql) as cursor:
            names = [d[0] for d in cursor.description]
            return [dict(zip(names, row)) for row in cursor.fetchall()]


def table(p: dlt.Pipeline, name: str = "users", limit: int | None = None) -> list[dict[str, Any]]:
    with p.sql_client() as client:
        qualified = client.make_qualified_table_name(name)
    sql = f"select * from {qualified}" + (f" limit {limit}" if limit else "")
    return [
        {k: v for k, v in row.items() if not k.startswith("_dlt")} for row in query(p, sql)
    ]


_ephemeral_key: bytes | None = None


def hmac_key() -> bytes:
    """Return the HMAC key from dlt secrets, or a random per-process key as a fallback."""
    global _ephemeral_key
    configured = dlt.secrets.get("anonymization.hmac_key")
    if configured and configured != "replace-me":
        return str(configured).encode()
    if _ephemeral_key is None:
        _ephemeral_key = secrets.token_bytes(32)
        warnings.warn(
            "No anonymization.hmac_key configured, so a random key is used for this process "
            "and tokens will differ between runs. Set ANONYMIZATION__HMAC_KEY or "
            ".dlt/secrets.toml for stable tokens.",
            stacklevel=2,
        )
    return _ephemeral_key
