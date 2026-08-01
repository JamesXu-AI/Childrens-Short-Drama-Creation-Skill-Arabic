"""Mode-specific audio facts shared by generation, review, and finishing."""

from __future__ import annotations

from typing import Any

from arabic_short_drama.core.contract_ids import (
    SEEDANCE_ORIGINAL_AUDIO_DIALOGUE_REPLACEMENT_CONTRACT,
    SEEDANCE_SILENT_PICTURE_NARRATION_CONTRACT,
)
from arabic_short_drama.core.project_domain import (
    NON_NARRATION_MODE,
    NARRATION_ONLY_MODE,
    seedance_generate_audio_for_narration_mode,
    sound_effects_audio_source_for_narration_mode,
)


def dubbing_contract_for_narration_mode(narration_mode: str) -> str:
    return (
        SEEDANCE_ORIGINAL_AUDIO_DIALOGUE_REPLACEMENT_CONTRACT
        if seedance_generate_audio_for_narration_mode(narration_mode)
        else SEEDANCE_SILENT_PICTURE_NARRATION_CONTRACT
    )


def dubbing_audio_policy_is_current(
    dubbing: Any,
    narration_mode: str,
) -> bool:
    """Validate only the mode-dependent portion of an embedding record."""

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
