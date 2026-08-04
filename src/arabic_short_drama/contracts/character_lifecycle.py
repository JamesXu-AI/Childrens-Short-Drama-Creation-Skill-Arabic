"""Shared character occupancy and appearance-transition contracts."""

from __future__ import annotations

from collections.abc import Sequence

FRAME_PRESENCE_STATES = frozenset(
    {"visible", "present_offscreen", "occluded", "absent"}
)
PRESENT_FRAME_STATES = FRAME_PRESENCE_STATES - {"absent"}
CHARACTER_PRESENCE_RULES = frozenset(
    {
        "must_remain_visible",
        "must_remain_present",
        "enter",
        "re_enter",
        "reveal",
        "conceal",
        "exit",
        "remain_absent",
        "reset_with_reason",
    }
)


def _raise(error_type: type[Exception], message: str) -> None:
    raise error_type(message)


def validate_screenplay_appearance(
    *,
    segment_id: str,
    entity_id: str,
    appearance_mode: str,
    action_shot_ids: Sequence[str],
    first_visible_shot_id: str,
    incoming_diegetic_presence: str,
    outgoing_diegetic_presence: str,
    required_visible_shot_ids: Sequence[str],
    error_type: type[Exception],
) -> None:
    """Bind authored first visibility to actual Shots and world occupancy."""

    if not action_shot_ids:
        _raise(
            error_type,
            f"{segment_id} {entity_id} on-screen staging has no visible performer Shot",
        )
    actual_first = action_shot_ids[0]
    if first_visible_shot_id != actual_first:
        _raise(
            error_type,
            f"{segment_id} {entity_id} declares First Visible Shot "
            f"{first_visible_shot_id}, but first appears as a performer in "
            f"{actual_first}",
        )
    if first_visible_shot_id not in required_visible_shot_ids:
        _raise(
            error_type,
            f"{segment_id} {entity_id} First Visible Shot must be a required "
            "visible Shot",
        )
    if appearance_mode == "enters":
        if (
            incoming_diegetic_presence != "absent_from_location"
            or outgoing_diegetic_presence != "present_in_location"
        ):
            _raise(
                error_type,
                f"{segment_id} {entity_id} enters must transition "
                "absent_from_location -> present_in_location",
            )
    elif appearance_mode == "present_at_open":
        if incoming_diegetic_presence != "present_in_location":
            _raise(
                error_type,
                f"{segment_id} {entity_id} present_at_open requires incoming "
                "present_in_location",
            )


def validate_frame_presence_transition(
    *,
    segment_id: str,
    entity_id: str,
    rule: str,
    incoming: str,
    outgoing: str,
    required_visible_shots: Sequence[str],
    allowed_occlusion: str,
    all_shots: Sequence[str],
    prior_outgoing: str | None,
    transition_cause: str,
    error_type: type[Exception],
) -> None:
    """Validate the complete Storyboard occupancy transition truth table."""

    if (
        rule not in CHARACTER_PRESENCE_RULES
        or incoming not in FRAME_PRESENCE_STATES
        or outgoing not in FRAME_PRESENCE_STATES
    ):
        _raise(error_type, f"{segment_id} {entity_id} has an invalid presence state")

    required = list(required_visible_shots)
    all_ids = list(all_shots)
    if len(required) != len(set(required)) or any(item not in all_ids for item in required):
        _raise(
            error_type,
            f"{segment_id} {entity_id} has invalid required visible Shots",
        )
    if required != [item for item in all_ids if item in set(required)]:
        _raise(
            error_type,
            f"{segment_id} {entity_id} required visible Shots must follow Shot order",
        )

    if (
        rule == "must_remain_present"
        and required != all_ids
        and allowed_occlusion.strip().casefold() == "none"
    ):
        _raise(
            error_type,
            f"{segment_id} {entity_id} remains in the story space but is not "
            "required visible in every Shot; Allowed Occlusion must declare "
            "off-crop, occluded, or passive non-performing partial spatial "
            "continuity instead of none",
        )

    nonempty_cause = bool(transition_cause.strip()) and transition_cause.casefold() != "none"
    if rule == "must_remain_visible":
        valid = incoming == outgoing == "visible" and required == all_ids
    elif rule == "must_remain_present":
        valid = incoming == outgoing and incoming in PRESENT_FRAME_STATES
    elif rule == "enter":
        valid = (
            prior_outgoing is None
            and incoming == "absent"
            and outgoing in PRESENT_FRAME_STATES
            and bool(required)
            and nonempty_cause
        )
    elif rule == "re_enter":
        valid = (
            prior_outgoing == "absent"
            and incoming == "absent"
            and outgoing in PRESENT_FRAME_STATES
            and bool(required)
            and nonempty_cause
        )
    elif rule == "reveal":
        valid = (
            incoming in {"present_offscreen", "occluded"}
            and outgoing == "visible"
            and bool(required)
            and nonempty_cause
        )
    elif rule == "conceal":
        valid = (
            incoming == "visible"
            and outgoing in {"present_offscreen", "occluded"}
            and bool(required)
            and nonempty_cause
        )
    elif rule == "exit":
        valid = (
            incoming in PRESENT_FRAME_STATES
            and outgoing == "absent"
            and bool(required)
            and nonempty_cause
        )
    elif rule == "remain_absent":
        valid = incoming == outgoing == "absent" and not required
    else:
        valid = nonempty_cause
    if not valid:
        _raise(
            error_type,
            f"{segment_id} {entity_id} invalid lifecycle transition: "
            f"{incoming} --[{rule}]--> {outgoing}",
        )
