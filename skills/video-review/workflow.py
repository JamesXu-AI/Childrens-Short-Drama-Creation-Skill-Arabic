"""Two independent review checkpoints around the dubbing department."""

from __future__ import annotations

from arabic_short_drama.contracts.segment import storyboard_segment_rows
from arabic_short_drama.core.json_io import load_json_object
from arabic_short_drama.workflow.model import ActionKind, WorkflowState
from arabic_short_drama.workflow.runtime import WorkflowContext
from arabic_short_drama.workflow.stage import BaseStage


class _VideoReviewStage(BaseStage):
    playbook = "skills/video-review/PLAYBOOK.md"

    def _segments(self, context: WorkflowContext):
        for row in storyboard_segment_rows(context.task_dir):
            segment_id = str(row["segment_id"])
            directory = (
                context.task_dir
                / ".pending"
                / "virtual-production"
                / "generation-segments"
                / segment_id
            )
            yield segment_id, directory


class PictureReviewStage(_VideoReviewStage):
    """Review every immutable picture before any final speech is generated."""

    stage_id = "picture-review"
    title = "Complete picture review"

    def assess(self, context: WorkflowContext):
        storyboard = (
            context.task_dir / "previsualize-cinematography" / "storyboard.md"
        )
        states: list[dict[str, object]] = []
        for segment_id, directory in self._segments(context):
            record = directory / "production-record.json"
            source = directory / "seedance-source.mp4"
            last_frame = directory / "last-frame.png"
            if (
                not record.is_file()
                or not source.is_file()
                or not last_frame.is_file()
            ):
                action = self.action(
                    context,
                    action_id=f"picture-review.return-missing.{segment_id}",
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary=(
                        f"Return missing {segment_id} picture media to virtual "
                        "production."
                    ),
                    reason_code="PICTURE_MEDIA_MISSING",
                    inputs=(storyboard,),
                    outputs=(record, source, last_frame),
                    metadata={"owning_department": "virtual-production"},
                )
                return self.stopped(
                    state=WorkflowState.FAILED,
                    reason_code="PICTURE_MEDIA_MISSING",
                    message=f"{segment_id} has no complete immutable picture handoff.",
                    action=action,
                    details={"segments": states},
                )
            review = self.action(
                context,
                action_id=f"picture-review.inspect.{segment_id}",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    f"Watch the complete immutable {segment_id} picture and last "
                    "frame; return NO_ISSUES or routed picture defects."
                ),
                reason_code="COMPLETE_PICTURE_REVIEW_REQUIRED",
                inputs=(storyboard, source, last_frame),
                metadata={
                    "segment_id": segment_id,
                    "production_record": context.display_path(record),
                    "allowed_results": ["NO_ISSUES", "ISSUES"],
                    "review_scope": "picture_only_complete_clip",
                },
            )
            completed = context.action_completed(
                review.action_id, review.input_digest
            )
            if completed is None:
                states.append({"segment_id": segment_id, "status": "REVIEW_REQUIRED"})
                return self.stopped(
                    state=WorkflowState.WAITING_FOR_CODEX,
                    reason_code="COMPLETE_PICTURE_REVIEW_REQUIRED",
                    message=f"{segment_id} requires complete picture review.",
                    action=review,
                    details={"segments": states},
                )
            result = str(completed.get("payload", {}).get("result", ""))
            if result != "NO_ISSUES":
                action = self.action(
                    context,
                    action_id=f"picture-review.route-defects.{segment_id}",
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary=(
                        f"Route {segment_id} picture defects to virtual production."
                    ),
                    reason_code="COMPLETE_PICTURE_REVIEW_FAILED",
                    inputs=(storyboard, source, last_frame),
                    outputs=(record, source, last_frame),
                    metadata={
                        "review": completed,
                        "owning_department": "virtual-production",
                    },
                )
                states.append({"segment_id": segment_id, "status": "ISSUES"})
                return self.stopped(
                    state=WorkflowState.FAILED,
                    reason_code="COMPLETE_PICTURE_REVIEW_FAILED",
                    message=f"{segment_id} picture did not receive NO_ISSUES.",
                    action=action,
                    details={"segments": states},
                )
            states.append({"segment_id": segment_id, "status": "NO_ISSUES"})
        return self.passed(details={"segments": states})


class AudioReviewStage(_VideoReviewStage):
    """Review final speech and picture/sound synchronization before finishing."""

    stage_id = "audio-review"
    title = "Complete audio and audiovisual review"

    def assess(self, context: WorkflowContext):
        storyboard = (
            context.task_dir / "previsualize-cinematography" / "storyboard.md"
        )
        review_prompt = (
            context.repository_root
            / "skills/video-review/references/audio-av-review.md"
        )
        segments = list(self._segments(context))
        all_audio_evidence = tuple(
            path
            for _, directory in segments
            for path in (
                directory / "production-record.json",
                directory / "seedance-source.mp4",
                directory / "video.mp4",
                directory / "arabic-embedding-record.json",
            )
        )
        states: list[dict[str, object]] = []
        for segment_id, directory in segments:
            record = directory / "production-record.json"
            source = directory / "seedance-source.mp4"
            video = directory / "video.mp4"
            embedding = directory / "arabic-embedding-record.json"
            try:
                payload = load_json_object(record, label=f"{segment_id} record")
            except Exception as exc:
                payload = {"status": "INVALID", "error": str(exc)}
            try:
                embedding_payload = load_json_object(
                    embedding, label=f"{segment_id} embedding record"
                )
            except Exception as exc:
                embedding_payload = {"status": "INVALID", "error": str(exc)}
            gate = payload.get("voice_identity_gate")
            selection = payload.get("dubbing_candidate_selection")
            embedded_selection = embedding_payload.get("candidate_selection")
            if (
                payload.get("status") != "GENERATED"
                or not source.is_file()
                or not video.is_file()
                or not embedding.is_file()
                or not isinstance(selection, dict)
                or selection.get("candidate_count") != 3
                or isinstance(selection.get("candidate_index"), bool)
                or not isinstance(selection.get("candidate_index"), int)
                or not 0 <= selection["candidate_index"] <= 2
                or embedded_selection != selection
                or not isinstance(gate, dict)
                or gate.get("blocks_acceptance") is not False
                or gate.get("status") not in {"PASS", "NOT_APPLICABLE"}
            ):
                action = self.action(
                    context,
                    action_id=f"audio-review.return-incomplete.{segment_id}",
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary=f"Return incomplete {segment_id} speech to dubbing.",
                    reason_code="DUBBING_HANDOFF_INCOMPLETE",
                inputs=(review_prompt, storyboard, record),
                outputs=(record, video, embedding),
                    metadata={
                        "owning_department": "dubbing",
                        "record": payload,
                        "embedding_record": embedding_payload,
                    },
                )
                return self.stopped(
                    state=WorkflowState.FAILED,
                    reason_code="DUBBING_HANDOFF_INCOMPLETE",
                    message=f"{segment_id} is not ready for complete audio review.",
                    action=action,
                    details={"segments": states},
                )
            review = self.action(
                context,
                action_id=f"audio-review.inspect.{segment_id}",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    f"Watch and listen to complete {segment_id} at normal speed; "
                    "return NO_ISSUES or routed sound/synchronization defects."
                ),
                reason_code="COMPLETE_AUDIO_REVIEW_REQUIRED",
                inputs=(
                    review_prompt,
                    storyboard,
                    source,
                    record,
                    embedding,
                    video,
                    *all_audio_evidence,
                ),
                metadata={
                    "segment_id": segment_id,
                    "allowed_results": ["NO_ISSUES", "ISSUES"],
                    "review_scope": "final_speech_and_audiovisual_sync",
                    "required_passes": [
                        "listen_without_picture",
                        "watch_normal_speed_twice",
                        "compare_full_film_continuity",
                    ],
                },
            )
            completed = context.action_completed(
                review.action_id, review.input_digest
            )
            if completed is None:
                states.append({"segment_id": segment_id, "status": "REVIEW_REQUIRED"})
                return self.stopped(
                    state=WorkflowState.WAITING_FOR_CODEX,
                    reason_code="COMPLETE_AUDIO_REVIEW_REQUIRED",
                    message=f"{segment_id} requires complete audio review.",
                    action=review,
                    details={"segments": states},
                )
            if str(completed.get("payload", {}).get("result", "")) != "NO_ISSUES":
                action = self.action(
                    context,
                    action_id=f"audio-review.route-defects.{segment_id}",
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary=f"Route {segment_id} sound defects to dubbing.",
                    reason_code="COMPLETE_AUDIO_REVIEW_FAILED",
                    inputs=(
                        review_prompt,
                        storyboard,
                        source,
                        record,
                        embedding,
                        video,
                    ),
                    outputs=(record, video, embedding),
                    metadata={"review": completed, "owning_department": "dubbing"},
                )
                states.append({"segment_id": segment_id, "status": "ISSUES"})
                return self.stopped(
                    state=WorkflowState.FAILED,
                    reason_code="COMPLETE_AUDIO_REVIEW_FAILED",
                    message=f"{segment_id} audio did not receive NO_ISSUES.",
                    action=action,
                    details={"segments": states},
                )
            acceptance = self.action(
                context,
                action_id=f"audio-review.accept.{segment_id}",
                kind=ActionKind.HUMAN_CONFIRMATION,
                summary=(
                    f"Accept, revise, retry, or stop {segment_id} after audio review."
                ),
                reason_code="SEGMENT_ACCEPTANCE_REQUIRED",
                inputs=(record, video),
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
                    message=f"{segment_id} passed audio review and awaits acceptance.",
                    action=acceptance,
                    details={"segments": states},
                )
            if decision.get("event") == "decision_rejected":
                action = self.action(
                    context,
                    action_id=f"audio-review.resolve-rejection.{segment_id}",
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary=f"Route the rejected {segment_id} to the smallest owner.",
                    reason_code="SEGMENT_NOT_ACCEPTED",
                    inputs=(
                        review_prompt,
                        storyboard,
                        source,
                        record,
                        embedding,
                        video,
                    ),
                    outputs=(record, video, embedding),
                    metadata={"decision": decision},
                )
                return self.stopped(
                    state=WorkflowState.WAITING_FOR_CODEX,
                    reason_code="SEGMENT_NOT_ACCEPTED",
                    message=f"{segment_id} was not accepted.",
                    action=action,
                    details={"segments": states},
                )
            states.append({"segment_id": segment_id, "status": "ACCEPTED"})
        return self.passed(details={"segments": states})
