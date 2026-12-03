"""Option 4: keyed pseudonymization (HMAC).

Replace the email with HMAC-SHA256(secret_key, email). The same email always gives
the same token, so records stay joinable, but nobody without the key can recompute
or verify a token. The output is still personal data while the key exists.
"""

from __future__ import annotations

import hashlib
import hmac
from typing import Any

from .common import hmac_key, run, table, users_resource
from .generalization import generalize_user

DATASET = "o4_hmac"


def token(value: str) -> str:
    return hmac.new(hmac_key(), value.strip().lower().encode(), hashlib.sha256).hexdigest()


def pseudonymize_user(user: dict[str, Any]) -> dict[str, Any]:
    return {"user_key": token(user["email"]), **generalize_user(user)}


def main() -> None:
    p = run(DATASET, users_resource().add_map(pseudonymize_user))
    print(f"{DATASET}: first row {table(p, limit=1)[0]}")


if __name__ == "__main__":
    main()
