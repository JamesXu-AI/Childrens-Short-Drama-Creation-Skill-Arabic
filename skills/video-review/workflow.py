"""Stage 5: independent audiovisual review and human Segment acceptance."""

from __future__ import annotations

from arabic_short_drama.contracts.segment import storyboard_segment_rows
from arabic_short_drama.workflow.model import ActionKind, WorkflowState
from arabic_short_drama.workflow.runtime import WorkflowContext
from arabic_short_drama.workflow.stage import BaseStage


class VideoReviewStage(BaseStage):
    stage_id = "video-review"
    title = "Independent review"
    playbook = "skills/video-review/PLAYBOOK.md"

    def assess(self, context: WorkflowContext):
        segment_ids = [
            str(row["segment_id"])
            for row in storyboard_segment_rows(context.task_dir)
        ]
        states: list[dict[str, object]] = []
        for segment_id in segment_ids:
            directory = (
                context.task_dir
                / ".pending"
                / "virtual-production"
                / "generation-segments"
                / segment_id
            )
            record = directory / "production-record.json"
            video = directory / "video.mp4"
            review = self.action(
                context,
                action_id=f"video-review.inspect.{segment_id}",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    f"Review the complete {segment_id} audiovisual result at normal "
                    "speed and return NO_ISSUES or routed defects."
                ),
                reason_code="SEGMENT_AV_REVIEW_REQUIRED",
                inputs=(record,),
                metadata={
                    "segment_id": segment_id,
                    "video": context.display_path(video),
                    "allowed_results": ["NO_ISSUES", "ISSUES"],
                },
            )
            completed = context.action_completed(review.action_id, review.input_digest)
            if completed is None:
                states.append({"segment_id": segment_id, "status": "REVIEW_REQUIRED"})
                return self.stopped(
                    state=WorkflowState.WAITING_FOR_CODEX,
                    reason_code="SEGMENT_AV_REVIEW_REQUIRED",
                    message=f"{segment_id} requires independent audiovisual review.",
                    action=review,
                    details={"segments": states},
                )
            result = str(completed.get("payload", {}).get("result", ""))
            if result != "NO_ISSUES":
                action = self.action(
                    context,
                    action_id=f"video-review.route-defects.{segment_id}",
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary=f"Route {segment_id} defects to the owning department.",
                    reason_code="SEGMENT_AV_REVIEW_FAILED",
                    inputs=(record,),
                    outputs=(record,),
                    metadata={"review": completed},
                )
                states.append({"segment_id": segment_id, "status": "ISSUES"})
                return self.stopped(
                    state=WorkflowState.FAILED,
                    reason_code="SEGMENT_AV_REVIEW_FAILED",
                    message=f"{segment_id} did not receive NO_ISSUES.",
                    action=action,
                    details={"segments": states},
                )

            acceptance = self.action(
                context,
                action_id=f"video-review.accept.{segment_id}",
                kind=ActionKind.HUMAN_CONFIRMATION,
                summary=f"Accept, revise, retry, or stop {segment_id}.",
                reason_code="SEGMENT_ACCEPTANCE_REQUIRED",
                inputs=(record,),
                human_confirmation_class="segment_release_decision",
                metadata={"segment_id": segment_id},
            )
            decision = context.decision(
                acceptance.action_id, acceptance.input_digest
            )
            if decision is None:
                states.append(
                    {"segment_id": segment_id, "status": "WAITING_ACCEPTANCE"}
                )
                return self.stopped(
                    state=WorkflowState.WAITING_FOR_HUMAN,
                    reason_code="SEGMENT_ACCEPTANCE_REQUIRED",
                    message=f"{segment_id} passed review and awaits release choice.",
                    action=acceptance,
                    details={"segments": states},
                )
            if decision.get("event") == "decision_rejected":
                action = self.action(
                    context,
                    action_id=f"video-review.resolve-rejection.{segment_id}",
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary=(
                        f"Route the user's {segment_id} rejection or retry request."
                    ),
                    reason_code="SEGMENT_NOT_ACCEPTED",
                    inputs=(record,),
                    outputs=(record,),
                    metadata={"decision": decision},
                )
                states.append({"segment_id": segment_id, "status": "REJECTED"})
                return self.stopped(
                    state=WorkflowState.WAITING_FOR_CODEX,
                    reason_code="SEGMENT_NOT_ACCEPTED",
                    message=f"{segment_id} was not accepted.",
                    action=action,
                    details={"segments": states},
                )
            states.append({"segment_id": segment_id, "status": "ACCEPTED"})
        return self.passed(details={"segments": states})
