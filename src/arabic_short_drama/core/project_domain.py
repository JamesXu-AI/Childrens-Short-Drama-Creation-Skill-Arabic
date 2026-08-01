"""Fixed identity for the Arabic short-drama production workflow."""

from __future__ import annotations

import re
from typing import Any

PRODUCTION_TYPE = "arabic_short_drama"
ASPECT_RATIO = "16:9"
DEFAULT_RESOLUTION = "1080p"
DEFAULT_VISUAL_STYLE = "3D Healing Animation"
SUPPORTED_RESOLUTIONS = frozenset({"480p", "720p", "1080p", "4k"})
NARRATION_ONLY_MODE = "narration"
NON_NARRATION_MODE = "non_narration"
DEFAULT_NARRATION_MODE = NARRATION_ONLY_MODE
NARRATION_MODES = frozenset({NARRATION_ONLY_MODE, NON_NARRATION_MODE})
TARGET_LANGUAGE = "Arabic"
TARGET_COUNTRY = "Saudi Arabia"
SPEECH_AUDIO_SOURCE = "elevenlabs_dubbed"
NARRATION_SOUND_EFFECTS_AUDIO_SOURCE = "none"
NON_NARRATION_SOUND_EFFECTS_AUDIO_SOURCE = "seedance_native"
# Compatibility name for code paths that apply only to non-narration dialogue.
SOUND_EFFECTS_AUDIO_SOURCE = NON_NARRATION_SOUND_EFFECTS_AUDIO_SOURCE
ARABIC_SCRIPT_RE = re.compile(
    r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]"
)
LATIN_LETTER_RE = re.compile(r"[A-Za-z]")


class ProjectDomainError(ValueError):
    """Raised when screenplay-owned project identity is invalid."""


def seedance_generate_audio_for_narration_mode(narration_mode: str) -> bool:
    if narration_mode == NARRATION_ONLY_MODE:
        return False
    if narration_mode == NON_NARRATION_MODE:
        return True
    raise ProjectDomainError(f"Unsupported narration mode: {narration_mode}")


def sound_effects_audio_source_for_narration_mode(narration_mode: str) -> str:
    return (
        NON_NARRATION_SOUND_EFFECTS_AUDIO_SOURCE
        if seedance_generate_audio_for_narration_mode(narration_mode)
        else NARRATION_SOUND_EFFECTS_AUDIO_SOURCE
    )


def validate_arabic_dialogue(text: Any, *, context: str) -> str:
    """Require Arabic-only spoken authority while permitting digits/punctuation."""

    if not isinstance(text, str) or not text.strip():
        raise ProjectDomainError(f"{context} Arabic dialogue must be present.")
    normalized = text.strip()
    if ARABIC_SCRIPT_RE.search(normalized) is None:
        raise ProjectDomainError(f"{context} must contain Arabic-script dialogue.")
    if LATIN_LETTER_RE.search(normalized):
        raise ProjectDomainError(
            f"{context} must not mix Latin letters into Arabic dialogue."
        )
    return normalized


def validate_project_context(
    payload: Any, *, context: str = "screenplay.md"
) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ProjectDomainError(f"{context} project context must be one mapping.")
    expected = {
        "production_type": PRODUCTION_TYPE,
        "aspect_ratio": ASPECT_RATIO,
        "target_language": TARGET_LANGUAGE,
        "target_country": TARGET_COUNTRY,
        "speech_audio_source": SPEECH_AUDIO_SOURCE,
    }
    for field, value in expected.items():
        if payload.get(field) != value:
            raise ProjectDomainError(f"{context} {field} must be {value}.")
    narration_mode = payload.get("narration_mode")
    if narration_mode not in NARRATION_MODES:
        raise ProjectDomainError(
            f"{context} narration_mode must be one of {sorted(NARRATION_MODES)}."
        )
    expected_sound_effects = sound_effects_audio_source_for_narration_mode(
        str(narration_mode)
    )
    if payload.get("sound_effects_audio_source") != expected_sound_effects:
        raise ProjectDomainError(
            f"{context} sound_effects_audio_source must be "
            f"{expected_sound_effects} for {narration_mode}."
        )
    resolution = payload.get("resolution")
    if resolution not in SUPPORTED_RESOLUTIONS:
        raise ProjectDomainError(
            f"{context} resolution must be one of "
            f"{sorted(SUPPORTED_RESOLUTIONS)}."
        )
    visual_style = payload.get("visual_style")
    if not isinstance(visual_style, str) or not visual_style.strip():
        raise ProjectDomainError(f"{context} Visual Style must be present.")
    return payload
