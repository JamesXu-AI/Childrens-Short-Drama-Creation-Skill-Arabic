from __future__ import annotations

import pytest

from narrated_fable_drama.contracts.screenplay.validation import (
    _validate_narration_mode,
)
from narrated_fable_drama.core.validation import StoryVideoError


def _screenplay(
    *,
    mode: str = "pure_narration",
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


def test_pure_narration_accepts_one_invisible_voiceover_narrator() -> None:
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
def test_pure_narration_rejects_character_speech_or_visible_narrator(
    changes: dict[str, object], message: str
) -> None:
    with pytest.raises(StoryVideoError, match=message):
        _validate_narration_mode(_screenplay(**changes))


def test_dramatic_dialogue_mode_preserves_flexible_speech_policy() -> None:
    _validate_narration_mode(
        _screenplay(
            mode="dramatic_dialogue",
            speaker="fox",
            delivery_mode="on_camera_dialogue",
            narrator_visible=True,
            character_speaks=True,
        )
    )
