"""Stage 3: final Storyboard direction and validation."""

from __future__ import annotations

from arabic_short_drama.workflow.model import ActionKind, WorkflowState
from arabic_short_drama.workflow.runtime import WorkflowContext
from arabic_short_drama.workflow.stage import BaseStage


class StoryboardStage(BaseStage):
    stage_id = "storyboard"
    title = "Storyboard"
    playbook = "skills/previsualize-cinematography/PLAYBOOK.md"

    def assess(self, context: WorkflowContext):
        screenplay = context.task_dir / "screenplay-writer" / "screenplay.md"
        plan = (
            context.task_dir
            / "direct-production-design"
            / "production-design-plan.json"
        )
        catalog = context.asset_catalog
        storyboard_contract = (
            context.repository_root
            / "skills/previsualize-cinematography/references/"
            / "storyboard-contract.md"
        )
        storyboard = (
            context.task_dir
            / "previsualize-cinematography"
            / "storyboard.md"
        )
        if not storyboard.is_file():
            action = self.action(
                context,
                action_id="storyboard.author",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    "Author the final Storyboard in the declared narration mode; "
                    "for narration, stage silent visual drama around the sole "
                    "external narrator's phrase and reaction rhythm."
                ),
                reason_code="STORYBOARD_MISSING",
                inputs=(storyboard_contract, screenplay, plan, catalog),
                outputs=(storyboard,),
                metadata={
                    "narration_authoring": (
                        "coverage_follows_silent_action_reaction_and_narrator_"
                        "phrase_boundaries_not_character_speaker_turns"
                    )
                },
            )
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="STORYBOARD_MISSING",
                message="Released production design is ready for Storyboard direction.",
                action=action,
            )
        gate = context.run_gate(
            "storyboard",
            "skills/previsualize-cinematography/scripts/validate_storyboard.py",
            "--task-dir",
            context.task_relative,
        )
        if gate.status != "PASS":
            action = self.action(
                context,
                action_id="storyboard.revise",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Revise storyboard.md against the complete gate failure.",
                reason_code="STORYBOARD_GATE_FAILED",
                inputs=(storyboard_contract, screenplay, plan, catalog, storyboard),
                outputs=(storyboard,),
                metadata={"gate_error": gate.details},
            )
            return self.stopped(
                state=WorkflowState.FAILED,
                reason_code="STORYBOARD_GATE_FAILED",
                message="The Storyboard is not released for Segment compilation.",
                action=action,
                gates=(gate,),
            )
        return self.passed(gates=(gate,))
