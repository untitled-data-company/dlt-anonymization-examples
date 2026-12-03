"""Turn the result of a dlt query into plain dicts, without dlt's own `_dlt_*` columns."""

from __future__ import annotations

from typing import Any


def as_dicts(relation: Any) -> list[dict[str, Any]]:
    """`relation` is what `pipeline.dataset().table(...)` or `pipeline.dataset()("select ...")` returns."""
    names = list(relation.columns)
    keep = [i for i, n in enumerate(names) if not n.startswith("_dlt")]
    return [{names[i]: row[i] for i in keep} for row in relation.fetchall()]
