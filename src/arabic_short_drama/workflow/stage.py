"""Shared helpers for stage drivers."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from arabic_short_drama.workflow.model import (
    ActionKind,
    StageAssessment,
    WorkflowAction,
    WorkflowState,
)
from arabic_short_drama.workflow.runtime import WorkflowContext


class StageDriver(Protocol):
    stage_id: str
    title: str
    playbook: str

    def assess(self, context: WorkflowContext) -> StageAssessment: ...


class BaseStage:
    stage_id = ""
    title = ""
    playbook = ""

    def action(
        self,
        context: WorkflowContext,
        *,
        action_id: str,
        kind: ActionKind,
        summary: str,
        reason_code: str,
        inputs: tuple[Path, ...] = (),
        outputs: tuple[Path, ...] = (),
        command: tuple[str, ...] = (),
        human_confirmation_class: str | None = None,
        safe_to_execute: bool = False,
        metadata: dict[str, object] | None = None,
    ) -> WorkflowAction:
        return WorkflowAction(
            action_id=action_id,
            stage=self.stage_id,
            kind=kind,
            summary=summary,
            reason_code=reason_code,
            playbook=self.playbook,
            input_digest=context.digest_paths(*inputs),
            inputs=tuple(context.display_path(path) for path in inputs),
            outputs=tuple(context.display_path(path) for path in outputs),
            command=command,
            human_confirmation_class=human_confirmation_class,
            safe_to_execute=safe_to_execute,
            metadata=dict(metadata or {}),
        )

    def passed(
        self,
        *,
        gates=(),
        details: dict[str, object] | None = None,
    ) -> StageAssessment:
        return StageAssessment(
            stage=self.stage_id,
            title=self.title,
            state=WorkflowState.PASSED,
            reason_code="STAGE_GATES_PASS",
            message=f"{self.title} passed all current gates.",
            playbook=self.playbook,
            gates=tuple(gates),
            details=dict(details or {}),
        )

    def stopped(
        self,
        *,
        state: WorkflowState,
        reason_code: str,
        message: str,
        action: WorkflowAction,
        gates=(),
        details: dict[str, object] | None = None,
    ) -> StageAssessment:
        return StageAssessment(
            stage=self.stage_id,
            title=self.title,
            state=state,
            reason_code=reason_code,
            message=message,
            playbook=self.playbook,
            gates=tuple(gates),
            next_action=action,
            details=dict(details or {}),
        )
