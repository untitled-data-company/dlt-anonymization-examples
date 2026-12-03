import ast
from collections import Counter
from pathlib import Path

import pytest

from dlt_anonymization.allowlist import keep_allowed
from dlt_anonymization.common import keys
from dlt_anonymization.common.example_data import example_support_note
from dlt_anonymization.common.generalize import age_band, postcode_prefix
from dlt_anonymization.generalization import generalize_user
from dlt_anonymization.hmac_pseudonymization import token
from dlt_anonymization.k_anonymity import k_anonymize
from dlt_anonymization.plain_hash import dictionary_attack, hash_user
from dlt_anonymization.regex_masking import mask, mask_note

PACKAGE = Path(__file__).parent.parent / "src" / "dlt_anonymization"


def make_user(i: int = 0, **overrides) -> dict:
    user = {
        "gender": "female" if i % 2 else "male",
        "email": f"person{i}@example.com",
        "phone": "(631) 672 8011",
        "nat": "DE",
        "name": {"first": "Ada", "last": "Lovelace"},
        "dob": {"age": 20 + i % 50},
        "registered": {"date": "2018-10-13T19:24:37.241Z"},
        "location": {"country": "Germany", "postcode": 10115 + i, "street": {"name": "Hauptstr."}},
        "login": {"password": "secret"},
    }
    user.update(overrides)
    return user


def test_allowlist_drops_everything_else():
    row = keep_allowed(make_user(new_api_field="surprise"))
    assert row == {"gender": "male", "nationality": "DE", "country": "Germany"}


def test_generalization_coarsens_values():
    row = generalize_user(make_user(dob={"age": 37}))
    assert row["age_band"] == "30-39"
    assert row["postcode_prefix"] == "10"
    assert row["registered_year"] == 2018
    assert "email" not in row


def test_shared_generalizers():
    assert age_band(37) == "30-39"
    assert age_band(37, width=20) == "20-39"
    assert postcode_prefix(10115) == "10"


def test_hmac_token_is_deterministic_and_depends_on_key(monkeypatch):
    monkeypatch.setattr(keys.dlt.secrets, "get", lambda key: "key-a")
    first = token("Ada@Example.com ")
    assert first == token("ada@example.com")
    monkeypatch.setattr(keys.dlt.secrets, "get", lambda key: "key-b")
    assert token("ada@example.com") != first


def test_plain_hash_falls_to_a_dictionary_attack():
    rows = [hash_user(make_user(i)) for i in range(10)]
    hits = dictionary_attack(rows, ["person3@example.com", "nobody@example.com"])
    assert list(hits.values()) == ["person3@example.com"]


@pytest.mark.parametrize(
    "text,leaks",
    [
        ("call 416-555-0100", False),
        ("mail ada@example.com", False),
        ("call (631) 672 8011", True),
        ("spoke with Ada Lovelace", True),
    ],
)
def test_regex_masking_misses_some_pii(text, leaks):
    masked = mask(text)
    assert (masked == text) is leaks


def test_example_note_records_which_pii_it_contains():
    user = make_user()
    note = example_support_note(user)
    assert note.kind in {"phone", "email", "name", "none"}
    assert mask_note(user)["pii_kind"] == note.kind


def test_k_anonymize_guarantees_k_on_output():
    records = [
        {"gender": g, "age_band": f"{a}-{a + 9}", "country": "DE", "postcode_prefix": str(p)}
        for g in ("male", "female")
        for a in (20, 30, 40)
        for p in range(10, 16)
    ] * 3
    kept, audit = k_anonymize(records, k=5, max_suppression=0.0)
    sizes = Counter(tuple(sorted(r.items())) for r in kept)
    assert min(sizes.values()) >= 5
    assert audit["rows_out"] == len(kept)
    assert "drop postcode_prefix" in audit["generalizations_applied"]


def _imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text())
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level:
            found.append(("." * node.level) + (node.module or ""))
        elif isinstance(node, ast.Import):
            found += [a.name for a in node.names]
    return found


EXAMPLES = [
    "allowlist", "k_anonymity", "generalization", "hmac_pseudonymization",
    "plain_hash", "regex_masking", "post_load_masking", "hooks",
]


@pytest.mark.parametrize("name", EXAMPLES)
def test_examples_import_dlt_and_only_share_the_common_package(name):
    imports = _imports(PACKAGE / f"{name}.py")
    assert "dlt" in imports, "every example must use dlt visibly"
    local = [i for i in imports if i.startswith(".")]
    assert all(i.startswith(".common") for i in local), f"{name} imports another example: {local}"
