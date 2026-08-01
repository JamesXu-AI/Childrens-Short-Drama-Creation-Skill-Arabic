from __future__ import annotations

import pytest

from narrated_fable_drama.contracts.screenplay.validation import (
    _validate_narration_mode,
)
from narrated_fable_drama.contracts.segment.common import (
    ARABIC_SEEDANCE_DIALOGUE_REPLACEMENT_DIRECTIVE,
    ARABIC_SEEDANCE_NARRATION_REPLACEMENT_DIRECTIVE,
    SegmentRuntimeError,
    seedance_audio_directive_for_narration_mode,
)
from narrated_fable_drama.core.validation import StoryVideoError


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


def test_seedance_audio_directive_keeps_narration_mouths_closed() -> None:
    directive = seedance_audio_directive_for_narration_mode("narration")

    assert directive == ARABIC_SEEDANCE_NARRATION_REPLACEMENT_DIRECTIVE
    assert "من دون حركة فم لأي شخصية مرئية" in directive
    assert (
        seedance_audio_directive_for_narration_mode("non_narration")
        == ARABIC_SEEDANCE_DIALOGUE_REPLACEMENT_DIRECTIVE
    )
    with pytest.raises(SegmentRuntimeError, match="Unsupported narration mode"):
        seedance_audio_directive_for_narration_mode("unknown")
