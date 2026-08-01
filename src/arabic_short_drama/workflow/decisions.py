"""Append-only technical decisions for the Skill-led action protocol."""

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


def _decode_events(path: Path, lines: list[str]) -> tuple[dict[str, Any], ...]:
    events: list[dict[str, Any]] = []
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


def load_events(task_dir: Path) -> tuple[dict[str, Any], ...]:
    path = event_path(task_dir)
    if not path.exists():
        return ()
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise WorkflowEventError(f"Cannot read workflow events: {path}") from exc
    return _decode_events(path, lines)


def _event_record(
    *,
    event: str,
    action_id: str,
    input_digest: str,
    payload: dict[str, Any] | None,
) -> dict[str, Any]:
    return {
        "contract": WORKFLOW_CONTROL_EVENT_CONTRACT,
        "event_id": str(uuid4()),
        "created_at": datetime.now(UTC).isoformat(),
        "event": event,
        "action_id": action_id,
        "input_digest": input_digest,
        "payload": dict(payload or {}),
    }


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
    record = _event_record(
        event=event,
        action_id=action_id,
        input_digest=input_digest,
        payload=payload,
    )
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


def claim_provider_authorization(
    task_dir: Path,
    *,
    action_id: str,
    input_digest: str,
    action_digest: str,
    command_digest: str,
    authorization_event_id: str,
) -> dict[str, Any]:
    """Atomically consume one exact current Provider approval."""

    path = event_path(task_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("a+", encoding="utf-8") as handle:
            if os.name == "posix":
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                handle.seek(0)
                events = _decode_events(path, handle.read().splitlines())
                matching_decisions = [
                    event
                    for event in events
                    if event.get("action_id") == action_id
                    and event.get("input_digest") == input_digest
                    and event.get("event") in {"decision_approved", "decision_rejected"}
                    and event.get("payload", {}).get("action_digest") == action_digest
                ]
                latest = matching_decisions[-1] if matching_decisions else None
                if (
                    latest is None
                    or latest.get("event_id") != authorization_event_id
                    or latest.get("event") != "decision_approved"
                ):
                    raise WorkflowEventError(
                        "The exact Provider approval is no longer current."
                    )
                if any(
                    event.get("event") == "provider_authorization_consumed"
                    and event.get("payload", {}).get("action_digest") == action_digest
                    for event in events
                ):
                    raise WorkflowEventError(
                        "The exact Provider action was already consumed."
                    )
                record = _event_record(
                    event="provider_authorization_consumed",
                    action_id=action_id,
                    input_digest=input_digest,
                    payload={
                        "confirmation_class": "provider",
                        "action_digest": action_digest,
                        "command_digest": command_digest,
                        "authorization_event_id": authorization_event_id,
                    },
                )
                handle.seek(0, os.SEEK_END)
                handle.write(
                    json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
                )
                handle.flush()
                os.fsync(handle.fileno())
            finally:
                if os.name == "posix":
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    except WorkflowEventError:
        raise
    except OSError as exc:
        raise WorkflowEventError(f"Cannot claim Provider approval: {path}") from exc
    return record
