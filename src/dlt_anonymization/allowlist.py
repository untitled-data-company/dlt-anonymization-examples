"""Option 1: allowlist (data minimization).

Emit only approved fields. Everything else, including fields the API adds in the
future, is dropped in memory before dlt writes anything.
"""

from __future__ import annotations

from typing import Any

from .common import run, table, users_resource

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


def main() -> None:
    p = run(DATASET, users_resource().add_map(keep_allowed))
    print(f"{DATASET}: loaded columns {list(table(p, limit=1)[0])}")


if __name__ == "__main__":
    main()
