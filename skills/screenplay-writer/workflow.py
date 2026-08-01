"""Stage 1: story intake and screenplay release."""

from __future__ import annotations

from arabic_short_drama.workflow.model import ActionKind, WorkflowState
from arabic_short_drama.workflow.runtime import WorkflowContext
from arabic_short_drama.workflow.stage import BaseStage


class ScreenplayStage(BaseStage):
    stage_id = "screenplay"
    title = "Intake and screenplay"
    playbook = "skills/screenplay-writer/PLAYBOOK.md"

    def assess(self, context: WorkflowContext):
        story = context.task_dir / "story.md"
        screenplay = context.task_dir / "screenplay-writer" / "screenplay.md"
        authoring_prompt = (
            context.repository_root
            / "skills/screenplay-writer/references/prompts/"
            / "story_to_screenplay_gen.md"
        )
        screenplay_contract = (
            context.repository_root
            / "skills/screenplay-writer/references/"
            / "screenplay-segment-contract.md"
        )
        task_arg = context.task_relative

        if not story.is_file():
            action = self.action(
                context,
                action_id="screenplay.author-story",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Create the canonical story.md from the user's Story.",
                reason_code="STORY_MISSING",
                outputs=(story,),
                metadata={
                    "required_reference": (
                        "skills/screenplay-writer/references/"
                        "story-input-contract.md"
                    )
                },
            )
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="STORY_MISSING",
                message="The task has no canonical story.md.",
                action=action,
            )

        story_gate = context.run_gate(
            "story-input",
            "skills/screenplay-writer/scripts/task_input.py",
            "--task-dir",
            task_arg,
        )
        if story_gate.status != "PASS":
            action = self.action(
                context,
                action_id="screenplay.repair-story",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Repair story.md to satisfy the fixed input contract.",
                reason_code="STORY_GATE_FAILED",
                inputs=(story,),
                outputs=(story,),
                metadata={"gate_error": story_gate.details},
            )
            return self.stopped(
                state=WorkflowState.FAILED,
                reason_code="STORY_GATE_FAILED",
                message="story.md failed the intake gate.",
                action=action,
                gates=(story_gate,),
            )

        if not screenplay.is_file():
            action = self.action(
                context,
                action_id="screenplay.author-screenplay",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    "Adapt the validated story into the declared narration mode; "
                    "in narration, one external narrator owns all speech and "
                    "characters perform the drama silently."
                ),
                reason_code="SCREENPLAY_MISSING",
                inputs=(story, authoring_prompt, screenplay_contract),
                outputs=(screenplay,),
                metadata={
                    "narration_authoring": (
                        "adapt_language_to_one_external_narrator_and_rebuild_"
                        "character_exchange_as_silent_visual_drama"
                    )
                },
            )
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="SCREENPLAY_MISSING",
                message="The validated story is ready for screenplay authorship.",
                action=action,
                gates=(story_gate,),
            )

        screenplay_gate = context.run_gate(
            "screenplay-check",
            "skills/screenplay-writer/scripts/build_screenplay.py",
            "check",
            "--task-dir",
            task_arg,
        )
        role_gate = context.run_gate(
            "role-asset-scope",
            "skills/screenplay-writer/scripts/character_performance_map.py",
            "role-asset-scope",
            "--task-dir",
            task_arg,
        )
        gates = (story_gate, screenplay_gate, role_gate)
        failed = [gate for gate in gates if gate.status != "PASS"]
        if failed:
            action = self.action(
                context,
                action_id="screenplay.revise-screenplay",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Revise the screenplay against the reported gate failures.",
                reason_code="SCREENPLAY_GATE_FAILED",
                inputs=(story, authoring_prompt, screenplay_contract, screenplay),
                outputs=(screenplay,),
                metadata={
                    "failed_gates": [gate.to_dict() for gate in failed],
                },
            )
            return self.stopped(
                state=WorkflowState.FAILED,
                reason_code="SCREENPLAY_GATE_FAILED",
                message="The current screenplay is not released for asset work.",
                action=action,
                gates=gates,
            )
        return self.passed(gates=gates)
