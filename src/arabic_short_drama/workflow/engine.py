"""Deterministic stage routing, action execution, and resumable decisions."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.workflow.decisions import append_event
from arabic_short_drama.workflow.model import (
    ActionKind,
    WorkflowAction,
    WorkflowSnapshot,
    WorkflowState,
)
from arabic_short_drama.workflow.registry import (
    StageRegistryError,
    load_stage_drivers,
)
from arabic_short_drama.workflow.runtime import GateExecutor, WorkflowContext
from arabic_short_drama.workflow.stage import StageDriver


class WorkflowError(RuntimeError):
    """Raised when the control plane cannot select or execute one safe action."""


TASK_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def initialize_task_dir(project_paths: ProjectPaths, *, task: str) -> Path:
    """Create one empty task boundary; story authorship remains a Codex work order."""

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
    """Resolve exactly one task without recursively searching the workspace."""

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
                "No task exists under workspace/tasks; create one task story.md first."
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


class WorkflowEngine:
    def __init__(
        self,
        *,
        project_paths: ProjectPaths,
        task_dir: Path,
        gate_executor: GateExecutor | None = None,
        stage_drivers: tuple[StageDriver, ...] | None = None,
    ) -> None:
        self.project_paths = project_paths
        self.task_dir = task_dir.expanduser().resolve()
        self.gate_executor = gate_executor
        try:
            self.stage_drivers = (
                load_stage_drivers(project_paths.repository_root)
                if stage_drivers is None
                else tuple(stage_drivers)
            )
        except StageRegistryError as exc:
            raise WorkflowError(str(exc)) from exc

    @classmethod
    def resolve(
        cls,
        *,
        task: str | None = None,
        task_dir: str | Path | None = None,
        start: str | Path | None = None,
        gate_executor: GateExecutor | None = None,
    ) -> "WorkflowEngine":
        paths = ProjectPaths.resolve(start)
        return cls(
            project_paths=paths,
            task_dir=resolve_task_dir(paths, task=task, task_dir=task_dir),
            gate_executor=gate_executor,
        )

    def _context(self) -> WorkflowContext:
        return WorkflowContext(
            project_paths=self.project_paths,
            task_dir=self.task_dir,
            gate_executor=self.gate_executor,
        )

    def inspect(self) -> WorkflowSnapshot:
        context = self._context()
        completed: list[str] = []
        for driver in self.stage_drivers:
            assessment = driver.assess(context)
            if assessment.state == WorkflowState.PASSED:
                completed.append(driver.stage_id)
                continue
            return WorkflowSnapshot(
                task=self.task_dir.name,
                task_dir=context.task_relative,
                state=assessment.state,
                current_stage=assessment.stage,
                reason_code=assessment.reason_code,
                message=assessment.message,
                completed_stages=tuple(completed),
                assessment=assessment,
                next_action=assessment.next_action,
            )
        return WorkflowSnapshot(
            task=self.task_dir.name,
            task_dir=context.task_relative,
            state=WorkflowState.COMPLETE,
            current_stage=None,
            reason_code="WORKFLOW_COMPLETE",
            message="All eight stages and final human acceptance are complete.",
            completed_stages=tuple(completed),
            assessment=None,
            next_action=None,
        )

    def _require_current_action(self, action_id: str | None) -> WorkflowAction:
        action = self.inspect().next_action
        if action is None:
            raise WorkflowError("The workflow has no pending action.")
        if action_id is not None and action.action_id != action_id:
            raise WorkflowError(
                f"Action is stale: expected {action.action_id}, received {action_id}."
            )
        return action

    def decide(
        self,
        *,
        approved: bool,
        action_id: str | None = None,
        reason: str | None = None,
    ) -> dict[str, Any]:
        action = self._require_current_action(action_id)
        if action.kind != ActionKind.HUMAN_CONFIRMATION:
            raise WorkflowError(
                f"{action.action_id} is {action.kind.value}, not a human gate."
            )
        payload: dict[str, Any] = {
            "stage": action.stage,
            "confirmation_class": action.human_confirmation_class,
        }
        if reason:
            payload["reason"] = reason
        return append_event(
            self.task_dir,
            event="decision_approved" if approved else "decision_rejected",
            action_id=action.action_id,
            input_digest=action.input_digest,
            payload=payload,
        )

    def complete_codex_action(
        self,
        *,
        result: str,
        action_id: str | None = None,
    ) -> dict[str, Any]:
        action = self._require_current_action(action_id)
        if action.kind != ActionKind.CODEX_WORK_ORDER:
            raise WorkflowError(
                f"{action.action_id} is {action.kind.value}, not a Codex work order."
            )
        payload: dict[str, Any] = {
            "stage": action.stage,
            "result": result,
        }
        return append_event(
            self.task_dir,
            event="codex_action_completed",
            action_id=action.action_id,
            input_digest=action.input_digest,
            payload=payload,
        )

    def execute_current(
        self,
        *,
        action_id: str | None = None,
        allow_provider: bool = False,
    ) -> dict[str, Any]:
        action = self._require_current_action(action_id)
        if action.kind == ActionKind.LOCAL_COMMAND:
            if not action.safe_to_execute:
                raise WorkflowError(
                    f"{action.action_id} is not marked safe for automatic execution."
                )
            event_name = "local_action_completed"
        elif action.kind == ActionKind.PROVIDER_ACTION:
            if not allow_provider:
                raise WorkflowError(
                    "Provider actions require explicit --allow-provider execution."
                )
            event_name = "provider_action_completed"
        else:
            raise WorkflowError(
                f"{action.action_id} cannot be executed as a command; "
                f"kind={action.kind.value}."
            )
        if not action.command:
            raise WorkflowError(f"{action.action_id} has no executable command.")
        authorization_event_id = action.metadata.get("authorization_event_id")
        if authorization_event_id:
            append_event(
                self.task_dir,
                event="provider_authorization_consumed",
                action_id=str(
                    action.metadata.get("authorization_action_id")
                    or action.action_id
                ),
                input_digest=action.input_digest,
                payload={
                    "stage": action.stage,
                    "provider_action_id": action.action_id,
                    "authorization_event_id": authorization_event_id,
                },
            )
        completed = subprocess.run(
            list(action.command),
            cwd=self.project_paths.repository_root,
            check=False,
            capture_output=True,
            text=True,
        )
        stdout = completed.stdout.strip()
        stderr = completed.stderr.strip()
        try:
            parsed = json.loads(stdout) if stdout else {}
            result: Any = parsed
        except json.JSONDecodeError:
            result = {"stdout": stdout}
        if not isinstance(result, dict):
            result = {"output": result}
        if stderr:
            result["stderr"] = stderr
        payload = {
            "stage": action.stage,
            "command": list(action.command),
            "exit_code": completed.returncode,
            "result": result,
        }
        if authorization_event_id:
            payload["authorization_event_id"] = str(authorization_event_id)
        append_event(
            self.task_dir,
            event=(event_name if completed.returncode == 0 else "action_failed"),
            action_id=action.action_id,
            input_digest=action.input_digest,
            payload=payload,
        )
        if completed.returncode != 0:
            raise WorkflowError(
                f"{action.action_id} failed with exit code {completed.returncode}: "
                f"{stderr or stdout}"
            )
        return payload

    def continue_local(self, *, max_actions: int = 20) -> dict[str, Any]:
        executed: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for _ in range(max_actions):
            snapshot = self.inspect()
            action = snapshot.next_action
            if (
                action is None
                or action.kind != ActionKind.LOCAL_COMMAND
                or not action.safe_to_execute
            ):
                return {
                    "executed": executed,
                    "snapshot": snapshot.to_dict(),
                }
            identity = (action.action_id, action.input_digest)
            if identity in seen:
                raise WorkflowError(
                    f"Workflow made no progress after {action.action_id}."
                )
            seen.add(identity)
            executed.append(self.execute_current(action_id=action.action_id))
        raise WorkflowError(
            f"Workflow exceeded the local-action limit ({max_actions})."
        )
