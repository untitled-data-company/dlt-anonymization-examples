"""Option 6: free-text scanning and masking with a regex.

The API has no free-text field, so `example_support_note` makes up a note per user that
contains a phone number, an email, a name or nothing. A typical regex then masks emails
and US-style phone numbers. Because the notes are made up, the script knows what PII each
one contained and can report what survived masking.
"""

from __future__ import annotations

import re
from typing import Any

import dlt

from .common.example_data import example_support_note, example_users_resource
from .common.inspection import as_dicts
from .common.settings import DUCKDB_PATH

DATASET = "o6_regex_masking"

PII_RE = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"  # email
    r"|\b\d{3}[-.]?\d{3}[-.]?\d{4}\b"  # phone like 416-555-0100
)


def mask(text: str) -> str:
    return PII_RE.sub("[MASKED]", text)


def mask_note(user: dict[str, Any]) -> dict[str, Any]:
    note = example_support_note(user)
    masked = mask(note.text)
    return {
        "pii_kind": note.kind,
        "notes_masked": masked,
        "pii_survived_masking": note.kind != "none" and any(v in masked for v in note.pii_values),
    }


def run() -> dlt.Pipeline:
    pipeline = dlt.pipeline(
        pipeline_name=f"dlt_anon_{DATASET}",
        destination=dlt.destinations.duckdb(DUCKDB_PATH),
        dataset_name=DATASET,
    )
    users = example_users_resource().add_map(mask_note)
    pipeline.run(users, write_disposition="replace")
    return pipeline


def leak_stats(pipeline: dlt.Pipeline) -> list[dict[str, Any]]:
    return as_dicts(
        pipeline.dataset()(
            "select pii_kind, count(*) as notes, sum(pii_survived_masking::int) as still_containing_pii "
            "from users group by pii_kind order by pii_kind"
        )
    )


def main() -> None:
    for s in leak_stats(run()):
        print(
            f"{DATASET}: {s['pii_kind']:6} notes={s['notes']:3} "
            f"still containing PII={s['still_containing_pii']}"
        )


if __name__ == "__main__":
    main()
