from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from unittest import mock

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DUBBING_SCRIPTS = REPOSITORY_ROOT / "skills" / "dubbing" / "scripts"
sys.path.insert(0, str(DUBBING_SCRIPTS))

from dubbing.project_voice_master import (  # noqa: E402
    ProjectVoiceMasterError,
    _speaker_projects,
    generate_project_voice_master,
)

from arabic_short_drama.contracts.dubbing import (  # noqa: E402
    ELEVENLABS_CONTINUITY_POLICY,
    ELEVENLABS_OPTIONAL_REQUEST_FIELDS,
    ELEVENLABS_REQUEST_SHAPE,
    ELEVENLABS_VOICE_STABILITY,
    TTS_MODEL_ID,
    elevenlabs_voice_seed,
)


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _direction(
    *,
    line_id: str,
    exact_text: str,
    tts_text: str,
    prompt: str,
) -> dict[str, object]:
    return {
        "line_id": line_id,
        "speaker_entity_id": "narrator",
        "exact_text": exact_text,
        "tts_text": tts_text,
        "tts_text_sha256": _digest(tts_text),
        "elevenlabs_prompt": prompt,
        "elevenlabs_prompt_sha256": _digest(prompt),
        "direction_sha256": _digest(line_id),
    }


def _script() -> dict[str, object]:
    return {
        "sha256": "d" * 64,
        "segments": {
            "segment-001": {
                "cues": [
                    _direction(
                        line_id="L-001",
                        exact_text="صاح الديك.",
                        tts_text="صَاحَ الدِّيكُ.",
                        prompt=(
                            "[strong Saudi Arabic accent]\n"
                            "[brightly] صَاحَ الدِّيكُ."
                        ),
                    )
                ]
            },
            "segment-002": {
                "cues": [
                    _direction(
                        line_id="L-002",
                        exact_text="ثم ابتسم.",
                        tts_text="ثُمَّ ابْتَسَمَ.",
                        prompt="[softly] ثُمَّ ابْتَسَمَ.",
                    )
                ]
            },
        },
    }


def test_project_voice_master_calls_eleven_v3_once_for_all_segments(
    tmp_path: Path,
) -> None:
    task_dir = tmp_path / "workspace" / "tasks" / "rooster"
    task_dir.mkdir(parents=True)
    script = _script()
    project = _speaker_projects(script)["narrator"]
    voice_id = "voice-narrator"
    response = {
        "audio": b"ID3-project-master",
        "alignment": {
            "characters": list(project["tts_text"]),
            "character_start_times_seconds": [
                index * 0.01 for index in range(len(project["tts_text"]))
            ],
            "character_end_times_seconds": [
                (index + 1) * 0.01
                for index in range(len(project["tts_text"]))
            ],
        },
        "request_id": "request-project-narrator",
        "model_id": TTS_MODEL_ID,
        "voice_id": voice_id,
        "elevenlabs_request_shape": ELEVENLABS_REQUEST_SHAPE,
        "elevenlabs_voice_continuity_policy": ELEVENLABS_CONTINUITY_POLICY,
        "elevenlabs_optional_request_fields_sent": list(
            ELEVENLABS_OPTIONAL_REQUEST_FIELDS
        ),
        "voice_settings": {"stability": ELEVENLABS_VOICE_STABILITY},
        "seed": elevenlabs_voice_seed(voice_id),
        "exact_text_sha256": _digest(str(project["exact_text"])),
        "tts_text_sha256": _digest(str(project["tts_text"])),
    }
    output_dir = task_dir / ".pending" / "dubbing" / "master"
    with (
        mock.patch(
            "dubbing.project_voice_master.load_dubbing_script",
            return_value=script,
        ),
        mock.patch(
            "dubbing.project_voice_master.load_voice_catalog",
            return_value={
                "voices": {
                    "narrator": {
                        "generation": {
                            "elevenlabs": {"voice_id": voice_id}
                        }
                    }
                }
            },
        ),
        mock.patch(
            "dubbing.project_voice_master.elevenlabs.synthesize_arabic_speech",
            return_value=response,
        ) as synthesize,
    ):
        manifest = generate_project_voice_master(
            task_dir=task_dir,
            output_dir=output_dir,
            request_timeout=300,
        )

    synthesize.assert_called_once_with(
        exact_text=project["exact_text"],
        tts_text=project["tts_text"],
        prompt_text=project["prompt_text"],
        voice_id=voice_id,
        timeout=300,
    )
    assert manifest["elevenlabs_request_count"] == 1
    assert manifest["speakers"]["narrator"]["request_id"] == (
        "request-project-narrator"
    )
    assert [
        binding["segment_id"]
        for binding in manifest["speakers"]["narrator"]["cue_bindings"]
    ] == ["segment-001", "segment-002"]
    assert (output_dir / "narrator.mp3").read_bytes() == b"ID3-project-master"


def test_project_voice_master_rejects_repeated_accent_lock() -> None:
    script = _script()
    script["segments"]["segment-002"]["cues"][0]["elevenlabs_prompt"] = (
        "[strong Saudi Arabic accent]\n[softly] ثُمَّ ابْتَسَمَ."
    )
    with pytest.raises(ProjectVoiceMasterError, match="repeats"):
        _speaker_projects(script)
