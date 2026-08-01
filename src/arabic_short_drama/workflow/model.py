"""Workflow states and serializable control-plane results."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from arabic_short_drama.core.contract_ids import WORKFLOW_SNAPSHOT_CONTRACT


class WorkflowState(StrEnum):
    NOT_STARTED = "NOT_STARTED"
    READY = "READY"
    RUNNING = "RUNNING"
    WAITING_FOR_CODEX = "WAITING_FOR_CODEX"
    WAITING_FOR_HUMAN = "WAITING_FOR_HUMAN"
    WAITING_FOR_PROVIDER = "WAITING_FOR_PROVIDER"
    BLOCKED = "BLOCKED"
    FAILED = "FAILED"
    PASSED = "PASSED"
    STALE = "STALE"
    COMPLETE = "COMPLETE"


class ActionKind(StrEnum):
    CODEX_WORK_ORDER = "codex_work_order"
    HUMAN_CONFIRMATION = "human_confirmation"
    LOCAL_COMMAND = "local_command"
    PROVIDER_ACTION = "provider_action"
    COMPLETE = "complete"


@dataclass(frozen=True)
class GateResult:
    name: str
    status: str
    command: tuple[str, ...] = ()
    exit_code: int | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "status": self.status,
            "command": list(self.command),
            "exit_code": self.exit_code,
            "details": self.details,
        }


@dataclass(frozen=True)
class WorkflowAction:
    action_id: str
    stage: str
    kind: ActionKind
    summary: str
    reason_code: str
    playbook: str
    input_digest: str
    inputs: tuple[str, ...] = ()
    outputs: tuple[str, ...] = ()
    command: tuple[str, ...] = ()
    human_confirmation_class: str | None = None
    safe_to_execute: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "action_id": self.action_id,
            "stage": self.stage,
            "kind": self.kind.value,
            "summary": self.summary,
            "reason_code": self.reason_code,
            "playbook": self.playbook,
            "input_digest": self.input_digest,
            "inputs": list(self.inputs),
            "outputs": list(self.outputs),
            "command": list(self.command),
            "human_confirmation_class": self.human_confirmation_class,
            "safe_to_execute": self.safe_to_execute,
            "metadata": self.metadata,
        }


@dataclass(frozen=True)
class StageAssessment:
    stage: str
    title: str
    state: WorkflowState
    reason_code: str
    message: str
    playbook: str
    gates: tuple[GateResult, ...] = ()
    next_action: WorkflowAction | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "stage": self.stage,
            "title": self.title,
            "state": self.state.value,
            "reason_code": self.reason_code,
            "message": self.message,
            "playbook": self.playbook,
            "gates": [gate.to_dict() for gate in self.gates],
            "details": self.details,
        }


@dataclass(frozen=True)
class WorkflowSnapshot:
    task: str
    task_dir: str
    state: WorkflowState
    current_stage: str | None
    reason_code: str
    message: str
    completed_stages: tuple[str, ...]
    assessment: StageAssessment | None
    next_action: WorkflowAction | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract": WORKFLOW_SNAPSHOT_CONTRACT,
            "task": self.task,
            "task_dir": self.task_dir,
            "state": self.state.value,
            "current_stage": self.current_stage,
            "reason_code": self.reason_code,
            "message": self.message,
            "completed_stages": list(self.completed_stages),
            "assessment": (
                self.assessment.to_dict() if self.assessment is not None else None
            ),
            "next_action": (
                self.next_action.to_dict() if self.next_action is not None else None
            ),
        }
