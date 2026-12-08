# ramani: pkg/src/treeolive/core/utils/string.py
"""String and URL path helpers."""

import hashlib
import json
import re
from typing import Any

__all__: list[str] = [
    "fingerprint",
    "normalize_url_path",
]


def fingerprint(data: Any) -> str:
    """Return a stable SHA-256 fingerprint for JSON-compatible data.

    Examples::

        fingerprint({"b": 2, "a": 1})  # stable 64-character hexadecimal hash
    """
    payload = json.dumps(data, sort_keys=True, default=str).encode()
    return hashlib.sha256(payload).hexdigest()


def normalize_url_path(
    url: str, leading_slash: bool = False, trailing_slash: bool = True
) -> str:
    """Collapse repeated slashes and set the leading/trailing slash; empty gives ``"/"``.

    Examples::

        normalize_url_path("api//v1//users/")  # "api/v1/users/"
        normalize_url_path("/api/v1", leading_slash=True)  # "/api/v1/"
        normalize_url_path("api/v1/", trailing_slash=False)  # "api/v1"
        normalize_url_path("")  # "/"
    """
    url = re.sub(r"/{2,}", "/", url)
    url = f"/{url.lstrip('/')}" if leading_slash else url.lstrip("/")
    url = f"{url.rstrip('/')}/" if trailing_slash else url.rstrip("/")
    return url or "/"
