"""Stage 4: audited Segment Prompts and bounded provider production."""

from __future__ import annotations

from arabic_short_drama.contracts.segment import (
    parse_segment_script,
    prompt_audit_path,
    require_prompt_audit,
    storyboard_segment_rows,
)
from arabic_short_drama.core.json_io import load_json_object
from arabic_short_drama.workflow.model import ActionKind, WorkflowState
from arabic_short_drama.workflow.runtime import WorkflowContext
from arabic_short_drama.workflow.stage import BaseStage


class VirtualProductionStage(BaseStage):
    stage_id = "virtual-production"
    title = "Segment production"
    playbook = "skills/virtual-production/PLAYBOOK.md"

    def _segment_ids(self, context: WorkflowContext) -> list[str]:
        return [
            str(row["segment_id"])
            for row in storyboard_segment_rows(context.task_dir)
        ]

    def _record(self, context: WorkflowContext, segment_id: str):
        path = (
            context.task_dir
            / ".pending"
            / "virtual-production"
            / "generation-segments"
            / segment_id
            / "production-record.json"
        )
        if not path.is_file():
            return path, None
        try:
            return path, load_json_object(path, label=f"{segment_id} record")
        except Exception as exc:
            return path, {"status": "INVALID", "error": str(exc)}

    def assess(self, context: WorkflowContext):
        storyboard = (
            context.task_dir
            / "previsualize-cinematography"
            / "storyboard.md"
        )
        prompt_root = (
            context.task_dir
            / ".pending"
            / "virtual-production"
            / "seedance-segment-scripts"
        )
        try:
            segment_ids = self._segment_ids(context)
        except Exception as exc:
            action = self.action(
                context,
                action_id="virtual-production.return-storyboard",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Return the invalid Segment plan to Storyboard ownership.",
                reason_code="STORYBOARD_SEGMENT_PLAN_INVALID",
                inputs=(storyboard,),
                outputs=(storyboard,),
                metadata={"error": str(exc)},
            )
            return self.stopped(
                state=WorkflowState.FAILED,
                reason_code="STORYBOARD_SEGMENT_PLAN_INVALID",
                message="The Storyboard cannot provide a valid Segment plan.",
                action=action,
            )
        prompt_paths = tuple(prompt_root / f"{item}.md" for item in segment_ids)
        missing = [path for path in prompt_paths if not path.is_file()]
        if missing:
            action = self.action(
                context,
                action_id="virtual-production.author-prompts",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Author the complete first set of Segment Prompts.",
                reason_code="SEGMENT_PROMPTS_MISSING",
                inputs=(storyboard,),
                outputs=prompt_paths,
                metadata={
                    "missing_segments": [path.stem for path in missing],
                },
            )
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="SEGMENT_PROMPTS_MISSING",
                message="One or more model-facing Segment Prompts are missing.",
                action=action,
                details={"segment_ids": segment_ids},
            )

        prompt_gate = context.run_gate(
            "segment-prompts",
            "skills/virtual-production/scripts/validate_segment_scripts.py",
            "validate",
            "--task-dir",
            context.task_relative,
        )
        if prompt_gate.status != "PASS":
            action = self.action(
                context,
                action_id="virtual-production.revise-prompts",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Revise the complete Segment Prompt set against the gate.",
                reason_code="SEGMENT_PROMPT_GATE_FAILED",
                inputs=(storyboard, *prompt_paths),
                outputs=prompt_paths,
                metadata={"gate_error": prompt_gate.details},
            )
            return self.stopped(
                state=WorkflowState.FAILED,
                reason_code="SEGMENT_PROMPT_GATE_FAILED",
                message="The complete Segment Prompt gate failed.",
                action=action,
                gates=(prompt_gate,),
                details={"segment_ids": segment_ids},
            )

        stale_audits: list[str] = []
        for segment_id in segment_ids:
            try:
                require_prompt_audit(
                    context.task_dir,
                    parse_segment_script(prompt_root / f"{segment_id}.md"),
                )
            except Exception:
                stale_audits.append(segment_id)
        if stale_audits:
            audit_outputs = tuple(
                prompt_audit_path(context.task_dir, segment_id)
                for segment_id in segment_ids
            )
            command = context.public_command(
                "skills/virtual-production/scripts/audit_segment_prompts.py",
                "--task-dir",
                context.task_relative,
                "--all",
            )
            action = self.action(
                context,
                action_id="virtual-production.audit-prompts",
                kind=ActionKind.LOCAL_COMMAND,
                summary="Create fresh independent audit records for all Prompts.",
                reason_code="PROMPT_AUDIT_MISSING_OR_STALE",
                inputs=(storyboard, *prompt_paths),
                outputs=audit_outputs,
                command=command,
                safe_to_execute=True,
                metadata={"stale_segments": stale_audits},
            )
            return self.stopped(
                state=WorkflowState.READY,
                reason_code="PROMPT_AUDIT_MISSING_OR_STALE",
                message="Prompt validation passed; independent audits are not current.",
                action=action,
                gates=(prompt_gate,),
                details={"segment_ids": segment_ids},
            )

        segment_states: list[dict[str, object]] = []
        for segment_id in segment_ids:
            record_path, record = self._record(context, segment_id)
            status = record.get("status") if isinstance(record, dict) else "MISSING"
            segment_states.append({"segment_id": segment_id, "status": status})
            if status == "GENERATED":
                continue
            if status == "PICTURE_GENERATED":
                source = record_path.parent / "seedance-source.mp4"
                video = record_path.parent / "video.mp4"
                picture_review = self.action(
                    context,
                    action_id=f"virtual-production.review-picture.{segment_id}",
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary=(
                        f"Review the immutable picture and last frame for {segment_id}."
                    ),
                    reason_code="SEGMENT_PICTURE_REVIEW_REQUIRED",
                    inputs=(record_path,),
                    metadata={
                        "segment_id": segment_id,
                        "source_video": context.display_path(source),
                        "allowed_results": ["NO_ISSUES", "ISSUES"],
                    },
                )
                review = context.action_completed(
                    picture_review.action_id,
                    picture_review.input_digest,
                )
                if review is None:
                    return self.stopped(
                        state=WorkflowState.WAITING_FOR_CODEX,
                        reason_code="SEGMENT_PICTURE_REVIEW_REQUIRED",
                        message=f"{segment_id} picture is ready for direct review.",
                        action=picture_review,
                        gates=(prompt_gate,),
                        details={"segments": segment_states},
                    )
                if review.get("payload", {}).get("result") != "NO_ISSUES":
                    action = self.action(
                        context,
                        action_id=f"virtual-production.repair-picture.{segment_id}",
                        kind=ActionKind.CODEX_WORK_ORDER,
                        summary=f"Route the observed {segment_id} picture defects.",
                        reason_code="SEGMENT_PICTURE_REVIEW_FAILED",
                        inputs=(record_path,),
                        outputs=(record_path,),
                        metadata={"review": review},
                    )
                    return self.stopped(
                        state=WorkflowState.FAILED,
                        reason_code="SEGMENT_PICTURE_REVIEW_FAILED",
                        message=f"{segment_id} picture did not receive NO_ISSUES.",
                        action=action,
                        gates=(prompt_gate,),
                        details={"segments": segment_states},
                    )
                action = self.action(
                    context,
                    action_id=f"virtual-production.complete-audio.{segment_id}",
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary=(
                        f"Inspect mouth windows and complete {segment_id} Arabic "
                        "dialogue replacement without regenerating picture."
                    ),
                    reason_code="SEGMENT_AUDIO_REQUIRED",
                    inputs=(record_path,),
                    outputs=(record_path, video),
                    metadata={
                        "segment_id": segment_id,
                        "entry_script": (
                            "skills/virtual-production/scripts/"
                            "build_segment_audio.py"
                        ),
                    },
                )
                return self.stopped(
                    state=WorkflowState.WAITING_FOR_CODEX,
                    reason_code="SEGMENT_AUDIO_REQUIRED",
                    message=f"{segment_id} has picture but not completed dubbed audio.",
                    action=action,
                    gates=(prompt_gate,),
                    details={"segments": segment_states},
                )
            if status not in {"MISSING", None}:
                action = self.action(
                    context,
                    action_id=f"virtual-production.recover.{segment_id}",
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary=f"Recover or route the invalid {segment_id} attempt.",
                    reason_code="SEGMENT_RECORD_INVALID",
                    inputs=(record_path,),
                    outputs=(record_path,),
                    metadata={"segment_id": segment_id, "record": record},
                )
                return self.stopped(
                    state=WorkflowState.FAILED,
                    reason_code="SEGMENT_RECORD_INVALID",
                    message=f"{segment_id} has an unusable production record.",
                    action=action,
                    gates=(prompt_gate,),
                    details={"segments": segment_states},
                )

            prompt = prompt_root / f"{segment_id}.md"
            audit = prompt_audit_path(context.task_dir, segment_id)
            preflight_command = context.public_command(
                "skills/virtual-production/scripts/preflight_segment.py",
                "--task-dir",
                context.task_relative,
                "--segment-script",
                context.display_path(prompt),
            )
            preflight = self.action(
                context,
                action_id=f"virtual-production.preflight.{segment_id}",
                kind=ActionKind.LOCAL_COMMAND,
                summary=f"Run the current exact preflight for {segment_id}.",
                reason_code="SEGMENT_PREFLIGHT_REQUIRED",
                inputs=(prompt, audit),
                command=preflight_command,
                safe_to_execute=True,
                metadata={"segment_id": segment_id},
            )
            completed = context.action_completed(
                preflight.action_id, preflight.input_digest
            )
            if completed is None:
                return self.stopped(
                    state=WorkflowState.READY,
                    reason_code="SEGMENT_PREFLIGHT_REQUIRED",
                    message=f"{segment_id} is audited and ready for preflight.",
                    action=preflight,
                    gates=(prompt_gate,),
                    details={"segments": segment_states},
                )
            result = completed.get("payload", {}).get("result", {})
            if not isinstance(result, dict) or result.get("status") != "PASS":
                action = self.action(
                    context,
                    action_id=f"virtual-production.repair-preflight.{segment_id}",
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary=f"Repair the authority blocking {segment_id} preflight.",
                    reason_code="SEGMENT_PREFLIGHT_FAILED",
                    inputs=(prompt, audit),
                    outputs=(prompt,),
                    metadata={"preflight": result},
                )
                return self.stopped(
                    state=WorkflowState.FAILED,
                    reason_code="SEGMENT_PREFLIGHT_FAILED",
                    message=f"{segment_id} failed its exact preflight.",
                    action=action,
                    gates=(prompt_gate,),
                    details={"segments": segment_states},
                )

            approval = self.action(
                context,
                action_id=f"virtual-production.authorize-generation.{segment_id}",
                kind=ActionKind.HUMAN_CONFIRMATION,
                summary=f"Authorize exactly one Seedance attempt for {segment_id}.",
                reason_code="SEGMENT_GENERATION_CONFIRMATION_REQUIRED",
                inputs=(prompt, audit),
                human_confirmation_class="seedance_single_attempt",
                metadata={"segment_id": segment_id},
            )
            decision = context.decision(approval.action_id, approval.input_digest)
            if decision is None:
                return self.stopped(
                    state=WorkflowState.WAITING_FOR_HUMAN,
                    reason_code="SEGMENT_GENERATION_CONFIRMATION_REQUIRED",
                    message=f"{segment_id} preflight passed and awaits one approval.",
                    action=approval,
                    gates=(prompt_gate,),
                    details={"segments": segment_states},
                )
            if decision.get("event") == "decision_rejected":
                action = self.action(
                    context,
                    action_id=f"virtual-production.revise-rejected.{segment_id}",
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary=f"Revise or stop {segment_id} after the rejected attempt.",
                    reason_code="SEGMENT_GENERATION_REJECTED",
                    inputs=(prompt, audit),
                    outputs=(prompt,),
                    metadata={"decision": decision},
                )
                return self.stopped(
                    state=WorkflowState.WAITING_FOR_CODEX,
                    reason_code="SEGMENT_GENERATION_REJECTED",
                    message=f"The user did not authorize {segment_id} generation.",
                    action=action,
                    gates=(prompt_gate,),
                    details={"segments": segment_states},
                )
            generate_command = context.public_command(
                "skills/virtual-production/scripts/generate_segment_videos.py",
                "--task-dir",
                context.task_relative,
                "--segments",
                segment_id,
                "--human-confirmed-segment",
                segment_id,
            )
            action = self.action(
                context,
                action_id=f"virtual-production.generate.{segment_id}",
                kind=ActionKind.PROVIDER_ACTION,
                summary=(
                    f"Consume the approval in one Seedance attempt for {segment_id}."
                ),
                reason_code="SEGMENT_PROVIDER_ATTEMPT_READY",
                inputs=(prompt, audit),
                outputs=(record_path,),
                command=generate_command,
                metadata={
                    "segment_id": segment_id,
                    "authorization_event_id": decision.get("event_id"),
                    "authorization_action_id": approval.action_id,
                },
            )
            return self.stopped(
                state=WorkflowState.WAITING_FOR_PROVIDER,
                reason_code="SEGMENT_PROVIDER_ATTEMPT_READY",
                message=f"{segment_id} has one current unconsumed authorization.",
                action=action,
                gates=(prompt_gate,),
                details={"segments": segment_states},
            )

        return self.passed(
            gates=(prompt_gate,),
            details={"segments": segment_states},
        )
