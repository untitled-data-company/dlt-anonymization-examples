"""Option 2: dataset-wide anonymization (k-anonymity).

A per-record hook can't tell whether a combination of attributes is rare. This
resource reads the whole source first, generalizes the quasi-identifiers step by
step until few enough rows sit in groups smaller than k, suppresses the rest, and
yields only the survivors plus an audit record. The result is then checked on the
loaded table.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Callable, Iterable

import dlt

from .common.example_data import example_users_resource
from .common.generalize import age_band, postcode_prefix
from .common.inspection import as_dicts
from .common.settings import DUCKDB_PATH

DATASET = "o2_k_anonymity"
K = 5
MAX_SUPPRESSION = 0.05
RESULTS = 1000
NATIONALITIES = "de,fr,es,nl"  # example data: few countries, so groups can reach k

Record = dict[str, Any]


def quasi_identifiers(user: Record) -> Record:
    return {
        "gender": user["gender"],
        "age_band": age_band(user["dob"]["age"]),
        "country": user["location"]["country"],
        "postcode_prefix": postcode_prefix(user["location"]["postcode"]),
    }


def drop(column: str) -> Callable[[Record], Record]:
    return lambda r: {k: v for k, v in r.items() if k != column}


def widen_age(r: Record) -> Record:
    low = int(r["age_band"].split("-")[0]) // 20 * 20
    return {**r, "age_band": f"{low}-{low + 19}"}


# Least to most destructive: each step coarsens or removes one column
LADDER: list[tuple[str, Callable[[Record], Record]]] = [
    ("drop postcode_prefix", drop("postcode_prefix")),
    ("widen age_band to 20 years", widen_age),
    ("drop country", drop("country")),
]


def k_anonymize(
    records: list[Record], k: int, max_suppression: float = MAX_SUPPRESSION
) -> tuple[list[Record], Record]:
    """Generalize until at most `max_suppression` of rows sit in groups smaller than k."""
    applied: list[str] = []
    for name, step in [("none", None), *LADDER]:
        if step:
            records = [step(r) for r in records]
            applied.append(name)
        sizes = Counter(tuple(sorted(r.items())) for r in records)
        too_small = sum(n for n in sizes.values() if n < k)
        if not records or too_small / len(records) <= max_suppression:
            break
    kept = [r for r in records if sizes[tuple(sorted(r.items()))] >= k]
    audit = {
        "k": k,
        "max_suppression": max_suppression,
        "rows_in": len(records),
        "rows_out": len(kept),
        "rows_suppressed": len(records) - len(kept),
        "generalizations_applied": "; ".join(applied) or "none",
        "quasi_identifiers": ", ".join(records[0]) if records else "",
    }
    return kept, audit


@dlt.resource(name="users")
def k_anonymous_users(source_users: Iterable[Record], k: int = K):
    records = [quasi_identifiers(u) for u in source_users]  # whole dataset in memory
    kept, audit = k_anonymize(records, k)
    yield kept
    yield dlt.mark.with_table_name(audit, "k_anonymity_audit")


def run() -> dlt.Pipeline:
    pipeline = dlt.pipeline(
        pipeline_name=f"dlt_anon_{DATASET}",
        destination=dlt.destinations.duckdb(DUCKDB_PATH),
        dataset_name=DATASET,
    )
    source_users = example_users_resource(results=RESULTS, nat=NATIONALITIES)
    pipeline.run(k_anonymous_users(source_users), write_disposition="replace")
    return pipeline


def audit_record(pipeline: dlt.Pipeline) -> Record:
    return as_dicts(pipeline.dataset().table("k_anonymity_audit"))[0]


def achieved_k(pipeline: dlt.Pipeline, columns: list[str]) -> int:
    group = ", ".join(columns)
    sql = f"select min(n) from (select count(*) as n from users group by {group})"
    return pipeline.dataset()(sql).fetchall()[0][0]


def main() -> None:
    pipeline = run()
    audit = audit_record(pipeline)
    smallest = achieved_k(pipeline, audit["quasi_identifiers"].split(", "))
    print(
        f"{DATASET}: kept {audit['rows_out']} of {audit['rows_in']} rows, "
        f"generalizations: {audit['generalizations_applied']}, "
        f"smallest group in the loaded table: {smallest} (target {K})"
    )


if __name__ == "__main__":
    main()
