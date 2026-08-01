"""Validate persisted post-picture dubbing and voice-identity evidence."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from arabic_short_drama.contracts.segment.audio import (
    dubbing_audio_policy_is_current,
)
from arabic_short_drama.contracts.segment.common import (
    SCRIPT_DIR_RELATIVE,
    sha256_file,
)
from arabic_short_drama.core.arabic_pronunciation import (
    ACCENT_PROFILE_ID,
    GRAMMATICAL_GENDER_POLICY,
    TTS_MODEL_ID,
)
from arabic_short_drama.core.contract_ids import (
    ARABIC_PRONUNCIATION_CONTRACT,
    GENERATED_SEGMENT_PRODUCTION_RECORD_CONTRACT,
    VIDEO_REVIEW_VOICE_IDENTITY_GATE_CONTRACT,
)
from arabic_short_drama.core.json_io import load_json_object, write_json_atomic
from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.core.project_context import load_project_context
from arabic_short_drama.core.project_domain import (
    NARRATION_MODES,
    SPEECH_AUDIO_SOURCE,
    ProjectDomainError,
)

PENDING_DIRNAME = ".pending"
DEPARTMENT_DIRNAME = "virtual-production"
GENERATION_DIRNAME = "generation-segments"


class DubbingPrecheckError(RuntimeError):
    """Raised when a dubbed Segment cannot enter audio review."""


def read_json(path: Path) -> dict[str, Any]:
    return load_json_object(
        path,
        label="dubbing production record",
        error_type=DubbingPrecheckError,
    )


def write_json(path: Path, value: dict[str, Any]) -> None:
    write_json_atomic(path, value, sort_keys=True)


REPOSITORY_ROOT = ProjectPaths.resolve(Path(__file__)).repository_root
VOICE_GATE_HELPER = (
    REPOSITORY_ROOT
    / "skills"
    / "dubbing"
    / "scripts"
    / "prepare_voice_identity_gate.py"
)


def _segment_directory(task_dir: Path, segment_id: str) -> Path:
    return (
        task_dir
        / PENDING_DIRNAME
        / DEPARTMENT_DIRNAME
        / GENERATION_DIRNAME
        / segment_id
    )


def _valid_current_audio_build(dubbing: Any, narration_mode: str) -> bool:
    if not isinstance(dubbing, dict):
        return False
    return (
        dubbing.get("language_code_sent") is False
        and dubbing.get("tts_model_id") == TTS_MODEL_ID
        and dubbing.get("accent_profile_id") == ACCENT_PROFILE_ID
        and dubbing.get("grammatical_gender_policy")
        == GRAMMATICAL_GENDER_POLICY
        and dubbing.get("pronunciation_contract")
        == ARABIC_PRONUNCIATION_CONTRACT
        and dubbing.get("speech_audio_source") == SPEECH_AUDIO_SOURCE
        and dubbing_audio_policy_is_current(dubbing, narration_mode)
    )


def prepare_voice_identity_precheck(
    task_dir: Path,
    segment_id: str,
) -> dict[str, Any]:
    """Measure one generated Segment and attach technical facts to its record."""

    task_dir = task_dir.expanduser().resolve()
    directory = _segment_directory(task_dir, segment_id)
    video_path = directory / "video.mp4"
    record_path = directory / "production-record.json"
    if not video_path.is_file() or not record_path.is_file():
        raise DubbingPrecheckError(
            f"{segment_id} lacks media required for voice-identity review."
        )
    record = read_json(record_path)
    narration_mode = str(load_project_context(task_dir)["narration_mode"])
    current_prompt_path = (
        task_dir / SCRIPT_DIR_RELATIVE / f"{segment_id}.md"
    )
    dubbing = record.get("dubbing")
    if (
        record.get("contract") != GENERATED_SEGMENT_PRODUCTION_RECORD_CONTRACT
        or record.get("segment_id") != segment_id
        or record.get("status") != "GENERATED"
        or not current_prompt_path.is_file()
        or record.get("segment_prompt_sha256")
        != sha256_file(current_prompt_path)
        or not _valid_current_audio_build(dubbing, narration_mode)
    ):
        raise DubbingPrecheckError(
            f"{segment_id} has a stale Prompt hash or no valid mode-specific "
            "ElevenLabs audio build."
        )
    if not VOICE_GATE_HELPER.is_file():
        raise DubbingPrecheckError(
            f"Voice-identity helper is missing: {VOICE_GATE_HELPER}"
        )
    command = [
        sys.executable,
        str(VOICE_GATE_HELPER),
        "--task-dir",
        str(task_dir),
        "--segment",
        segment_id,
        "--video",
        str(video_path),
    ]
    try:
        completed = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
            timeout=300,
        )
        gate = json.loads(completed.stdout)
    except (
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
        json.JSONDecodeError,
        OSError,
    ) as exc:
        detail = (
            completed.stderr.strip()
            if "completed" in locals() and completed.stderr
            else str(exc)
        )
        raise DubbingPrecheckError(
            f"{segment_id} voice-identity gate could not run: {detail}"
        ) from exc
    if (
        not isinstance(gate, dict)
        or gate.get("contract") != VIDEO_REVIEW_VOICE_IDENTITY_GATE_CONTRACT
        or gate.get("segment_id") != segment_id
        or gate.get("language") != "Arabic"
        or gate.get("language_code") != "ar"
        or gate.get("status") not in {"PASS", "FAIL", "NOT_APPLICABLE"}
        or not isinstance(gate.get("blocks_acceptance"), bool)
    ):
        raise DubbingPrecheckError(
            f"{segment_id} voice-identity helper returned an invalid result."
        )
    record["voice_identity_gate"] = gate
    write_json(record_path, record)
    return gate


def recorded_voice_gate_allows_downstream(
    task_dir: Path,
    segment_id: str,
) -> bool:
    """Require the current mode-specific audio build and voice identity."""

    record_path = _segment_directory(task_dir, segment_id) / "production-record.json"
    if not record_path.is_file():
        return False
    record = read_json(record_path)
    current_prompt_path = (
        task_dir / SCRIPT_DIR_RELATIVE / f"{segment_id}.md"
    )
    current_prompt_matches = (
        current_prompt_path.is_file()
        and record.get("segment_prompt_sha256")
        == sha256_file(current_prompt_path)
    )
    dubbing = record.get("dubbing")
    try:
        narration_mode = str(load_project_context(task_dir)["narration_mode"])
    except ProjectDomainError:
        narration_mode = str(
            dubbing.get("narration_mode") if isinstance(dubbing, dict) else ""
        )
        if narration_mode not in NARRATION_MODES:
            return False
    current_audio_build = _valid_current_audio_build(dubbing, narration_mode)
    if not (current_audio_build and current_prompt_matches):
        return False
    gate = record.get("voice_identity_gate")
    return (
        isinstance(gate, dict)
        and gate.get("status") in {"PASS", "NOT_APPLICABLE"}
        and gate.get("blocks_acceptance") is False
    )
