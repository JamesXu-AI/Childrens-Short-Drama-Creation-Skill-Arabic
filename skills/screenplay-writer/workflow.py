"""Stage 1: story intake and screenplay release."""

from __future__ import annotations

import json

from arabic_short_drama.core.project_domain import (
    NARRATION_MODES,
    NARRATION_ONLY_MODE,
)
from arabic_short_drama.workflow.model import ActionKind, WorkflowState
from arabic_short_drama.workflow.runtime import WorkflowContext
from arabic_short_drama.workflow.stage import BaseStage

NARRATION_REVIEW_DIMENSIONS = (
    "story_fidelity",
    "causal_information_order",
    "line_visual_beat_function",
    "arabic_oral_naturalness",
    "narrator_perspective_and_arc",
    "nonredundancy_and_speakability",
)


def _narration_review_decision(event: dict[str, object]) -> bool:
    payload = event.get("payload")
    raw = payload.get("result") if isinstance(payload, dict) else None
    try:
        decision = json.loads(raw) if isinstance(raw, str) else None
    except json.JSONDecodeError as exc:
        raise ValueError("Narration review result is not valid JSON") from exc
    expected_keys = {"result", *NARRATION_REVIEW_DIMENSIONS}
    if not isinstance(decision, dict) or set(decision) != expected_keys:
        raise ValueError(
            "Narration review must return the complete dramaturgy receipt"
        )
    results = [decision.get(field) for field in NARRATION_REVIEW_DIMENSIONS]
    if any(result not in {"PASS", "FAIL"} for result in results):
        raise ValueError("Narration review dimensions must be PASS or FAIL")
    if decision.get("result") == "APPROVED" and all(
        result == "PASS" for result in results
    ):
        return True
    if decision.get("result") == "REVISE" and any(
        result == "FAIL" for result in results
    ):
        return False
    raise ValueError(
        "Narration APPROVED requires all PASS; REVISE requires at least one FAIL"
    )


class ScreenplayStage(BaseStage):
    stage_id = "screenplay"
    title = "Intake and screenplay"
    playbook = "skills/screenplay-writer/PLAYBOOK.md"

    def assess(self, context: WorkflowContext):
        story = context.task_dir / "story.md"
        screenplay = context.task_dir / "screenplay-writer" / "screenplay.md"
        narration_authoring_prompt = (
            context.repository_root
            / "skills/screenplay-writer/references/prompts/"
            / "story_to_narration_screenplay_gen.md"
        )
        dialogue_authoring_prompt = (
            context.repository_root
            / "skills/screenplay-writer/references/prompts/"
            / "story_to_character_dialogue_screenplay_gen.md"
        )
        narration_review_prompt = (
            context.repository_root
            / "skills/screenplay-writer/references/prompts/"
            / "narration_dramaturgy_review.md"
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

        narration_mode = story_gate.details.get("narration_mode")
        if narration_mode not in NARRATION_MODES:
            action = self.action(
                context,
                action_id="screenplay.repair-story-gate-evidence",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Restore the validated story narration-mode evidence.",
                reason_code="STORY_GATE_EVIDENCE_INVALID",
                inputs=(story,),
                outputs=(story,),
                metadata={"story_gate": story_gate.to_dict()},
            )
            return self.stopped(
                state=WorkflowState.FAILED,
                reason_code="STORY_GATE_EVIDENCE_INVALID",
                message="The story gate did not expose a valid Narration Mode.",
                action=action,
                gates=(story_gate,),
            )
        is_narration = narration_mode == NARRATION_ONLY_MODE
        authoring_prompt = (
            narration_authoring_prompt
            if is_narration
            else dialogue_authoring_prompt
        )

        if not screenplay.is_file():
            action = self.action(
                context,
                action_id="screenplay.author-screenplay",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    "Adapt the validated story with the dedicated narration "
                    "screenplay prompt; one external narrator owns all speech "
                    "and characters perform the drama silently."
                    if is_narration
                    else "Adapt the validated story with the dedicated "
                    "character-dialogue screenplay prompt."
                ),
                reason_code="SCREENPLAY_MISSING",
                inputs=(story, authoring_prompt, screenplay_contract),
                outputs=(screenplay,),
                metadata={
                    "narration_mode": narration_mode,
                    "prompt_route": (
                        "dedicated_narration_authoring"
                        if is_narration
                        else "dedicated_character_dialogue_authoring"
                    ),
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
        if not is_narration:
            return self.passed(gates=gates)

        review_inputs = (
            story,
            screenplay,
            narration_review_prompt,
            narration_authoring_prompt,
            screenplay_contract,
        )
        review = self.action(
            context,
            action_id="screenplay.review-narration",
            kind=ActionKind.CODEX_WORK_ORDER,
            summary=(
                "Independently review every narrator Line against the story, "
                "dramatic information order, visual beat, and spoken Arabic."
            ),
            reason_code="NARRATION_DRAMATURGY_REVIEW_REQUIRED",
            inputs=review_inputs,
            metadata={
                "result_format": {
                    "result": "APPROVED|REVISE",
                    **{
                        dimension: "PASS|FAIL"
                        for dimension in NARRATION_REVIEW_DIMENSIONS
                    },
                },
                "creative_text_authority": "screenplay.md",
                "review_scope": "every_external_voiceover_line",
            },
        )
        completed = context.action_completed(review.action_id, review.input_digest)
        if completed is None:
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="NARRATION_DRAMATURGY_REVIEW_REQUIRED",
                message=(
                    "The structurally valid narration screenplay requires an "
                    "independent dramaturgy and Arabic-orality review."
                ),
                action=review,
                gates=gates,
            )
        try:
            approved = _narration_review_decision(completed)
        except ValueError as exc:
            invalid = self.action(
                context,
                action_id=review.action_id,
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Repeat the narration review with the exact receipt.",
                reason_code="NARRATION_DRAMATURGY_REVIEW_INVALID",
                inputs=review_inputs,
                metadata={"error": str(exc), **review.metadata},
            )
            return self.stopped(
                state=WorkflowState.FAILED,
                reason_code="NARRATION_DRAMATURGY_REVIEW_INVALID",
                message=str(exc),
                action=invalid,
                gates=gates,
            )
        if not approved:
            completed_payload = completed.get("payload")
            review_receipt = (
                completed_payload.get("result")
                if isinstance(completed_payload, dict)
                else None
            )
            revise = self.action(
                context,
                action_id=(
                    "screenplay.revise-narration."
                    + str(completed.get("event_id", "review")).replace("-", "")[:16]
                ),
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    "Revise only the failed narration dramaturgy dimensions in "
                    "the canonical screenplay, then rerun all screenplay gates."
                ),
                reason_code="NARRATION_DRAMATURGY_REVISION_REQUIRED",
                inputs=review_inputs,
                outputs=(screenplay,),
                metadata={
                    "review_receipt": review_receipt,
                    "single_content_authority": "screenplay.md",
                    "forbid_narration_sidecar": True,
                },
            )
            return self.stopped(
                state=WorkflowState.FAILED,
                reason_code="NARRATION_DRAMATURGY_REVISION_REQUIRED",
                message="The narration screenplay failed independent review.",
                action=revise,
                gates=gates,
            )
        return self.passed(
            gates=gates,
            details={"narration_dramaturgy_review": "APPROVED"},
        )
