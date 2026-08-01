"""Narrow artifact access and existing-validator execution for workflow stages."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.workflow.decisions import load_events, matching_event
from arabic_short_drama.workflow.model import GateResult

GateExecutor = Callable[[str, tuple[str, ...]], GateResult]

_DETAIL_KEYS = frozenset(
    {
        "status",
        "error",
        "contract",
        "mode",
        "gate",
        "release_files",
        "narration_mode",
        "speech_rate_gate",
        "first_full_prompt_gate",
        "image_asset_generation",
        "human_confirmation_ready",
        "provider_submission_ready",
    }
)


def _compact_gate_details(payload: dict[str, Any]) -> dict[str, Any]:
    """Keep routing evidence while excluding creative source text and large rows."""

    return {
        key: value
        for key, value in payload.items()
        if key in _DETAIL_KEYS
        or key.endswith(("_count", "_status", "_path"))
    }


def event_result(event: dict[str, Any]) -> dict[str, Any]:
    payload = event.get("payload", {})
    result = payload.get("result", {}) if isinstance(payload, dict) else {}
    return result if isinstance(result, dict) else {}


def event_token(event: dict[str, Any]) -> str:
    return str(event.get("event_id", "event")).replace("-", "")[:16]


@dataclass
class WorkflowContext:
    project_paths: ProjectPaths
    task_dir: Path
    gate_executor: GateExecutor | None = None

    def __post_init__(self) -> None:
        self.task_dir = self.task_dir.expanduser().resolve()
        self.events = load_events(self.task_dir)

    @property
    def repository_root(self) -> Path:
        return self.project_paths.repository_root

    @property
    def task_relative(self) -> str:
        return self.task_dir.relative_to(self.repository_root).as_posix()

    @property
    def asset_catalog(self) -> Path:
        return self.project_paths.shared_assets_root / "assets.json"

    def public_command(self, script: str, *arguments: str) -> tuple[str, ...]:
        return (
            "./scripts/repo.py",
            "run",
            script,
            *arguments,
        )

    def run_gate(
        self,
        name: str,
        script: str,
        *arguments: str,
    ) -> GateResult:
        public = self.public_command(script, *arguments)
        if self.gate_executor is not None:
            return self.gate_executor(name, public)
        completed = subprocess.run(
            [sys.executable, str(self.repository_root / script), *arguments],
            cwd=self.repository_root,
            check=False,
            capture_output=True,
            text=True,
        )
        stdout = completed.stdout.strip()
        stderr = completed.stderr.strip()
        payload: dict[str, Any]
        try:
            parsed = json.loads(stdout) if stdout else {}
            payload = parsed if isinstance(parsed, dict) else {"output": parsed}
        except json.JSONDecodeError:
            payload = {"stdout": stdout}
        if stderr:
            payload["stderr"] = stderr
        declared = payload.get("status")
        status = (
            str(declared)
            if isinstance(declared, str)
            else ("PASS" if completed.returncode == 0 else "FAIL")
        )
        if completed.returncode != 0 and status == "PASS":
            status = "FAIL"
        return GateResult(
            name=name,
            status=status,
            command=public,
            exit_code=completed.returncode,
            details=_compact_gate_details(payload),
        )

    def display_path(self, path: Path) -> str:
        resolved = path.expanduser().resolve()
        try:
            return resolved.relative_to(self.repository_root).as_posix()
        except ValueError:
            return str(resolved)

    def digest_paths(self, *paths: Path) -> str:
        """Hash declared direct inputs; never discover unrelated workspace files."""

        digest = hashlib.sha256()
        for path in paths:
            resolved = path.expanduser().resolve()
            digest.update(self.display_path(resolved).encode("utf-8"))
            if not resolved.is_file():
                digest.update(b"<missing>")
                continue
            try:
                with resolved.open("rb") as handle:
                    for block in iter(lambda: handle.read(1024 * 1024), b""):
                        digest.update(block)
            except OSError as exc:
                digest.update(f"<unreadable:{exc}>".encode("utf-8"))
        return digest.hexdigest()

    def action_event(
        self,
        action_id: str,
        input_digest: str,
        *event_names: str,
    ) -> dict[str, Any] | None:
        return matching_event(
            self.events,
            action_id=action_id,
            input_digest=input_digest,
            event_names=set(event_names),
        )

    def action_completed(
        self, action_id: str, input_digest: str
    ) -> dict[str, Any] | None:
        return self.action_event(
            action_id,
            input_digest,
            "local_action_completed",
            "codex_action_completed",
            "provider_action_completed",
        )

    def decision(
        self, action_id: str, input_digest: str
    ) -> dict[str, Any] | None:
        consumed = {
            str(record.get("payload", {}).get("authorization_event_id"))
            for record in self.events
            if record.get("event") == "provider_authorization_consumed"
        }
        for record in reversed(self.events):
            if (
                record.get("action_id") != action_id
                or record.get("input_digest") != input_digest
                or record.get("event")
                not in {"decision_approved", "decision_rejected"}
            ):
                continue
            if record.get("event") == "decision_rejected":
                return record
            return None if str(record.get("event_id")) in consumed else record
        return None
