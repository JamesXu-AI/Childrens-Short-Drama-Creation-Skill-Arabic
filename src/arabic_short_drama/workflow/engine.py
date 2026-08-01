"""Thin action protocol for a Skill-led production workflow.

The model and the repository Playbooks own stage selection.  This module owns
only task isolation, exact action fingerprints, append-only human decisions,
and single-use Provider execution.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any, Callable, Sequence

from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.workflow.decisions import (
    WorkflowEventError,
    append_event,
    claim_provider_authorization,
    load_events,
)


class WorkflowError(RuntimeError):
    """Raised when an action violates the thin workflow protocol."""


class ConfirmationClass(StrEnum):
    CREATIVE = "creative"
    DESTRUCTIVE = "destructive"
    PROVIDER = "provider"
    RELEASE = "release"


TASK_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ACTION_ID_RE = re.compile(r"^[a-z0-9]+(?:[a-z0-9._-]*[a-z0-9])?$")
CommandRunner = Callable[..., subprocess.CompletedProcess[str]]


def initialize_task_dir(project_paths: ProjectPaths, *, task: str) -> Path:
    """Create one empty task boundary without selecting a production stage."""

    if TASK_NAME_RE.fullmatch(task) is None:
        raise WorkflowError(
            "--task must use lowercase letters, digits, and single hyphens."
        )
    tasks_root = project_paths.tasks_root.resolve()
    selected = tasks_root / task
    if selected.exists():
        raise WorkflowError(f"Task already exists: {selected}")
    selected.mkdir(parents=True)
    return selected.resolve()


def resolve_task_dir(
    project_paths: ProjectPaths,
    *,
    task: str | None = None,
    task_dir: str | Path | None = None,
) -> Path:
    """Resolve exactly one direct task without searching its contents."""

    tasks_root = project_paths.tasks_root.resolve()
    if task and task_dir:
        raise WorkflowError("Use either --task or --task-dir, not both.")
    if task:
        if task in {".", ".."} or "/" in task or "\\" in task:
            raise WorkflowError("--task must be one direct workspace task name.")
        selected = (tasks_root / task).resolve()
    elif task_dir:
        selected = Path(task_dir).expanduser().resolve()
    else:
        candidates = (
            sorted(path for path in tasks_root.iterdir() if path.is_dir())
            if tasks_root.is_dir()
            else []
        )
        if not candidates:
            raise WorkflowError(
                "No task exists under workspace/tasks; initialize one first."
            )
        if len(candidates) != 1:
            names = ", ".join(path.name for path in candidates)
            raise WorkflowError(
                "Multiple tasks exist; select one with --task. Available: " + names
            )
        selected = candidates[0].resolve()
    try:
        relative = selected.relative_to(tasks_root)
    except ValueError as exc:
        raise WorkflowError(
            f"Task must stay directly under {tasks_root}: {selected}"
        ) from exc
    if len(relative.parts) != 1 or not selected.is_dir():
        raise WorkflowError(f"Task directory does not exist: {selected}")
    return selected


def _digest_files(
    repository_root: Path, paths: Sequence[str | Path]
) -> tuple[str, ...]:
    digest = hashlib.sha256()
    displayed: list[str] = []
    seen: set[str] = set()
    for raw in paths:
        candidate = Path(raw).expanduser()
        resolved = (
            candidate.resolve()
            if candidate.is_absolute()
            else (repository_root / candidate).resolve()
        )
        try:
            relative = resolved.relative_to(repository_root).as_posix()
        except ValueError as exc:
            raise WorkflowError(f"Action input escapes the repository: {raw}") from exc
        if relative in seen:
            raise WorkflowError(f"Action input is declared more than once: {relative}")
        if not resolved.is_file():
            raise WorkflowError(f"Action input is not a file: {relative}")
        seen.add(relative)
        displayed.append(relative)
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        try:
            with resolved.open("rb") as handle:
                for block in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(block)
        except OSError as exc:
            raise WorkflowError(f"Cannot read action input {relative}: {exc}") from exc
        digest.update(b"\0")
    return tuple(displayed), digest.hexdigest()


def _command_digest(command: Sequence[str]) -> str:
    encoded = json.dumps(list(command), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _validate_provider_command(repository_root: Path, command: tuple[str, ...]) -> None:
    if len(command) < 3 or command[:2] != ("./scripts/repo.py", "run"):
        raise WorkflowError(
            "Provider execution must use ./scripts/repo.py run DEPARTMENT_SCRIPT."
        )
    script = (repository_root / command[2]).resolve()
    try:
        relative = script.relative_to(repository_root)
    except ValueError as exc:
        raise WorkflowError("Provider script escapes the repository.") from exc
    if not relative.parts or relative.parts[0] != "skills" or script.suffix != ".py":
        raise WorkflowError(
            "Provider execution must target a department Python script."
        )
    if not script.is_file():
        raise WorkflowError(f"Provider script does not exist: {relative.as_posix()}")


@dataclass(frozen=True)
class ActionBinding:
    action_id: str
    confirmation_class: ConfirmationClass
    inputs: tuple[str, ...]
    input_digest: str
    command: tuple[str, ...]
    command_digest: str
    action_digest: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "action_id": self.action_id,
            "confirmation_class": self.confirmation_class.value,
            "inputs": list(self.inputs),
            "input_digest": self.input_digest,
            "command": list(self.command),
            "command_digest": self.command_digest,
            "action_digest": self.action_digest,
        }


def bind_action(
    project_paths: ProjectPaths,
    task_dir: Path,
    *,
    action_id: str,
    confirmation_class: str | ConfirmationClass,
    inputs: Sequence[str | Path] = (),
    command: Sequence[str] = (),
) -> ActionBinding:
    """Bind a model-declared action to exact direct inputs and command bytes."""

    if ACTION_ID_RE.fullmatch(action_id) is None:
        raise WorkflowError(
            "--action-id must contain lowercase letters, digits, dots, hyphens, "
            "or underscores."
        )
    try:
        category = ConfirmationClass(confirmation_class)
    except ValueError as exc:
        choices = ", ".join(item.value for item in ConfirmationClass)
        raise WorkflowError(
            f"Unknown confirmation class; choose one of: {choices}"
        ) from exc
    normalized_command = tuple(str(item) for item in command)
    if category == ConfirmationClass.PROVIDER:
        _validate_provider_command(project_paths.repository_root, normalized_command)
    elif normalized_command:
        raise WorkflowError(
            "Only provider confirmations may bind an executable command."
        )
    displayed, input_digest = _digest_files(
        project_paths.repository_root, tuple(inputs)
    )
    command_digest = _command_digest(normalized_command)
    task_relative = task_dir.relative_to(project_paths.repository_root).as_posix()
    identity = {
        "task_dir": task_relative,
        "action_id": action_id,
        "confirmation_class": category.value,
        "input_digest": input_digest,
        "command_digest": command_digest,
    }
    action_digest = hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return ActionBinding(
        action_id=action_id,
        confirmation_class=category,
        inputs=displayed,
        input_digest=input_digest,
        command=normalized_command,
        command_digest=command_digest,
        action_digest=action_digest,
    )


class SkillWorkflow:
    """Protect side effects without deciding which production stage is current."""

    def __init__(
        self,
        *,
        project_paths: ProjectPaths,
        task_dir: Path,
        command_runner: CommandRunner | None = None,
    ) -> None:
        self.project_paths = project_paths
        self.task_dir = task_dir.expanduser().resolve()
        self.command_runner = command_runner or subprocess.run

    @classmethod
    def resolve(
        cls,
        *,
        task: str | None = None,
        task_dir: str | Path | None = None,
        start: str | Path | None = None,
    ) -> "SkillWorkflow":
        paths = ProjectPaths.resolve(start)
        return cls(
            project_paths=paths,
            task_dir=resolve_task_dir(paths, task=task, task_dir=task_dir),
        )

    def bind(
        self,
        *,
        action_id: str,
        confirmation_class: str | ConfirmationClass,
        inputs: Sequence[str | Path] = (),
        command: Sequence[str] = (),
    ) -> ActionBinding:
        return bind_action(
            self.project_paths,
            self.task_dir,
            action_id=action_id,
            confirmation_class=confirmation_class,
            inputs=inputs,
            command=command,
        )

    def _events(self) -> tuple[dict[str, Any], ...]:
        try:
            return load_events(self.task_dir)
        except WorkflowEventError as exc:
            raise WorkflowError(str(exc)) from exc

    @staticmethod
    def _decision_for(
        events: Sequence[dict[str, Any]], binding: ActionBinding
    ) -> dict[str, Any] | None:
        for event in reversed(events):
            payload = event.get("payload")
            if (
                event.get("action_id") == binding.action_id
                and event.get("input_digest") == binding.input_digest
                and event.get("event") in {"decision_approved", "decision_rejected"}
                and isinstance(payload, dict)
                and payload.get("action_digest") == binding.action_digest
            ):
                return event
        return None

    @staticmethod
    def _binding_consumed(
        events: Sequence[dict[str, Any]], binding: ActionBinding
    ) -> bool:
        return any(
            event.get("event") == "provider_authorization_consumed"
            and event.get("payload", {}).get("action_digest") == binding.action_digest
            for event in events
        )

    def inspect(self, binding: ActionBinding | None = None) -> dict[str, Any]:
        events = self._events()
        result: dict[str, Any] = {
            "task": self.task_dir.name,
            "task_dir": self.task_dir.relative_to(
                self.project_paths.repository_root
            ).as_posix(),
            "routing_owner": "SKILL.md",
            "event_count": len(events),
        }
        if binding is None:
            return result
        decision = self._decision_for(events, binding)
        consumed = self._binding_consumed(events, binding)
        result.update(
            {
                "action": binding.to_dict(),
                "decision": (
                    "unrecorded"
                    if decision is None
                    else (
                        "approved"
                        if decision.get("event") == "decision_approved"
                        else "rejected"
                    )
                ),
                "authorization_consumed": consumed,
            }
        )
        return result

    def decide(self, *, approved: bool, binding: ActionBinding) -> dict[str, Any]:
        if (
            approved
            and binding.confirmation_class == ConfirmationClass.PROVIDER
            and self._binding_consumed(self._events(), binding)
        ):
            raise WorkflowError(
                "The exact provider action was already attempted; use a new "
                "attempt action ID."
            )
        return append_event(
            self.task_dir,
            event="decision_approved" if approved else "decision_rejected",
            action_id=binding.action_id,
            input_digest=binding.input_digest,
            payload={
                "confirmation_class": binding.confirmation_class.value,
                "action_digest": binding.action_digest,
                "command_digest": binding.command_digest,
            },
        )

    def execute_provider(
        self,
        *,
        binding: ActionBinding,
        allow_provider: bool,
    ) -> dict[str, Any]:
        if binding.confirmation_class != ConfirmationClass.PROVIDER:
            raise WorkflowError("Only a provider action can be executed here.")
        if not allow_provider:
            raise WorkflowError(
                "Provider execution requires explicit --allow-provider."
            )
        events = self._events()
        decision = self._decision_for(events, binding)
        if decision is None or decision.get("event") != "decision_approved":
            raise WorkflowError("The exact provider action has no current approval.")
        authorization_event_id = str(decision.get("event_id", ""))
        if self._binding_consumed(events, binding):
            raise WorkflowError(
                "The exact provider authorization was already consumed."
            )
        try:
            claim_provider_authorization(
                self.task_dir,
                action_id=binding.action_id,
                input_digest=binding.input_digest,
                action_digest=binding.action_digest,
                command_digest=binding.command_digest,
                authorization_event_id=authorization_event_id,
            )
        except WorkflowEventError as exc:
            raise WorkflowError(str(exc)) from exc
        completed = self.command_runner(
            list(binding.command),
            cwd=self.project_paths.repository_root,
            check=False,
            capture_output=True,
            text=True,
        )
        append_event(
            self.task_dir,
            event=(
                "provider_action_completed"
                if completed.returncode == 0
                else "action_failed"
            ),
            action_id=binding.action_id,
            input_digest=binding.input_digest,
            payload={
                "confirmation_class": ConfirmationClass.PROVIDER.value,
                "action_digest": binding.action_digest,
                "command_digest": binding.command_digest,
                "authorization_event_id": authorization_event_id,
                "exit_code": completed.returncode,
            },
        )
        stdout = completed.stdout.strip()
        stderr = completed.stderr.strip()
        try:
            output: Any = json.loads(stdout) if stdout else {}
        except json.JSONDecodeError:
            output = {"stdout": stdout}
        if completed.returncode != 0:
            detail = (stderr or stdout or "no command output")[:2000]
            raise WorkflowError(
                "Provider action failed with exit code "
                f"{completed.returncode}: {detail}"
            )
        return {
            "action_id": binding.action_id,
            "action_digest": binding.action_digest,
            "exit_code": completed.returncode,
            "output": output,
            **({"stderr": stderr} if stderr else {}),
        }
