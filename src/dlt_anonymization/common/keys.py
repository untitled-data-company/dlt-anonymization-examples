"""Where the HMAC key comes from.

In real use the key lives in a secret store and is injected through dlt secrets. The fallback
below exists only so the examples run out of the box.
"""

from __future__ import annotations

import secrets
import warnings

import dlt

_ephemeral_key: bytes | None = None


def hmac_key() -> bytes:
    """Return the key from dlt secrets (`anonymization.hmac_key` in .dlt/secrets.toml or the
    ANONYMIZATION__HMAC_KEY environment variable), or a random per-process key as a fallback."""
    global _ephemeral_key
    configured = dlt.secrets.get("anonymization.hmac_key")
    if configured and configured != "replace-me":
        return str(configured).encode()
    if _ephemeral_key is None:
        _ephemeral_key = secrets.token_bytes(32)
        warnings.warn(
            "No anonymization.hmac_key configured, so a random key is used for this process "
            "and tokens will differ between runs. Set ANONYMIZATION__HMAC_KEY or "
            ".dlt/secrets.toml for stable tokens.",
            stacklevel=2,
        )
    return _ephemeral_key
