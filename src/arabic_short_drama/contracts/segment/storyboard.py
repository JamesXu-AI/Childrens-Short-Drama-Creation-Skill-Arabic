"""Compile the shared Storyboard contract into per-Segment runtime metadata."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from arabic_short_drama.contracts.asset_catalog import load_asset_catalog
from arabic_short_drama.contracts.character_lifecycle import (
    build_prompt_presence_requirements,
    validate_frame_presence_transition,
)
from arabic_short_drama.contracts.screenplay import load_screenplay_file
from arabic_short_drama.contracts.segment.common import (
    ALLOWED_DELIVERY_MODES,
    ALLOWED_OPERATIONS,
    ALLOWED_PROVIDER_ROLES,
    CHARACTER_STATE_HEADERS,
    DIALOGUE_CELL_RE,
    ENGINEERED_SECTION_LABELS,
    GENERATION_PLAN_HEADERS,
    LOCATION_STATE_HEADERS,
    OPERATION_BY_ENUM,
    ORDERED_SHOT_HEADERS,
    QUALITY_FALLBACK_DIRECTIVE,
    REFERENCE_PLAN_HEADERS,
    SHOT_AUTHORITY_LABELS,
    SHOT_ELEMENT_LABELS,
    SPEECH_TRANSITION_HEADERS,
    TOKEN_RE,
    SegmentRuntimeError,
    seedance_audio_directive_for_narration_mode,
    sha256_file,
    token_sort_key,
    validate_seedance_prompt_language,
)
from arabic_short_drama.contracts.storyboard import (
    POSITION_CHANGE_EXCEPTION_PREFIX,
    STRONG_RESET_SHOT_SIZES,
    WIDE_EXCEPTION_SHOT_SIZES,
    StoryboardDocument,
    table_after_heading,
)
from arabic_short_drama.core.project_context import load_project_context
from arabic_short_drama.core.project_domain import (
    ProjectDomainError,
    validate_arabic_dialogue,
)
from arabic_short_drama.core.speech_rate import (
    SpeechRateError,
    require_speech_rate,
)

POSITIVE_VISUAL_REFERENCE_ROLES = {"reference_image", "reference_video"}


def _provider_visual_style_en(visual_style: str) -> str:
    value = " ".join(visual_style.split())
    validate_seedance_prompt_language(value, label="Visual Style")
    return value


def _field_table(section: str, heading: str) -> dict[str, str]:
    headers, rows = table_after_heading(
        section,
        heading,
        stop_at_level_two=False,
        error_type=SegmentRuntimeError,
    )
    if headers != ["Field", "Value"]:
        raise SegmentRuntimeError(f"{heading} must use Field | Value")
    values = {row[0]: row[1] for row in rows}
    if len(values) != len(rows):
        raise SegmentRuntimeError(f"{heading} repeats a field")
    return values

def _shot_numbers(value: str) -> list[int]:
    if value.strip().casefold() == "none":
        return []
    numbers = [int(item) for item in re.findall(r"Shot ([1-9][0-9]*)", value)]
    if not numbers:
        raise SegmentRuntimeError(f"Invalid Shot list: {value}")
    return numbers


def _character_names(task_dir: Path) -> dict[str, str]:
    screenplay = (
        task_dir / "screenplay-writer" / "screenplay.md"
    ).read_text(encoding="utf-8")
    headers, rows = table_after_heading(
        screenplay,
        "## Characters",
        error_type=SegmentRuntimeError,
    )
    if not headers or headers[0:2] != ["Entity ID", "Character"]:
        raise SegmentRuntimeError("Screenplay Characters table is invalid")
    return {row[0]: row[1] for row in rows}


def _external_narrator_visual_authority(
    task_dir: Path,
) -> frozenset[str]:
    screenplay = load_screenplay_file(
        task_dir / "screenplay-writer" / "screenplay.md"
    )
    if screenplay["production_information"]["Narration Mode"] != "narration":
        return frozenset()
    return frozenset(
        str(character["entity_id"])
        for character in screenplay["characters"]
        if character["narration_eligibility"] == "storyteller"
    )


def _reference_bindings(
    task_dir: Path,
    segment_id: str,
    section: str,
    *,
    external_narrator_authority: frozenset[str],
) -> list[dict[str, Any]]:
    headers, rows = table_after_heading(
        section,
        "### Reference Plan",
        stop_at_level_two=False,
        error_type=SegmentRuntimeError,
    )
    if tuple(headers) != REFERENCE_PLAN_HEADERS:
        raise SegmentRuntimeError(
            f"{segment_id} Reference Plan columns differ from contract"
        )
    result: list[dict[str, Any]] = []
    seen_tokens: set[str] = set()
    for index, row in enumerate(rows, start=1):
        token, role, namespace, subject, purpose, scope, forbidden = row
        match = TOKEN_RE.fullmatch(token)
        if (
            match is None
            or role not in ALLOWED_PROVIDER_ROLES
            or match.group(1) != ALLOWED_PROVIDER_ROLES[role]
            or token in seen_tokens
            or not all((namespace, subject, purpose, scope, forbidden))
        ):
            raise SegmentRuntimeError(f"{segment_id} has an invalid Reference Plan row")
        if role == "reference_audio":
            raise SegmentRuntimeError(
                f"{segment_id} Reference Plan must not send audio to guide-only Seedance"
            )
        if (
            role in POSITIVE_VISUAL_REFERENCE_ROLES
            and namespace in external_narrator_authority
        ):
            raise SegmentRuntimeError(
                f"{segment_id} Reference Plan must not bind external narrator "
                f"{namespace!r} as a positive {role}"
            )
        for label, value in (
            ("Readable Subject", subject),
            ("Reference Purpose", purpose),
            ("Forbidden Inheritance", forbidden),
        ):
            validate_seedance_prompt_language(
                value,
                label=f"{segment_id} {label}",
            )
        seen_tokens.add(token)
        result.append(
            {
                "binding_id": f"{segment_id}-binding-{index:02d}",
                "provider_token": token,
                "provider_role": role,
                "asset_namespace": namespace,
                "readable_subject": subject,
                "purpose_en": purpose,
                "shot_scope": (
                    [f"Shot {number}" for number in _shot_numbers(scope)]
                    if scope.casefold() != "all"
                    else ["all"]
                ),
                "forbidden_inheritance_en": forbidden,
                "prompt_declaration_en": (
                    f"{token} ({subject}) is the approved reference; use it only "
                    f"for {purpose}; "
                    f"do not inherit {forbidden}."
                ),
            }
        )
    return result


def _character_states(
    segment_id: str, all_rows: list[list[str]]
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for row in all_rows:
        if row[1] != segment_id:
            continue
        (
            _chain,
            _segment,
            entity_id,
            asset_id,
            state_source,
            incoming,
            rule,
            required,
            occlusion,
            condition,
            cause,
            outgoing,
        ) = row
        result.append(
            {
                "location_state_chain": _chain,
                "screenplay_entity_id": entity_id,
                "character_asset_id": asset_id,
                "state_source_segment_id": state_source,
                "incoming_presence": incoming,
                "segment_presence_rule": rule,
                "outgoing_presence": outgoing,
                "required_visible_shots": _shot_numbers(required),
                "allowed_occlusion_en": occlusion,
                "transition_cause_en": cause,
                "position_and_condition_en": condition,
                "prompt_presence_lock_en": (
                    f"{entity_id}: incoming {incoming}; rule {rule}; outgoing "
                    f"{outgoing}; preserve {condition}; occlusion {occlusion}; "
                    f"transition only by {cause}."
                ),
            }
        )
    return result


def _dialogue_cues(
    task_dir: Path,
    segment_id: str,
    ordered_rows: list[list[str]],
    transition_rows: list[list[str]],
    duration: float,
) -> list[dict[str, Any]]:
    transition_by_line = {row[2]: row for row in transition_rows}
    names = _character_names(task_dir)
    result: list[dict[str, Any]] = []
    for shot_index, row in enumerate(ordered_rows, start=1):
        cell = row[8]
        if "L-" not in cell:
            continue
        match = DIALOGUE_CELL_RE.search(cell)
        if match is None:
            raise SegmentRuntimeError(
                f"{segment_id} Shot {shot_index} Dialogue and Dubbing Audio must use "
                "the exact Line/window/speaker/mode/transition/text syntax"
            )
        line_id, start, end, speaker, mode, transition_id, exact_text = match.groups()
        if mode not in ALLOWED_DELIVERY_MODES:
            raise SegmentRuntimeError(f"{line_id} has an invalid delivery mode")
        transition = transition_by_line.get(line_id)
        if (
            transition is None
            or transition[0] != transition_id
            or transition[1] != segment_id
            or transition[3] != f"{speaker}; mode={mode}"
        ):
            raise SegmentRuntimeError(
                f"{line_id} Ordered Shot differs from Speech Transition Plan"
            )
        start_seconds = float(start)
        end_seconds = float(end)
        if start_seconds < 0 or end_seconds <= start_seconds or end_seconds > duration:
            raise SegmentRuntimeError(f"{line_id} has an invalid Storyboard speech window")
        try:
            validate_arabic_dialogue(exact_text, context=line_id)
            speech_rate = require_speech_rate(
                line_id=line_id,
                text=exact_text,
                window_seconds=end_seconds - start_seconds,
                stage=f"segment-prompt gate {segment_id}/Shot {shot_index}",
            )
        except (ProjectDomainError, SpeechRateError) as exc:
            raise SegmentRuntimeError(str(exc)) from exc
        result.append(
            {
                "line_id": line_id,
                "speaker_entity_id": speaker,
                "speaker_name": names.get(speaker, speaker),
                "delivery_mode": mode,
                "transition_id": transition_id,
                "transition_direction": {
                    "trigger_and_phrase_boundary": transition[4],
                    "listener_and_mouth_behavior": transition[5],
                    "visual_handoff": transition[6],
                    "voice_and_ambience_continuity": transition[7],
                },
                "exact_text": exact_text,
                "shot_number": shot_index,
                "start_seconds": start_seconds,
                "end_seconds": end_seconds,
                "speech_rate": speech_rate,
            }
        )
    return result


def _validate_narration_dialogue_authority(
    *,
    narration_mode: str,
    dialogue_cues: list[dict[str, Any]],
    external_narrator_authority: frozenset[str],
) -> None:
    """Prevent Storyboard edits from giving narration Lines to story characters."""

    if narration_mode != "narration":
        return
    if len(external_narrator_authority) != 1:
        raise SegmentRuntimeError(
            "narration requires exactly one external narrator authority"
        )
    narrator_id = next(iter(external_narrator_authority))
    invalid_lines = [
        str(cue.get("line_id", "unknown"))
        for cue in dialogue_cues
        if cue.get("speaker_entity_id") != narrator_id
        or cue.get("delivery_mode") != "external_voiceover"
    ]
    if invalid_lines:
        raise SegmentRuntimeError(
            "narration forbids story-character dialogue; only the sole external "
            "narrator may speak using external_voiceover: "
            + ", ".join(invalid_lines)
        )


def storyboard_segment_rows(
    task_dir: Path,
    *,
    validation_through_segment_id: str | None = None,
) -> list[dict[str, Any]]:
    root = task_dir.expanduser().resolve(strict=True)
    project_context = load_project_context(root)
    asset_catalog = load_asset_catalog(root)
    catalog_assets = asset_catalog.get("assets")
    if not isinstance(catalog_assets, dict):
        raise SegmentRuntimeError("Asset catalog has no assets object")
    external_narrator_authority = _external_narrator_visual_authority(root)
    storyboard = StoryboardDocument.load(root, error_type=SegmentRuntimeError)
    headers, generation_rows = storyboard.table("## Generation Plan")
    if tuple(headers) != GENERATION_PLAN_HEADERS:
        raise SegmentRuntimeError("Generation Plan columns differ from contract")
    location_headers, location_rows = storyboard.table("## Location State Plan")
    if tuple(location_headers) != LOCATION_STATE_HEADERS:
        raise SegmentRuntimeError("Location State Plan columns differ from contract")
    character_headers, character_rows = storyboard.table(
        "## Character Segment State Plan"
    )
    if tuple(character_headers) != CHARACTER_STATE_HEADERS:
        raise SegmentRuntimeError("Character Segment State Plan columns differ from contract")
    speech_headers, speech_rows = storyboard.table("## Speech Transition Plan")
    if tuple(speech_headers) != SPEECH_TRANSITION_HEADERS:
        raise SegmentRuntimeError("Speech Transition Plan columns differ from contract")
    sections = storyboard.segments
    expected = [f"segment-{index:03d}" for index in range(1, len(generation_rows) + 1)]
    if [row[0] for row in generation_rows] != expected or list(sections) != expected:
        raise SegmentRuntimeError(
            "Storyboard Generation Segments must be consecutive and match Generation Plan"
        )
    location_by_segment = {row[1]: row for row in location_rows}
    if list(location_by_segment) != expected:
        raise SegmentRuntimeError("Location State Plan must cover every Segment in order")
    rows: list[dict[str, Any]] = []
    ordered_visual_grammar: list[tuple[str, str, str]] = []
    wave_by_id: dict[str, int] = {}
    latest_character_state_by_chain: dict[
        str, dict[str, dict[str, Any]]
    ] = {}
    source_hash = sha256_file(storyboard.path)
    for generation in generation_rows:
        (
            segment_id,
            screenplay_range,
            scene_value,
            duration_value,
            operation,
            predecessor,
            seam,
            internal_shots,
            packing_reason,
        ) = generation
        if operation not in ALLOWED_OPERATIONS:
            raise SegmentRuntimeError(f"{segment_id} has unsupported operation")
        try:
            duration = int(duration_value)
            declared_shots = int(internal_shots)
        except ValueError as exc:
            raise SegmentRuntimeError(
                f"{segment_id} duration and Internal Shots must be integers"
            ) from exc
        if not 4 <= duration <= 15 or declared_shots < 1:
            raise SegmentRuntimeError(f"{segment_id} has invalid duration or Shot count")
        dependencies = [] if predecessor.casefold() == "none" else [predecessor]
        if any(item not in wave_by_id for item in dependencies):
            raise SegmentRuntimeError(f"{segment_id} has a forward or unknown predecessor")
        planned_wave = (
            0 if not dependencies else 1 + max(wave_by_id[item] for item in dependencies)
        )
        wave_by_id[segment_id] = planned_wave
        section = sections[segment_id]
        direction = _field_table(section, "### Segment Direction")
        for field in (
            "Visible Character Economy",
            "Eyeline Axis and Screen Direction",
        ):
            if not direction.get(field, "").strip():
                raise SegmentRuntimeError(f"{segment_id} lacks {field}")
        shot_headers, ordered_rows = storyboard.table(
            "### Ordered Shots",
            section=section,
            stop_at_level_two=False,
        )
        if tuple(shot_headers) != ORDERED_SHOT_HEADERS or len(ordered_rows) != declared_shots:
            raise SegmentRuntimeError(
                f"{segment_id} Ordered Shots differ from Generation Plan"
            )
        for shot in ordered_rows:
            shot_size = shot[2]
            ordered_visual_grammar.append((segment_id, shot[0], shot_size))
            if (
                shot_size in WIDE_EXCEPTION_SHOT_SIZES
                and not shot[5].casefold().startswith(
                    POSITION_CHANGE_EXCEPTION_PREFIX
                )
            ):
                raise SegmentRuntimeError(
                    f"{segment_id} {shot[0]} wider framing lacks the literal "
                    "position-change exception"
                )
        bindings = _reference_bindings(
            root,
            segment_id,
            section,
            external_narrator_authority=external_narrator_authority,
        )
        location = location_by_segment[segment_id]
        relationship = location[2]
        state_source = location[3]
        character_states = _character_states(segment_id, character_rows)
        chain = location[0]
        if relationship == "reset_with_reason":
            latest_character_state_by_chain[chain] = {}
        latest_character_states = latest_character_state_by_chain.setdefault(
            chain, {}
        )
        current_character_ids = {
            str(item["screenplay_entity_id"]) for item in character_states
        }
        silently_dropped = sorted(
            entity_id
            for entity_id, prior in latest_character_states.items()
            if prior["outgoing_presence"] != "absent"
            and entity_id not in current_character_ids
        )
        if silently_dropped:
            raise SegmentRuntimeError(
                f"{segment_id} silently drops characters still present in "
                f"Location State Chain {chain}: {silently_dropped}"
            )
        for character_state in character_states:
            entity_id = str(character_state["screenplay_entity_id"])
            if character_state["location_state_chain"] != chain:
                raise SegmentRuntimeError(
                    f"{segment_id} {entity_id} Character state chain must equal "
                    "its Location State Chain"
                )
            prior = latest_character_states.get(entity_id)
            source = str(character_state["state_source_segment_id"])
            if prior is None:
                if source != "none":
                    raise SegmentRuntimeError(
                        f"{segment_id} {entity_id} has no earlier state in {chain}"
                    )
                prior_outgoing = None
            else:
                if source != prior["segment_id"]:
                    raise SegmentRuntimeError(
                        f"{segment_id} {entity_id} must source {prior['segment_id']}"
                    )
                if character_state["incoming_presence"] != prior["outgoing_presence"]:
                    raise SegmentRuntimeError(
                        f"{segment_id} {entity_id} incoming presence differs "
                        "from its source"
                    )
                prior_outgoing = str(prior["outgoing_presence"])
            validate_frame_presence_transition(
                segment_id=segment_id,
                entity_id=entity_id,
                rule=str(character_state["segment_presence_rule"]),
                incoming=str(character_state["incoming_presence"]),
                outgoing=str(character_state["outgoing_presence"]),
                required_visible_shots=list(
                    character_state["required_visible_shots"]
                ),
                all_shots=list(range(1, declared_shots + 1)),
                prior_outgoing=prior_outgoing,
                transition_cause=str(character_state["transition_cause_en"]),
                error_type=SegmentRuntimeError,
            )
            latest_character_states[entity_id] = {
                "segment_id": segment_id,
                "outgoing_presence": character_state["outgoing_presence"],
            }
        presence_requirements_by_shot = build_prompt_presence_requirements(
            character_states,
            shot_count=declared_shots,
        )
        for shot_label, presence_lock in presence_requirements_by_shot.items():
            validate_seedance_prompt_language(
                presence_lock,
                label=f"{segment_id} {shot_label} Character Presence lock",
            )
        visual_performers = [
            item["character_asset_id"]
            for item in character_states
            if item["segment_presence_rule"] != "remain_absent"
        ]
        dialogue_cues = _dialogue_cues(
            root,
            segment_id,
            ordered_rows,
            speech_rows,
            float(duration),
        )
        _validate_narration_dialogue_authority(
            narration_mode=str(project_context["narration_mode"]),
            dialogue_cues=dialogue_cues,
            external_narrator_authority=external_narrator_authority,
        )
        required_evidence = (
            "approved_complete_predecessor"
            if operation == "video_extension"
            else "none"
            if seam.replace(" ", "_") == "strong_coverage_reset"
            else "approved_provider_last_frame"
            if dependencies and operation == "multimodal_reference"
            else "none"
        )
        world_ids: list[str] = []
        temporal_ids: list[str] = []
        for binding in bindings:
            if binding["asset_namespace"] == "continuity":
                temporal_ids.append(binding["binding_id"])
            elif (
                binding["provider_role"] == "reference_image"
                and isinstance(
                    catalog_assets.get(binding["asset_namespace"]),
                    dict,
                )
                and catalog_assets[binding["asset_namespace"]].get("type")
                == "location_master"
            ):
                world_ids.append(binding["binding_id"])
        if not world_ids:
            raise SegmentRuntimeError(
                f"{segment_id} Reference Plan must bind an explicit "
                "location_master image"
            )
        visual_style_en = _provider_visual_style_en(
            str(project_context["visual_style"])
        )
        narration_mode = str(project_context["narration_mode"])
        seedance_audio_directive = seedance_audio_directive_for_narration_mode(
            narration_mode
        )
        performance_constraints_en = (
            "Keep the sole narrator external and invisible; every visible "
            "character keeps a closed mouth and no character speaks; Seedance "
            "generates no audio, and the exact Arabic narration is added later "
            "with the approved ElevenLabs voice"
            if narration_mode == "narration"
            else (
                "Preserve the exact speaker, character identity, mouth motion, "
                "speech handoffs, references, and continuity; the visible "
                "speaker articulates the exact Arabic dialogue once with a "
                "temporary audible guide for mouth motion"
            )
        )
        prompt_contract = {
            "authoring_ruleset": (
                "skills/virtual-production/references/"
                "seedance-2-prompt-authoring-contract.md"
            ),
            "language": "English production directions with exact Arabic speech",
            "model_prompt_language": "English",
            "language_code": "en",
            "spoken_language": "Arabic",
            "spoken_language_code": "ar",
            "english_text_policy": (
                "required_except_exact_arabic_dialogue_inside_braces"
            ),
            "operation_instruction_en": OPERATION_BY_ENUM[operation],
            "visual_style_instruction_en": visual_style_en,
            "authoring_sequence": [
                "resolve authored operation and dynamics",
                "map atomic provider references",
                "confirm eight Storyboard-authorized core elements",
                "write engineered three-part Prompt",
                "run independent final Prompt audit",
            ],
            "missing_or_conflicting_information_policy": (
                "return_to_owning_upstream_department_without_silent_modification"
            ),
            "composite_reference_policy": (
                "split_and_approve_atomic_images_upstream"
            ),
            "global_constraints_en": (
                f"16:9 aspect ratio; approved visual style: {visual_style_en}; "
                "show the minimum active character population; preserve the "
                "eyeline axis and screen direction; use close-up-led coverage "
                "and widen only for a labeled position-change exception; "
                f"{performance_constraints_en}; preserve authored character "
                "occupancy and execute every entrance, reveal, concealment, or "
                "exit only at its compiled Shot trigger; do not create, delete, "
                "duplicate, teleport, or silently replace any character; no "
                "music, generated captions, subtitles, or visible text."
            ),
            "visible_character_economy_source_en": direction.get(
                "Visible Character Economy", ""
            ),
            "eyeline_axis_and_screen_direction_source_en": direction.get(
                "Eyeline Axis and Screen Direction", ""
            ),
            "shot_size_policy_en": (
                "Extreme close-ups, close-ups, and medium close-ups dominate; "
                "use wider framing only for the shortest labeled position-change "
                "exception, then return directly to tight coverage."
            ),
            "reference_priority_order": [
                item["provider_token"]
                for item in sorted(bindings, key=lambda value: token_sort_key(value["provider_token"]))
            ],
            "dialogue_delimiter": "{}",
            "music_delimiter": "()",
            "subtitle_delimiter": "【】",
            "background_music_policy": "forbidden",
            "seedance_audio_directive": seedance_audio_directive,
            "dubbing_source": (
                (
                    "No Seedance audio; exact ElevenLabs Arabic narration over "
                    "digital silence immediately after this Segment is generated"
                )
                if narration_mode == "narration"
                else (
                    "Seedance native ambience and action sound, with speech-free "
                    "Seedance native audio repairing dialogue cuts, plus exact "
                    "ElevenLabs Arabic dialogue embedded immediately after this "
                    "Segment is generated"
                )
            ),
            "generated_subtitle_policy": "forbidden",
            "avoid_precise_time_ranges": True,
            "single_dominant_camera_move_per_shot": True,
            "engineered_prompt_sections": [
                ENGINEERED_SECTION_LABELS[0],
                "Shot N: <Storyboard-authorized English shot size>.",
                ENGINEERED_SECTION_LABELS[1],
            ],
            "eight_core_elements": [
                "precise subject",
                "action details",
                "setting and environment",
                "lighting and tone",
                "dominant camera behavior",
                "approved visual style",
                "image quality",
                "constraints and anti-distortion fallback",
            ],
            "reference_noun_after_every_token": True,
            "shot_element_labels": list(SHOT_ELEMENT_LABELS),
            "shot_authority_labels": list(SHOT_AUTHORITY_LABELS),
            "quality_and_fallback_directive": QUALITY_FALLBACK_DIRECTIVE,
        }
        row = {
            "segment_id": segment_id,
            "visual_style": project_context["visual_style"],
            "resolution": project_context["resolution"],
            "narration_mode": narration_mode,
            "source_storyboard_sha256": source_hash,
            "scene_ids": re.findall(r"scene-[0-9]{3,}", scene_value),
            "screenplay_range": screenplay_range,
            "target_duration": duration,
            "shot_count": declared_shots,
            "operation": operation,
            "shooting_plan_status": (
                "observed_adapted" if dependencies else "locked"
            ),
            "schedule_mode": (
                "serial_after_predecessor_review" if dependencies else "independent"
            ),
            "planned_wave": planned_wave,
            "depends_on_segment_ids": dependencies,
            "dependency_reason": packing_reason,
            "predecessor_review_required": bool(dependencies),
            "required_predecessor_evidence": required_evidence,
            "successor_recompile_required": bool(dependencies),
            "fallback_operation_and_story_cost": direction.get(
                "Concise Constraints", "Repack at a motivated boundary."
            ),
            "seam_class": seam,
            "seam_resynthesis_allowed": False,
            "seam_story_reason": packing_reason,
            "editorial_intent": direction.get("Outgoing State", packing_reason),
            "reference_video_scope": (
                "complete_predecessor"
                if operation == "video_extension"
                else "provider_last_frame"
                if required_evidence == "approved_provider_last_frame"
                else "none"
            ),
            "reference_video_audio": (
                "strip_predecessor_audio"
                if operation == "video_extension"
                else "none"
            ),
            "camera_ensemble_color_resynthesis_allowed": False,
            "continuity": {
                "location_state_chain": location[0],
                "relationship": relationship,
                "state_source_segment_id": state_source,
                "world_binding_ids": world_ids,
                "temporal_binding_ids": temporal_ids,
                "embedded_npc_asset_ids": [],
                "authorized_independent_performer_asset_ids": visual_performers,
                "character_segment_states": character_states,
                "population_lock_en": direction.get(
                    "Authorized Population", "No unapproved people or creatures."
                ),
            },
            "prompt_contract": prompt_contract,
            "presence_requirements_by_shot": presence_requirements_by_shot,
            "bindings": bindings,
            "dialogue_cues": dialogue_cues,
            "final_visible_state": direction.get(
                "Outgoing State", ordered_rows[-1][9]
            ),
            "final_sound_state": ordered_rows[-1][8],
            "ordered_shots": ordered_rows,
        }
        rows.append(row)
    for index, (segment_id, shot_label, shot_size) in enumerate(
        ordered_visual_grammar[:-1]
    ):
        if (
            shot_size in WIDE_EXCEPTION_SHOT_SIZES
            and ordered_visual_grammar[index + 1][2] not in STRONG_RESET_SHOT_SIZES
        ):
            raise SegmentRuntimeError(
                f"{segment_id} {shot_label} position-change exception must return "
                "directly to ECU/CU/MCU"
            )
    tight_count = sum(
        shot_size in STRONG_RESET_SHOT_SIZES
        for _, _, shot_size in ordered_visual_grammar
    )
    if (
        len(ordered_visual_grammar) >= 2
        and tight_count <= len(ordered_visual_grammar) - tight_count
    ):
        raise SegmentRuntimeError(
            "ECU/CU/MCU Shots must outnumber all other Storyboard Shot sizes"
        )
    if validation_through_segment_id is not None:
        ids = [row["segment_id"] for row in rows]
        if validation_through_segment_id not in ids:
            raise SegmentRuntimeError(
                f"Unknown validation Segment ID: {validation_through_segment_id}"
            )
        rows = rows[: ids.index(validation_through_segment_id) + 1]
    return rows
