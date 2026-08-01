"""Parse and validate exact Seedance Segment Prompt files."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from arabic_short_drama.contracts.segment.common import (
    ENGINEERED_SECTION_LABELS,
    LATIN_LETTER_RE,
    OPERATION_BY_ENUM,
    PRECISE_TIME_RANGE_RE,
    SCRIPT_RE,
    SEEDANCE_REPLACEMENT_DIRECTIVES,
    SHOT_AUTHORITY_LABELS,
    SHOT_ELEMENT_LABELS,
    SHOT_SIZE_BY_ENUM,
    TOKEN_SCAN_RE,
    VISUAL_DOCTRINE_LABELS,
    SegmentRuntimeError,
    seedance_audio_directive_for_narration_mode,
    token_sort_key,
    validate_seedance_prompt_language,
)
from arabic_short_drama.contracts.segment.storyboard import (
    storyboard_segment_rows,
)
from arabic_short_drama.contracts.storyboard import (
    POSITION_CHANGE_EXCEPTION_PREFIX,
    WIDE_EXCEPTION_SHOT_SIZES,
)
from arabic_short_drama.core.project_domain import (
    seedance_generate_audio_for_narration_mode,
)

SHOT_HEADING_RE = re.compile(
    r"^(?:#{1,6}\s*)?Shot ([1-9][0-9]*): ("
    + "|".join(
        re.escape(value)
        for value in sorted(
            SHOT_SIZE_BY_ENUM.values(),
            key=len,
            reverse=True,
        )
    )
    + r")\.",
    re.MULTILINE,
)
SHOT_SIZE_ENUM_BY_ENGLISH = {
    value: key for key, value in SHOT_SIZE_BY_ENUM.items()
}
CAMERA_FAMILY_PATTERNS = {
    "locked": re.compile(r"\b(?:locked(?:-off)?|static)\b", re.I),
    "pan": re.compile(r"\bpan(?:s|ning)?\b", re.I),
    "tilt": re.compile(r"\btilt(?:s|ing)?\b", re.I),
    "dolly": re.compile(
        r"\b(?:dolly|dollies|dolly(?:ing)?|push(?:es)? in|pull(?:s)? out)\b",
        re.I,
    ),
    "track": re.compile(r"\btrack(?:s|ing)?\b", re.I),
    "pedestal": re.compile(r"\bpedestal(?:s|ing)?\b", re.I),
    "arc": re.compile(r"\b(?:arc(?:s|ing)?|orbit(?:s|ing)?)\b", re.I),
    "crane": re.compile(r"\b(?:crane|jib)(?:s|ing)?\b", re.I),
    "zoom": re.compile(r"\bzoom(?:s|ing)?\b", re.I),
}
INTERNAL_ASSET_ID_RE = re.compile(r"\basset-[a-z0-9][a-z0-9-]*\b", re.I)


def _prompt_dialogue_blocks(text: str) -> list[str]:
    if (
        text.count("{") != text.count("}")
        or "{{" in text
        or "}}" in text
    ):
        raise SegmentRuntimeError(
            "Seedance Prompt dialogue braces must be balanced, non-nested "
            "literal pairs"
        )
    return re.findall(r"\{([^{}]+)\}", text)


def _shot_matches(prompt: str) -> list[re.Match[str]]:
    return list(SHOT_HEADING_RE.finditer(prompt))


def _shot_number(value: str) -> int:
    return int(value)


def _validate_reference_mapping(prompt: str, row: dict[str, Any]) -> None:
    if INTERNAL_ASSET_ID_RE.search(prompt):
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt exposes an internal asset ID; use only "
            "@ImageN/@VideoN plus a readable noun"
        )
    shot_matches = _shot_matches(prompt)
    if not shot_matches:
        return
    reference_map = prompt[: shot_matches[0].start()]
    for binding in row["bindings"]:
        token = str(binding["provider_token"])
        declaration = re.search(
            re.escape(token) + r"\s*\(\s*([^()\n]{1,120}?)\s*\)",
            reference_map,
        )
        if declaration is None:
            raise SegmentRuntimeError(
                f"{row['segment_id']} must declare {token} with an English "
                "readable noun before Shot 1"
            )
        english_subject = declaration.group(1).strip()
        if not LATIN_LETTER_RE.search(english_subject):
            raise SegmentRuntimeError(
                f"{row['segment_id']} {token} readable noun must be English"
            )
        for occurrence in re.finditer(re.escape(token), prompt):
            suffix = prompt[occurrence.end() :]
            noun = re.match(r"\s*\(\s*([^()\n]{1,120}?)\s*\)", suffix)
            if noun is None:
                raise SegmentRuntimeError(
                    f"{row['segment_id']} every {token} use must be followed "
                    "immediately by the same English readable noun in parentheses"
                )
            if noun.group(1).strip() != english_subject:
                raise SegmentRuntimeError(
                    f"{row['segment_id']} every {token} use must keep the same "
                    f"English readable noun {english_subject!r}"
                )


def _validate_engineered_structure(prompt: str, row: dict[str, Any]) -> None:
    contract = row["prompt_contract"]
    if (
        contract.get("authoring_ruleset")
        != (
            "skills/virtual-production/references/"
            "seedance-2-prompt-authoring-contract.md"
        )
        or contract.get("engineered_prompt_sections")
        != [
            "Global Setup and Reference Map:",
            "Shot N: <Storyboard-authorized English shot size>.",
            "Quality and Constraints:",
        ]
        or contract.get("shot_element_labels") != list(SHOT_ELEMENT_LABELS)
        or contract.get("shot_authority_labels")
        != list(SHOT_AUTHORITY_LABELS)
        or contract.get("single_dominant_camera_move_per_shot") is not True
        or contract.get("reference_noun_after_every_token") is not True
        or contract.get("model_prompt_language") != "English"
        or contract.get("english_text_policy")
        != "required_except_exact_arabic_dialogue_inside_braces"
        or contract.get("missing_or_conflicting_information_policy")
        != (
            "return_to_owning_upstream_department_without_silent_modification"
        )
    ):
        raise SegmentRuntimeError(
            f"{row['segment_id']} Storyboard Prompt authoring contract is stale"
        )
    folded = prompt.casefold()
    global_label, quality_label = ENGINEERED_SECTION_LABELS
    global_position = folded.find(global_label.casefold())
    quality_position = folded.find(quality_label.casefold())
    shot_matches = _shot_matches(prompt)
    if (
        global_position < 0
        or quality_position < 0
        or not shot_matches
        or global_position > shot_matches[0].start()
        or quality_position < shot_matches[-1].end()
    ):
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt must use the ordered English global "
            "setup, Shot, and quality sections"
        )

    directive = row["prompt_contract"]["quality_and_fallback_directive"]
    if directive.casefold() not in folded[quality_position:]:
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt lacks the approved quality and "
            "anti-distortion fallback"
        )

    for index, match in enumerate(shot_matches):
        block_end = (
            shot_matches[index + 1].start()
            if index + 1 < len(shot_matches)
            else quality_position
        )
        block = prompt[match.end() : block_end]
        block_folded = block.casefold()
        missing = [
            label
            for label in (*SHOT_ELEMENT_LABELS, *SHOT_AUTHORITY_LABELS)
            if block_folded.count(label.casefold()) != 1
        ]
        if missing:
            raise SegmentRuntimeError(
                f"{row['segment_id']} Shot {index + 1} must state each engineered "
                f"element exactly once: {', '.join(missing)}"
            )
        camera_match = re.search(
            r"^Dominant Camera Behavior:\s*(\S[^\n]*)$",
            block,
            re.MULTILINE,
        )
        if camera_match is None:
            raise SegmentRuntimeError(
                f"{row['segment_id']} Shot {index + 1} has no readable dominant "
                "camera behavior"
            )
        camera = camera_match.group(1)
        families = [
            name
            for name, pattern in CAMERA_FAMILY_PATTERNS.items()
            if pattern.search(camera)
        ]
        if len(families) != 1:
            raise SegmentRuntimeError(
                f"{row['segment_id']} Shot {index + 1} must select exactly one "
                f"dominant camera family; found {families or ['unrecognized']}"
            )
        if len(row["ordered_shots"][index]) != 10:
            raise SegmentRuntimeError(
                f"{row['segment_id']} Shot {index + 1} Storyboard authority "
                "is incomplete"
            )
        presence_match = re.search(
            r"^Character Presence:\s*(\S[^\n]*)$",
            block,
            re.MULTILINE,
        )
        expected_presence = row["presence_requirements_by_shot"].get(
            f"Shot {index + 1}"
        )
        if (
            presence_match is None
            or not expected_presence
            or presence_match.group(1).strip() != expected_presence
        ):
            raise SegmentRuntimeError(
                f"{row['segment_id']} Shot {index + 1} must reproduce the exact "
                "compiled Character Presence lock"
            )


def _validate_visual_doctrine(prompt: str, row: dict[str, Any]) -> None:
    for label in VISUAL_DOCTRINE_LABELS:
        matches = re.findall(
            rf"^{re.escape(label)}\s*(\S[^\n]*)$",
            prompt,
            re.MULTILINE,
        )
        if len(matches) != 1 or not LATIN_LETTER_RE.search(matches[0]):
            raise SegmentRuntimeError(
                f"{row['segment_id']} Prompt must contain one complete English "
                f"visual-doctrine declaration: {label}"
            )

    shot_matches = _shot_matches(prompt)
    expected_sizes = [shot[2] for shot in row["ordered_shots"]]
    actual = [
        (_shot_number(match.group(1)), SHOT_SIZE_ENUM_BY_ENGLISH[match.group(2)])
        for match in shot_matches
    ]
    expected = list(enumerate(expected_sizes, start=1))
    if actual != expected:
        raise SegmentRuntimeError(
            f"{row['segment_id']} English Prompt Shot headings must preserve "
            "the exact Storyboard shot sizes in order"
        )
    for index, match in enumerate(shot_matches):
        if SHOT_SIZE_ENUM_BY_ENGLISH[match.group(2)] not in WIDE_EXCEPTION_SHOT_SIZES:
            continue
        end = (
            shot_matches[index + 1].start()
            if index + 1 < len(shot_matches)
            else len(prompt)
        )
        shot_block = prompt[match.end() : end]
        if POSITION_CHANGE_EXCEPTION_PREFIX not in shot_block.casefold():
            raise SegmentRuntimeError(
                f"{row['segment_id']} Shot {index + 1} wider framing lacks the "
                "literal English position-change exception"
            )


def _validate_prompt(text: str, row: dict[str, Any], path: Path) -> str:
    prompt = text.strip()
    if not prompt:
        raise SegmentRuntimeError(f"Seedance Prompt is empty: {path}")
    validate_seedance_prompt_language(
        prompt,
        label=f"{row['segment_id']} Seedance Prompt",
    )
    tokens = sorted(
        set(match.group(0) for match in TOKEN_SCAN_RE.finditer(prompt)),
        key=token_sort_key,
    )
    expected_tokens = sorted(
        [item["provider_token"] for item in row["bindings"]],
        key=token_sort_key,
    )
    if tokens != expected_tokens:
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt provider tokens differ from Storyboard Reference Plan"
        )
    if PRECISE_TIME_RANGE_RE.search(prompt):
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt must use event order, not precise second ranges"
        )
    visual_style_en = str(
        row["prompt_contract"].get("visual_style_instruction_en") or ""
    )
    if not visual_style_en or visual_style_en not in prompt:
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt must name the approved visual style "
            "in English"
        )
    operation = str(row["operation"])
    operation_en = OPERATION_BY_ENUM.get(operation)
    if operation_en is None or operation_en not in prompt:
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt must name its authored operation in English"
        )
    if "【" in prompt or "】" in prompt:
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt requests generated subtitles or text"
        )
    audio_directive = row["prompt_contract"]["seedance_audio_directive"]
    narration_mode = str(row.get("narration_mode", "non_narration"))
    expected_audio_directive = seedance_audio_directive_for_narration_mode(
        narration_mode
    )
    if (
        audio_directive not in SEEDANCE_REPLACEMENT_DIRECTIVES
        or audio_directive != expected_audio_directive
        or audio_directive.casefold() not in prompt.casefold()
    ):
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt must include the mandatory native-audio "
            "speech-replacement Seedance directive for its Narration Mode"
        )
    _validate_reference_mapping(prompt, row)
    _validate_engineered_structure(prompt, row)
    _validate_visual_doctrine(prompt, row)
    dialogue_blocks = _prompt_dialogue_blocks(prompt)
    permitted_delivery_modes = (
        {"external_voiceover"}
        if narration_mode == "narration"
        else {"on_camera_dialogue", "embedded_character_dialogue"}
    )
    if any(
        cue["delivery_mode"] not in permitted_delivery_modes
        for cue in row["dialogue_cues"]
    ):
        raise SegmentRuntimeError(
            f"{row['segment_id']} speech cues conflict with Narration Mode "
            f"{narration_mode}"
        )
    for cue in row["dialogue_cues"]:
        exact = cue["exact_text"]
        if dialogue_blocks.count(exact) != 1:
            raise SegmentRuntimeError(
                f"{cue['line_id']} exact speech must appear once in literal braces"
            )
    unexpected = [item for item in dialogue_blocks if item not in {
        cue["exact_text"] for cue in row["dialogue_cues"]
    }]
    if unexpected:
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt contains unauthorised spoken text in braces"
        )
    return prompt


def parse_segment_script(path: Path) -> dict[str, Any]:
    script_path = path.expanduser().resolve()
    try:
        text = script_path.read_text(encoding="utf-8")
    except (FileNotFoundError, UnicodeDecodeError) as exc:
        raise SegmentRuntimeError(f"Unreadable Seedance Prompt: {script_path}") from exc
    match = SCRIPT_RE.fullmatch(script_path.name)
    if match is None:
        raise SegmentRuntimeError(f"Invalid Seedance Prompt filename: {script_path.name}")
    segment_id = f"segment-{int(match.group(1)):03d}"
    task_dir = script_path.parents[3]
    rows = storyboard_segment_rows(
        task_dir, validation_through_segment_id=segment_id
    )
    row = next(item for item in rows if item["segment_id"] == segment_id)
    prompt = _validate_prompt(text, row, script_path)
    return {
        "segment_id": segment_id,
        "number": int(match.group(1)),
        "path": script_path,
        "text": text,
        "script_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "metadata": row,
        "duration": row["target_duration"],
        "prompt": prompt,
        "bindings": row["bindings"],
        "seedance_audio_mode": (
            "original_audio_dialogue_replacement"
            if seedance_generate_audio_for_narration_mode(
                str(row.get("narration_mode", "non_narration"))
            )
            else "disabled_for_narration"
        ),
        "generate_audio": seedance_generate_audio_for_narration_mode(
            str(row.get("narration_mode", "non_narration"))
        ),
    }
