"""Stage 6: evidence-led final assembly and delivery acceptance."""

from __future__ import annotations

from arabic_short_drama.contracts.segment import storyboard_segment_rows
from arabic_short_drama.workflow.model import ActionKind, WorkflowState
from arabic_short_drama.workflow.runtime import WorkflowContext
from arabic_short_drama.workflow.stage import BaseStage


class FinishPostproductionStage(BaseStage):
    stage_id = "finish-postproduction"
    title = "Final assembly"
    playbook = "skills/finish-postproduction/PLAYBOOK.md"

    def _segment_records(self, context: WorkflowContext):
        return tuple(
            context.task_dir
            / ".pending"
            / "virtual-production"
            / "generation-segments"
            / str(row["segment_id"])
            / "production-record.json"
            for row in storyboard_segment_rows(context.task_dir)
        )

    def assess(self, context: WorkflowContext):
        storyboard = (
            context.task_dir
            / "previsualize-cinematography"
            / "storyboard.md"
        )
        records = self._segment_records(context)
        finish_pending = context.task_dir / ".pending" / "finish-postproduction"
        evidence = finish_pending / "llm-evidence" / "evidence-manifest.json"
        repair_plan = finish_pending / "llm-repair-plan.json"
        final_root = context.task_dir / "finish-postproduction"
        clean = final_root / "final-clean-master.mp4"
        captioned = final_root / "final-captioned-master.mp4"
        manifest = final_root / "final-delivery-manifest.json"
        srt = final_root / "subtitles" / "master.srt"
        vtt = final_root / "subtitles" / "master.vtt"

        assembly = self.action(
            context,
            action_id="finish-postproduction.authorize-assembly",
            kind=ActionKind.HUMAN_CONFIRMATION,
            summary="Confirm the final assembly plan may be prepared.",
            reason_code="ASSEMBLY_CONFIRMATION_REQUIRED",
            inputs=(storyboard, *records),
            human_confirmation_class="final_assembly_confirmation",
        )
        decision = context.decision(assembly.action_id, assembly.input_digest)
        if decision is None:
            return self.stopped(
                state=WorkflowState.WAITING_FOR_HUMAN,
                reason_code="ASSEMBLY_CONFIRMATION_REQUIRED",
                message="All Segments are accepted; final assembly needs confirmation.",
                action=assembly,
            )
        if decision.get("event") == "decision_rejected":
            action = self.action(
                context,
                action_id="finish-postproduction.resolve-assembly-rejection",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    "Resolve the rejected assembly plan without changing authority."
                ),
                reason_code="ASSEMBLY_REJECTED",
                inputs=(storyboard, *records),
                metadata={"decision": decision},
            )
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="ASSEMBLY_REJECTED",
                message="The user did not authorize final assembly.",
                action=action,
            )

        if not evidence.is_file():
            command = context.public_command(
                "skills/finish-postproduction/scripts/inspect_finish_media.py",
                "--task-dir",
                context.task_relative,
            )
            action = self.action(
                context,
                action_id="finish-postproduction.inspect-media",
                kind=ActionKind.LOCAL_COMMAND,
                summary="Generate real-media boundary evidence without edit decisions.",
                reason_code="FINISH_EVIDENCE_REQUIRED",
                inputs=records,
                outputs=(evidence,),
                command=command,
                safe_to_execute=True,
            )
            return self.stopped(
                state=WorkflowState.READY,
                reason_code="FINISH_EVIDENCE_REQUIRED",
                message="Accepted media is ready for evidence extraction.",
                action=action,
            )

        if not repair_plan.is_file():
            action = self.action(
                context,
                action_id="finish-postproduction.author-repair-plan",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Inspect the evidence and author the explicit repair plan.",
                reason_code="REPAIR_PLAN_MISSING",
                inputs=(storyboard, evidence, *records),
                outputs=(repair_plan,),
            )
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="REPAIR_PLAN_MISSING",
                message="Real-media evidence is ready for editorial decisions.",
                action=action,
            )

        plan_gate = context.run_gate(
            "finish-repair-plan",
            "skills/finish-postproduction/scripts/validate_repair_plan.py",
            "--task-dir",
            context.task_relative,
            "--evidence-manifest",
            context.display_path(evidence),
            "--repair-plan",
            context.display_path(repair_plan),
        )
        if plan_gate.status != "PASS":
            action = self.action(
                context,
                action_id="finish-postproduction.revise-repair-plan",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Revise the repair plan against the evidence gate.",
                reason_code="REPAIR_PLAN_GATE_FAILED",
                inputs=(evidence, repair_plan, *records),
                outputs=(repair_plan,),
                metadata={"gate_error": plan_gate.details},
            )
            return self.stopped(
                state=WorkflowState.FAILED,
                reason_code="REPAIR_PLAN_GATE_FAILED",
                message="The authored repair plan is not executable.",
                action=action,
                gates=(plan_gate,),
            )

        deliverables = (clean, captioned, manifest, srt, vtt)
        if any(not path.is_file() for path in deliverables):
            command = context.public_command(
                "skills/finish-postproduction/scripts/finish_postproduction.py",
                "--task-dir",
                context.task_relative,
                "--evidence-manifest",
                context.display_path(evidence),
                "--repair-plan",
                context.display_path(repair_plan),
            )
            action = self.action(
                context,
                action_id="finish-postproduction.render-delivery",
                kind=ActionKind.LOCAL_COMMAND,
                summary="Render and validate the declared final delivery.",
                reason_code="FINAL_DELIVERY_RENDER_REQUIRED",
                inputs=(evidence, repair_plan, *records),
                outputs=deliverables,
                command=command,
                safe_to_execute=True,
            )
            return self.stopped(
                state=WorkflowState.READY,
                reason_code="FINAL_DELIVERY_RENDER_REQUIRED",
                message="The validated repair plan is ready for exact rendering.",
                action=action,
                gates=(plan_gate,),
            )

        acceptance = self.action(
            context,
            action_id="finish-postproduction.accept-delivery",
            kind=ActionKind.HUMAN_CONFIRMATION,
            summary="Accept or reject the actual final deliverables.",
            reason_code="FINAL_DELIVERY_ACCEPTANCE_REQUIRED",
            inputs=(manifest,),
            human_confirmation_class="final_delivery_acceptance",
            metadata={
                "deliverables": [context.display_path(path) for path in deliverables]
            },
        )
        final_decision = context.decision(
            acceptance.action_id, acceptance.input_digest
        )
        if final_decision is None:
            return self.stopped(
                state=WorkflowState.WAITING_FOR_HUMAN,
                reason_code="FINAL_DELIVERY_ACCEPTANCE_REQUIRED",
                message="Final deliverables exist and await end-to-end acceptance.",
                action=acceptance,
                gates=(plan_gate,),
            )
        if final_decision.get("event") == "decision_rejected":
            action = self.action(
                context,
                action_id="finish-postproduction.resolve-delivery-rejection",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Route the rejected delivery to the smallest owning repair.",
                reason_code="FINAL_DELIVERY_REJECTED",
                inputs=(manifest,),
                outputs=deliverables,
                metadata={"decision": final_decision},
            )
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="FINAL_DELIVERY_REJECTED",
                message="The user rejected the current final delivery.",
                action=action,
                gates=(plan_gate,),
            )
        return self.passed(gates=(plan_gate,))
