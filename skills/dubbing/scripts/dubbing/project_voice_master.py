"""Generate and validate one Eleven v3 project take per speaking voice."""

from __future__ import annotations

import hashlib
import re
import tempfile
from pathlib import Path
from typing import Any

import elevenlabs
from dubbing_script import DUBBING_SCRIPT_RELATIVE_PATH, load_dubbing_script
from voice_casting import elevenlabs_voice_map, load_voice_catalog

from arabic_short_drama.contracts.dubbing import (
    ELEVENLABS_CONTINUITY_POLICY,
    ELEVENLABS_MAX_PROJECT_PROMPT_CHARACTERS,
    ELEVENLABS_OPTIONAL_REQUEST_FIELDS,
    ELEVENLABS_PROJECT_GENERATION_POLICY,
    ELEVENLABS_REQUEST_SHAPE,
    ELEVENLABS_VOICE_STABILITY,
    SAUDI_ACCENT_AUDIO_TAG,
    TTS_MODEL_ID,
    elevenlabs_voice_seed,
)
from arabic_short_drama.core.contract_ids import (
    DUBBING_PROJECT_VOICE_MASTER_CONTRACT,
    DUBBING_SCRIPT_CONTRACT,
)
from arabic_short_drama.core.hashing import sha256_file
from arabic_short_drama.core.json_io import load_json_object, write_json_atomic
from arabic_short_drama.provider_runtime import SeedMediaError

WORD_RE = re.compile(r"\S+")
DEFAULT_MASTER_ROOT = Path(".pending/dubbing/project-voice-masters")


class ProjectVoiceMasterError(RuntimeError):
    """Raised when a project voice master is missing, stale, or unsafe."""


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _speaker_projects(dubbing_script: dict[str, Any]) -> dict[str, dict[str, Any]]:
    projects: dict[str, dict[str, Any]] = {}
    for segment_id, segment in dubbing_script["segments"].items():
        for direction in segment["cues"]:
            speaker_id = str(direction["speaker_entity_id"])
            project = projects.setdefault(
                speaker_id,
                {
                    "speaker_entity_id": speaker_id,
                    "directions": [],
                },
            )
            project["directions"].append(
                {"segment_id": segment_id, **direction}
            )
    for speaker_id, project in projects.items():
        directions = project["directions"]
        if not directions:
            raise ProjectVoiceMasterError(
                f"Project voice master has no cues for {speaker_id}"
            )
        first_prompt = str(directions[0]["elevenlabs_prompt"])
        if not first_prompt.startswith(SAUDI_ACCENT_AUDIO_TAG):
            raise ProjectVoiceMasterError(
                f"{speaker_id} project Prompt must begin with "
                f"{SAUDI_ACCENT_AUDIO_TAG}"
            )
        repeated_accent = [
            f"{item['segment_id']}/{item['line_id']}"
            for item in directions[1:]
            if SAUDI_ACCENT_AUDIO_TAG in str(item["elevenlabs_prompt"])
        ]
        if repeated_accent:
            raise ProjectVoiceMasterError(
                f"{speaker_id} repeats the project-level Saudi accent lock: "
                + ", ".join(repeated_accent)
            )
        exact_text = " ".join(str(item["exact_text"]) for item in directions)
        tts_text = " ".join(str(item["tts_text"]) for item in directions)
        prompt_text = "\n".join(
            str(item["elevenlabs_prompt"]) for item in directions
        )
        if len(prompt_text) > ELEVENLABS_MAX_PROJECT_PROMPT_CHARACTERS:
            raise ProjectVoiceMasterError(
                f"{speaker_id} project Prompt has {len(prompt_text)} characters; "
                f"Eleven v3 project takes are limited to "
                f"{ELEVENLABS_MAX_PROJECT_PROMPT_CHARACTERS}"
            )
        word_cursor = 0
        cue_bindings: list[dict[str, Any]] = []
        for item in directions:
            word_count = len(WORD_RE.findall(str(item["exact_text"])))
            cue_bindings.append(
                {
                    "segment_id": str(item["segment_id"]),
                    "line_id": str(item["line_id"]),
                    "word_start_index": word_cursor,
                    "word_end_index": word_cursor + word_count,
                    "direction_sha256": str(item["direction_sha256"]),
                    "exact_text_sha256": _sha256_text(str(item["exact_text"])),
                    "tts_text_sha256": str(item["tts_text_sha256"]),
                    "cue_prompt_sha256": str(
                        item["elevenlabs_prompt_sha256"]
                    ),
                }
            )
            word_cursor += word_count
        project.update(
            {
                "exact_text": exact_text,
                "tts_text": tts_text,
                "prompt_text": prompt_text,
                "prompt_sha256": _sha256_text(prompt_text),
                "prompt_character_count": len(prompt_text),
                "cue_bindings": cue_bindings,
            }
        )
    return projects


def default_project_voice_master_path(task_dir: Path) -> Path:
    script = load_dubbing_script(task_dir)
    return (
        task_dir.expanduser().resolve()
        / DEFAULT_MASTER_ROOT
        / str(script["sha256"])
        / "manifest.json"
    )


def inspect_project_voice_master(
    task_dir: Path,
    *,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """Return every exact non-secret Provider request without calling it."""

    task_dir = task_dir.expanduser().resolve(strict=True)
    destination = (
        output_dir.expanduser().resolve()
        if output_dir is not None
        else default_project_voice_master_path(task_dir).parent
    )
    try:
        destination.relative_to(task_dir)
    except ValueError as exc:
        raise ProjectVoiceMasterError(
            "Project voice master must be stored inside its task directory"
        ) from exc
    if destination.exists():
        raise ProjectVoiceMasterError(
            f"Project voice master already exists: {destination}"
        )
    dubbing_script = load_dubbing_script(task_dir, verify_media_segment="*")
    speaker_projects = _speaker_projects(dubbing_script)
    voice_map = elevenlabs_voice_map(
        load_voice_catalog(repository_root=task_dir.parents[2])
    )
    missing = sorted(set(speaker_projects) - set(voice_map))
    if missing:
        raise ProjectVoiceMasterError(
            "Voice catalog lacks project speakers: " + ", ".join(missing)
        )
    requests: list[dict[str, Any]] = []
    for speaker_id, project in speaker_projects.items():
        try:
            prepared = elevenlabs.prepare_arabic_speech_request(
                exact_text=str(project["exact_text"]),
                tts_text=str(project["tts_text"]),
                prompt_text=str(project["prompt_text"]),
                voice_id=voice_map[speaker_id],
            )
        except SeedMediaError as exc:
            raise ProjectVoiceMasterError(str(exc)) from exc
        requests.append(
            {
                "speaker_entity_id": speaker_id,
                "voice_id": voice_map[speaker_id],
                "url": prepared["url"],
                "request_body": prepared["body"],
                "prompt_sha256": project["prompt_sha256"],
                "prompt_character_count": project[
                    "prompt_character_count"
                ],
                "cue_bindings": project["cue_bindings"],
            }
        )
    return {
        "status": "READY_FOR_PROVIDER_APPROVAL",
        "contract": DUBBING_PROJECT_VOICE_MASTER_CONTRACT,
        "dubbing_script_sha256": dubbing_script["sha256"],
        "output_manifest": str(destination / "manifest.json"),
        "elevenlabs_generation_policy": ELEVENLABS_PROJECT_GENERATION_POLICY,
        "provider_request_count": len(requests),
        "requests": requests,
    }


def generate_project_voice_master(
    *,
    task_dir: Path,
    output_dir: Path,
    request_timeout: int,
) -> dict[str, Any]:
    """Call ElevenLabs once per project speaker and atomically publish the takes."""

    task_dir = task_dir.expanduser().resolve(strict=True)
    destination = output_dir.expanduser().resolve()
    try:
        destination.relative_to(task_dir)
    except ValueError as exc:
        raise ProjectVoiceMasterError(
            "Project voice master must be stored inside its task directory"
        ) from exc
    if destination.exists():
        raise ProjectVoiceMasterError(
            f"Refusing to overwrite project voice master: {destination}"
        )
    dubbing_script = load_dubbing_script(task_dir, verify_media_segment="*")
    speaker_projects = _speaker_projects(dubbing_script)
    repository_root = task_dir.parents[2]
    voice_map = elevenlabs_voice_map(
        load_voice_catalog(repository_root=repository_root)
    )
    missing = sorted(set(speaker_projects) - set(voice_map))
    if missing:
        raise ProjectVoiceMasterError(
            "Voice catalog lacks project speakers: " + ", ".join(missing)
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=".project-voice-master-",
        dir=destination.parent,
    ) as temporary:
        stage = Path(temporary) / "ready"
        stage.mkdir()
        speakers: dict[str, dict[str, Any]] = {}
        for speaker_id, project in speaker_projects.items():
            try:
                result = elevenlabs.synthesize_arabic_speech(
                    exact_text=str(project["exact_text"]),
                    tts_text=str(project["tts_text"]),
                    prompt_text=str(project["prompt_text"]),
                    voice_id=voice_map[speaker_id],
                    timeout=request_timeout,
                )
            except SeedMediaError as exc:
                raise ProjectVoiceMasterError(str(exc)) from exc
            request_id = result.get("request_id")
            if not isinstance(request_id, str) or not request_id.strip():
                raise ProjectVoiceMasterError(
                    f"ElevenLabs returned no Request ID for {speaker_id}"
                )
            audio_name = f"{speaker_id}.mp3"
            audio_path = stage / audio_name
            audio_path.write_bytes(result["audio"])
            if not audio_path.is_file() or audio_path.stat().st_size <= 0:
                raise ProjectVoiceMasterError(
                    f"ElevenLabs returned an empty project take for {speaker_id}"
                )
            relative_audio = (
                destination / audio_name
            ).relative_to(task_dir).as_posix()
            speakers[speaker_id] = {
                "speaker_entity_id": speaker_id,
                "voice_id": result["voice_id"],
                "request_id": request_id.strip(),
                "model_id": result["model_id"],
                "request_shape": result["elevenlabs_request_shape"],
                "continuity_policy": result[
                    "elevenlabs_voice_continuity_policy"
                ],
                "optional_request_fields_sent": result[
                    "elevenlabs_optional_request_fields_sent"
                ],
                "voice_settings": result["voice_settings"],
                "seed": result["seed"],
                "prompt_sha256": project["prompt_sha256"],
                "prompt_character_count": project[
                    "prompt_character_count"
                ],
                "exact_text_sha256": result["exact_text_sha256"],
                "tts_text_sha256": result["tts_text_sha256"],
                "audio_path": relative_audio,
                "audio_sha256": sha256_file(audio_path),
                "alignment": result["alignment"],
                "cue_bindings": project["cue_bindings"],
            }
        manifest = {
            "contract": DUBBING_PROJECT_VOICE_MASTER_CONTRACT,
            "dubbing_script_contract": DUBBING_SCRIPT_CONTRACT,
            "dubbing_script_path": DUBBING_SCRIPT_RELATIVE_PATH.as_posix(),
            "dubbing_script_sha256": dubbing_script["sha256"],
            "tts_model_id": TTS_MODEL_ID,
            "elevenlabs_request_shape": ELEVENLABS_REQUEST_SHAPE,
            "elevenlabs_voice_continuity_policy": ELEVENLABS_CONTINUITY_POLICY,
            "elevenlabs_generation_policy": (
                ELEVENLABS_PROJECT_GENERATION_POLICY
            ),
            "elevenlabs_optional_request_fields_sent": list(
                ELEVENLABS_OPTIONAL_REQUEST_FIELDS
            ),
            "elevenlabs_request_count": len(speakers),
            "speakers": speakers,
        }
        write_json_atomic(stage / "manifest.json", manifest)
        stage.replace(destination)
    return load_project_voice_master(
        task_dir=task_dir,
        manifest_path=destination / "manifest.json",
        dubbing_script=dubbing_script,
    )


def load_project_voice_master(
    *,
    task_dir: Path,
    manifest_path: Path,
    dubbing_script: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Load one current project master and bind every cue to its source words."""

    task_dir = task_dir.expanduser().resolve(strict=True)
    manifest_path = manifest_path.expanduser().resolve(strict=True)
    try:
        manifest_path.relative_to(task_dir)
    except ValueError as exc:
        raise ProjectVoiceMasterError(
            "Project voice master manifest is outside the task directory"
        ) from exc
    script = dubbing_script or load_dubbing_script(task_dir)
    manifest = load_json_object(
        manifest_path,
        label="project voice master",
        error_type=ProjectVoiceMasterError,
    )
    if (
        manifest.get("contract") != DUBBING_PROJECT_VOICE_MASTER_CONTRACT
        or manifest.get("dubbing_script_contract") != DUBBING_SCRIPT_CONTRACT
        or manifest.get("dubbing_script_path")
        != DUBBING_SCRIPT_RELATIVE_PATH.as_posix()
        or manifest.get("dubbing_script_sha256") != script["sha256"]
        or manifest.get("tts_model_id") != TTS_MODEL_ID
        or manifest.get("elevenlabs_request_shape")
        != ELEVENLABS_REQUEST_SHAPE
        or manifest.get("elevenlabs_voice_continuity_policy")
        != ELEVENLABS_CONTINUITY_POLICY
        or manifest.get("elevenlabs_generation_policy")
        != ELEVENLABS_PROJECT_GENERATION_POLICY
        or manifest.get("elevenlabs_optional_request_fields_sent")
        != list(ELEVENLABS_OPTIONAL_REQUEST_FIELDS)
    ):
        raise ProjectVoiceMasterError(
            "Project voice master is stale against the current dubbing contract"
        )
    expected_projects = _speaker_projects(script)
    speakers = manifest.get("speakers")
    if (
        not isinstance(speakers, dict)
        or set(speakers) != set(expected_projects)
        or manifest.get("elevenlabs_request_count") != len(speakers)
    ):
        raise ProjectVoiceMasterError(
            "Project voice master speaker coverage is invalid"
        )
    voice_map = elevenlabs_voice_map(
        load_voice_catalog(repository_root=task_dir.parents[2])
    )
    runtime_speakers: dict[str, dict[str, Any]] = {}
    for speaker_id, project in expected_projects.items():
        observed = speakers[speaker_id]
        if not isinstance(observed, dict):
            raise ProjectVoiceMasterError(
                f"Project voice master entry is invalid for {speaker_id}"
            )
        expected_seed = elevenlabs_voice_seed(voice_map[speaker_id])
        if (
            observed.get("speaker_entity_id") != speaker_id
            or observed.get("voice_id") != voice_map[speaker_id]
            or not isinstance(observed.get("request_id"), str)
            or not observed["request_id"].strip()
            or observed.get("model_id") != TTS_MODEL_ID
            or observed.get("request_shape") != ELEVENLABS_REQUEST_SHAPE
            or observed.get("continuity_policy")
            != ELEVENLABS_CONTINUITY_POLICY
            or observed.get("optional_request_fields_sent")
            != list(ELEVENLABS_OPTIONAL_REQUEST_FIELDS)
            or observed.get("voice_settings")
            != {"stability": ELEVENLABS_VOICE_STABILITY}
            or observed.get("seed") != expected_seed
            or observed.get("prompt_sha256") != project["prompt_sha256"]
            or observed.get("prompt_character_count")
            != project["prompt_character_count"]
            or observed.get("exact_text_sha256")
            != _sha256_text(str(project["exact_text"]))
            or observed.get("tts_text_sha256")
            != _sha256_text(str(project["tts_text"]))
            or observed.get("cue_bindings") != project["cue_bindings"]
        ):
            raise ProjectVoiceMasterError(
                f"Project voice master provenance is stale for {speaker_id}"
            )
        alignment = observed.get("alignment")
        if not isinstance(alignment, dict):
            raise ProjectVoiceMasterError(
                f"Project voice master lacks alignment for {speaker_id}"
            )
        audio_value = observed.get("audio_path")
        if not isinstance(audio_value, str) or not audio_value:
            raise ProjectVoiceMasterError(
                f"Project voice master lacks audio path for {speaker_id}"
            )
        audio_path = (task_dir / audio_value).resolve(strict=True)
        try:
            audio_path.relative_to(task_dir)
        except ValueError as exc:
            raise ProjectVoiceMasterError(
                f"Project voice master audio escapes the task: {speaker_id}"
            ) from exc
        if observed.get("audio_sha256") != sha256_file(audio_path):
            raise ProjectVoiceMasterError(
                f"Project voice master audio is stale for {speaker_id}"
            )
        runtime_speakers[speaker_id] = {
            **observed,
            "audio_path_resolved": audio_path,
            "exact_text": project["exact_text"],
            "tts_text": project["tts_text"],
        }
    return {
        **manifest,
        "manifest_path": manifest_path,
        "manifest_sha256": sha256_file(manifest_path),
        "speakers": runtime_speakers,
    }


__all__ = [
    "DEFAULT_MASTER_ROOT",
    "ProjectVoiceMasterError",
    "default_project_voice_master_path",
    "generate_project_voice_master",
    "inspect_project_voice_master",
    "load_project_voice_master",
]
