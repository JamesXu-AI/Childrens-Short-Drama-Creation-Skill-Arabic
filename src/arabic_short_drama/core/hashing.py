"""Shared deterministic hashing helpers."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any


def sha256_file(
    path: str | Path,
    *,
    error_type: type[Exception] = OSError,
    label: str = "file",
) -> str:
    source = Path(path)
    try:
        digest = hashlib.sha256()
        with source.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()
    except OSError as exc:
        raise error_type(f"Cannot hash {label}: {source}") from exc


def sha256_json(value: Any) -> str:
    import json

    encoded = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
