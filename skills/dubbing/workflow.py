"""Stage 6: post-picture Arabic narration and dialogue dubbing."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from arabic_short_drama.contracts.segment import storyboard_segment_rows
from arabic_short_drama.core.contract_ids import (
    DUBBING_CANDIDATE_VOICE_GATES_CONTRACT,
)
from arabic_short_drama.core.json_io import load_json_object
from arabic_short_drama.workflow.model import ActionKind, WorkflowState
from arabic_short_drama.workflow.runtime import (
    WorkflowContext,
)
from arabic_short_drama.workflow.runtime import (
    event_result as _event_result,
)
from arabic_short_drama.workflow.runtime import (
    event_token as _event_token,
)
from arabic_short_drama.workflow.stage import BaseStage

REVIEWED_FLAGS = frozenset(
    {
        "--reviewed-cue-window",
        "--reviewed-cue-speed",
        "--reviewed-cue-stability",
        "--reviewed-cue-style",
        "--reviewed-cue-seed",
    }
)
INITIAL_REVIEWED_FLAGS = REVIEWED_FLAGS - {"--reviewed-cue-seed"}
PERFORMANCE_REVIEW_FLAGS = INITIAL_REVIEWED_FLAGS
VOICE_DECISION_FLAGS = frozenset({"--preview-index"})
VOICE_SCRIPT = "skills/dubbing/scripts/generate_elevenlabs_role_voices.py"
VOICE_REFERENCE_ROOT = Path("skills/dubbing/references")
DIRECTION_PROMPT = VOICE_REFERENCE_ROOT / "post-picture-performance-direction.md"
CANDIDATE_REVIEW_PROMPT = VOICE_REFERENCE_ROOT / "dubbing-candidate-review.md"
DUBBING_CANDIDATE_COUNT = 3
MAX_DUBBING_CANDIDATE_ROUNDS = 3


def _review_arguments(
    event: dict[str, Any],
    *,
    allowed_flags: frozenset[str] = REVIEWED_FLAGS,
    required_line_ids: tuple[str, ...] | None = None,
) -> tuple[str, ...]:
    payload = event.get("payload", {})
    raw = payload.get("result") if isinstance(payload, dict) else None
    try:
        decision = json.loads(raw) if isinstance(raw, str) else None
    except json.JSONDecodeError as exc:
        raise ValueError("Dubbing review result is not valid JSON") from exc
    rows = decision.get("arguments") if isinstance(decision, dict) else None
    if set(decision or {}) != {"arguments"} or not isinstance(rows, list):
        raise ValueError("Dubbing review must return exactly one arguments array")
    arguments: list[str] = []
    seen: set[tuple[str, str]] = set()
    flags_by_line: dict[str, set[str]] = {}
    for row in rows:
        value = row[1] if isinstance(row, list) and len(row) == 2 else None
        line_id = value.partition("=")[0].strip() if isinstance(value, str) else ""
        if (
            not isinstance(row, list)
            or len(row) != 2
            or row[0] not in allowed_flags
            or not isinstance(row[1], str)
            or not row[1]
            or "=" not in row[1]
            or not line_id
            or (row[0], line_id) in seen
        ):
            raise ValueError(
                "Every dubbing override must be one unique allowed flag and line ID"
            )
        seen.add((row[0], line_id))
        flags_by_line.setdefault(line_id, set()).add(row[0])
        arguments.extend((row[0], row[1]))
    incomplete = sorted(
        line_id
        for line_id, flags in flags_by_line.items()
        if not PERFORMANCE_REVIEW_FLAGS.issubset(flags)
    )
    expected_lines = (
        set(required_line_ids)
        if required_line_ids is not None
        else set(flags_by_line)
    )
    if (
        incomplete
        or set(flags_by_line) != expected_lines
        or (required_line_ids is None and not flags_by_line)
    ):
        raise ValueError(
            "Dubbing direction must provide window, speed, stability, and "
            "style for every required line"
        )
    return tuple(arguments)


def _voice_decision_arguments(event: dict[str, Any]) -> tuple[str, ...]:
    payload = event.get("payload", {})
    raw = payload.get("result") if isinstance(payload, dict) else None
    try:
        decision = json.loads(raw) if isinstance(raw, str) else None
    except json.JSONDecodeError as exc:
        raise ValueError("Voice selection result is not valid JSON") from exc
    rows = decision.get("arguments") if isinstance(decision, dict) else None
    if (
        set(decision or {}) != {"arguments"}
        or not isinstance(rows, list)
        or len(rows) != 1
        or not isinstance(rows[0], list)
        or len(rows[0]) != 2
        or rows[0][0] not in VOICE_DECISION_FLAGS
        or rows[0][1] not in {"0", "1", "2"}
    ):
        raise ValueError(
            "Voice selection must return one --preview-index value: 0, 1, or 2"
        )
    return tuple(str(item) for item in rows[0])


def _candidate_gate_indices(path: Path, *, segment_id: str) -> tuple[int, ...]:
    manifest = load_json_object(path, label="dubbing candidate voice gates")
    candidates = manifest.get("candidates")
    eligible = manifest.get("eligible_candidate_indices")
    if (
        manifest.get("contract") != DUBBING_CANDIDATE_VOICE_GATES_CONTRACT
        or manifest.get("segment_id") != segment_id
        or manifest.get("candidate_count") != DUBBING_CANDIDATE_COUNT
        or not isinstance(candidates, list)
        or len(candidates) != DUBBING_CANDIDATE_COUNT
        or not isinstance(eligible, list)
    ):
        raise ValueError("Dubbing candidate voice-gate manifest is invalid")
    expected_eligible: list[int] = []
    seen: set[int] = set()
    for candidate in candidates:
        index = (
            candidate.get("candidate_index")
            if isinstance(candidate, dict)
            else None
        )
        if (
            isinstance(index, bool)
            or not isinstance(index, int)
            or not 0 <= index < DUBBING_CANDIDATE_COUNT
            or index in seen
            or candidate.get("status") not in {"PASS", "FAIL", "NOT_APPLICABLE"}
            or not isinstance(candidate.get("blocks_selection"), bool)
            or not isinstance(candidate.get("voice_identity_gate"), dict)
        ):
            raise ValueError("Dubbing candidate voice-gate rows are invalid")
        seen.add(index)
        if (
            candidate["status"] in {"PASS", "NOT_APPLICABLE"}
            and candidate["blocks_selection"] is False
        ):
            expected_eligible.append(index)
    if seen != set(range(DUBBING_CANDIDATE_COUNT)) or eligible != sorted(
        expected_eligible
    ):
        raise ValueError("Dubbing candidate eligibility is inconsistent")
    return tuple(eligible)


def _candidate_decision(
    event: dict[str, Any],
    *,
    eligible_indices: tuple[int, ...],
    minimum_review_seconds: float,
) -> int | None:
    payload = event.get("payload", {})
    raw = payload.get("result") if isinstance(payload, dict) else None
    try:
        decision = json.loads(raw) if isinstance(raw, str) else None
    except json.JSONDecodeError as exc:
        raise ValueError("Dubbing candidate result is not valid JSON") from exc
    expected_keys = {
        "result",
        "candidate_index",
        "reviewed_candidate_indices",
        "normal_speed_review_seconds",
        "approved_reference_compared",
        "adjacent_continuity_compared",
    }
    if not isinstance(decision, dict) or set(decision) != expected_keys:
        raise ValueError(
            "Dubbing candidate review must return the complete playback receipt"
        )
    result = decision.get("result")
    candidate_index = decision.get("candidate_index")
    reviewed_indices = decision.get("reviewed_candidate_indices")
    review_seconds = decision.get("normal_speed_review_seconds")
    if (
        reviewed_indices != list(range(DUBBING_CANDIDATE_COUNT))
        or isinstance(review_seconds, bool)
        or not isinstance(review_seconds, (int, float))
        or float(review_seconds) + 0.01 < float(minimum_review_seconds)
        or decision.get("approved_reference_compared") is not True
        or decision.get("adjacent_continuity_compared") is not True
    ):
        raise ValueError(
            "Dubbing candidate review lacks complete normal-speed playback evidence"
        )
    if result == "NO_ACCEPTABLE_CANDIDATE" and candidate_index is None:
        return None
    if (
        result != "SELECTED"
        or isinstance(candidate_index, bool)
        or not isinstance(candidate_index, int)
        or not 0 <= candidate_index < DUBBING_CANDIDATE_COUNT
        or candidate_index not in eligible_indices
    ):
        raise ValueError(
            "Selected candidate must be an acoustically eligible index"
        )
    return candidate_index


class DubbingStage(BaseStage):
    stage_id = "dubbing"
    title = "Post-picture Arabic dubbing"
    playbook = "skills/dubbing/PLAYBOOK.md"

    def _voice_authority(
        self,
        context: WorkflowContext,
        *,
        storyboard: Path,
        execution_inputs: tuple[Path, ...],
    ):
        story = context.task_dir / "story.md"
        screenplay = context.task_dir / "screenplay-writer" / "screenplay.md"
        casting = context.task_dir / "dubbing" / "voice-casting.json"
        catalog = context.repository_root / "workspace" / "voices" / "voices.json"
        authoring_prompt = (
            context.repository_root
            / VOICE_REFERENCE_ROOT
            / "voice-casting-authoring.md"
        )
        review_prompt = (
            context.repository_root / VOICE_REFERENCE_ROOT / "voice-preview-review.md"
        )
        casting_contract = (
            context.repository_root / "skills/dubbing/scripts/voice_casting.py"
        )
        if not casting.is_file():
            action = self.action(
                context,
                action_id="dubbing.author-voice-casting",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    "Author the dubbing-owned voice casting from the released "
                    "story, screenplay, Storyboard, and actual picture performances."
                ),
                reason_code="DUBBING_VOICE_CASTING_MISSING",
                inputs=(
                    authoring_prompt,
                    casting_contract,
                    story,
                    screenplay,
                    storyboard,
                    *execution_inputs,
                ),
                outputs=(casting,),
            )
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="DUBBING_VOICE_CASTING_MISSING",
                message="Dubbing must choose each speaking role's voice character.",
                action=action,
            )

        inspect = self.action(
            context,
            action_id="dubbing.inspect-role-voices",
            kind=ActionKind.LOCAL_COMMAND,
            summary="Find the next dubbed speaker needing a reviewed voice.",
            reason_code="DUBBING_VOICE_INSPECTION_REQUIRED",
            inputs=(casting_contract, casting, catalog),
            command=context.public_command(
                VOICE_SCRIPT,
                "--task-dir",
                context.task_relative,
                "--inspect",
            ),
            safe_to_execute=True,
        )
        inspected = context.action_completed(inspect.action_id, inspect.input_digest)
        if inspected is None:
            return self.stopped(
                state=WorkflowState.READY,
                reason_code="DUBBING_VOICE_INSPECTION_REQUIRED",
                message="Voice inspection is ready and makes no casting decision.",
                action=inspect,
            )
        result = _event_result(inspected)
        if result.get("status") == "PASS":
            return None
        entity_id = result.get("entity_id")
        if result.get("status") != "PREVIEW_REQUIRED" or not isinstance(
            entity_id, str
        ):
            action = self.action(
                context,
                action_id=f"dubbing.repair-voice-casting.{_event_token(inspected)}",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Repair only the dubbing-owned voice casting authority.",
                reason_code="DUBBING_VOICE_CASTING_INVALID",
                inputs=(authoring_prompt, casting_contract, casting, storyboard),
                outputs=(casting,),
                metadata={"error": result},
            )
            return self.stopped(
                state=WorkflowState.FAILED,
                reason_code="DUBBING_VOICE_CASTING_INVALID",
                message="The voice casting or catalog is invalid.",
                action=action,
            )

        preview_root = (
            context.task_dir
            / ".pending"
            / "dubbing"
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
            action_id=f"dubbing.preview-role-voice.{_event_token(inspected)}",
            kind=ActionKind.PROVIDER_ACTION,
            summary=f"Generate three dubbing voice previews for {entity_id}.",
            reason_code="DUBBING_VOICE_PREVIEWS_REQUIRED",
            inputs=(casting, review_prompt),
            outputs=(*preview_paths, selection),
            command=context.public_command(
                VOICE_SCRIPT,
                "--task-dir",
                context.task_relative,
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
                reason_code="DUBBING_VOICE_PREVIEWS_REQUIRED",
                message=f"{entity_id} is ready for three bounded voice previews.",
                action=preview,
            )

        review = self.action(
            context,
            action_id=f"dubbing.review-role-voice.{_event_token(previewed)}",
            kind=ActionKind.CODEX_WORK_ORDER,
            summary=f"Listen to all three {entity_id} previews and select one.",
            reason_code="DUBBING_VOICE_SELECTION_REQUIRED",
            inputs=(review_prompt, casting, selection, *preview_paths),
            outputs=(),
            metadata={"result_format": {"arguments": [["--preview-index", "0"]]}},
        )
        reviewed = context.action_completed(review.action_id, review.input_digest)
        if reviewed is None:
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="DUBBING_VOICE_SELECTION_REQUIRED",
                message=f"The dubbing department must select {entity_id}'s timbre.",
                action=review,
            )
        try:
            arguments = _voice_decision_arguments(reviewed)
        except ValueError as exc:
            invalid = self.action(
                context,
                action_id=review.action_id,
                kind=ActionKind.CODEX_WORK_ORDER,
                summary="Correct the voice-selection result format.",
                reason_code="DUBBING_VOICE_SELECTION_INVALID",
                inputs=(review_prompt, casting, selection, *preview_paths),
                outputs=(),
                metadata={"error": str(exc)},
            )
            return self.stopped(
                state=WorkflowState.FAILED,
                reason_code="DUBBING_VOICE_SELECTION_INVALID",
                message=str(exc),
                action=invalid,
            )

        reference = (
            context.repository_root / "workspace" / "voices" / entity_id / "voice.wav"
        )
        select = self.action(
            context,
            action_id=f"dubbing.save-role-voice.{_event_token(reviewed)}",
            kind=ActionKind.PROVIDER_ACTION,
            summary=f"Save the reviewed dubbing voice for {entity_id}.",
            reason_code="DUBBING_VOICE_SELECTION_READY",
            inputs=(casting, selection, *preview_paths),
            outputs=(catalog, selection, reference),
            command=context.public_command(
                VOICE_SCRIPT,
                "--task-dir",
                context.task_relative,
                "--select-preview",
                context.display_path(selection),
                *arguments,
            ),
        )
        return self.stopped(
            state=WorkflowState.WAITING_FOR_PROVIDER,
            reason_code="DUBBING_VOICE_SELECTION_READY",
            message=f"The reviewed {entity_id} voice is ready to publish.",
            action=select,
        )

    def _segment_paths(self, context: WorkflowContext):
        rows = storyboard_segment_rows(context.task_dir)
        result = []
        for row in rows:
            segment_id = str(row["segment_id"])
            directory = (
                context.task_dir
                / ".pending"
                / "virtual-production"
                / "generation-segments"
                / segment_id
            )
            result.append(
                {
                    "segment_id": segment_id,
                    "dialogue_cues": tuple(row.get("dialogue_cues", ())),
                    "directory": directory,
                    "record": directory / "production-record.json",
                    "source": directory / "seedance-source.mp4",
                    "last_frame": directory / "last-frame.png",
                    "video": directory / "video.mp4",
                    "embedding": directory / "arabic-embedding-record.json",
                }
            )
        return result

    def _candidate_dubbing(
        self,
        context: WorkflowContext,
        *,
        segment_id: str,
        record_path: Path,
        source: Path,
        last_frame: Path,
        video: Path,
        embedding: Path,
        storyboard: Path,
        contract: Path,
        all_execution_inputs: tuple[Path, ...],
        states: list[dict[str, object]],
        required_line_ids: tuple[str, ...],
    ):
        direction_prompt = context.repository_root / DIRECTION_PROMPT
        candidate_prompt = context.repository_root / CANDIDATE_REVIEW_PROMPT
        direction_inputs = (
            direction_prompt,
            contract,
            storyboard,
            *all_execution_inputs,
        )
        direction = self.action(
            context,
            action_id=f"dubbing.inspect-performance.{segment_id}",
            kind=ActionKind.CODEX_WORK_ORDER,
            summary=(
                f"Watch the full picture set, then return only bounded technical "
                f"direction for {segment_id} exact Arabic speech."
            ),
            reason_code="DUBBING_PERFORMANCE_REVIEW_REQUIRED",
            inputs=direction_inputs,
            metadata={
                "segment_id": segment_id,
                "result_format": {
                    "arguments": "window/speed/stability/style rows per line"
                },
                "required_line_ids": list(required_line_ids),
                "allowed_flags": sorted(INITIAL_REVIEWED_FLAGS),
                "creative_text_authority": "storyboard_exact_text",
                "required_viewing": "complete_picture_set_then_target_segment",
            },
        )
        direction_event = context.action_completed(
            direction.action_id, direction.input_digest
        )
        if direction_event is None:
            return self.stopped(
                state=WorkflowState.WAITING_FOR_CODEX,
                reason_code="DUBBING_PERFORMANCE_REVIEW_REQUIRED",
                message=(
                    "All pictures passed review; full-film performance direction "
                    f"is required before {segment_id} speech generation."
                ),
                action=direction,
                details={"segments": states},
            )

        current_direction_action_id = direction.action_id
        current_direction_inputs = direction_inputs
        for round_index in range(MAX_DUBBING_CANDIDATE_ROUNDS):
            allowed_flags = (
                INITIAL_REVIEWED_FLAGS if round_index == 0 else REVIEWED_FLAGS
            )
            try:
                arguments = _review_arguments(
                    direction_event,
                    allowed_flags=allowed_flags,
                    required_line_ids=required_line_ids,
                )
            except ValueError as exc:
                invalid = self.action(
                    context,
                    action_id=current_direction_action_id,
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary="Correct the bounded dubbing-direction result.",
                    reason_code="DUBBING_REVIEW_RESULT_INVALID",
                    inputs=current_direction_inputs,
                    metadata={
                        "error": str(exc),
                        "result_format": {
                            "arguments": (
                                "window/speed/stability/style rows per line"
                            )
                        },
                        "required_line_ids": list(required_line_ids),
                        "allowed_flags": sorted(allowed_flags),
                    },
                )
                return self.stopped(
                    state=WorkflowState.FAILED,
                    reason_code="DUBBING_REVIEW_RESULT_INVALID",
                    message=str(exc),
                    action=invalid,
                    details={"segments": states},
                )

            direction_token = _event_token(direction_event)
            candidate_root = (
                context.task_dir
                / ".pending"
                / "dubbing"
                / "speech-candidates"
                / segment_id
                / direction_token
            )
            candidate_videos = tuple(
                candidate_root / f"candidate-{index}.mp4"
                for index in range(DUBBING_CANDIDATE_COUNT)
            )
            candidate_records = tuple(
                candidate_root / f"candidate-{index}.json"
                for index in range(DUBBING_CANDIDATE_COUNT)
            )
            for candidate_index, (candidate_video, candidate_record) in enumerate(
                zip(candidate_videos, candidate_records, strict=True)
            ):
                candidate = self.action(
                    context,
                    action_id=(
                        f"dubbing.generate-candidate.{segment_id}."
                        f"{direction_token}.{candidate_index}"
                    ),
                    kind=ActionKind.PROVIDER_ACTION,
                    summary=(
                        f"Generate {segment_id} speech candidate "
                        f"{candidate_index + 1}/{DUBBING_CANDIDATE_COUNT}."
                    ),
                    reason_code="DUBBING_CANDIDATE_GENERATION_REQUIRED",
                    inputs=(
                        direction_prompt,
                        contract,
                        storyboard,
                        record_path,
                        source,
                    ),
                    outputs=(candidate_video, candidate_record),
                    command=context.public_command(
                        "skills/dubbing/scripts/build_segment_audio.py",
                        "--task-dir",
                        context.task_relative,
                        "--segment-id",
                        segment_id,
                        "--seedance-source",
                        context.display_path(source),
                        "--output",
                        context.display_path(candidate_video),
                        "--record-out",
                        context.display_path(candidate_record),
                        *arguments,
                    ),
                    metadata={
                        "candidate_index": candidate_index,
                        "candidate_count": DUBBING_CANDIDATE_COUNT,
                        "fresh_take": (
                            "all_cues"
                            if round_index == 0
                            else "all_unseeded_cues"
                        ),
                    },
                )
                generated = context.action_completed(
                    candidate.action_id, candidate.input_digest
                )
                if generated is None:
                    return self.stopped(
                        state=WorkflowState.WAITING_FOR_PROVIDER,
                        reason_code="DUBBING_CANDIDATE_GENERATION_REQUIRED",
                        message=(
                            f"{segment_id} candidate {candidate_index + 1} is ready "
                            "for one fresh ElevenLabs take."
                        ),
                        action=candidate,
                        details={"segments": states, "candidate_round": round_index},
                    )
                if not candidate_video.is_file() or not candidate_record.is_file():
                    recover = self.action(
                        context,
                        action_id=(
                            f"dubbing.recover-candidate.{segment_id}."
                            f"{direction_token}.{candidate_index}"
                        ),
                        kind=ActionKind.CODEX_WORK_ORDER,
                        summary=f"Recover missing {segment_id} candidate artifacts.",
                        reason_code="DUBBING_CANDIDATE_MEDIA_MISSING",
                        inputs=(record_path, source),
                        outputs=(candidate_video, candidate_record),
                        metadata={"provider_event": generated},
                    )
                    return self.stopped(
                        state=WorkflowState.FAILED,
                        reason_code="DUBBING_CANDIDATE_MEDIA_MISSING",
                        message=(
                            f"{segment_id} candidate {candidate_index} completed "
                            "without both declared artifacts."
                        ),
                        action=recover,
                        details={"segments": states},
                    )

            candidate_gate_manifest = candidate_root / "candidate-voice-gates.json"
            candidate_gate_arguments = tuple(
                item
                for index in range(DUBBING_CANDIDATE_COUNT)
                for item in (
                    "--candidate-video",
                    f"{index}={context.display_path(candidate_videos[index])}",
                    "--candidate-record",
                    f"{index}={context.display_path(candidate_records[index])}",
                )
            )
            measure_candidates = self.action(
                context,
                action_id=(
                    f"dubbing.measure-candidates.{segment_id}.{direction_token}"
                ),
                kind=ActionKind.LOCAL_COMMAND,
                summary=(
                    f"Measure all {segment_id} candidates against approved "
                    "voice references before listening selection."
                ),
                reason_code="DUBBING_CANDIDATE_VOICE_GATES_REQUIRED",
                inputs=(
                    context.repository_root
                    / "skills/dubbing/scripts/prepare_candidate_voice_gates.py",
                    context.repository_root
                    / "skills/dubbing/assets/voice-identity-gate.json",
                    context.repository_root / "workspace/voices/voices.json",
                    *candidate_videos,
                    *candidate_records,
                ),
                outputs=(candidate_gate_manifest,),
                command=context.public_command(
                    "skills/dubbing/scripts/prepare_candidate_voice_gates.py",
                    "--task-dir",
                    context.task_relative,
                    "--segment-id",
                    segment_id,
                    *candidate_gate_arguments,
                    "--output",
                    context.display_path(candidate_gate_manifest),
                ),
                safe_to_execute=True,
            )
            measured = context.action_completed(
                measure_candidates.action_id,
                measure_candidates.input_digest,
            )
            if measured is None:
                return self.stopped(
                    state=WorkflowState.READY,
                    reason_code="DUBBING_CANDIDATE_VOICE_GATES_REQUIRED",
                    message=(
                        f"{segment_id} candidates require acoustic eligibility "
                        "measurement before listening selection."
                    ),
                    action=measure_candidates,
                    details={"segments": states, "candidate_round": round_index},
                )
            try:
                eligible_indices = _candidate_gate_indices(
                    candidate_gate_manifest,
                    segment_id=segment_id,
                )
                candidate_payloads = [
                    load_json_object(path, label=f"{segment_id} candidate record")
                    for path in candidate_records
                ]
                candidate_durations = [
                    float(payload["picture_duration_seconds"])
                    for payload in candidate_payloads
                ]
                if (
                    not candidate_durations
                    or max(candidate_durations) - min(candidate_durations) > 0.05
                    or min(candidate_durations) <= 0.0
                ):
                    raise ValueError("Candidate picture durations are inconsistent")
                minimum_review_seconds = (
                    min(candidate_durations) * (DUBBING_CANDIDATE_COUNT + 1)
                )
            except (KeyError, TypeError, ValueError) as exc:
                invalid_gates = self.action(
                    context,
                    action_id=measure_candidates.action_id,
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary="Repair invalid dubbing candidate voice-gate evidence.",
                    reason_code="DUBBING_CANDIDATE_VOICE_GATES_INVALID",
                    inputs=(candidate_gate_manifest, *candidate_records),
                    outputs=(candidate_gate_manifest,),
                    metadata={"error": str(exc)},
                )
                return self.stopped(
                    state=WorkflowState.FAILED,
                    reason_code="DUBBING_CANDIDATE_VOICE_GATES_INVALID",
                    message=str(exc),
                    action=invalid_gates,
                    details={"segments": states, "candidate_round": round_index},
                )

            candidate_review_inputs = (
                candidate_prompt,
                storyboard,
                source,
                last_frame,
                *all_execution_inputs,
                *candidate_videos,
                *candidate_records,
                candidate_gate_manifest,
            )
            review = self.action(
                context,
                action_id=(
                    f"dubbing.review-candidates.{segment_id}.{direction_token}"
                ),
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    f"Watch and listen to all three {segment_id} candidates at "
                    "normal speed, then select one release-worthy take."
                ),
                reason_code="DUBBING_CANDIDATE_REVIEW_REQUIRED",
                inputs=candidate_review_inputs,
                metadata={
                    "segment_id": segment_id,
                    "candidate_count": DUBBING_CANDIDATE_COUNT,
                    "eligible_candidate_indices": list(eligible_indices),
                    "minimum_normal_speed_review_seconds": round(
                        minimum_review_seconds,
                        3,
                    ),
                    "result_format": {
                        "result": "SELECTED",
                        "candidate_index": "eligible 0|1|2",
                        "reviewed_candidate_indices": [0, 1, 2],
                        "normal_speed_review_seconds": "number",
                        "approved_reference_compared": True,
                        "adjacent_continuity_compared": True,
                    },
                    "no_candidate_result": {
                        "result": "NO_ACCEPTABLE_CANDIDATE",
                        "candidate_index": None,
                        "reviewed_candidate_indices": [0, 1, 2],
                        "normal_speed_review_seconds": "number",
                        "approved_reference_compared": True,
                        "adjacent_continuity_compared": True,
                    },
                },
            )
            candidate_review = context.action_completed(
                review.action_id, review.input_digest
            )
            if candidate_review is None:
                return self.stopped(
                    state=WorkflowState.WAITING_FOR_CODEX,
                    reason_code="DUBBING_CANDIDATE_REVIEW_REQUIRED",
                    message=(
                        f"{segment_id} has three complete takes awaiting normal-"
                        "speed audiovisual comparison."
                    ),
                    action=review,
                    details={"segments": states, "candidate_round": round_index},
                )
            try:
                selected_index = _candidate_decision(
                    candidate_review,
                    eligible_indices=eligible_indices,
                    minimum_review_seconds=minimum_review_seconds,
                )
            except ValueError as exc:
                invalid = self.action(
                    context,
                    action_id=review.action_id,
                    kind=ActionKind.CODEX_WORK_ORDER,
                    summary="Correct the dubbing-candidate selection result.",
                    reason_code="DUBBING_CANDIDATE_REVIEW_INVALID",
                    inputs=candidate_review_inputs,
                    metadata={"error": str(exc)},
                )
                return self.stopped(
                    state=WorkflowState.FAILED,
                    reason_code="DUBBING_CANDIDATE_REVIEW_INVALID",
                    message=str(exc),
                    action=invalid,
                    details={"segments": states},
                )
            if selected_index is not None:
                selected_video = candidate_videos[selected_index]
                selected_record = candidate_records[selected_index]
                publish = self.action(
                    context,
                    action_id=(
                        f"dubbing.publish-candidate."
                        f"{_event_token(candidate_review)}"
                    ),
                    kind=ActionKind.LOCAL_COMMAND,
                    summary=(
                        f"Publish reviewed {segment_id} candidate {selected_index}."
                    ),
                    reason_code="DUBBING_CANDIDATE_SELECTED",
                    inputs=(
                        contract,
                        storyboard,
                        record_path,
                        source,
                        selected_video,
                        selected_record,
                        candidate_gate_manifest,
                    ),
                    outputs=(record_path, video, embedding),
                    command=context.public_command(
                        "skills/dubbing/scripts/publish_dubbing_candidate.py",
                        "--segment-id",
                        segment_id,
                        "--candidate-index",
                        str(selected_index),
                        "--candidate-video",
                        context.display_path(selected_video),
                        "--candidate-record",
                        context.display_path(selected_record),
                        "--candidate-voice-gates",
                        context.display_path(candidate_gate_manifest),
                        "--output",
                        context.display_path(video),
                        "--record-out",
                        context.display_path(embedding),
                        "--production-record",
                        context.display_path(record_path),
                    ),
                    safe_to_execute=True,
                    metadata={
                        "candidate_index": selected_index,
                        "candidate_count": DUBBING_CANDIDATE_COUNT,
                        "selection_event_id": candidate_review.get("event_id"),
                    },
                )
                return self.stopped(
                    state=WorkflowState.READY,
                    reason_code="DUBBING_CANDIDATE_SELECTED",
                    message=(
                        f"{segment_id} candidate {selected_index} passed comparison "
                        "and is ready for atomic local publication."
                    ),
                    action=publish,
                    details={"segments": states, "candidate_round": round_index},
                )

            if round_index == MAX_DUBBING_CANDIDATE_ROUNDS - 1:
                break
            revision_inputs = (
                direction_prompt,
                candidate_prompt,
                contract,
                storyboard,
                *all_execution_inputs,
                *candidate_videos,
                *candidate_records,
                candidate_gate_manifest,
            )
            revise = self.action(
                context,
                action_id=(
                    f"dubbing.revise-performance."
                    f"{_event_token(candidate_review)}"
                ),
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=(
                    f"Use the failed {segment_id} takes to revise only bounded "
                    "speech timing parameters; keep text, Voice ID, and picture."
                ),
                reason_code="DUBBING_SPEECH_ONLY_RETRY_REQUIRED",
                inputs=revision_inputs,
                metadata={
                    "result_format": {
                        "arguments": "window/speed/stability/style rows per line"
                    },
                    "required_line_ids": list(required_line_ids),
                    "allowed_flags": sorted(REVIEWED_FLAGS),
                    "immutable": ["storyboard_text", "voice_id", "picture"],
                },
            )
            revised = context.action_completed(revise.action_id, revise.input_digest)
            if revised is None:
                return self.stopped(
                    state=WorkflowState.WAITING_FOR_CODEX,
                    reason_code="DUBBING_SPEECH_ONLY_RETRY_REQUIRED",
                    message=(
                        f"No {segment_id} candidate passed; only bounded speech "
                        "parameters may be revised."
                    ),
                    action=revise,
                    details={"segments": states, "candidate_round": round_index},
                )
            direction_event = revised
            current_direction_action_id = revise.action_id
            current_direction_inputs = revision_inputs

        exhausted = self.action(
            context,
            action_id=f"dubbing.stop-candidates.{segment_id}",
            kind=ActionKind.CODEX_WORK_ORDER,
            summary=f"Escalate {segment_id}; three speech-only rounds all failed.",
            reason_code="DUBBING_CANDIDATE_ROUNDS_EXHAUSTED",
            inputs=(contract, storyboard, record_path, source),
            metadata={"maximum_rounds": MAX_DUBBING_CANDIDATE_ROUNDS},
        )
        return self.stopped(
            state=WorkflowState.FAILED,
            reason_code="DUBBING_CANDIDATE_ROUNDS_EXHAUSTED",
            message=(
                f"{segment_id} needs authority or timing escalation after three "
                "failed speech-only candidate rounds."
            ),
            action=exhausted,
            details={"segments": states},
        )

    def assess(self, context: WorkflowContext):
        storyboard = (
            context.task_dir / "previsualize-cinematography" / "storyboard.md"
        )
        contract = (
            context.repository_root
            / "skills/dubbing/references/elevenlabs-segment-audio-contract.md"
        )
        segments = self._segment_paths(context)
        all_execution_inputs = tuple(
            path
            for item in segments
            for path in (
                item["record"],
                item["source"],
                item["last_frame"],
                item["video"],
            )
        )
        voice_assessment = self._voice_authority(
            context,
            storyboard=storyboard,
            execution_inputs=all_execution_inputs,
        )
        if voice_assessment is not None:
            return voice_assessment
        states: list[dict[str, object]] = []
        for item in segments:
            segment_id = str(item["segment_id"])
            record_path = Path(item["record"])
            source = Path(item["source"])
            video = Path(item["video"])
            embedding = Path(item["embedding"])
            try:
                record = load_json_object(record_path, label=f"{segment_id} record")
            except Exception as exc:
                record = {"status": "INVALID", "error": str(exc)}
            status = record.get("status")
            states.append({"segment_id": segment_id, "status": status})
            if status == "PICTURE_GENERATED":
                if not source.is_file():
                    action = self.action(
                        context,
                        action_id=f"dubbing.return-picture.{segment_id}",
                        kind=ActionKind.CODEX_WORK_ORDER,
                        summary=(
                            f"Return missing {segment_id} source picture to "
                            "virtual production."
                        ),
                        reason_code="DUBBING_PICTURE_SOURCE_MISSING",
                        inputs=(storyboard, record_path),
                        outputs=(source,),
                        metadata={"owning_department": "virtual-production"},
                    )
                    return self.stopped(
                        state=WorkflowState.FAILED,
                        reason_code="DUBBING_PICTURE_SOURCE_MISSING",
                        message=f"{segment_id} has no immutable picture source.",
                        action=action,
                        details={"segments": states},
                    )
                return self._candidate_dubbing(
                    context,
                    segment_id=segment_id,
                    record_path=record_path,
                    source=source,
                    last_frame=Path(item["last_frame"]),
                    video=video,
                    embedding=embedding,
                    storyboard=storyboard,
                    contract=contract,
                    all_execution_inputs=all_execution_inputs,
                    states=states,
                    required_line_ids=tuple(
                        str(cue["line_id"])
                        for cue in item["dialogue_cues"]
                        if isinstance(cue, dict) and cue.get("line_id")
                    ),
                )
            if status == "GENERATED":
                if not video.is_file() or not embedding.is_file():
                    action = self.action(
                        context,
                        action_id=f"dubbing.recover-media.{segment_id}",
                        kind=ActionKind.CODEX_WORK_ORDER,
                        summary=f"Recover incomplete dubbed media for {segment_id}.",
                        reason_code="DUBBING_MEDIA_INCOMPLETE",
                        inputs=(contract, storyboard, record_path, source),
                        outputs=(record_path, video, embedding),
                    )
                    return self.stopped(
                        state=WorkflowState.FAILED,
                        reason_code="DUBBING_MEDIA_INCOMPLETE",
                        message=(
                            f"{segment_id} claims GENERATED without complete media."
                        ),
                        action=action,
                        details={"segments": states},
                    )
                gate = record.get("voice_identity_gate")
                if not isinstance(gate, dict) or gate.get("status") == "PENDING":
                    action = self.action(
                        context,
                        action_id=f"dubbing.measure-voice.{segment_id}",
                        kind=ActionKind.LOCAL_COMMAND,
                        summary=(
                            f"Measure {segment_id} against approved voice references."
                        ),
                        reason_code="VOICE_IDENTITY_GATE_REQUIRED",
                        inputs=(record_path, video, embedding),
                        outputs=(record_path,),
                        command=context.public_command(
                            "skills/dubbing/scripts/prepare_voice_identity_gate.py",
                            "--task-dir",
                            context.task_relative,
                            "--segment",
                            segment_id,
                            "--video",
                            context.display_path(video),
                            "--production-record",
                            context.display_path(record_path),
                        ),
                        safe_to_execute=True,
                    )
                    return self.stopped(
                        state=WorkflowState.READY,
                        reason_code="VOICE_IDENTITY_GATE_REQUIRED",
                        message=(
                            f"{segment_id} is ready for acoustic identity evidence."
                        ),
                        action=action,
                        details={"segments": states},
                    )
                if (
                    gate.get("status") not in {"PASS", "NOT_APPLICABLE"}
                    or gate.get("blocks_acceptance") is not False
                ):
                    action = self.action(
                        context,
                        action_id=f"dubbing.revise-voice.{segment_id}",
                        kind=ActionKind.CODEX_WORK_ORDER,
                        summary=(
                            f"Rebuild only {segment_id} speech from the immutable "
                            "picture after inspecting the failed voice evidence."
                        ),
                        reason_code="VOICE_IDENTITY_GATE_FAILED",
                        inputs=(contract, storyboard, record_path, source, video),
                        outputs=(record_path, video, embedding),
                        metadata={"gate": gate},
                    )
                    return self.stopped(
                        state=WorkflowState.FAILED,
                        reason_code="VOICE_IDENTITY_GATE_FAILED",
                        message=f"{segment_id} voice identity did not pass.",
                        action=action,
                        details={"segments": states},
                    )
                continue
            action = self.action(
                context,
                action_id=f"dubbing.recover-record.{segment_id}",
                kind=ActionKind.CODEX_WORK_ORDER,
                summary=f"Return invalid {segment_id} execution state to its owner.",
                reason_code="DUBBING_INPUT_RECORD_INVALID",
                inputs=(storyboard, record_path),
                outputs=(record_path,),
                metadata={"record": record},
            )
            return self.stopped(
                state=WorkflowState.FAILED,
                reason_code="DUBBING_INPUT_RECORD_INVALID",
                message=f"{segment_id} cannot enter dubbing from status {status}.",
                action=action,
                details={"segments": states},
            )
        return self.passed(details={"segments": states})
