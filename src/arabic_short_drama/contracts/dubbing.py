"""Shared Dubbing pronunciation and delivered-audio contracts."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from typing import Any

from arabic_short_drama.core.contract_ids import (
    ARABIC_PRONUNCIATION_CONTRACT,
    SEEDANCE_ORIGINAL_AUDIO_DIALOGUE_REPLACEMENT_CONTRACT,
    SEEDANCE_SILENT_PICTURE_NARRATION_CONTRACT,
)
from arabic_short_drama.core.project_domain import (
    NARRATION_ONLY_MODE,
    NON_NARRATION_MODE,
    seedance_generate_audio_for_narration_mode,
    sound_effects_audio_source_for_narration_mode,
    validate_arabic_dialogue,
)

TTS_MODEL_ID = "eleven_v3"
ELEVENLABS_REQUEST_SHAPE = "fixed_voice_id_robust_seed_project_take_v1"
ELEVENLABS_VOICE_STABILITY = 1.0
ELEVENLABS_OPTIONAL_REQUEST_FIELDS = [
    "seed",
    "voice_settings",
]
ELEVENLABS_CONTINUITY_POLICY = "one_project_take_per_speaker_v1"
ELEVENLABS_PROJECT_GENERATION_POLICY = "one_request_per_project_speaker"
ELEVENLABS_MAX_PROJECT_PROMPT_CHARACTERS = 5000
LANGUAGE_CODE = "ar"
ACCENT_PROFILE_ID = "saudi_arabic_neutral_urban_riyadh_v1"
SAUDI_ACCENT_AUDIO_TAG = "[strong Saudi Arabic accent]"
PRONUNCIATION_AUTHORITY_POLICY = "model_authored_per_cue"
ACCENT_LOCK_PHRASE = "neutral urban Riyadh Saudi accent"


def elevenlabs_voice_seed(voice_id: str) -> int:
    """Return the stable per-Voice-ID seed used by every v3 request."""

    normalized = voice_id.strip()
    if not normalized:
        raise ValueError("ElevenLabs voice ID must not be empty")
    return int.from_bytes(
        hashlib.sha256(normalized.encode("utf-8")).digest()[:4],
        "big",
    )

# Arabic combining marks, including Qur'anic annotation ranges. The wider range
# prevents a model-authored vocalized string from bypassing reversibility checks.
ARABIC_DIACRITICS_RE = re.compile(
    "["
    "\u0610-\u061a"
    "\u064b-\u065f"
    "\u0670"
    "\u06d6-\u06ed"
    "]"
)
AUDIO_TAG_RE = re.compile(r"\[[^\[\]\r\n]{1,80}\]")
ENGLISH_AUDIO_TAG_RE = re.compile(r"\[[A-Za-z][A-Za-z0-9 ,.'!?-]{0,79}\]")
SSML_TAG_RE = re.compile(r"<[^>]+>")


class ArabicPronunciationError(ValueError):
    """Raised when model-authored TTS text changes locked Arabic dialogue."""


def strip_arabic_diacritics(text: str) -> str:
    """Remove Arabic combining marks without changing letters or punctuation."""

    normalized = unicodedata.normalize("NFC", text)
    return ARABIC_DIACRITICS_RE.sub("", normalized)


def validate_arabic_tts_text(
    *,
    exact_text: Any,
    tts_text: Any,
    context: str = "ElevenLabs Arabic cue",
) -> dict[str, Any]:
    """Validate reversible model-authored tashkeel without choosing pronunciation."""

    locked = validate_arabic_dialogue(exact_text, context=context)
    if ARABIC_DIACRITICS_RE.search(locked):
        raise ArabicPronunciationError(
            f"{context} exact_text must remain unvocalized; tashkeel belongs "
            "only in model-authored tts_text."
        )
    rendered = validate_arabic_dialogue(tts_text, context=f"{context} tts_text")
    rendered = unicodedata.normalize("NFC", rendered)
    if strip_arabic_diacritics(rendered) != locked:
        raise ArabicPronunciationError(
            f"{context} tts_text changes letters, punctuation, or spacing."
        )
    return {
        "contract": ARABIC_PRONUNCIATION_CONTRACT,
        "exact_text": locked,
        "tts_text": rendered,
        "exact_text_sha256": hashlib.sha256(locked.encode("utf-8")).hexdigest(),
        "tts_text_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
        "tts_text_diacritic_count": len(ARABIC_DIACRITICS_RE.findall(rendered)),
        "pronunciation_authority": PRONUNCIATION_AUTHORITY_POLICY,
        "accent_profile_id": ACCENT_PROFILE_ID,
        "applied_rules": ["model_authored_reversible_tashkeel"],
    }


def _collapsed_prompt_text(value: str) -> str:
    """Collapse presentation whitespace without changing spoken characters."""

    return re.sub(r"\s+", " ", value).strip()


def validate_eleven_v3_prompt(
    *,
    tts_text: Any,
    prompt_text: Any,
    context: str = "ElevenLabs v3 Arabic cue",
) -> dict[str, Any]:
    """Validate one model-authored v3 prompt without inventing performance tags."""

    if not isinstance(tts_text, str) or not tts_text.strip():
        raise ArabicPronunciationError(f"{context} tts_text must not be empty.")
    if not isinstance(prompt_text, str) or not prompt_text.strip():
        raise ArabicPronunciationError(
            f"{context} ElevenLabs Prompt must not be empty."
        )
    prompt = prompt_text.strip()
    if SSML_TAG_RE.search(prompt):
        raise ArabicPronunciationError(
            f"{context} Eleven v3 Prompt must not contain SSML/XML tags."
        )
    tags = AUDIO_TAG_RE.findall(prompt)
    without_tags = AUDIO_TAG_RE.sub("", prompt)
    if "[" in without_tags or "]" in without_tags:
        raise ArabicPronunciationError(
            f"{context} ElevenLabs Audio Tags must use balanced square brackets."
        )
    invalid_tags = [tag for tag in tags if ENGLISH_AUDIO_TAG_RE.fullmatch(tag) is None]
    if invalid_tags:
        raise ArabicPronunciationError(
            f"{context} ElevenLabs Audio Tags must use concise English text."
        )
    if _collapsed_prompt_text(without_tags) != _collapsed_prompt_text(tts_text):
        raise ArabicPronunciationError(
            f"{context} ElevenLabs Prompt changes the authored TTS words or "
            "punctuation."
        )
    return {
        "prompt_text": prompt,
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "audio_tags": tags,
        "audio_tag_count": len(tags),
        "spoken_text": tts_text,
        "request_shape": ELEVENLABS_REQUEST_SHAPE,
    }


def has_current_arabic_pronunciation_contract(value: Any) -> bool:
    """Return whether one persisted dubbing record carries every hard lock."""

    return (
        isinstance(value, dict)
        and value.get("language_code") == LANGUAGE_CODE
        and value.get("language_code_sent") is False
        and value.get("tts_model_id") == TTS_MODEL_ID
        and value.get("elevenlabs_request_shape")
        == ELEVENLABS_REQUEST_SHAPE
        and value.get("accent_profile_id") == ACCENT_PROFILE_ID
        and value.get("pronunciation_authority_policy")
        == PRONUNCIATION_AUTHORITY_POLICY
        and value.get("pronunciation_contract") == ARABIC_PRONUNCIATION_CONTRACT
    )


def dubbing_contract_for_narration_mode(narration_mode: str) -> str:
    """Return the delivered-audio contract owned by the narration mode."""

    return (
        SEEDANCE_ORIGINAL_AUDIO_DIALOGUE_REPLACEMENT_CONTRACT
        if seedance_generate_audio_for_narration_mode(narration_mode)
        else SEEDANCE_SILENT_PICTURE_NARRATION_CONTRACT
    )


def dubbing_audio_policy_is_current(
    dubbing: Any,
    narration_mode: str,
) -> bool:
    """Validate the mode-dependent portion of a Dubbing embedding record."""

    if not isinstance(dubbing, dict):
        return False
    cleaned_gate = dubbing.get("seedance_clean_background_speech_gate")
    audio_edit = dubbing.get("seedance_audio_edit")
    if not isinstance(cleaned_gate, dict) or not isinstance(audio_edit, dict):
        return False
    common = (
        dubbing.get("narration_mode") == narration_mode
        and dubbing.get("contract")
        == dubbing_contract_for_narration_mode(narration_mode)
        and dubbing.get("sound_effects_audio_source")
        == sound_effects_audio_source_for_narration_mode(narration_mode)
        and dubbing.get("elevenlabs_usage_scope") == "arabic_dialogue_only"
        and dubbing.get("elevenlabs_request_shape")
        == ELEVENLABS_REQUEST_SHAPE
        and dubbing.get("elevenlabs_prompt_authority") == "dubbing_script"
        and dubbing.get("elevenlabs_optional_request_fields_sent")
        == ELEVENLABS_OPTIONAL_REQUEST_FIELDS
        and dubbing.get("elevenlabs_voice_continuity_policy")
        == ELEVENLABS_CONTINUITY_POLICY
        and dubbing.get("elevenlabs_generation_policy")
        == ELEVENLABS_PROJECT_GENERATION_POLICY
        and dubbing.get("elevenlabs_segment_request_count") == 0
        and dubbing.get("elevenlabs_provider_requests") == []
        and dubbing.get("elevenlabs_retry_count") == 0
        and dubbing.get("elevenlabs_non_dialogue_request_count") == 0
        and dubbing.get("dialogue_gap_fill_source")
        in {"digital_silence", "not_required"}
        and dubbing.get("seedance_speech_forbidden") is True
        and dubbing.get("seedance_speech_in_delivery") is False
        and dubbing.get("picture_frames_retimed") is False
    )
    if not common:
        return False
    if narration_mode == NARRATION_ONLY_MODE:
        return (
            dubbing.get("alignment_method")
            == "storyboard_window_natural_phrase_atempo"
            and dubbing.get("native_audio_full_duration") is False
            and dubbing.get("seedance_generate_audio") is False
            and dubbing.get("seedance_audio_forbidden") is True
            and dubbing.get("seedance_audio_in_delivery") is False
            and dubbing.get("seedance_background_audio_retained") is False
            and cleaned_gate.get("status") == "NOT_APPLICABLE"
            and audio_edit.get("status") == "NOT_APPLICABLE"
        )
    if narration_mode == NON_NARRATION_MODE:
        return (
            dubbing.get("alignment_method")
            == "seedance_detected_or_storyboard_window_natural_phrase_atempo"
            and dubbing.get("native_audio_full_duration") is True
            and dubbing.get("seedance_generate_audio") is True
            and dubbing.get("seedance_audio_forbidden") is False
            and dubbing.get("seedance_audio_in_delivery") is True
            and dubbing.get("seedance_background_audio_retained") is True
            and cleaned_gate.get("status") == "PASS"
            and audio_edit.get("status") in {"APPLIED", "NOT_REQUIRED"}
        )
    return False
