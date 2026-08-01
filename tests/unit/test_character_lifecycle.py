from __future__ import annotations

import pytest

from arabic_short_drama.contracts.character_lifecycle import (
    build_prompt_presence_requirements,
    validate_frame_presence_transition,
)
from arabic_short_drama.contracts.screenplay.performance import (
    _validate_performance,
)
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
            all_shots=[1, 2],
            prior_outgoing=prior,
            transition_cause="door opens",
            error_type=StoryVideoError,
        )


def test_compiled_presence_lock_forbids_pre_entry_leak_and_pop_in() -> None:
    locks = build_prompt_presence_requirements(
        [
            {
                "screenplay_entity_id": "fox",
                "incoming_presence": "absent",
                "segment_presence_rule": "enter",
                "outgoing_presence": "visible",
                "required_visible_shots": [2],
                "transition_cause_en": "the door opens",
            }
        ],
        shot_count=2,
    )

    assert "remains fully absent" in locks["Shot 1"]
    assert "shadow, reflection, or duplicate" in locks["Shot 1"]
    assert "first visible in this shot only after the door opens" in locks["Shot 2"]
    assert "no pop-in or teleportation" in locks["Shot 2"]
