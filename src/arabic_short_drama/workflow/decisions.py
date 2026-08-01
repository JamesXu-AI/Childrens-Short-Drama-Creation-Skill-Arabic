"""Append-only technical workflow events used for resumable control decisions."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from arabic_short_drama.core.contract_ids import WORKFLOW_CONTROL_EVENT_CONTRACT

EVENTS_RELATIVE = Path(".pending/workflow/events.jsonl")


class WorkflowEventError(RuntimeError):
    """Raised when the technical event stream is invalid."""


def event_path(task_dir: Path) -> Path:
    return task_dir / EVENTS_RELATIVE


def load_events(task_dir: Path) -> tuple[dict[str, Any], ...]:
    path = event_path(task_dir)
    if not path.exists():
        return ()
    events: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise WorkflowEventError(f"Cannot read workflow events: {path}") from exc
    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise WorkflowEventError(
                f"Invalid workflow event JSON at {path}:{line_number}"
            ) from exc
        if (
            not isinstance(value, dict)
            or value.get("contract") != WORKFLOW_CONTROL_EVENT_CONTRACT
        ):
            raise WorkflowEventError(
                f"Invalid workflow event contract at {path}:{line_number}"
            )
        events.append(value)
    return tuple(events)


def append_event(
    task_dir: Path,
    *,
    event: str,
    action_id: str,
    input_digest: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Append one process-control event without storing creative authority."""

    path = event_path(task_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "contract": WORKFLOW_CONTROL_EVENT_CONTRACT,
        "event_id": str(uuid4()),
        "created_at": datetime.now(UTC).isoformat(),
        "event": event,
        "action_id": action_id,
        "input_digest": input_digest,
        "payload": dict(payload or {}),
    }
    encoded = json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
    try:
        with path.open("a", encoding="utf-8") as handle:
            if os.name == "posix":
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            finally:
                if os.name == "posix":
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    except OSError as exc:
        raise WorkflowEventError(f"Cannot append workflow event: {path}") from exc
    return record


def matching_event(
    events: tuple[dict[str, Any], ...],
    *,
    action_id: str,
    input_digest: str,
    event_names: set[str],
) -> dict[str, Any] | None:
    for record in reversed(events):
        if (
            record.get("action_id") == action_id
            and record.get("input_digest") == input_digest
            and record.get("event") in event_names
        ):
            return record
    return None
