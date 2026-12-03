from __future__ import annotations

from typing import Any


def age_band(age: int, width: int = 10) -> str:
    low = age // width * width
    return f"{low}-{low + width - 1}"


def postcode_prefix(postcode: Any, length: int = 2) -> str:
    return str(postcode)[:length]
