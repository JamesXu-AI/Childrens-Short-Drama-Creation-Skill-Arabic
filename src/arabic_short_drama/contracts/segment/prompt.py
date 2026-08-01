"""Parse and validate exact Seedance Segment Prompt files."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from arabic_short_drama.contracts.segment.common import (
    PRECISE_TIME_RANGE_RE,
    SCRIPT_RE,
    SEEDANCE_REPLACEMENT_DIRECTIVES,
    TOKEN_SCAN_RE,
    SegmentRuntimeError,
    seedance_audio_directive_for_narration_mode,
    token_sort_key,
    validate_seedance_prompt_language,
)
from arabic_short_drama.contracts.segment.storyboard import (
    storyboard_segment_rows,
)
from arabic_short_drama.core.project_domain import (
    seedance_generate_audio_for_narration_mode,
)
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


def _validate_reference_mapping(prompt: str, row: dict[str, Any]) -> None:
    """Validate only provider-token identity; readable semantics belong to audit."""

    if INTERNAL_ASSET_ID_RE.search(prompt):
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt exposes an internal asset ID; use only "
            "@ImageN/@VideoN plus a readable noun"
        )
    for binding in row["bindings"]:
        token = str(binding["provider_token"])
        if token not in prompt:
            raise SegmentRuntimeError(
                f"{row['segment_id']} Prompt omits provider token {token}"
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
    if "【" in prompt or "】" in prompt:
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt requests generated subtitles or text"
        )
    narration_mode = str(row.get("narration_mode", "non_narration"))
    audio_directive = seedance_audio_directive_for_narration_mode(
        narration_mode
    )
    if (
        audio_directive not in SEEDANCE_REPLACEMENT_DIRECTIVES
        or audio_directive.casefold() not in prompt.casefold()
    ):
        raise SegmentRuntimeError(
            f"{row['segment_id']} Prompt must include the mandatory native-audio "
            "speech-replacement Seedance directive for its Narration Mode"
        )
    _validate_reference_mapping(prompt, row)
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
