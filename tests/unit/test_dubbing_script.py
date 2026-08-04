from __future__ import annotations

import hashlib
import inspect
import json
import sys
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DUBBING_SCRIPTS = REPOSITORY_ROOT / "skills" / "dubbing" / "scripts"
sys.path.insert(0, str(DUBBING_SCRIPTS))

import dubbing_script  # noqa: E402
from dubbing.arabic_segment import embed_arabic_segment  # noqa: E402
from dubbing_script import DubbingScriptError, load_dubbing_script  # noqa: E402


def _project() -> dict[str, object]:
    return {
        "target_language": "Arabic",
        "target_country": "Saudi Arabia",
        "narration_mode": "narration",
    }


def _handoff() -> dict[str, object]:
    return {
        "segment-001": {
            "timeline_blocks": [
                {
                    "dialogue_cues": [
                        {
                            "cue_id": "L-001",
                            "speaker_entity_id": "narrator",
                            "delivery_mode": "external_voiceover",
                            "start_seconds": 1.0,
                            "end_seconds": 4.0,
                            "exact_text": "هذا نص عربي.",
                        }
                    ]
                }
            ]
        }
    }


def _digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _write_script(
    task_dir: Path,
    *,
    picture_hash: str = "a" * 64,
    production_hash: str = "b" * 64,
    last_frame_hash: str = "c" * 64,
    storyboard_reference_text: str = "هذا نص عربي.",
    final_recording_text: str = "هذا نص موجز.",
    tts_text: str = "هٰذا نَصّ مُوجَز.",
    elevenlabs_prompt: str | None = None,
    tc_in: str = "00:00:01.100",
    tc_out: str = "00:00:03.900",
    performance_objective: str = "Reveal the consequence with calm concern.",
) -> Path:
    if elevenlabs_prompt is None:
        elevenlabs_prompt = (
            "[strong Saudi Arabic accent]\n"
            f"{tts_text}"
        )
    prompt_cell = (
        elevenlabs_prompt
        if elevenlabs_prompt == dubbing_script.PENDING_ELEVEN_V3_PROMPT
        else json.dumps(elevenlabs_prompt, ensure_ascii=False)
    )
    screenplay = task_dir / dubbing_script.SOURCE_SCREENPLAY
    storyboard = task_dir / dubbing_script.SOURCE_STORYBOARD
    screenplay.parent.mkdir(parents=True, exist_ok=True)
    storyboard.parent.mkdir(parents=True, exist_ok=True)
    screenplay.write_text(
        "# Screenplay\n\nCurrent dramatic context.\n",
        encoding="utf-8",
    )
    storyboard.write_text("# Storyboard\n\nCurrent cue authority.\n", encoding="utf-8")
    source_video = (
        ".pending/virtual-production/generation-segments/"
        "segment-001/seedance-source.mp4"
    )
    production_record = (
        ".pending/virtual-production/generation-segments/"
        "segment-001/production-record.json"
    )
    last_frame = (
        ".pending/virtual-production/generation-segments/"
        "segment-001/last-frame.png"
    )
    adaptation_rationale = (
        "Tighten the reference wording to land naturally on the observed "
        "reaction."
    )
    path = task_dir / "dubbing" / "dubbing-script.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"""# Arabic Dubbing Script: Test Film

## Recording Header

| Field | Value |
| --- | --- |
| Contract | {dubbing_script.DUBBING_SCRIPT_CONTRACT} |
| Target Language | Arabic |
| Target Country | Saudi Arabia |
| Narration Mode | narration |
| Accent Profile | neutral urban Riyadh Saudi accent |
| Timecode Basis | segment-local HH:MM:SS.mmm |
| Source Screenplay | screenplay-writer/screenplay.md |
| Source Screenplay SHA-256 | {_digest(screenplay.read_bytes())} |
| Source Storyboard | previsualize-cinematography/storyboard.md |
| Source Storyboard SHA-256 | {_digest(storyboard.read_bytes())} |
| Picture Conform Status | CONFORMED_TO_LATEST_REVIEWED_PICTURE |

## Segment segment-001

### Picture Conform

| Field | Value |
| --- | --- |
| Source Video | {source_video} |
| Picture SHA-256 | {picture_hash} |
| Picture Duration Seconds | 6.000000 |
| Production Record | {production_record} |
| Production Record SHA-256 | {production_hash} |
| Last Frame | {last_frame} |
| Last Frame SHA-256 | {last_frame_hash} |
| Picture Review Status | NO_ISSUES |
| Observed Picture State | The child sees the result and settles before the line. |
| Adjacent Continuity | Begin from the prior quiet breath and land in stillness. |

### Cue L-001

| Field | Value |
| --- | --- |
| Cue ID | L-001 |
| Character / Voice | External Narrator |
| Speaker Entity ID | narrator |
| Delivery Mode | external_voiceover |
| Sync Type | voice_over |
| TC In | {tc_in} |
| TC Out | {tc_out} |
| Storyboard Reference Text | {storyboard_reference_text} |
| Final Recording Text | {final_recording_text} |
| Adaptation Rationale | {adaptation_rationale} |
| TTS Text | {tts_text} |
| ElevenLabs Prompt | {prompt_cell} |
| Phrase End Word Indices | 2,3 |
| Performance Objective | {performance_objective} |
| Pre-Life / Trigger | Enter after the child's eyes settle on the result. |
| Pace / Energy / Arc | Quiet opening, gentle lift, then a settled final word. |
| Emphasis / Pronunciation | Carry meaning on نص and keep عربي natural. |
| Breath / Pause | One short semantic breath after word two. |
| Picture Sync | The phrase turns with the child's reaction, never with lip movement. |
| Transition / Tail | Release the final word before the held reaction. |
""",
        encoding="utf-8",
    )
    return path


def _patch_authority(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        dubbing_script,
        "load_project_context",
        lambda _path: _project(),
    )
    monkeypatch.setattr(
        dubbing_script,
        "load_segment_handoff",
        lambda _path: _handoff(),
    )


def test_dubbing_script_binds_industry_cue_fields_to_storyboard(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_authority(monkeypatch)
    _write_script(tmp_path)

    result = load_dubbing_script(tmp_path)
    cue = result["segments"]["segment-001"]["cues"][0]

    assert result["contract"] == dubbing_script.DUBBING_SCRIPT_CONTRACT
    assert cue["line_id"] == "L-001"
    assert cue["start_seconds"] == pytest.approx(1.1)
    assert cue["end_seconds"] == pytest.approx(3.9)
    assert cue["storyboard_reference_text"] == "هذا نص عربي."
    assert cue["exact_text"] == "هذا نص موجز."
    assert cue["phrase_end_word_indices"] == [2, 3]
    assert cue["elevenlabs_prompt"] == (
        "[strong Saudi Arabic accent]\nهٰذا نَصّ مُوجَز."
    )
    assert cue["elevenlabs_audio_tags"] == [
        "[strong Saudi Arabic accent]"
    ]
    assert cue["elevenlabs_prompt_pending"] is False
    assert len(cue["direction_sha256"]) == 64


def test_dubbing_script_draft_requires_separate_prompt_transcription(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_authority(monkeypatch)
    _write_script(
        tmp_path,
        elevenlabs_prompt=dubbing_script.PENDING_ELEVEN_V3_PROMPT,
    )

    draft = load_dubbing_script(tmp_path, allow_pending_prompts=True)
    cue = draft["segments"]["segment-001"]["cues"][0]
    assert cue["elevenlabs_prompt_pending"] is True

    with pytest.raises(
        DubbingScriptError,
        match="still requires Eleven v3 Prompt transcription",
    ):
        load_dubbing_script(tmp_path)


def test_dubbing_script_rejects_prompt_that_rewrites_spoken_text(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_authority(monkeypatch)
    _write_script(
        tmp_path,
        elevenlabs_prompt=(
            "[strong Saudi Arabic accent] هٰذا نَصّ مُخْتَلِف."
        ),
    )

    with pytest.raises(DubbingScriptError, match="changes the authored TTS"):
        load_dubbing_script(tmp_path)


def test_dubbing_script_requires_explicit_saudi_accent_in_provider_prompt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_authority(monkeypatch)
    _write_script(
        tmp_path,
        elevenlabs_prompt="[curious]\nهٰذا نَصّ مُوجَز.",
    )

    with pytest.raises(DubbingScriptError, match="Saudi Arabic accent"):
        load_dubbing_script(tmp_path)


def test_dubbing_script_allows_picture_led_adaptation_of_storyboard_words(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_authority(monkeypatch)
    _write_script(
        tmp_path,
        final_recording_text="هذا قول موجز.",
        tts_text="هٰذا قَوْلٌ مُوجَز.",
    )

    result = load_dubbing_script(tmp_path)

    assert result["segments"]["segment-001"]["cues"][0]["exact_text"] == (
        "هذا قول موجز."
    )


def test_dubbing_script_rejects_stale_storyboard_reference_text(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_authority(monkeypatch)
    _write_script(tmp_path, storyboard_reference_text="هذا مرجع قديم.")

    with pytest.raises(DubbingScriptError, match="reference text is stale"):
        load_dubbing_script(tmp_path)


def test_dubbing_script_rejects_changed_upstream_screenplay(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_authority(monkeypatch)
    _write_script(tmp_path)
    (tmp_path / dubbing_script.SOURCE_SCREENPLAY).write_text(
        "# Screenplay\n\nChanged dramatic context.\n",
        encoding="utf-8",
    )

    with pytest.raises(DubbingScriptError, match="Recording Header is stale"):
        load_dubbing_script(tmp_path)


def test_dubbing_script_requires_director_readable_performance_direction(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_authority(monkeypatch)
    _write_script(tmp_path, performance_objective="")

    with pytest.raises(DubbingScriptError, match="Performance Objective"):
        load_dubbing_script(tmp_path)


def test_narration_timecode_must_stay_near_storyboard_authority(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_authority(monkeypatch)
    _write_script(
        tmp_path,
        tc_in="00:00:00.100",
        tc_out="00:00:03.900",
    )

    with pytest.raises(DubbingScriptError, match="exceed Storyboard authority"):
        load_dubbing_script(tmp_path)


def test_dubbing_script_picture_conform_rejects_changed_latest_video(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_authority(monkeypatch)
    segment_dir = (
        tmp_path
        / ".pending"
        / "virtual-production"
        / "generation-segments"
        / "segment-001"
    )
    segment_dir.mkdir(parents=True)
    source = segment_dir / "seedance-source.mp4"
    production = segment_dir / "production-record.json"
    last_frame = segment_dir / "last-frame.png"
    source.write_bytes(b"latest-picture")
    last_frame.write_bytes(b"latest-frame")
    production.write_text(
        json.dumps(
            {
                "segment_id": "segment-001",
                "status": "PICTURE_GENERATED",
                "seedance_source_path": "seedance-source.mp4",
                "seedance_source_sha256": _digest(source.read_bytes()),
                "last_frame_path": "last-frame.png",
            },
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    _write_script(
        tmp_path,
        picture_hash=_digest(source.read_bytes()),
        production_hash=_digest(production.read_bytes()),
        last_frame_hash=_digest(last_frame.read_bytes()),
    )
    monkeypatch.setattr(dubbing_script, "_media_duration", lambda _path: 6.0)

    load_dubbing_script(tmp_path, verify_media_segment="segment-001")
    source.write_bytes(b"newer-picture")

    with pytest.raises(DubbingScriptError, match="stale against seedance-source.mp4"):
        load_dubbing_script(tmp_path, verify_media_segment="segment-001")


def test_dubbing_script_can_verify_every_picture_with_wildcard(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_authority(monkeypatch)
    segment_dir = (
        tmp_path
        / ".pending"
        / "virtual-production"
        / "generation-segments"
        / "segment-001"
    )
    segment_dir.mkdir(parents=True)
    source = segment_dir / "seedance-source.mp4"
    production = segment_dir / "production-record.json"
    last_frame = segment_dir / "last-frame.png"
    source.write_bytes(b"latest-picture")
    last_frame.write_bytes(b"latest-frame")
    production.write_text(
        json.dumps(
            {
                "segment_id": "segment-001",
                "status": "PICTURE_GENERATED",
                "seedance_source_path": "seedance-source.mp4",
                "seedance_source_sha256": _digest(source.read_bytes()),
                "last_frame_path": "last-frame.png",
            },
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    _write_script(
        tmp_path,
        picture_hash=_digest(source.read_bytes()),
        production_hash=_digest(production.read_bytes()),
        last_frame_hash=_digest(last_frame.read_bytes()),
    )
    monkeypatch.setattr(dubbing_script, "_media_duration", lambda _path: 6.0)

    result = load_dubbing_script(tmp_path, verify_media_segment="*")

    assert list(result["segments"]) == ["segment-001"]


def test_dubbing_script_allows_downstream_production_record_publication(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_authority(monkeypatch)
    segment_dir = (
        tmp_path
        / ".pending"
        / "virtual-production"
        / "generation-segments"
        / "segment-001"
    )
    segment_dir.mkdir(parents=True)
    source = segment_dir / "seedance-source.mp4"
    production = segment_dir / "production-record.json"
    last_frame = segment_dir / "last-frame.png"
    source.write_bytes(b"latest-picture")
    last_frame.write_bytes(b"latest-frame")
    picture_record = {
        "segment_id": "segment-001",
        "status": "PICTURE_GENERATED",
        "seedance_source_path": "seedance-source.mp4",
        "seedance_source_sha256": _digest(source.read_bytes()),
        "last_frame_path": "last-frame.png",
    }
    production.write_text(
        json.dumps(picture_record, sort_keys=True),
        encoding="utf-8",
    )
    _write_script(
        tmp_path,
        picture_hash=_digest(source.read_bytes()),
        production_hash=_digest(production.read_bytes()),
        last_frame_hash=_digest(last_frame.read_bytes()),
    )
    monkeypatch.setattr(dubbing_script, "_media_duration", lambda _path: 6.0)

    load_dubbing_script(tmp_path, verify_media_segment="segment-001")
    production.write_text(
        json.dumps(
            {
                **picture_record,
                "status": "GENERATED",
                "video_path": "video.mp4",
                "dubbing": {"dubbing_script_sha256": "d" * 64},
            },
            sort_keys=True,
        ),
        encoding="utf-8",
    )

    result = load_dubbing_script(tmp_path, verify_media_segment="segment-001")

    assert list(result["segments"]) == ["segment-001"]


def test_audio_execution_has_no_semantic_cue_override_interface() -> None:
    parameters = inspect.signature(embed_arabic_segment).parameters
    build_source = (
        DUBBING_SCRIPTS / "build_segment_audio.py"
    ).read_text(encoding="utf-8")

    assert set(parameters) == {
        "task_dir",
        "segment_id",
        "seedance_background_video",
        "output_video",
        "project_voice_master_path",
    }
    assert "--reviewed-cue" not in build_source
    assert "--voice-master" in build_source
    assert "--request-timeout" not in build_source
