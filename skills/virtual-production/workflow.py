"""Stage 4: audited Segment Prompts and bounded provider production."""

from __future__ import annotations

from arabic_short_drama.contracts.segment import (
    PROMPT_AUDIT_CHECKS,
    load_execution_plan,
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

    def _predecessor_observation(
        self, context: WorkflowContext, segment_id: str
    ) -> tuple[str | None, tuple]:
        """Bind a transient reviewed predecessor to the exact workflow command."""

        plan = load_execution_plan(context.task_dir, segment_id)
        shooting = plan.get("shooting_plan")
        if not isinstance(shooting, dict) or not shooting.get(
            "predecessor_review_required"
        ):
            return None, ()
        dependencies = shooting.get("depends_on_segment_ids")
        if not isinstance(dependencies, list) or len(dependencies) != 1:
            return None, ()
        source_segment_id = str(dependencies[0])
        record_path, record = self._record(context, source_segment_id)
        attempt_id = record.get("provider_attempt_id") if isinstance(record, dict) else None
        if not isinstance(attempt_id, str):
            return None, ()
        source_root = record_path.parent
        source_video = (
            source_root / "video.mp4"
            if record.get("status") == "GENERATED"
            else source_root / "seedance-source.mp4"
        )
        return (
            f"{segment_id}={attempt_id}",
            (record_path, source_video, source_root / "last-frame.png"),
        )

    def assess(self, context: WorkflowContext):
        storyboard = (
            context.task_dir
            / "previsualize-cinematography"
            / "storyboard.md"
        )
        prompt_authoring_contract = (
            context.repository_root
            / "skills/virtual-production/references/"
            "seedance-2-prompt-authoring-contract.md"
        )
        prompt_guidance = (
            context.repository_root
            / "skills/virtual-production/references/"
            "natural-language-seedance-prompt.md"
        )
        prompt_audit_contract = (
            context.repository_root
            / "skills/virtual-production/references/"
            "seedance-2-prompt-audit-contract.md"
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
                inputs=(
                    storyboard,
                    prompt_authoring_contract,
                    prompt_guidance,
                ),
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

        capability_profile = (
            context.task_dir
            / "virtual-production"
            / "seedance-capability-profile.json"
        )
        if not capability_profile.is_file():
            command = context.public_command(
                "skills/virtual-production/scripts/"
                "refresh_seedance_capability_profile.py",
                "--task-dir",
                context.task_relative,
            )
            action = self.action(
                context,
                action_id="virtual-production.refresh-capability-profile",
                kind=ActionKind.LOCAL_COMMAND,
                summary="Record the active Seedance adapter capability profile.",
                reason_code="SEEDANCE_CAPABILITY_PROFILE_MISSING",
                inputs=(prompt_authoring_contract,),
                outputs=(capability_profile,),
                command=command,
                safe_to_execute=True,
            )
            return self.stopped(
                state=WorkflowState.READY,
                reason_code="SEEDANCE_CAPABILITY_PROFILE_MISSING",
                message="The task needs its current Seedance capability profile.",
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
                inputs=(
                    storyboard,
                    prompt_authoring_contract,
                    prompt_guidance,
                    *prompt_paths,
                ),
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
                for segment_id in stale_audits
            )
            action = self.action(
                context,
                action_id="virtual-production.audit-prompts",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    "Independently review every stale Segment Prompt, revise any "
                    "failed Prompt, and record explicit per-check judgments."
                ),
                reason_code="PROMPT_AUDIT_MISSING_OR_STALE",
                inputs=(
                    storyboard,
                    prompt_authoring_contract,
                    prompt_audit_contract,
                    *prompt_paths,
                ),
                outputs=(*prompt_paths, *audit_outputs),
                metadata={
                    "stale_segments": stale_audits,
                    "required_checks": list(PROMPT_AUDIT_CHECKS),
                    "record_command": (
                        "./scripts/repo.py run skills/virtual-production/scripts/"
                        "audit_segment_prompts.py --task-dir TASK_DIR --segment "
                        "segment-NNN --review-summary SUMMARY --check NAME=PASS|FAIL"
                    ),
                },
            )
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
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
            if status in {"PICTURE_GENERATED", "GENERATED"}:
                continue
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
            predecessor_observation, predecessor_inputs = (
                self._predecessor_observation(context, segment_id)
            )
            preflight_command = context.public_command(
                "skills/virtual-production/scripts/preflight_segment.py",
                "--task-dir",
                context.task_relative,
                "--segment-script",
                context.display_path(prompt),
                *(
                    ("--observed-predecessor", predecessor_observation)
                    if predecessor_observation is not None
                    else ()
                ),
            )
            preflight = self.action(
                context,
                action_id=f"virtual-production.preflight.{segment_id}",
                kind=ActionKind.LOCAL_COMMAND,
                summary=f"Run the current exact preflight for {segment_id}.",
                reason_code="SEGMENT_PREFLIGHT_REQUIRED",
                inputs=(prompt, audit, *predecessor_inputs),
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
                *(
                    ("--observed-predecessor", predecessor_observation)
                    if predecessor_observation is not None
                    else ()
                ),
            )
            action = self.action(
                context,
                action_id=f"virtual-production.generate.{segment_id}",
                kind=ActionKind.PROVIDER_ACTION,
                summary=(
                    f"Consume the approval in one Seedance attempt for {segment_id}."
                ),
                reason_code="SEGMENT_PROVIDER_ATTEMPT_READY",
                inputs=(prompt, audit, *predecessor_inputs),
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
