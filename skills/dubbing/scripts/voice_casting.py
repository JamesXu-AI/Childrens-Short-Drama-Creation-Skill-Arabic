"""Validate dubbing-owned voice casting and reusable voice authority."""

from __future__ import annotations

import json
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlsplit

from arabic_short_drama.contracts.dubbing import (
    ACCENT_LOCK_PHRASE,
    validate_arabic_tts_text,
)
from arabic_short_drama.contracts.role_scope import load_character_performance_map
from arabic_short_drama.core.contract_ids import (
    DUBBING_VOICE_CASTING_CONTRACT,
    DUBBING_VOICE_CATALOG_CONTRACT,
    VOICE_GENERATION_AUTHORITY_CONTRACT,
)
from arabic_short_drama.core.json_io import load_json_object
from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.core.project_domain import ARABIC_SCRIPT_RE, LATIN_LETTER_RE
from arabic_short_drama.core.validation import ASSET_ID_RE

REPOSITORY_ROOT = ProjectPaths.resolve(Path(__file__)).repository_root
VOICE_CASTING_RELATIVE_PATH = Path("dubbing/voice-casting.json")
VOICE_CATALOG_RELATIVE_PATH = Path("workspace/voices/voices.json")
VOICE_MEDIA_RELATIVE_PATH = Path("workspace/voices")

CASTING_ROOT_KEYS = {"contract", "voices"}
CASTING_VOICE_KEYS = {
    "entity_id",
    "voice_description_en",
    "voice_sample_text_ar",
    "voice_sample_tts_text_ar",
    "voice_generation_prompt",
}
VOICE_PROMPT_KEYS = {
    "text_ar",
    "voice_direction_en",
    "delivery_en",
    "exclusions_en",
}
CATALOG_ROOT_KEYS = {"contract", "path_resolution", "voices"}
CATALOG_VOICE_KEYS = {"description_en", "reference", "generation"}
REFERENCE_KEYS = {"path", "uri"}
MAX_VOICE_PROMPT_CHARS = 2000
MAX_NARRATION_WINDOW_ADJUSTMENT_SECONDS = 0.75
MIN_REVIEWED_STABILITY = 0.55
MAX_REVIEWED_STABILITY = 0.90
MIN_REVIEWED_STYLE = 0.0
MAX_REVIEWED_STYLE = 0.30


class VoiceCastingError(RuntimeError):
    """Raised when dubbing-owned voice authority is invalid."""


def _exact(value: Any, keys: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise VoiceCastingError(f"{label} must be an object")
    missing = sorted(keys - set(value))
    unknown = sorted(set(value) - keys)
    if missing or unknown:
        raise VoiceCastingError(
            f"{label} must use exact keys; missing={missing}, unknown={unknown}"
        )
    return value


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise VoiceCastingError(f"{label} must be non-empty text")
    return value.strip()


def _text_list(value: Any, label: str) -> list[str]:
    if (
        not isinstance(value, list)
        or not value
        or any(not isinstance(item, str) or not item.strip() for item in value)
    ):
        raise VoiceCastingError(f"{label} must be a non-empty text array")
    return [item.strip() for item in value]


def _voice_prompt(
    value: Any,
    *,
    label: str,
    sample_text_ar: str,
    description_en: str,
) -> dict[str, Any]:
    raw = _exact(value, VOICE_PROMPT_KEYS, label)
    prompt = {
        "text_ar": _text(raw["text_ar"], f"{label}.text_ar"),
        "voice_direction_en": _text(
            raw["voice_direction_en"], f"{label}.voice_direction_en"
        ),
        "delivery_en": _text(raw["delivery_en"], f"{label}.delivery_en"),
        "exclusions_en": _text_list(
            raw["exclusions_en"], f"{label}.exclusions_en"
        ),
    }
    if prompt["text_ar"] != sample_text_ar:
        raise VoiceCastingError(
            f"{label}.text_ar must exactly equal voice_sample_text_ar"
        )
    if prompt["voice_direction_en"] != description_en:
        raise VoiceCastingError(
            f"{label}.voice_direction_en must equal voice_description_en"
        )
    if len(json.dumps(prompt, ensure_ascii=False, separators=(",", ":"))) > (
        MAX_VOICE_PROMPT_CHARS
    ):
        raise VoiceCastingError(
            f"{label} exceeds the {MAX_VOICE_PROMPT_CHARS}-character limit"
        )
    return prompt


def _parse_casting_voice(index: int, value: Any) -> dict[str, Any]:
    label = f"voices[{index}]"
    raw = _exact(value, CASTING_VOICE_KEYS, label)
    entity_id = _text(raw["entity_id"], f"{label}.entity_id")
    if not ASSET_ID_RE.fullmatch(entity_id):
        raise VoiceCastingError(f"{label}.entity_id is not canonical")
    description = _text(
        raw["voice_description_en"], f"{label}.voice_description_en"
    )
    sample = _text(raw["voice_sample_text_ar"], f"{label}.voice_sample_text_ar")
    if not ARABIC_SCRIPT_RE.search(sample) or LATIN_LETTER_RE.search(sample):
        raise VoiceCastingError(
            f"{entity_id} voice sample must be Arabic without Latin text"
        )
    if not 100 <= len(sample) <= 1000:
        raise VoiceCastingError(
            f"{entity_id} voice sample must be 100..1000 characters"
        )
    sample_tts = _text(
        raw["voice_sample_tts_text_ar"],
        f"{label}.voice_sample_tts_text_ar",
    )
    try:
        validate_arabic_tts_text(
            exact_text=sample,
            tts_text=sample_tts,
            context=f"{entity_id} voice sample",
        )
    except ValueError as exc:
        raise VoiceCastingError(str(exc)) from exc
    if "Saudi Arabic" not in description or ACCENT_LOCK_PHRASE not in description:
        raise VoiceCastingError(
            f"{entity_id} voice description must lock the neutral urban Riyadh "
            "Saudi accent profile"
        )
    return {
        "entity_id": entity_id,
        "voice_description_en": description,
        "voice_sample_text_ar": sample,
        "voice_sample_tts_text_ar": sample_tts,
        "voice_generation_prompt": _voice_prompt(
            raw["voice_generation_prompt"],
            label=f"{label}.voice_generation_prompt",
            sample_text_ar=sample,
            description_en=description,
        ),
    }


def load_voice_casting(task_root: Path) -> dict[str, Any]:
    """Load the task-owned voice casting and require exact speaker coverage."""

    task_root = task_root.expanduser().resolve(strict=True)
    path = task_root / VOICE_CASTING_RELATIVE_PATH
    payload = load_json_object(
        path,
        label="dubbing voice casting",
        error_type=VoiceCastingError,
    )
    _exact(payload, CASTING_ROOT_KEYS, "voice-casting root")
    if payload["contract"] != DUBBING_VOICE_CASTING_CONTRACT:
        raise VoiceCastingError("voice-casting contract is invalid")
    raw_voices = payload["voices"]
    if not isinstance(raw_voices, list) or not raw_voices:
        raise VoiceCastingError("voice-casting voices must be a non-empty array")
    voices = [_parse_casting_voice(index, row) for index, row in enumerate(raw_voices)]
    actual = [voice["entity_id"] for voice in voices]
    if len(actual) != len(set(actual)):
        raise VoiceCastingError("voice-casting repeats a speaker entity ID")

    performance = load_character_performance_map(task_root)
    expected = list(
        dict.fromkeys(
            call["entity_id"]
            for segment in performance["scene_segment_calls"]
            for call in segment["calls"]
            if call["entity_kind"] == "individual" and call["speaks"]
        )
    )
    if actual != expected:
        raise VoiceCastingError(
            "voice-casting voices must exactly cover speaking individuals in "
            f"screenplay order; expected={expected}, actual={actual}"
        )
    return {"contract": DUBBING_VOICE_CASTING_CONTRACT, "voices": voices}


def empty_voice_catalog() -> dict[str, Any]:
    return {
        "contract": DUBBING_VOICE_CATALOG_CONTRACT,
        "path_resolution": "repository_root_relative",
        "voices": {},
    }


def _voice_reference_path(
    repository_root: Path, *, entity_id: str, raw_path: Any
) -> tuple[str, Path]:
    path_value = _text(raw_path, f"voice {entity_id} reference.path")
    portable = PurePosixPath(path_value)
    expected = PurePosixPath("workspace", "voices", entity_id, "voice.wav")
    if portable.is_absolute() or portable != expected or ".." in portable.parts:
        raise VoiceCastingError(
            f"voice {entity_id} reference.path must be {expected.as_posix()}"
        )
    try:
        resolved = repository_root.joinpath(*portable.parts).resolve(strict=True)
    except (FileNotFoundError, OSError) as exc:
        raise VoiceCastingError(
            f"voice {entity_id} reference file is missing: {path_value}"
        ) from exc
    if not resolved.is_file():
        raise VoiceCastingError(f"voice {entity_id} reference must be a file")
    return path_value, resolved


def load_voice_catalog(
    *, repository_root: Path = REPOSITORY_ROOT
) -> dict[str, Any]:
    """Load the dubbing-owned reusable voice catalog."""

    repository_root = repository_root.expanduser().resolve()
    path = repository_root / VOICE_CATALOG_RELATIVE_PATH
    payload = load_json_object(
        path,
        label="dubbing voice catalog",
        error_type=VoiceCastingError,
    )
    _exact(payload, CATALOG_ROOT_KEYS, "voice-catalog root")
    if (
        payload["contract"] != DUBBING_VOICE_CATALOG_CONTRACT
        or payload["path_resolution"] != "repository_root_relative"
    ):
        raise VoiceCastingError("voice-catalog fixed fields are invalid")
    raw_voices = payload["voices"]
    if not isinstance(raw_voices, dict):
        raise VoiceCastingError("voice-catalog voices must be an object")
    voices: dict[str, dict[str, Any]] = {}
    voice_ids: dict[str, str] = {}
    for entity_id, raw in raw_voices.items():
        if not isinstance(entity_id, str) or not ASSET_ID_RE.fullmatch(entity_id):
            raise VoiceCastingError(f"invalid voice entity ID: {entity_id!r}")
        voice = _exact(raw, CATALOG_VOICE_KEYS, f"voice {entity_id}")
        reference = _exact(
            voice["reference"], REFERENCE_KEYS, f"voice {entity_id} reference"
        )
        path_value, _ = _voice_reference_path(
            repository_root,
            entity_id=entity_id,
            raw_path=reference["path"],
        )
        uri = _text(reference["uri"], f"voice {entity_id} reference.uri")
        parsed = urlsplit(uri)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            raise VoiceCastingError(f"voice {entity_id} reference.uri must be HTTP(S)")
        generation = voice["generation"]
        if (
            not isinstance(generation, dict)
            or generation.get("contract") != VOICE_GENERATION_AUTHORITY_CONTRACT
            or generation.get("entity_id") != entity_id
        ):
            raise VoiceCastingError(
                f"voice {entity_id} generation authority is stale"
            )
        provider = generation.get("elevenlabs")
        voice_id = provider.get("voice_id") if isinstance(provider, dict) else None
        if not isinstance(voice_id, str) or not voice_id.strip():
            raise VoiceCastingError(f"voice {entity_id} lacks an ElevenLabs voice ID")
        if voice_id in voice_ids:
            raise VoiceCastingError(
                f"ElevenLabs voice ID is reused by {voice_ids[voice_id]} and {entity_id}"
            )
        voice_ids[voice_id] = entity_id
        voices[entity_id] = {
            "description_en": _text(
                voice["description_en"], f"voice {entity_id} description_en"
            ),
            "reference": {"path": path_value, "uri": uri},
            "generation": generation,
        }
    return {
        "contract": DUBBING_VOICE_CATALOG_CONTRACT,
        "path_resolution": "repository_root_relative",
        "voices": voices,
    }


def elevenlabs_voice_map(catalog: dict[str, Any]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for entity_id, voice in catalog.get("voices", {}).items():
        generation = voice.get("generation") if isinstance(voice, dict) else None
        provider = generation.get("elevenlabs") if isinstance(generation, dict) else None
        voice_id = provider.get("voice_id") if isinstance(provider, dict) else None
        if isinstance(voice_id, str) and voice_id:
            mapping[str(entity_id)] = voice_id
    return mapping


__all__ = [
    "MAX_NARRATION_WINDOW_ADJUSTMENT_SECONDS",
    "MAX_REVIEWED_STABILITY",
    "MAX_REVIEWED_STYLE",
    "MIN_REVIEWED_STABILITY",
    "MIN_REVIEWED_STYLE",
    "REPOSITORY_ROOT",
    "VOICE_CASTING_RELATIVE_PATH",
    "VOICE_CATALOG_RELATIVE_PATH",
    "VOICE_MEDIA_RELATIVE_PATH",
    "VoiceCastingError",
    "elevenlabs_voice_map",
    "empty_voice_catalog",
    "load_voice_casting",
    "load_voice_catalog",
]
