"""Validate and normalize ElevenLabs voice-reference authority."""

from __future__ import annotations

import re
import struct
import wave
from pathlib import Path, PurePosixPath
from typing import Any

from voice_casting import VOICE_CATALOG_RELATIVE_PATH, load_voice_catalog
from arabic_short_drama.contracts.dubbing import validate_arabic_tts_text
from arabic_short_drama.core.contract_ids import (
    VOICE_GENERATION_AUTHORITY_CONTRACT,
)
from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.core.validation import StoryVideoError
from arabic_short_drama.media.ffmpeg import (
    MediaCommandError,
)
from arabic_short_drama.media.ffmpeg import (
    run as run_media_command,
)

REPOSITORY_ROOT = ProjectPaths.resolve(Path(__file__)).repository_root


VOICE_SAMPLE_RATE_HZ = 48000
VOICE_CHANNELS = 2
VOICE_SAMPLE_WIDTH_BYTES = 2
VOICE_MAX_EDGE_SILENCE_SECONDS = 1.0
VOICE_MAX_INTERNAL_WORD_GAP_SECONDS = 0.8
VOICE_MAX_PUNCTUATED_WORD_GAP_SECONDS = 1.5
VOICE_DURATION_TOLERANCE_SECONDS = 0.02
VOICE_DURATION_POLICY = "natural_duration_from_exact_sample_text"


class VoiceAuthorityError(StoryVideoError):
    """Raised when repository-owned voice evidence is missing or inconsistent."""


def _wav_evidence(path: Path) -> dict[str, Any] | None:
    try:
        with wave.open(str(path), "rb") as source:
            if (
                source.getcomptype() != "NONE"
                or source.getframerate() != VOICE_SAMPLE_RATE_HZ
                or source.getnchannels() != VOICE_CHANNELS
                or source.getsampwidth() != VOICE_SAMPLE_WIDTH_BYTES
                or source.getnframes() <= 0
            ):
                return None
            return {
                "duration_seconds": source.getnframes() / float(source.getframerate()),
                "sample_frames": source.getnframes(),
            }
    except (FileNotFoundError, OSError, wave.Error):
        return None


def _brief(character: dict[str, Any]) -> dict[str, Any]:
    return {
        "contract": VOICE_GENERATION_AUTHORITY_CONTRACT,
        "entity_id": character["entity_id"],
        "voice_description_en": character["voice_description_en"],
        "sample_text_ar": character["voice_sample_text_ar"],
        "sample_tts_text_ar": character["voice_sample_tts_text_ar"],
        "generation_prompt": character["voice_generation_prompt"],
        "output": {
            "sample_rate_hz": VOICE_SAMPLE_RATE_HZ,
            "channels": VOICE_CHANNELS,
            "codec": "pcm_s16le",
            "duration_policy": VOICE_DURATION_POLICY,
            "timing_authority": "provider_exact_word_subtitles",
            "max_lead_in_seconds": VOICE_MAX_EDGE_SILENCE_SECONDS,
            "max_trailing_silence_seconds": VOICE_MAX_EDGE_SILENCE_SECONDS,
            "max_internal_word_gap_seconds": VOICE_MAX_INTERNAL_WORD_GAP_SECONDS,
        },
    }


def _expected_words(text: str) -> list[str]:
    return [
        "".join(character.casefold() for character in token if character.isalnum())
        for token in re.findall(r"[^\W_]+(?:['’][^\W_]+)*", text, flags=re.UNICODE)
    ]


def _allowed_word_gap_seconds(text: str, word_index: int) -> float:
    """Allow natural sentence/phrase pauses without tolerating silent dropouts."""

    matches = list(
        re.finditer(
            r"[^\W_]+(?:['’][^\W_]+)*",
            text,
            flags=re.UNICODE,
        )
    )
    if word_index <= 0 or word_index >= len(matches):
        return VOICE_MAX_INTERNAL_WORD_GAP_SECONDS
    separator = text[matches[word_index - 1].end() : matches[word_index].start()]
    if re.search(r"[,.!?;:،؛؟…]", separator):
        return VOICE_MAX_PUNCTUATED_WORD_GAP_SECONDS
    return VOICE_MAX_INTERNAL_WORD_GAP_SECONDS


def _normalize_to_contract(source: Path, target: Path) -> float:
    """Normalize only the PCM transport format; preserve the authored timeline."""

    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.tmp.wav")
    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(source),
        "-ar",
        str(VOICE_SAMPLE_RATE_HZ),
        "-ac",
        str(VOICE_CHANNELS),
        "-c:a",
        "pcm_s16le",
        str(temporary),
    ]
    try:
        run_media_command(command, context="Voice PCM normalization")
        evidence = _wav_evidence(temporary)
        if evidence is None:
            raise VoiceAuthorityError(
                f"Normalized voice does not meet the PCM transport contract: {target}"
            )
        temporary.replace(target)
        return evidence["duration_seconds"]
    except MediaCommandError as exc:
        raise VoiceAuthorityError(
            f"Could not normalize voice transport: {target}"
        ) from exc
    finally:
        temporary.unlink(missing_ok=True)

def _catalog_reference_file(repository_root: Path, raw_path: Any, label: str) -> Path:
    if not isinstance(raw_path, str) or not raw_path:
        raise VoiceAuthorityError(f"{label} is missing from the voice catalog.")
    portable = PurePosixPath(raw_path)
    try:
        resolved = repository_root.joinpath(*portable.parts).resolve(strict=True)
    except (FileNotFoundError, OSError) as exc:
        raise VoiceAuthorityError(f"{label} cannot be inspected: {raw_path}") from exc
    if not resolved.is_file():
        raise VoiceAuthorityError(f"{label} must identify a regular file: {raw_path}")
    return resolved


def _pcm_data_size(path: Path) -> int:
    """Return PCM payload bytes, including streamed WAVs with 0xffffffff sizes."""

    file_size = path.stat().st_size
    with path.open("rb") as source:
        header = source.read(12)
        if (
            len(header) != 12
            or header[:4] not in (b"RIFF", b"RF64")
            or header[8:] != b"WAVE"
        ):
            raise VoiceAuthorityError(f"Not a RIFF/RF64 WAV file: {path}")
        while source.tell() + 8 <= file_size:
            chunk_id = source.read(4)
            size_bytes = source.read(4)
            if len(chunk_id) != 4 or len(size_bytes) != 4:
                break
            declared_size = struct.unpack("<I", size_bytes)[0]
            payload_offset = source.tell()
            if chunk_id == b"data":
                available = file_size - payload_offset
                return (
                    available
                    if declared_size == 0xFFFFFFFF
                    else min(declared_size, available)
                )
            if declared_size == 0xFFFFFFFF:
                raise VoiceAuthorityError(
                    f"Indeterminate non-audio WAV chunk in {path}"
                )
            source.seek(declared_size + (declared_size % 2), 1)
    raise VoiceAuthorityError(f"WAV evidence has no audio data chunk: {path}")


def _validated_wav_evidence(path: Path) -> dict[str, Any]:
    try:
        with wave.open(str(path), "rb") as source:
            channels = source.getnchannels()
            sample_rate = source.getframerate()
            sample_width = source.getsampwidth()
            compression = source.getcomptype()
    except (OSError, EOFError, wave.Error) as exc:
        raise VoiceAuthorityError(f"Invalid WAV evidence at {path}: {exc}") from exc
    if compression != "NONE":
        raise VoiceAuthorityError(
            f"Voice evidence must be uncompressed PCM WAV: {path}"
        )
    codec = {
        1: "pcm_u8",
        2: "pcm_s16le",
        3: "pcm_s24le",
        4: "pcm_s32le",
    }.get(sample_width)
    block_align = channels * sample_width
    pcm_data_size = _pcm_data_size(path)
    if codec is None or sample_rate <= 0 or block_align <= 0 or pcm_data_size <= 0:
        raise VoiceAuthorityError(f"Unsupported or empty WAV evidence at {path}")
    if pcm_data_size % block_align:
        raise VoiceAuthorityError(
            f"PCM payload is not aligned to complete sample frames: {path}"
        )
    sample_frames = pcm_data_size // block_align
    return {
        "duration_seconds": round(sample_frames / float(sample_rate), 6),
        "byte_size": path.stat().st_size,
        "audio_stream": {
            "codec": codec,
            "sample_rate_hz": sample_rate,
            "channels": channels,
        },
    }


def _validate_dynamic_timing(
    *, asset_id: str, sample_text: str, evidence: Any, audio_duration: float
) -> None:
    if not isinstance(evidence, dict) or set(evidence) != {"uri", "words"}:
        raise VoiceAuthorityError(
            f"character {asset_id} lacks compact dynamic-duration evidence"
        )
    words = evidence.get("words")
    if not isinstance(words, list) or not words:
        raise VoiceAuthorityError(
            f"character {asset_id} lacks exact sample word timing"
        )
    actual_words: list[str] = []
    previous_end = 0.0
    previous_start = 0.0
    gap_violation = False
    first_start = 0.0
    last_end = 0.0
    for index, word in enumerate(words):
        if (
            not isinstance(word, dict)
            or set(word) != {"text", "start_seconds", "end_seconds"}
            or not isinstance(word.get("text"), str)
        ):
            raise VoiceAuthorityError(
                f"character {asset_id} has invalid sample word timing"
            )
        start = word.get("start_seconds")
        end = word.get("end_seconds")
        if (
            isinstance(start, bool)
            or isinstance(end, bool)
            or not isinstance(start, (int, float))
            or not isinstance(end, (int, float))
            or start < 0
            or end <= start
            or end > audio_duration + VOICE_DURATION_TOLERANCE_SECONDS
            or (index and start < previous_start)
            or (index and end < previous_end)
        ):
            raise VoiceAuthorityError(
                f"character {asset_id} has word timing outside its voice WAV"
            )
        if index:
            gap = float(start) - previous_end
            if gap > _allowed_word_gap_seconds(sample_text, index):
                gap_violation = True
        else:
            first_start = float(start)
        previous_end = float(end)
        previous_start = float(start)
        last_end = float(end)
        actual_words.append(
            "".join(
                character.casefold()
                for character in word["text"]
                if character.isalnum()
            )
        )
    if actual_words != _expected_words(sample_text):
        raise VoiceAuthorityError(
            f"character {asset_id} spoken words differ from its sample text"
        )
    if (
        first_start > VOICE_MAX_EDGE_SILENCE_SECONDS
        or audio_duration - last_end > VOICE_MAX_EDGE_SILENCE_SECONDS
        or gap_violation
    ):
        raise VoiceAuthorityError(
            f"character {asset_id} has an anomalous sample-text pause"
        )


def validate_voice_authority(
    task_root: Path, *, repository_root: Path = REPOSITORY_ROOT
) -> dict[str, Any]:
    task_root = task_root.expanduser().resolve()
    repository_root = repository_root.expanduser().resolve()
    del task_root
    catalog = load_voice_catalog(repository_root=repository_root)

    validated: list[dict[str, Any]] = []
    for asset_id, voice in sorted(catalog["voices"].items()):
        reference = voice["reference"]
        audio_path = _catalog_reference_file(
            repository_root,
            reference.get("path"),
            f"character {asset_id} voice.reference.path",
        )
        evidence = _validated_wav_evidence(audio_path)
        stream = evidence["audio_stream"]
        if (
            stream["codec"] != "pcm_s16le"
            or stream["sample_rate_hz"] != VOICE_SAMPLE_RATE_HZ
            or stream["channels"] != VOICE_CHANNELS
        ):
            raise VoiceAuthorityError(
                f"character {asset_id} voice must be pcm_s16le, "
                f"{VOICE_SAMPLE_RATE_HZ} Hz, {VOICE_CHANNELS} channels"
            )
        brief = voice.get("generation")
        if (
            not isinstance(brief, dict)
            or brief.get("contract") != VOICE_GENERATION_AUTHORITY_CONTRACT
            or brief.get("entity_id") != asset_id
            or not isinstance(brief.get("sample_text_ar"), str)
            or not brief["sample_text_ar"].strip()
            or not isinstance(brief.get("sample_tts_text_ar"), str)
            or not brief["sample_tts_text_ar"].strip()
            or brief.get("output", {}).get("duration_policy") != VOICE_DURATION_POLICY
            or "duration_seconds" in brief.get("output", {})
            or not isinstance(brief.get("evidence"), dict)
            or brief["evidence"].get("uri") != reference.get("uri")
        ):
            raise VoiceAuthorityError(
                f"character {asset_id} voice generation evidence is stale or incomplete"
            )
        try:
            validate_arabic_tts_text(
                exact_text=brief["sample_text_ar"],
                tts_text=brief["sample_tts_text_ar"],
                context=f"character {asset_id} voice sample",
            )
        except ValueError as exc:
            raise VoiceAuthorityError(str(exc)) from exc
        _validate_dynamic_timing(
            asset_id=asset_id,
            sample_text=brief["sample_text_ar"],
            evidence=brief["evidence"],
            audio_duration=evidence["duration_seconds"],
        )
        validated.append(
            {
                "asset_id": asset_id,
                "name": asset_id,
                "reference_path": reference["path"],
                "sample_text_ar": brief["sample_text_ar"],
                "evidence": evidence,
            }
        )

    return {
        "result": "PASS",
        "catalog_path": str((repository_root / VOICE_CATALOG_RELATIVE_PATH).resolve()),
        "speaker_count": len(validated),
        "remote_service_calls": 0,
        "speakers": validated,
    }
