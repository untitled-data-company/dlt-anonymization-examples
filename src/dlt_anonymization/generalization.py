"""Option 3: generalization.

Replace exact values with ranges or prefixes. This lowers the risk of singling
someone out, but it doesn't measure it: the script counts how many rows are still
unique on the generalized columns after the load.
"""

from __future__ import annotations

from typing import Any

from .common import query, run, users_resource

DATASET = "o3_generalization"
COLUMNS = ["gender", "age_band", "country", "postcode_prefix", "registered_year"]


def age_band(age: int, width: int = 10) -> str:
    low = age // width * width
    return f"{low}-{low + width - 1}"


def postcode_prefix(postcode: Any, length: int = 2) -> str:
    return str(postcode)[:length]


def generalize_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "gender": user["gender"],
        "age_band": age_band(user["dob"]["age"]),
        "country": user["location"]["country"],
        "postcode_prefix": postcode_prefix(user["location"]["postcode"]),
        "registered_year": int(user["registered"]["date"][:4]),
    }


def unique_rows(p, columns: list[str]) -> tuple[int, int]:
    """Return (rows whose column combination appears only once, total rows)."""
    cols = ", ".join(columns)
    groups = query(p, f"select count(*) as n from {p.dataset_name}.users group by {cols}")
    return sum(1 for g in groups if g["n"] == 1), sum(g["n"] for g in groups)


def main() -> None:
    p = run(DATASET, users_resource().add_map(generalize_user))
    unique, total = unique_rows(p, COLUMNS)
    print(f"{DATASET}: {unique} of {total} rows are still unique on {COLUMNS}")


if __name__ == "__main__":
    main()
