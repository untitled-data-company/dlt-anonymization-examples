from collections import Counter

import pytest

from dlt_anonymization import common
from dlt_anonymization.allowlist import keep_allowed
from dlt_anonymization.generalization import generalize_user
from dlt_anonymization.hmac_pseudonymization import token
from dlt_anonymization.k_anonymity import k_anonymize
from dlt_anonymization.plain_hash import dictionary_attack, hash_user
from dlt_anonymization.regex_masking import mask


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


def test_hmac_token_is_deterministic_and_depends_on_key(monkeypatch):
    monkeypatch.setattr(common.dlt.secrets, "get", lambda key: "key-a")
    first = token("Ada@Example.com ")
    assert first == token("ada@example.com")
    monkeypatch.setattr(common.dlt.secrets, "get", lambda key: "key-b")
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
