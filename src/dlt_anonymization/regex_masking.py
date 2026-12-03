"""Option 6: free-text scanning and masking with a regex.

The API has no free-text field, so the script writes a synthetic support note per
user that contains a phone number, an email, a name or nothing. A typical regex
then masks emails and US-style phone numbers. Because the data is synthetic, the
script knows what PII each note contained and can report what survived masking.
"""

from __future__ import annotations

import re
import zlib
from typing import Any

from .common import query, run, users_resource

DATASET = "o6_regex_masking"

PII_RE = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"  # email
    r"|\b\d{3}[-.]?\d{3}[-.]?\d{4}\b"  # phone like 416-555-0100
)

TEMPLATES = [
    ("phone", "Customer asked for a call back on {phone}."),
    ("email", "Send the renewal documents to {email}."),
    ("name", "Spoke with {first} {last} about the claim."),
    ("none", "Customer asked about the renewal date."),
]


def mask(text: str) -> str:
    return PII_RE.sub("[MASKED]", text)


def note_record(user: dict[str, Any]) -> dict[str, Any]:
    kind, template = TEMPLATES[zlib.crc32(user["email"].encode()) % len(TEMPLATES)]
    pii = {
        "phone": user["phone"],
        "email": user["email"],
        "first": user["name"]["first"],
        "last": user["name"]["last"],
    }
    masked = mask(template.format(**pii))
    return {
        "pii_kind": kind,
        "notes_masked": masked,
        "pii_survived_masking": kind != "none" and any(v in masked for v in pii.values()),
    }


def main() -> None:
    p = run(DATASET, users_resource().add_map(note_record))
    stats = query(
        p,
        f"select pii_kind, count(*) as notes, sum(pii_survived_masking::int) as leaked "
        f"from {DATASET}.users group by pii_kind order by pii_kind",
    )
    for s in stats:
        print(f"{DATASET}: {s['pii_kind']:6} notes={s['notes']:3} still containing PII={s['leaked']}")


if __name__ == "__main__":
    main()
