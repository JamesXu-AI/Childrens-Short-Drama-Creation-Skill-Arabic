"""Shared low-level Markdown parsing helpers."""

from __future__ import annotations


def next_nonempty_line(lines: list[str], index: int) -> int:
    while index < len(lines) and not lines[index].strip():
        index += 1
    return index
