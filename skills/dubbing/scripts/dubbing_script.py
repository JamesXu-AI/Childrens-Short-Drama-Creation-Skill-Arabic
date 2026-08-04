#!/usr/bin/env python3
"""Inspect, parse, and validate the canonical post-picture dubbing script."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
SOURCE_ROOT = REPOSITORY_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from voice_casting import MAX_NARRATION_WINDOW_ADJUSTMENT_SECONDS  # noqa: E402

from arabic_short_drama.contracts.dubbing import (  # noqa: E402
    ACCENT_LOCK_PHRASE,
    SAUDI_ACCENT_AUDIO_TAG,
    validate_arabic_tts_text,
    validate_eleven_v3_prompt,
)
from arabic_short_drama.contracts.segment.handoff import (  # noqa: E402
    load_segment_handoff,
)
from arabic_short_drama.contracts.storyboard import (  # noqa: E402
    table_after_heading,
)
from arabic_short_drama.core.contract_ids import (  # noqa: E402
    DUBBING_SCRIPT_CONTRACT,
)
from arabic_short_drama.core.hashing import sha256_file  # noqa: E402
from arabic_short_drama.core.json_io import load_json_object  # noqa: E402
from arabic_short_drama.core.project_context import (  # noqa: E402
    load_project_context,
)
from arabic_short_drama.core.speech_rate import (  # noqa: E402
    SpeechRateError,
    require_speech_rate,
)
from arabic_short_drama.media.ffmpeg import MediaCommandError  # noqa: E402
from arabic_short_drama.media.probe import probe_json  # noqa: E402

DUBBING_SCRIPT_RELATIVE_PATH = Path("dubbing/dubbing-script.md")
SOURCE_SCREENPLAY = "screenplay-writer/screenplay.md"
SOURCE_STORYBOARD = "previsualize-cinematography/storyboard.md"
TIMECODE_BASIS = "segment-local HH:MM:SS.mmm"
PICTURE_CONFORM_STATUS = "CONFORMED_TO_LATEST_REVIEWED_PICTURE"
PENDING_ELEVEN_V3_PROMPT = "PENDING_ELEVEN_V3_PROMPT_TRANSCRIPTION"

RECORDING_HEADER_FIELDS = (
    "Contract",
    "Target Language",
    "Target Country",
    "Narration Mode",
    "Accent Profile",
    "Timecode Basis",
    "Source Screenplay",
    "Source Screenplay SHA-256",
    "Source Storyboard",
    "Source Storyboard SHA-256",
    "Picture Conform Status",
)
PICTURE_CONFORM_FIELDS = (
    "Source Video",
    "Picture SHA-256",
    "Picture Duration Seconds",
    "Production Record",
    "Production Record SHA-256",
    "Last Frame",
    "Last Frame SHA-256",
    "Picture Review Status",
    "Observed Picture State",
    "Adjacent Continuity",
)
CUE_FIELDS = (
    "Cue ID",
    "Character / Voice",
    "Speaker Entity ID",
    "Delivery Mode",
    "Sync Type",
    "TC In",
    "TC Out",
    "Storyboard Reference Text",
    "Final Recording Text",
    "Adaptation Rationale",
    "TTS Text",
    "ElevenLabs Prompt",
    "Phrase End Word Indices",
    "Performance Objective",
    "Pre-Life / Trigger",
    "Pace / Energy / Arc",
    "Emphasis / Pronunciation",
    "Breath / Pause",
    "Picture Sync",
    "Transition / Tail",
)

SEGMENT_HEADING_RE = re.compile(
    r"^## Segment (segment-[0-9]{3})$",
    re.MULTILINE,
)
CUE_HEADING_RE = re.compile(r"^### Cue (L-[0-9]{3})$", re.MULTILINE)
TIMECODE_RE = re.compile(
    r"^(?P<hour>[0-9]{2}):(?P<minute>[0-5][0-9]):"
    r"(?P<second>[0-5][0-9])\.(?P<millisecond>[0-9]{3})$"
)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
WORD_RE = re.compile(r"\S+")


class DubbingScriptError(RuntimeError):
    """Raised when the canonical dubbing script is missing, stale, or invalid."""


def _field_table(text: str, heading: str) -> tuple[dict[str, str], tuple[str, ...]]:
    headers, rows = table_after_heading(
        text,
        heading,
        stop_at_level_two=False,
        error_type=DubbingScriptError,
    )
    if headers != ["Field", "Value"]:
        raise DubbingScriptError(f"{heading} must use Field | Value")
    values = {row[0]: row[1] for row in rows}
    if len(values) != len(rows):
        raise DubbingScriptError(f"{heading} repeats a field")
    return values, tuple(row[0] for row in rows)


def _sections(
    text: str,
    pattern: re.Pattern[str],
    *,
    end: int | None = None,
) -> list[tuple[str, str]]:
    matches = list(pattern.finditer(text, 0, len(text) if end is None else end))
    return [
        (
            match.group(1),
            text[
                match.end() : (
                    matches[index + 1].start()
                    if index + 1 < len(matches)
                    else len(text) if end is None else end
                )
            ],
        )
        for index, match in enumerate(matches)
    ]


def _timecode_seconds(value: str, *, label: str) -> float:
    match = TIMECODE_RE.fullmatch(value)
    if match is None:
        raise DubbingScriptError(f"{label} must use HH:MM:SS.mmm")
    return (
        int(match.group("hour")) * 3600
        + int(match.group("minute")) * 60
        + int(match.group("second"))
        + int(match.group("millisecond")) / 1000
    )


def _seconds_timecode(value: float) -> str:
    milliseconds = round(value * 1000)
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds, milliseconds = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}"


def _number(
    value: str,
    *,
    label: str,
    minimum: float,
    maximum: float,
) -> float:
    try:
        number = float(value)
    except ValueError as exc:
        raise DubbingScriptError(f"{label} must be numeric") from exc
    if number < minimum or number > maximum:
        raise DubbingScriptError(
            f"{label} must stay between {minimum} and {maximum}"
        )
    return number


def _phrase_breaks(value: str, *, line_id: str, word_count: int) -> list[int]:
    try:
        breaks = [int(item.strip()) for item in value.split(",")]
    except ValueError as exc:
        raise DubbingScriptError(
            f"{line_id} Phrase End Word Indices must be comma-separated integers"
        ) from exc
    if (
        not breaks
        or breaks != sorted(set(breaks))
        or breaks[0] < 1
        or breaks[-1] != word_count
    ):
        raise DubbingScriptError(
            f"{line_id} phrase indices must increase and end at word {word_count}"
        )
    return breaks


def _prompt_from_table_cell(value: str, *, context: str) -> str:
    """Decode a JSON string so an exact multiline Prompt fits one Markdown cell."""

    try:
        prompt = json.loads(value)
    except json.JSONDecodeError as exc:
        raise DubbingScriptError(
            f"{context} ElevenLabs Prompt must be one JSON string literal"
        ) from exc
    if not isinstance(prompt, str) or not prompt.strip():
        raise DubbingScriptError(
            f"{context} ElevenLabs Prompt must decode to non-empty text"
        )
    return prompt


def _task_path(task_dir: Path, value: str, *, label: str) -> Path:
    candidate = Path(value)
    if candidate.is_absolute() or not value or "\\" in value:
        raise DubbingScriptError(f"{label} must be a task-relative POSIX path")
    resolved = (task_dir / candidate).resolve()
    if not resolved.is_relative_to(task_dir):
        raise DubbingScriptError(f"{label} escapes the task directory")
    return resolved


def _expected_media_paths(task_dir: Path, segment_id: str) -> dict[str, Path]:
    root = (
        task_dir
        / ".pending"
        / "virtual-production"
        / "generation-segments"
        / segment_id
    )
    return {
        "Source Video": root / "seedance-source.mp4",
        "Production Record": root / "production-record.json",
        "Last Frame": root / "last-frame.png",
    }


def _relative(task_dir: Path, path: Path) -> str:
    return path.resolve().relative_to(task_dir).as_posix()


def _media_duration(path: Path) -> float:
    try:
        payload = probe_json(path, timeout=60)
        duration = float((payload.get("format") or {}).get("duration"))
    except (MediaCommandError, TypeError, ValueError) as exc:
        raise DubbingScriptError(f"Could not probe dubbing picture: {path}") from exc
    if duration <= 0:
        raise DubbingScriptError(f"Dubbing picture has no positive duration: {path}")
    return duration


def _parse_document(path: Path) -> dict[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
    except (FileNotFoundError, UnicodeDecodeError) as exc:
        raise DubbingScriptError(f"Missing or invalid dubbing script: {path}") from exc
    title_match = re.match(
        r"^# Arabic Dubbing Script: (.+)$",
        text,
        re.MULTILINE,
    )
    if title_match is None or not title_match.group(1).strip():
        raise DubbingScriptError(
            "Dubbing script must start with # Arabic Dubbing Script: <title>"
        )
    header, header_order = _field_table(text, "## Recording Header")
    if header_order != RECORDING_HEADER_FIELDS:
        raise DubbingScriptError(
            "Recording Header fields must use the exact contract order"
        )
    segment_rows = _sections(text, SEGMENT_HEADING_RE)
    if not segment_rows:
        raise DubbingScriptError("Dubbing script must contain Segment sections")
    if len({segment_id for segment_id, _ in segment_rows}) != len(segment_rows):
        raise DubbingScriptError("Dubbing script repeats a Segment")
    segments: dict[str, dict[str, Any]] = {}
    for segment_id, section in segment_rows:
        picture, picture_order = _field_table(section, "### Picture Conform")
        if picture_order != PICTURE_CONFORM_FIELDS:
            raise DubbingScriptError(
                f"{segment_id} Picture Conform fields differ from the contract"
            )
        cue_rows = _sections(section, CUE_HEADING_RE)
        if len({line_id for line_id, _ in cue_rows}) != len(cue_rows):
            raise DubbingScriptError(f"{segment_id} repeats a Cue")
        cues: list[dict[str, Any]] = []
        for line_id, cue_section in cue_rows:
            cue, cue_order = _field_table(
                f"### Cue {line_id}{cue_section}",
                f"### Cue {line_id}",
            )
            if cue_order != CUE_FIELDS:
                raise DubbingScriptError(
                    f"{segment_id}/{line_id} fields differ from the cue contract"
                )
            cues.append({"heading_line_id": line_id, "fields": cue})
        segments[segment_id] = {"picture": picture, "cues": cues}
    return {
        "path": path,
        "text": text,
        "title": title_match.group(1).strip(),
        "header": header,
        "segments": segments,
    }


def _source_hash(task_dir: Path, relative_path: str, *, label: str) -> str:
    path = task_dir / relative_path
    if not path.is_file() or path.stat().st_size <= 0:
        raise DubbingScriptError(f"Missing current {label}: {path}")
    return sha256_file(path)


def _validate_header(
    header: dict[str, str],
    project: dict[str, Any],
    task_dir: Path,
) -> None:
    expected = {
        "Contract": DUBBING_SCRIPT_CONTRACT,
        "Target Language": str(project["target_language"]),
        "Target Country": str(project["target_country"]),
        "Narration Mode": str(project["narration_mode"]),
        "Accent Profile": ACCENT_LOCK_PHRASE,
        "Timecode Basis": TIMECODE_BASIS,
        "Source Screenplay": SOURCE_SCREENPLAY,
        "Source Screenplay SHA-256": _source_hash(
            task_dir,
            SOURCE_SCREENPLAY,
            label="source screenplay",
        ),
        "Source Storyboard": SOURCE_STORYBOARD,
        "Source Storyboard SHA-256": _source_hash(
            task_dir,
            SOURCE_STORYBOARD,
            label="source Storyboard",
        ),
        "Picture Conform Status": PICTURE_CONFORM_STATUS,
    }
    if header != expected:
        raise DubbingScriptError(
            "Recording Header is stale against current project authority"
        )


def _validate_picture(
    *,
    task_dir: Path,
    segment_id: str,
    picture: dict[str, str],
    verify_media: bool,
) -> dict[str, Any]:
    expected_paths = _expected_media_paths(task_dir, segment_id)
    resolved: dict[str, Path] = {}
    for field, expected_path in expected_paths.items():
        value = picture[field]
        path = _task_path(task_dir, value, label=f"{segment_id} {field}")
        if path != expected_path.resolve():
            raise DubbingScriptError(
                f"{segment_id} {field} is not the canonical current picture path"
            )
        resolved[field] = path
    for field in (
        "Picture SHA-256",
        "Production Record SHA-256",
        "Last Frame SHA-256",
    ):
        if SHA256_RE.fullmatch(picture[field]) is None:
            raise DubbingScriptError(f"{segment_id} {field} must be lowercase SHA-256")
    duration = _number(
        picture["Picture Duration Seconds"],
        label=f"{segment_id} Picture Duration Seconds",
        minimum=0.001,
        maximum=240.0,
    )
    if picture["Picture Review Status"] != "NO_ISSUES":
        raise DubbingScriptError(f"{segment_id} lacks picture-review NO_ISSUES")
    for field in ("Observed Picture State", "Adjacent Continuity"):
        if not picture[field].strip():
            raise DubbingScriptError(f"{segment_id} {field} must be authored")
    if verify_media:
        checks = (
            ("Source Video", "Picture SHA-256"),
            ("Last Frame", "Last Frame SHA-256"),
        )
        for path_field, hash_field in checks:
            path = resolved[path_field]
            if not path.is_file() or path.stat().st_size <= 0:
                raise DubbingScriptError(
                    f"{segment_id} conformed media is missing: {path}"
                )
            if sha256_file(path) != picture[hash_field]:
                raise DubbingScriptError(
                    f"{segment_id} dubbing script is stale against {path.name}"
                )
        production_record_path = resolved["Production Record"]
        if (
            not production_record_path.is_file()
            or production_record_path.stat().st_size <= 0
        ):
            raise DubbingScriptError(
                f"{segment_id} conformed media is missing: {production_record_path}"
            )
        production_record = load_json_object(
            production_record_path,
            label=f"{segment_id} production record",
            error_type=DubbingScriptError,
        )
        production_status = production_record.get("status")
        if (
            production_record.get("segment_id") != segment_id
            or production_status not in {"PICTURE_GENERATED", "GENERATED"}
            or production_record.get("seedance_source_path")
            != resolved["Source Video"].name
            or production_record.get("seedance_source_sha256")
            != picture["Picture SHA-256"]
            or production_record.get("last_frame_path")
            != resolved["Last Frame"].name
        ):
            raise DubbingScriptError(
                f"{segment_id} production record no longer binds the conformed picture"
            )
        if (
            production_status == "PICTURE_GENERATED"
            and sha256_file(production_record_path)
            != picture["Production Record SHA-256"]
        ):
            raise DubbingScriptError(
                f"{segment_id} dubbing script is stale against production-record.json"
            )
        actual_duration = _media_duration(resolved["Source Video"])
        if abs(actual_duration - duration) > 0.05:
            raise DubbingScriptError(
                f"{segment_id} Picture Duration Seconds is stale"
            )
    return {
        **picture,
        "picture_duration_seconds": duration,
        "source_video_path": resolved["Source Video"],
    }


def _expected_sync_type(delivery_mode: str) -> str:
    return {
        "external_voiceover": "voice_over",
        "on_camera_dialogue": "lip_sync",
        "embedded_character_dialogue": "off_screen_sync",
    }[delivery_mode]


def _validate_cue(
    *,
    segment_id: str,
    authored: dict[str, Any],
    expected: dict[str, Any],
    picture_duration: float,
    narration_mode: str,
    allow_pending_prompt: bool,
) -> dict[str, Any]:
    fields = authored["fields"]
    line_id = str(expected["cue_id"])
    if authored["heading_line_id"] != line_id or fields["Cue ID"] != line_id:
        raise DubbingScriptError(f"{segment_id} cue order or Cue ID is stale")
    if fields["Speaker Entity ID"] != str(expected["speaker_entity_id"]):
        raise DubbingScriptError(f"{segment_id}/{line_id} speaker is stale")
    delivery_mode = str(expected["delivery_mode"])
    if fields["Delivery Mode"] != delivery_mode:
        raise DubbingScriptError(f"{segment_id}/{line_id} delivery mode is stale")
    if fields["Sync Type"] != _expected_sync_type(delivery_mode):
        raise DubbingScriptError(f"{segment_id}/{line_id} Sync Type is invalid")
    if not fields["Character / Voice"].strip():
        raise DubbingScriptError(f"{segment_id}/{line_id} lacks Character / Voice")
    storyboard_reference_text = str(expected["exact_text"])
    if fields["Storyboard Reference Text"] != storyboard_reference_text:
        raise DubbingScriptError(
            f"{segment_id}/{line_id} Storyboard reference text is stale"
        )
    final_recording_text = fields["Final Recording Text"]
    if not fields["Adaptation Rationale"].strip():
        raise DubbingScriptError(
            f"{segment_id}/{line_id} Adaptation Rationale must be authored"
        )
    try:
        pronunciation = validate_arabic_tts_text(
            exact_text=final_recording_text,
            tts_text=fields["TTS Text"],
            context=f"{segment_id}/{line_id} dubbing script",
        )
    except ValueError as exc:
        raise DubbingScriptError(str(exc)) from exc
    prompt_cell = fields["ElevenLabs Prompt"]
    prompt_is_pending = prompt_cell == PENDING_ELEVEN_V3_PROMPT
    if prompt_is_pending:
        if not allow_pending_prompt:
            raise DubbingScriptError(
                f"{segment_id}/{line_id} still requires Eleven v3 Prompt transcription"
            )
        provider_prompt = {
            "prompt_text": PENDING_ELEVEN_V3_PROMPT,
            "prompt_sha256": None,
            "audio_tags": [],
        }
    else:
        prompt_text = _prompt_from_table_cell(
            prompt_cell,
            context=f"{segment_id}/{line_id}",
        )
        try:
            provider_prompt = validate_eleven_v3_prompt(
                tts_text=pronunciation["tts_text"],
                prompt_text=prompt_text,
                context=f"{segment_id}/{line_id} dubbing script",
            )
        except ValueError as exc:
            raise DubbingScriptError(str(exc)) from exc
    word_count = len(WORD_RE.findall(final_recording_text))
    phrase_breaks = _phrase_breaks(
        fields["Phrase End Word Indices"],
        line_id=line_id,
        word_count=word_count,
    )
    start = _timecode_seconds(fields["TC In"], label=f"{line_id} TC In")
    end = _timecode_seconds(fields["TC Out"], label=f"{line_id} TC Out")
    if start < 0 or end <= start or end > picture_duration + 0.001:
        raise DubbingScriptError(
            f"{segment_id}/{line_id} timecodes fall outside the conformed picture"
        )
    if narration_mode == "narration" and (
        abs(start - float(expected["start_seconds"]))
        > MAX_NARRATION_WINDOW_ADJUSTMENT_SECONDS
        or abs(end - float(expected["end_seconds"]))
        > MAX_NARRATION_WINDOW_ADJUSTMENT_SECONDS
    ):
        raise DubbingScriptError(
            f"{segment_id}/{line_id} narration timecodes exceed Storyboard authority"
        )
    try:
        speech_rate = require_speech_rate(
            line_id=line_id,
            text=final_recording_text,
            window_seconds=end - start,
            stage=f"dubbing-script {segment_id}",
        )
    except SpeechRateError as exc:
        raise DubbingScriptError(str(exc)) from exc
    semantic_fields = (
        "Performance Objective",
        "Pre-Life / Trigger",
        "Pace / Energy / Arc",
        "Emphasis / Pronunciation",
        "Breath / Pause",
        "Picture Sync",
        "Transition / Tail",
    )
    for field in semantic_fields:
        if not fields[field].strip():
            raise DubbingScriptError(f"{segment_id}/{line_id} {field} must be authored")
    direction = {
        "line_id": line_id,
        "character_voice": fields["Character / Voice"],
        "speaker_entity_id": fields["Speaker Entity ID"],
        "delivery_mode": delivery_mode,
        "sync_type": fields["Sync Type"],
        "start_seconds": start,
        "end_seconds": end,
        "storyboard_reference_text": storyboard_reference_text,
        "exact_text": pronunciation["exact_text"],
        "adaptation_rationale": fields["Adaptation Rationale"],
        "tts_text": pronunciation["tts_text"],
        "tts_text_sha256": pronunciation["tts_text_sha256"],
        "tts_text_diacritic_count": pronunciation["tts_text_diacritic_count"],
        "pronunciation_rules": pronunciation["applied_rules"],
        "elevenlabs_prompt": provider_prompt["prompt_text"],
        "elevenlabs_prompt_sha256": provider_prompt["prompt_sha256"],
        "elevenlabs_audio_tags": provider_prompt["audio_tags"],
        "elevenlabs_prompt_pending": prompt_is_pending,
        "phrase_end_word_indices": phrase_breaks,
        "speech_rate": speech_rate,
        "performance_objective": fields["Performance Objective"],
        "pre_life_trigger": fields["Pre-Life / Trigger"],
        "pace_energy_arc": fields["Pace / Energy / Arc"],
        "emphasis_pronunciation": fields["Emphasis / Pronunciation"],
        "breath_pause": fields["Breath / Pause"],
        "picture_sync": fields["Picture Sync"],
        "transition_tail": fields["Transition / Tail"],
    }
    direction["direction_sha256"] = hashlib.sha256(
        json.dumps(
            direction,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    return direction


def load_dubbing_script(
    task_dir: Path,
    *,
    verify_media_segment: str | None = None,
    allow_pending_prompts: bool = False,
) -> dict[str, Any]:
    """Load the sole dubbing script and bind it to current upstream authority."""

    task_dir = task_dir.expanduser().resolve(strict=True)
    path = task_dir / DUBBING_SCRIPT_RELATIVE_PATH
    document = _parse_document(path)
    project = load_project_context(task_dir)
    handoff = load_segment_handoff(task_dir)
    _validate_header(document["header"], project, task_dir)
    if list(document["segments"]) != list(handoff):
        raise DubbingScriptError(
            "Dubbing script Segment order differs from the current Storyboard"
        )
    if (
        verify_media_segment is not None
        and verify_media_segment != "*"
        and verify_media_segment not in handoff
    ):
        raise DubbingScriptError(f"Unknown Segment: {verify_media_segment}")
    validated_segments: dict[str, dict[str, Any]] = {}
    for segment_id, handoff_segment in handoff.items():
        authored_segment = document["segments"][segment_id]
        picture = _validate_picture(
            task_dir=task_dir,
            segment_id=segment_id,
            picture=authored_segment["picture"],
            verify_media=(
                verify_media_segment == segment_id
                or verify_media_segment == "*"
            ),
        )
        expected_cues = [
            cue
            for block in handoff_segment["timeline_blocks"]
            for cue in block["dialogue_cues"]
        ]
        authored_cues = authored_segment["cues"]
        if len(authored_cues) != len(expected_cues):
            raise DubbingScriptError(
                f"{segment_id} cue coverage differs from the current Storyboard"
            )
        cues = [
            _validate_cue(
                segment_id=segment_id,
                authored=authored,
                expected=expected,
                picture_duration=float(picture["picture_duration_seconds"]),
                narration_mode=str(project["narration_mode"]),
                allow_pending_prompt=allow_pending_prompts,
            )
            for authored, expected in zip(
                authored_cues,
                expected_cues,
                strict=True,
            )
        ]
        validated_segments[segment_id] = {"picture": picture, "cues": cues}
    speaker_cues: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for segment_id, segment in validated_segments.items():
        for cue in segment["cues"]:
            speaker_cues.setdefault(
                str(cue["speaker_entity_id"]), []
            ).append((segment_id, cue))
    for speaker_id, ordered_cues in speaker_cues.items():
        finalized = [
            (segment_id, cue)
            for segment_id, cue in ordered_cues
            if not cue["elevenlabs_prompt_pending"]
        ]
        if not finalized:
            continue
        first_segment_id, first_cue = finalized[0]
        if not first_cue["elevenlabs_prompt"].startswith(
            SAUDI_ACCENT_AUDIO_TAG
        ):
            raise DubbingScriptError(
                f"{first_segment_id}/{first_cue['line_id']} is the first "
                f"project Cue for {speaker_id} and must begin with "
                f"{SAUDI_ACCENT_AUDIO_TAG}"
            )
        repeated = [
            f"{segment_id}/{cue['line_id']}"
            for segment_id, cue in finalized[1:]
            if SAUDI_ACCENT_AUDIO_TAG in cue["elevenlabs_prompt"]
        ]
        if repeated:
            raise DubbingScriptError(
                f"{speaker_id} repeats the project-level Saudi accent lock: "
                + ", ".join(repeated)
            )
    return {
        "contract": DUBBING_SCRIPT_CONTRACT,
        "path": path,
        "sha256": sha256_file(path),
        "title": document["title"],
        "header": document["header"],
        "segments": validated_segments,
    }


def inspect_dubbing_inputs(task_dir: Path) -> dict[str, Any]:
    """Return ephemeral deterministic facts for the model authoring work order."""

    task_dir = task_dir.expanduser().resolve(strict=True)
    project = load_project_context(task_dir)
    handoff = load_segment_handoff(task_dir)
    source_authority = {
        "screenplay": SOURCE_SCREENPLAY,
        "screenplay_sha256": _source_hash(
            task_dir,
            SOURCE_SCREENPLAY,
            label="source screenplay",
        ),
        "storyboard": SOURCE_STORYBOARD,
        "storyboard_sha256": _source_hash(
            task_dir,
            SOURCE_STORYBOARD,
            label="source Storyboard",
        ),
    }
    segments: list[dict[str, Any]] = []
    for segment_id, handoff_segment in handoff.items():
        paths = _expected_media_paths(task_dir, segment_id)
        for label, path in paths.items():
            if not path.is_file() or path.stat().st_size <= 0:
                raise DubbingScriptError(f"{segment_id} lacks {label}: {path}")
        cues = [
            cue
            for block in handoff_segment["timeline_blocks"]
            for cue in block["dialogue_cues"]
        ]
        segments.append(
            {
                "segment_id": segment_id,
                "source_video": _relative(task_dir, paths["Source Video"]),
                "picture_sha256": sha256_file(paths["Source Video"]),
                "picture_duration_seconds": round(
                    _media_duration(paths["Source Video"]), 6
                ),
                "production_record": _relative(
                    task_dir, paths["Production Record"]
                ),
                "production_record_sha256": sha256_file(
                    paths["Production Record"]
                ),
                "last_frame": _relative(task_dir, paths["Last Frame"]),
                "last_frame_sha256": sha256_file(paths["Last Frame"]),
                "cues": [
                    {
                        "cue_id": cue["cue_id"],
                        "speaker_entity_id": cue["speaker_entity_id"],
                        "delivery_mode": cue["delivery_mode"],
                        "storyboard_tc_in": _seconds_timecode(
                            float(cue["start_seconds"])
                        ),
                        "storyboard_tc_out": _seconds_timecode(
                            float(cue["end_seconds"])
                        ),
                        "storyboard_reference_text": cue["exact_text"],
                    }
                    for cue in cues
                ],
            }
        )
    return {
        "status": "READY_FOR_MODEL_AUTHORING",
        "output": DUBBING_SCRIPT_RELATIVE_PATH.as_posix(),
        "project": {
            "target_language": project["target_language"],
            "target_country": project["target_country"],
            "narration_mode": project["narration_mode"],
            "accent_profile": ACCENT_LOCK_PHRASE,
        },
        "source_authority": source_authority,
        "segments": segments,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("inspect", "validate-draft", "validate"):
        command_parser = subparsers.add_parser(command)
        command_parser.add_argument("--task-dir", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            result = inspect_dubbing_inputs(args.task_dir)
        else:
            script = load_dubbing_script(
                args.task_dir,
                verify_media_segment="*",
                allow_pending_prompts=args.command == "validate-draft",
            )
            result = {
                "status": (
                    "PASS_DRAFT_READY_FOR_PROMPT_TRANSCRIPTION"
                    if args.command == "validate-draft"
                    else "PASS"
                ),
                "contract": script["contract"],
                "path": str(script["path"]),
                "sha256": script["sha256"],
                "segment_count": len(script["segments"]),
                "cue_count": sum(
                    len(segment["cues"])
                    for segment in script["segments"].values()
                ),
            }
    except (DubbingScriptError, OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
