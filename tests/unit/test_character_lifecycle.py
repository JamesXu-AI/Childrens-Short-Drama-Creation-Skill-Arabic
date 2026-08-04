from __future__ import annotations

import pytest

from arabic_short_drama.contracts.character_lifecycle import (
    validate_frame_presence_transition,
)
from arabic_short_drama.contracts.screenplay.performance import (
    _validate_performance,
)
from arabic_short_drama.contracts.segment.storyboard import _visual_role_authority
from arabic_short_drama.core.validation import StoryVideoError


def _shot(shot_id: str, *, visible: bool) -> dict[str, object]:
    performer_ids = ["fox"] if visible else []
    return {
        "shot_id": shot_id,
        "performer_ids": performer_ids,
        "completion_mode": "completed",
        "dialogue": None,
        "gaze_relations": (
            {
                "fox": {
                    "facing": "three-quarter profile",
                    "gaze": "toward the doorway",
                    "target": "environment",
                }
            }
            if visible
            else {}
        ),
    }


def _screenplay(
    *,
    appearance_mode: str,
    first_visible_shot_id: str,
    visible_shots: tuple[str, ...],
    incoming: str,
    outgoing: str,
) -> dict[str, object]:
    shots = [
        _shot("A-001", visible="A-001" in visible_shots),
        _shot("A-002", visible="A-002" in visible_shots),
    ]
    return {
        "characters": [
            {
                "entity_id": "fox",
                "entity_kind": "individual",
                "recurring": True,
                "group_role_type_en": "none",
                "ensemble_member_types_en": [],
            }
        ],
        "character_scene_states": [
            {
                "segment_id": "segment-001",
                "entity_id": "fox",
                "incoming_diegetic_presence": incoming,
                "outgoing_diegetic_presence": outgoing,
                "required_visible_shot_ids": list(visible_shots),
            }
        ],
        "segments": [
            {
                "story_plan": {"segment_id": "segment-001"},
                "shots": shots,
                "performance_calls": [
                    {
                        "entity_id": "fox",
                        "presence_mode": "on_screen",
                        "appearance_mode": appearance_mode,
                        "speaks": False,
                        "line_ids": [],
                        "action_block_ids": list(visible_shots),
                        "appearance_trigger_en": (
                            "opening"
                            if appearance_mode == "present_at_open"
                            else "the wooden door opens"
                        ),
                        "entry_path_or_opening_position_en": "doorway to rug",
                        "first_visible_block_id": first_visible_shot_id,
                        "first_visible_moment_en": "face clears the door frame",
                        "landing_block_id": visible_shots[-1],
                        "landing_result_en": "both feet settle on the rug",
                    }
                ],
            }
        ],
    }


def test_screenplay_rejects_declared_first_visibility_after_actual_appearance() -> None:
    screenplay = _screenplay(
        appearance_mode="present_at_open",
        first_visible_shot_id="A-002",
        visible_shots=("A-001", "A-002"),
        incoming="present_in_location",
        outgoing="present_in_location",
    )

    with pytest.raises(StoryVideoError, match="first appears as a performer"):
        _validate_performance(screenplay)


def test_screenplay_entrance_requires_absent_to_present_world_state() -> None:
    screenplay = _screenplay(
        appearance_mode="enters",
        first_visible_shot_id="A-002",
        visible_shots=("A-002",),
        incoming="present_in_location",
        outgoing="present_in_location",
    )

    with pytest.raises(StoryVideoError, match="absent_from_location"):
        _validate_performance(screenplay)


def test_screenplay_accepts_motivated_first_visible_entrance() -> None:
    _validate_performance(
        _screenplay(
            appearance_mode="enters",
            first_visible_shot_id="A-002",
            visible_shots=("A-002",),
            incoming="absent_from_location",
            outgoing="present_in_location",
        )
    )


@pytest.mark.parametrize(
    ("rule", "incoming", "outgoing", "prior", "required"),
    [
        ("enter", "visible", "visible", None, [1]),
        ("enter", "absent", "visible", "absent", [1]),
        ("re_enter", "absent", "visible", None, [1]),
        ("reveal", "absent", "visible", "absent", [1]),
        ("exit", "visible", "visible", "visible", [1]),
        ("remain_absent", "absent", "absent", None, [1]),
    ],
)
def test_storyboard_lifecycle_truth_table_rejects_invalid_transitions(
    rule: str,
    incoming: str,
    outgoing: str,
    prior: str | None,
    required: list[int],
) -> None:
    with pytest.raises(StoryVideoError, match="invalid lifecycle transition"):
        validate_frame_presence_transition(
            segment_id="segment-001",
            entity_id="fox",
            rule=rule,
            incoming=incoming,
            outgoing=outgoing,
            required_visible_shots=required,
            allowed_occlusion="none",
            all_shots=[1, 2],
            prior_outgoing=prior,
            transition_cause="door opens",
            error_type=StoryVideoError,
        )


def test_story_presence_without_full_visibility_requires_spatial_direction() -> None:
    with pytest.raises(StoryVideoError, match="passive non-performing partial"):
        validate_frame_presence_transition(
            segment_id="segment-001",
            entity_id="donkey",
            rule="must_remain_present",
            incoming="visible",
            outgoing="visible",
            required_visible_shots=[1],
            allowed_occlusion="none",
            all_shots=[1, 2],
            prior_outgoing=None,
            transition_cause="camera changes primary reaction",
            error_type=StoryVideoError,
        )


def test_story_presence_allows_nonperforming_partial_spatial_continuity() -> None:
    validate_frame_presence_transition(
        segment_id="segment-001",
        entity_id="donkey",
        rule="must_remain_present",
        incoming="visible",
        outgoing="visible",
        required_visible_shots=[1],
        allowed_occlusion=(
            "Shot 2 permits only a passive cropped back edge in the lower-left "
            "foreground, with no face, action, gaze, or reaction"
        ),
        all_shots=[1, 2],
        prior_outgoing=None,
        transition_cause="camera changes primary reaction",
        error_type=StoryVideoError,
    )


def test_visual_role_compilation_separates_three_character_layers() -> None:
    authority = _visual_role_authority(
        character_states=[
            {
                "character_asset_id": "donkey",
                "segment_presence_rule": "must_remain_present",
                "required_visible_shots": [1],
                "allowed_occlusion_en": (
                    "Shot 2 optionally permits a passive lower-left back edge"
                ),
            },
            {
                "character_asset_id": "dog",
                "segment_presence_rule": "must_remain_present",
                "required_visible_shots": [2],
                "allowed_occlusion_en": "Shot 1 outside crop",
            },
        ],
        shot_count=2,
        visible_character_economy_en=(
            "Shot 1 Donkey; Shot 2 Dog with optional passive Donkey edge"
        ),
        required_presence_locks_en="Donkey performs only in Shot 1; Dog in Shot 2",
    )

    shot_2 = authority["per_shot"]["Shot 2"]
    assert shot_2["required_visible_character_asset_ids"] == ["dog"]
    assert shot_2["story_present_not_required_visible_character_asset_ids"] == [
        "donkey"
    ]
    assert shot_2[
        "allowed_nonperforming_spatial_continuity_en_by_character"
    ] == {"donkey": "Shot 2 optionally permits a passive lower-left back edge"}
