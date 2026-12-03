"""Example data. Nothing in this module is anonymization logic.

The source is the Random User Generator API (https://randomuser.me), which returns synthetic
people with names, emails, phone numbers, addresses and login data. A fixed seed makes every
run return the same users, so results are reproducible.
"""

from __future__ import annotations

import zlib
from typing import Any, NamedTuple

from dlt.sources.rest_api import RESTAPIConfig, rest_api_resources

EXAMPLE_API_BASE_URL = "https://randomuser.me/"
EXAMPLE_SEED = "dlt-anonymization"
EXAMPLE_DEFAULT_RESULTS = 200


def example_users_config(
    results: int = EXAMPLE_DEFAULT_RESULTS, nat: str | None = None, **resource_extras: Any
) -> RESTAPIConfig:
    """`rest_api` config for the example users. Extra keys, such as `processing_steps`, are
    added to the `users` resource."""
    params: dict[str, Any] = {"results": results, "seed": EXAMPLE_SEED}
    if nat:
        params["nat"] = nat
    return {
        "client": {"base_url": EXAMPLE_API_BASE_URL},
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


def example_users_resource(
    results: int = EXAMPLE_DEFAULT_RESULTS, nat: str | None = None, **resource_extras: Any
):
    (users,) = rest_api_resources(example_users_config(results, nat, **resource_extras))
    return users


EXAMPLE_NOTE_TEMPLATES = [
    ("phone", "Customer asked for a call back on {phone}."),
    ("email", "Send the renewal documents to {email}."),
    ("name", "Spoke with {first} {last} about the claim."),
    ("none", "Customer asked about the renewal date."),
]


class ExampleNote(NamedTuple):
    kind: str
    text: str
    pii_values: tuple[str, ...]


def example_support_note(user: dict[str, Any]) -> ExampleNote:
    """A made-up support note for a user. The API has no free-text field, so this stands in
    for the notes you would find in a real system. The note records which PII it contains."""
    kind, template = EXAMPLE_NOTE_TEMPLATES[
        zlib.crc32(user["email"].encode()) % len(EXAMPLE_NOTE_TEMPLATES)
    ]
    values = {
        "phone": user["phone"],
        "email": user["email"],
        "first": user["name"]["first"],
        "last": user["name"]["last"],
    }
    return ExampleNote(kind, template.format(**values), tuple(values.values()))


def example_candidate_emails(
    users: list[dict[str, Any]], known: int = 25, decoys: int = 1000
) -> list[str]:
    """A made-up list of candidate emails, such as an attacker might get from a breach: some
    real addresses from the users plus decoys."""
    return [u["email"] for u in users[:known]] + [f"decoy{i}@example.com" for i in range(decoys)]
