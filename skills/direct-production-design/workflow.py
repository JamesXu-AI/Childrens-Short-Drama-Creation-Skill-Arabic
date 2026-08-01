"""Stage 2: Prompt-driven production-design decisions and asset execution."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from arabic_short_drama.workflow.model import (
    ActionKind,
    StageAssessment,
    WorkflowState,
)
from arabic_short_drama.workflow.runtime import WorkflowContext
from arabic_short_drama.workflow.stage import BaseStage

BUILD_SCRIPT = (
    "skills/direct-production-design/scripts/build_initial_production_design.py"
)
REFERENCE_ROOT = Path("skills/direct-production-design/references")
IMAGE_DECISION_FLAGS = frozenset(
    {
        "--codex-reuse-asset",
        "--codex-regenerate-visual-asset",
        "--codex-accept-generated-visual-asset",
        "--codex-reject-generated-visual-asset",
    }
)
VOICE_DECISION_FLAGS = frozenset({"--preview-index"})


def _event_result(event: dict[str, Any]) -> dict[str, Any]:
    payload = event.get("payload", {})
    result = payload.get("result", {}) if isinstance(payload, dict) else {}
    return result if isinstance(result, dict) else {}


def _event_token(event: dict[str, Any]) -> str:
    return str(event.get("event_id", "event")).replace("-", "")[:16]


def _decision_arguments(
    event: dict[str, Any], *, allowed_flags: frozenset[str]
) -> tuple[str, ...]:
    payload = event.get("payload", {})
    raw = payload.get("result") if isinstance(payload, dict) else None
    try:
        decision = json.loads(raw) if isinstance(raw, str) else None
    except json.JSONDecodeError as exc:
        raise ValueError("Codex decision is not valid JSON") from exc
    rows = decision.get("arguments") if isinstance(decision, dict) else None
    if set(decision or {}) != {"arguments"} or not isinstance(rows, list) or not rows:
        raise ValueError("Codex must return one non-empty arguments list")
    arguments: list[str] = []
    for row in rows:
        if (
            not isinstance(row, list)
            or len(row) != 2
            or row[0] not in allowed_flags
            or not isinstance(row[1], str)
            or not row[1]
        ):
            raise ValueError("Every decision must be one allowed [flag, value] pair")
        arguments.extend((row[0], row[1]))
    return tuple(arguments)


class ProductionDesignStage(BaseStage):
    stage_id = "production-design"
    title = "Assets and voices"
    playbook = "skills/direct-production-design/PLAYBOOK.md"

    def _prompt(self, context: WorkflowContext, name: str) -> Path:
        return context.repository_root / REFERENCE_ROOT / name

    def _repair(
        self,
        context: WorkflowContext,
        *,
        story: Path,
        screenplay: Path,
        plan: Path,
        catalog: Path,
        error: Any,
        suffix: str,
    ) -> StageAssessment:
        prompt = self._prompt(context, "production-design-repair.md")
        action = self.action(
            context,
            action_id=f"production-design.repair.{suffix}",
            kind=ActionKind.CODEX_WORK_ORDER,
            summary="Use the repair Prompt to fix the owning asset authority.",
            reason_code="PRODUCTION_DESIGN_REPAIR_REQUIRED",
            inputs=(prompt, story, screenplay, plan, catalog),
            outputs=(plan, catalog),
            metadata={"error": error},
        )
        return self.stopped(
            state=WorkflowState.FAILED,
            reason_code="PRODUCTION_DESIGN_REPAIR_REQUIRED",
            message="Codex must judge which asset authority needs repair.",
            action=action,
        )

    def _decision_step(
        self,
        context: WorkflowContext,
        *,
        source_event: dict[str, Any],
        prompt: Path,
        plan: Path,
        catalog: Path,
        script: str,
        command_prefix: tuple[str, ...],
        allowed_flags: frozenset[str],
        summary: str,
        review_inputs: tuple[Path, ...] = (),
        outputs: tuple[Path, ...] | None = None,
    ) -> tuple[dict[str, Any] | None, StageAssessment | None]:
        token = _event_token(source_event)
        review = self.action(
            context,
            action_id=f"production-design.review.{token}",
            kind=ActionKind.CODEX_WORK_ORDER,
            summary=summary,
            reason_code="ASSET_PROMPT_REVIEW_REQUIRED",
            inputs=(prompt, plan, *review_inputs),
            outputs=(),
            metadata={
                "source_result": _event_result(source_event),
                "result_format": {
                    "arguments": [[sorted(allowed_flags)[0], "VALUE"]]
                },
            },
        )
        decision = context.action_completed(review.action_id, review.input_digest)
        if decision is None:
            return None, self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="ASSET_PROMPT_REVIEW_REQUIRED",
                message="The current asset decision requires Codex Prompt judgment.",
                action=review,
            )
        try:
            arguments = _decision_arguments(
                decision,
                allowed_flags=allowed_flags,
            )
        except ValueError as exc:
            invalid = self.action(
                context,
                action_id=review.action_id,
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    "Correct the Prompt result; return only allowed command arguments."
                ),
                reason_code="ASSET_PROMPT_RESULT_INVALID",
                inputs=(prompt, plan, *review_inputs),
                outputs=(),
                metadata={
                    "source_result": _event_result(source_event),
                    "error": str(exc),
                },
            )
            return None, self.stopped(
                state=WorkflowState.FAILED,
                reason_code="ASSET_PROMPT_RESULT_INVALID",
                message=str(exc),
                action=invalid,
            )

        execute = self.action(
            context,
            action_id=f"production-design.execute.{_event_token(decision)}",
            kind=ActionKind.PROVIDER_ACTION,
            summary="Execute exactly the command arguments selected by Codex.",
            reason_code="CODEX_ASSET_DECISION_READY",
            inputs=(prompt, plan, *review_inputs),
            outputs=outputs or (catalog,),
            command=context.public_command(
                script,
                *command_prefix,
                *arguments,
            ),
        )
        completed = context.action_completed(execute.action_id, execute.input_digest)
        if completed is None:
            return None, self.stopped(
                state=WorkflowState.WAITING_FOR_PROVIDER,
                reason_code="CODEX_ASSET_DECISION_READY",
                message="Codex made the decision; its bounded execution is ready.",
                action=execute,
            )
        return completed, None

    def _voice_step(
        self,
        context: WorkflowContext,
        *,
        story: Path,
        screenplay: Path,
        plan: Path,
        catalog: Path,
        task_arg: str,
        gate,
    ) -> StageAssessment:
        script = (
            "skills/direct-production-design/scripts/"
            "generate_elevenlabs_role_voices.py"
        )
        prompt = self._prompt(context, "voice-preview-review.md")
        inspect = self.action(
            context,
            action_id="production-design.inspect-role-voices",
            kind=ActionKind.LOCAL_COMMAND,
            summary="Find the next speaking role needing a reviewed voice.",
            reason_code="ROLE_VOICE_INSPECTION_REQUIRED",
            inputs=(prompt, plan, catalog),
            command=context.public_command(script, "--task-dir", task_arg, "--inspect"),
            safe_to_execute=True,
        )
        inspected = context.action_completed(inspect.action_id, inspect.input_digest)
        if inspected is None:
            return self.stopped(
                state=WorkflowState.READY,
                reason_code="ROLE_VOICE_INSPECTION_REQUIRED",
                message="Voice inspection is ready; it makes no casting decision.",
                action=inspect,
                gates=(gate,),
            )
        result = _event_result(inspected)
        entity_id = result.get("entity_id")
        if result.get("status") != "PREVIEW_REQUIRED" or not isinstance(
            entity_id, str
        ):
            return self._repair(
                context,
                story=story,
                screenplay=screenplay,
                plan=plan,
                catalog=catalog,
                error=result,
                suffix="voice-inspection",
            )

        preview_root = (
            context.task_dir
            / ".pending"
            / "direct-production-design"
            / "voice-previews"
            / f"{entity_id}-{_event_token(inspected)}"
        )
        selection = preview_root / "selection.json"
        preview_paths = tuple(
            preview_root / f"{entity_id}-candidate-{index}.mp3"
            for index in (1, 2, 3)
        )
        preview = self.action(
            context,
            action_id=f"production-design.preview-role-voice.{_event_token(inspected)}",
            kind=ActionKind.PROVIDER_ACTION,
            summary=f"Generate three Voice Design previews for {entity_id}.",
            reason_code="ROLE_VOICE_PREVIEWS_REQUIRED",
            inputs=(prompt, plan, catalog),
            outputs=(*preview_paths, selection),
            command=context.public_command(
                script,
                "--task-dir",
                task_arg,
                "--preview-only",
                "--entity-id",
                entity_id,
                "--preview-dir",
                context.display_path(preview_root),
            ),
        )
        previewed = context.action_completed(preview.action_id, preview.input_digest)
        if previewed is None:
            return self.stopped(
                state=WorkflowState.WAITING_FOR_PROVIDER,
                reason_code="ROLE_VOICE_PREVIEWS_REQUIRED",
                message="The role is ready for three bounded voice previews.",
                action=preview,
                gates=(gate,),
            )

        completed, stopped = self._decision_step(
            context,
            source_event=previewed,
            prompt=prompt,
            plan=plan,
            catalog=catalog,
            script=script,
            command_prefix=(
                "--task-dir",
                task_arg,
                "--select-preview",
                context.display_path(selection),
            ),
            allowed_flags=VOICE_DECISION_FLAGS,
            summary=f"Listen to all three {entity_id} previews and select one.",
            review_inputs=(selection, *preview_paths),
            outputs=(
                catalog,
                selection,
                context.repository_root
                / "workspace"
                / "assets"
                / "characters"
                / entity_id
                / "voice.wav",
            ),
        )
        if stopped is not None:
            return stopped
        return self._repair(
            context,
            story=story,
            screenplay=screenplay,
            plan=plan,
            catalog=catalog,
            error=_event_result(completed or {}),
            suffix="voice-selection",
        )

    def assess(self, context: WorkflowContext):
        story = context.task_dir / "story.md"
        screenplay = context.task_dir / "screenplay-writer" / "screenplay.md"
        plan = (
            context.task_dir
            / "direct-production-design"
            / "production-design-plan.json"
        )
        catalog = context.asset_catalog
        task_arg = context.task_relative
        author_prompt = self._prompt(context, "production-design-authoring.md")
        semantic_prompt = self._prompt(context, "asset-semantic-reuse-review.md")
        visual_prompt = self._prompt(context, "generated-visual-review.md")
        contract = (
            context.repository_root
            / "skills/direct-production-design/scripts/production_design/contract.py"
        )

        if not plan.is_file():
            action = self.action(
                context,
                action_id="production-design.author-plan",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    "Use the authoring Prompt to create the production-design plan."
                ),
                reason_code="PRODUCTION_DESIGN_PLAN_MISSING",
                inputs=(author_prompt, contract, story, screenplay),
                outputs=(plan,),
            )
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="PRODUCTION_DESIGN_PLAN_MISSING",
                message="The production-design plan needs Codex design judgment.",
                action=action,
            )

        inspect = self.action(
            context,
            action_id="production-design.inspect-semantic-reuse",
            kind=ActionKind.LOCAL_COMMAND,
            summary="Discover same-type candidates without judging them.",
            reason_code="SEMANTIC_REUSE_INSPECTION_REQUIRED",
            inputs=(semantic_prompt, plan),
            command=context.public_command(
                BUILD_SCRIPT,
                "--task-dir",
                task_arg,
                "--inspect-semantic-reuse",
            ),
            safe_to_execute=True,
            metadata={"asset_catalog": context.display_path(catalog)},
        )
        current = context.action_completed(inspect.action_id, inspect.input_digest)
        if current is None:
            return self.stopped(
                state=WorkflowState.READY,
                reason_code="SEMANTIC_REUSE_INSPECTION_REQUIRED",
                message="Candidate discovery is ready; it makes no semantic decision.",
                action=inspect,
            )

        result = _event_result(current)
        if result.get("uncatalogued_exact_path_matches"):
            return self._repair(
                context,
                story=story,
                screenplay=screenplay,
                plan=plan,
                catalog=catalog,
                error=result,
                suffix=_event_token(current),
            )

        if result.get("status") == "PASS" and (
            not catalog.is_file() or result.get("generated_visual_state_path")
        ):
            build = self.action(
                context,
                action_id="production-design.build-assets",
                kind=ActionKind.PROVIDER_ACTION,
                summary="Build unresolved assets from the Codex-authored plan.",
                reason_code="ASSET_CATALOG_BUILD_REQUIRED",
                inputs=(author_prompt, plan),
                outputs=(catalog,),
                command=context.public_command(
                    BUILD_SCRIPT,
                    "--task-dir",
                    task_arg,
                    "--max-workers",
                    "4",
                ),
            )
            built = context.action_completed(build.action_id, build.input_digest)
            if built is None:
                return self.stopped(
                    state=WorkflowState.WAITING_FOR_PROVIDER,
                    reason_code="ASSET_CATALOG_BUILD_REQUIRED",
                    message="The plan is ready for one bounded asset build.",
                    action=build,
                )
            current = built

        for _ in range(8):
            result = _event_result(current)
            status = result.get("status")
            if status == "PASS":
                break
            if status in {"REVIEW_REQUIRED", "REGENERATION_REQUIRED"}:
                is_semantic = bool(result.get("candidates"))
                prompt = semantic_prompt if is_semantic else visual_prompt
                summary = (
                    "Judge one reuse-or-regenerate result per target."
                    if is_semantic
                    else "Inspect candidate state and choose the next image decisions."
                )
                current, stopped = self._decision_step(
                    context,
                    source_event=current,
                    prompt=prompt,
                    plan=plan,
                    catalog=catalog,
                    script=BUILD_SCRIPT,
                    command_prefix=(
                        "--task-dir",
                        task_arg,
                        "--max-workers",
                        "4",
                    ),
                    allowed_flags=IMAGE_DECISION_FLAGS,
                    summary=summary,
                )
                if stopped is not None:
                    return stopped
                continue
            return self._repair(
                context,
                story=story,
                screenplay=screenplay,
                plan=plan,
                catalog=catalog,
                error=result,
                suffix=_event_token(current),
            )
        else:
            return self._repair(
                context,
                story=story,
                screenplay=screenplay,
                plan=plan,
                catalog=catalog,
                error="asset decision chain exceeded its bounded attempts",
                suffix="attempt-limit",
            )

        gate = context.run_gate(
            "production-design",
            "skills/direct-production-design/scripts/validate_production_design.py",
            "--task-dir",
            task_arg,
        )
        if gate.status == "PASS":
            return self.passed(gates=(gate,))

        error = str(gate.details.get("error", ""))
        if any(
            marker in error.casefold()
            for marker in ("voice", "elevenlabs", "speaker")
        ):
            return self._voice_step(
                context,
                story=story,
                screenplay=screenplay,
                plan=plan,
                catalog=catalog,
                task_arg=task_arg,
                gate=gate,
            )

        return self._repair(
            context,
            story=story,
            screenplay=screenplay,
            plan=plan,
            catalog=catalog,
            error=gate.details,
            suffix="gate",
        )
