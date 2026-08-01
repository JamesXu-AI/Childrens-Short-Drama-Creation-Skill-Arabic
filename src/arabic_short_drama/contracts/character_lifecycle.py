"""Shared character occupancy and appearance-transition contracts."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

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


def _safe_text(value: Any) -> str:
    return " ".join(str(value).replace("|", "/").split())


def _state_phrase(state: Mapping[str, Any], shot_number: int) -> str:
    name = _safe_text(
        state.get("character_name_en") or state.get("screenplay_entity_id")
    )
    rule = str(state.get("segment_presence_rule"))
    incoming = str(state.get("incoming_presence"))
    outgoing = str(state.get("outgoing_presence"))
    required = [int(value) for value in state.get("required_visible_shots", [])]
    cause = _safe_text(state.get("transition_cause_en") or "none")
    first_visible = min(required) if required else None
    last_visible = max(required) if required else None

    if rule == "remain_absent":
        return (
            f"{name} remains fully absent; no body part, shadow, reflection, "
            "or duplicate may appear"
        )
    if rule == "must_remain_visible":
        return f"{name} remains clearly visible in this shot without duplication"
    if rule == "must_remain_present":
        if shot_number in required:
            return f"{name} remains clearly visible in this shot"
        return (
            f"{name} remains physically present outside the crop and must not "
            "disappear or enter again"
        )
    if rule in {"enter", "re_enter"}:
        if first_visible is not None and shot_number < first_visible:
            return (
                f"{name} remains fully absent before the authored {rule} trigger; "
                "no body part, shadow, reflection, or duplicate may appear"
            )
        if shot_number == first_visible:
            return (
                f"{name} becomes first visible in this shot only after {cause}; "
                f"execute the authored {rule} through a readable path with no "
                "pop-in or teleportation"
            )
        if shot_number in required:
            return f"{name} remains visibly present after the authored {rule}"
        return f"{name} remains physically present outside the crop after the authored {rule}"
    if rule == "reveal":
        if first_visible is not None and shot_number < first_visible:
            return f"{name} remains {incoming} and is not yet visible"
        if shot_number == first_visible:
            return (
                f"{name} becomes first visible in this shot only after {cause}; "
                "show the ordered reveal from the authored occluder"
            )
        return f"{name} preserves the post-reveal state {outgoing}"
    if rule == "exit":
        if shot_number < (last_visible or 0):
            return f"{name} remains present before the authored exit"
        if shot_number == last_visible:
            return (
                f"{name} exits visibly in this shot only through {cause}; "
                "complete edge release before the shot landing"
            )
        return f"{name} remains fully absent after the authored exit"
    if rule == "conceal":
        if shot_number < (last_visible or 0):
            return f"{name} remains visible before the authored concealment"
        if shot_number == last_visible:
            return (
                f"{name} becomes concealed in this shot only through {cause}; "
                "show the ordered concealment"
            )
        return f"{name} remains {outgoing} after the authored concealment"
    return (
        f"{name} follows the authorized reset {incoming} -> {outgoing} only "
        f"through {cause}"
    )


def build_prompt_presence_requirements(
    character_states: Sequence[Mapping[str, Any]],
    *,
    shot_count: int,
) -> dict[str, str]:
    """Compile exact English, per-Shot presence locks for Seedance Prompts."""

    result: dict[str, str] = {}
    for shot_number in range(1, shot_count + 1):
        phrases = [_state_phrase(state, shot_number) for state in character_states]
        result[f"Shot {shot_number}"] = (
            "; ".join(phrases)
            if phrases
            else "No independently controlled character changes occupancy in this shot"
        )
    return result
