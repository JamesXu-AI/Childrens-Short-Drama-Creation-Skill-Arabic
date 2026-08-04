from __future__ import annotations

import pytest

from arabic_short_drama.contracts.dubbing import (
    ELEVENLABS_CONTINUITY_POLICY,
    ELEVENLABS_OPTIONAL_REQUEST_FIELDS,
    ELEVENLABS_PROJECT_GENERATION_POLICY,
    ELEVENLABS_REQUEST_SHAPE,
    dubbing_audio_policy_is_current,
)
from arabic_short_drama.contracts.screenplay.validation import (
    _validate_narration_mode,
)
from arabic_short_drama.contracts.segment.common import (
    SEEDANCE_DIALOGUE_REPLACEMENT_DIRECTIVE,
    SEEDANCE_NARRATION_REPLACEMENT_DIRECTIVE,
    SegmentRuntimeError,
    seedance_audio_directive_for_narration_mode,
)
from arabic_short_drama.contracts.segment.storyboard import (
    _validate_narration_dialogue_authority,
)
from arabic_short_drama.core.contract_ids import (
    SEEDANCE_SILENT_PICTURE_NARRATION_CONTRACT,
)
from arabic_short_drama.core.project_domain import (
    seedance_generate_audio_for_narration_mode,
)
from arabic_short_drama.core.validation import StoryVideoError


def _screenplay(
    *,
    mode: str = "narration",
    speaker: str = "narrator",
    delivery_mode: str = "external_voiceover",
    narrator_presence: str = "voice_over",
    narrator_visible: bool = False,
    character_speaks: bool = False,
    narrator_state_visible: bool = False,
) -> dict[str, object]:
    performers = ["fox"]
    if narrator_visible:
        performers.append("narrator")
    return {
        "production_information": {"Narration Mode": mode},
        "characters": [
            {
                "entity_id": "narrator",
                "entity_kind": "individual",
                "narration_eligibility": "storyteller",
            },
            {
                "entity_id": "fox",
                "entity_kind": "individual",
                "narration_eligibility": "none",
            },
        ],
        "character_scene_states": [
            {
                "entity_id": "narrator",
                "visibility_requirement": (
                    "may_be_offscreen"
                    if narrator_state_visible
                    else "must_remain_absent"
                ),
                "incoming_diegetic_presence": (
                    "present_in_location"
                    if narrator_state_visible
                    else "absent_from_location"
                ),
                "outgoing_diegetic_presence": (
                    "present_in_location"
                    if narrator_state_visible
                    else "absent_from_location"
                ),
            }
        ],
        "segments": [
            {
                "performance_calls": [
                    {
                        "entity_id": "narrator",
                        "presence_mode": narrator_presence,
                        "speaks": True,
                    },
                    {
                        "entity_id": "fox",
                        "presence_mode": "on_screen",
                        "speaks": character_speaks,
                    },
                ],
                "shots": [
                    {
                        "performer_ids": performers,
                        "dialogue": {
                            "speaker_entity_id": speaker,
                            "delivery_mode": delivery_mode,
                        },
                    }
                ],
            }
        ],
    }


def test_narration_accepts_one_invisible_voiceover_narrator() -> None:
    _validate_narration_mode(_screenplay())


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"speaker": "fox"}, "single narrator"),
        ({"delivery_mode": "on_camera_dialogue"}, "external_voiceover"),
        ({"narrator_presence": "off_screen"}, "staged as voice_over"),
        ({"narrator_visible": True}, "visually absent"),
        ({"narrator_state_visible": True}, "remain absent"),
        ({"character_speaks": True}, "story characters must use Speaks=no"),
    ],
)
def test_narration_rejects_character_speech_or_visible_narrator(
    changes: dict[str, object], message: str
) -> None:
    with pytest.raises(StoryVideoError, match=message):
        _validate_narration_mode(_screenplay(**changes))


def test_storyboard_narration_rejects_character_dialogue_disguised_as_voiceover(
) -> None:
    with pytest.raises(
        SegmentRuntimeError,
        match="narration forbids story-character dialogue",
    ):
        _validate_narration_dialogue_authority(
            narration_mode="narration",
            dialogue_cues=[
                {
                    "line_id": "L-001",
                    "speaker_entity_id": "fox",
                    "delivery_mode": "external_voiceover",
                }
            ],
            external_narrator_authority=frozenset({"narrator"}),
        )


def test_storyboard_narration_accepts_only_the_external_narrator() -> None:
    _validate_narration_dialogue_authority(
        narration_mode="narration",
        dialogue_cues=[
            {
                "line_id": "L-001",
                "speaker_entity_id": "narrator",
                "delivery_mode": "external_voiceover",
            }
        ],
        external_narrator_authority=frozenset({"narrator"}),
    )


def _non_narration_screenplay(
    *,
    delivery_mode: str = "on_camera_dialogue",
    narration_eligibility: str = "dialogue_only",
) -> dict[str, object]:
    return {
        "production_information": {"Narration Mode": "non_narration"},
        "characters": [
            {
                "entity_id": "fox",
                "entity_kind": "individual",
                "narration_eligibility": narration_eligibility,
            }
        ],
        "character_scene_states": [],
        "segments": [
            {
                "performance_calls": [
                    {
                        "entity_id": "fox",
                        "presence_mode": "on_screen",
                        "speaks": True,
                    }
                ],
                "shots": [
                    {
                        "performer_ids": ["fox"],
                        "dialogue": {
                            "speaker_entity_id": "fox",
                            "delivery_mode": delivery_mode,
                        },
                    }
                ],
            }
        ],
    }


def test_non_narration_mode_accepts_character_dialogue_without_narrator() -> None:
    _validate_narration_mode(_non_narration_screenplay())


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"delivery_mode": "external_voiceover"}, "character dialogue only"),
        ({"narration_eligibility": "storyteller"}, "forbids storyteller"),
    ],
)
def test_non_narration_rejects_narrator_or_storytelling_modes(
    changes: dict[str, str], message: str
) -> None:
    with pytest.raises(StoryVideoError, match=message):
        _validate_narration_mode(_non_narration_screenplay(**changes))


def test_seedance_audio_directive_disables_narration_audio() -> None:
    directive = seedance_audio_directive_for_narration_mode("narration")

    assert directive == SEEDANCE_NARRATION_REPLACEMENT_DIRECTIVE
    assert "Seedance audio: disabled" in directive
    assert "no audio track" in directive
    assert "never lip-sync or articulate speech" in directive
    assert "non-speech mouth or beak movement remain allowed" in directive
    assert seedance_generate_audio_for_narration_mode("narration") is False
    assert seedance_generate_audio_for_narration_mode("non_narration") is True
    assert (
        seedance_audio_directive_for_narration_mode("non_narration")
        == SEEDANCE_DIALOGUE_REPLACEMENT_DIRECTIVE
    )
    with pytest.raises(SegmentRuntimeError, match="Unsupported narration mode"):
        seedance_audio_directive_for_narration_mode("unknown")


def test_narration_dubbing_record_forbids_seedance_audio() -> None:
    record = {
        "contract": SEEDANCE_SILENT_PICTURE_NARRATION_CONTRACT,
        "narration_mode": "narration",
        "alignment_method": "storyboard_window_natural_phrase_atempo",
        "sound_effects_audio_source": "none",
        "native_audio_full_duration": False,
        "elevenlabs_usage_scope": "arabic_dialogue_only",
        "elevenlabs_request_shape": ELEVENLABS_REQUEST_SHAPE,
        "elevenlabs_prompt_authority": "dubbing_script",
        "elevenlabs_optional_request_fields_sent": list(
            ELEVENLABS_OPTIONAL_REQUEST_FIELDS
        ),
        "elevenlabs_voice_continuity_policy": ELEVENLABS_CONTINUITY_POLICY,
        "elevenlabs_generation_policy": ELEVENLABS_PROJECT_GENERATION_POLICY,
        "elevenlabs_segment_request_count": 0,
        "elevenlabs_provider_requests": [],
        "elevenlabs_retry_count": 0,
        "elevenlabs_non_dialogue_request_count": 0,
        "dialogue_gap_fill_source": "digital_silence",
        "seedance_generate_audio": False,
        "seedance_audio_forbidden": True,
        "seedance_audio_in_delivery": False,
        "seedance_background_audio_retained": False,
        "seedance_speech_forbidden": True,
        "seedance_speech_in_delivery": False,
        "seedance_clean_background_speech_gate": {"status": "NOT_APPLICABLE"},
        "seedance_audio_edit": {"status": "NOT_APPLICABLE"},
        "picture_frames_retimed": False,
    }

    assert dubbing_audio_policy_is_current(record, "narration") is True
    record["seedance_generate_audio"] = True
    assert dubbing_audio_policy_is_current(record, "narration") is False
