"""The three dlt hooks that run your code before anything is written.

The same policy (HMAC pseudonymization) is attached in three ways. A fourth run
shows what happens when a transformer is added to a source and the parent isn't
deselected: the raw table is loaded too.
"""

from __future__ import annotations

from typing import Any

import dlt
from dlt.sources.rest_api import rest_api_source

from .common import query, run, users_config, users_resource
from .hmac_pseudonymization import pseudonymize_user


def is_adult(user: dict[str, Any]) -> bool:
    return user["dob"]["age"] >= 18


@dlt.transformer(table_name="users_pseudonymized")
def pseudonymize_page(page: list[dict[str, Any]]):
    # a rest_api resource yields pages (lists), not single records
    for user in page:
        yield pseudonymize_user(user)


def with_add_map():
    return run("hooks_add_map", users_resource().add_map(pseudonymize_user))


def with_processing_steps():
    steps = [{"filter": is_adult}, {"map": pseudonymize_user}]
    return run("hooks_processing_steps", users_resource(processing_steps=steps))


def with_transformer():
    source = rest_api_source(users_config())
    source.resources.add(source.resources["users"] | pseudonymize_page)
    source.resources["users"].selected = False
    return run("hooks_transformer", source)


def with_transformer_parent_selected():
    source = rest_api_source(users_config())
    source.resources.add(source.resources["users"] | pseudonymize_page)
    return run("hooks_transformer_leak", source)


def tables(p) -> list[str]:
    rows = query(
        p,
        "select table_name from information_schema.tables "
        f"where table_schema = '{p.dataset_name}' and table_name not like '\\_dlt%' escape '\\'",
    )
    return sorted(r["table_name"] for r in rows)


def main() -> None:
    for build in (with_add_map, with_processing_steps, with_transformer, with_transformer_parent_selected):
        p = build()
        print(f"{p.dataset_name}: tables {tables(p)}")


if __name__ == "__main__":
    main()
