"""Shared Segment contract vocabulary, paths, errors, hashes, and JSON I/O."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any

from arabic_short_drama.core.hashing import (
    sha256_file as _sha256_file,
)
from arabic_short_drama.core.hashing import (
    sha256_json as sha256_json,
)
from arabic_short_drama.core.json_io import load_json_object, write_json_sorted
from arabic_short_drama.core.paths import ProjectPaths

REPOSITORY_ROOT = ProjectPaths.resolve(Path(__file__)).repository_root

SCRIPT_DIR_RELATIVE = Path(".pending/virtual-production/seedance-segment-scripts")
CAPABILITY_PROFILE_RELATIVE = Path("virtual-production/seedance-capability-profile.json")
WHITE_MODEL_RESET_CONTRACT_RELATIVE = Path(
    "skills/virtual-production/assets/white-model-quality-reset.json"
)

SEGMENT_RE = re.compile(r"^segment-([0-9]{3,})$")
SCRIPT_RE = re.compile(r"^segment-([0-9]{3,})\.md$")
TOKEN_RE = re.compile(r"^@(Image|Video|Audio)([1-9][0-9]*)$")
TOKEN_SCAN_RE = re.compile(r"@(Image|Video|Audio)([1-9][0-9]*)")
PRECISE_TIME_RANGE_RE = re.compile(
    r"(?:\b(?:from\s+)?[0-9]+(?:\.[0-9]+)?\s*(?:-|–|—|to)\s*"
    r"[0-9]+(?:\.[0-9]+)?\s*(?:s|sec(?:ond)?s?)\b|"
    r"(?<![\w@])[0-9٠-٩]+(?:[.,٫][0-9٠-٩]+)?\s*(?:-|–|—|إلى)\s*"
    r"[0-9٠-٩]+(?:[.,٫][0-9٠-٩]+)?\s*"
    r"(?:ثانية|ثانيتين|ثوان|ثوانٍ))",
    re.I,
)
DIALOGUE_CELL_RE = re.compile(
    r'(L-[0-9]{3,}); window=([0-9]+(?:\.[0-9]+)?)-'
    r'([0-9]+(?:\.[0-9]+)?); speaker=([a-z0-9]+(?:-[a-z0-9]+)*); '
    r'mode=([a-z_]+); transition=(T-[0-9]{3,}); text="([^"]+)"'
)

GENERATION_PLAN_HEADERS = (
    "Segment",
    "Screenplay Range",
    "Scene",
    "Duration Seconds",
    "Operation",
    "Predecessor",
    "Seam",
    "Internal Shots",
    "Packing Reason",
)
REFERENCE_PLAN_HEADERS = (
    "Provider Token",
    "Provider Role",
    "Asset Namespace",
    "Readable Subject",
    "Purpose",
    "Shot Scope",
    "Forbidden Inheritance",
)
ORDERED_SHOT_HEADERS = (
    "Shot",
    "Screenplay Shot",
    "Shot Size",
    "Transition and Camera",
    "Subject Action and Expression",
    "Space, Blocking and Gaze",
    "Persistent Anchors",
    "Lighting and Color",
    "Dialogue and Dubbing Audio",
    "Landing and Edit",
)
CHARACTER_STATE_HEADERS = (
    "Location State Chain",
    "Segment",
    "Screenplay Entity ID",
    "Character Asset ID",
    "State Source",
    "Incoming Presence",
    "Segment Presence Rule",
    "Required Visible Shots",
    "Allowed Occlusion",
    "Position, Injury and Condition",
    "Transition Cause",
    "Outgoing Presence",
)
LOCATION_STATE_HEADERS = (
    "Location State Chain",
    "Segment",
    "Relationship",
    "State Source",
    "Temporal Evidence",
    "World and Population Evidence",
    "Persistent Anchors",
    "Allowed Changes",
)
SPEECH_TRANSITION_HEADERS = (
    "Transition ID",
    "Segment",
    "Line",
    "Speaker and Mode",
    "Trigger and Phrase Boundary",
    "Listener and Mouth Behavior",
    "J/L Cut and Visual Handoff",
    "Voice and Ambience Continuity",
)
ALLOWED_OPERATIONS = {"multimodal_reference", "video_extension", "text_to_video"}
ALLOWED_PROVIDER_ROLES = {
    "reference_image": "Image",
    "reference_video": "Video",
    "reference_audio": "Audio",
}
ALLOWED_DELIVERY_MODES = {
    "on_camera_dialogue",
    "external_voiceover",
    "embedded_character_dialogue",
}

ENGINEERED_SECTION_LABELS = (
    "Global Setup and Reference Map:",
    "Quality and Constraints:",
)
SHOT_ELEMENT_LABELS = (
    "Dominant Camera Behavior:",
    "Subject and Action:",
    "Setting and Environment:",
    "Lighting and Tone:",
)
SHOT_AUTHORITY_LABELS = (
    "Storyboard Transition and Camera Authority:",
    "Character Presence:",
    "Persistent Anchors:",
    "Landing and Edit:",
)
VISUAL_DOCTRINE_LABELS = (
    "Visible Character Economy:",
    "Eyeline Axis and Screen Direction:",
    "Close-up-led Coverage:",
)
SHOT_SIZE_BY_ENUM = {
    "extreme_close_up": "extreme close-up",
    "close_up": "close-up",
    "medium_close_up": "medium close-up",
    "medium": "medium shot",
    "medium_wide": "medium wide shot",
    "wide": "wide shot",
    "extreme_wide": "extreme wide shot",
}
OPERATION_BY_ENUM = {
    "multimodal_reference": "multimodal reference generation",
    "video_extension": "video extension",
    "text_to_video": "text-to-video generation",
}
SEEDANCE_DIALOGUE_REPLACEMENT_DIRECTIVE = (
    "Seedance audio: generate the complete original ambience and action track, "
    "and make each visible speaking character articulate only the exact Arabic "
    "dialogue inside braces as a lip-motion guide; after generation, remove all "
    "character voices and replace them with the exact Arabic dialogue from "
    "ElevenLabs; no music, captions, or subtitles."
)
SEEDANCE_NARRATION_REPLACEMENT_DIRECTIVE = (
    "Seedance audio: disabled; generate visuals only with no audio track, "
    "speech, ambience, sound effects, or music; add the exact Arabic external "
    "voiceover later from ElevenLabs while every visible character keeps a "
    "closed mouth; no captions or subtitles."
)
SEEDANCE_REPLACEMENT_DIRECTIVES = frozenset(
    {
        SEEDANCE_DIALOGUE_REPLACEMENT_DIRECTIVE,
        SEEDANCE_NARRATION_REPLACEMENT_DIRECTIVE,
    }
)


def seedance_audio_directive_for_narration_mode(narration_mode: str) -> str:
    if narration_mode == "narration":
        return SEEDANCE_NARRATION_REPLACEMENT_DIRECTIVE
    if narration_mode == "non_narration":
        return SEEDANCE_DIALOGUE_REPLACEMENT_DIRECTIVE
    raise SegmentRuntimeError(f"Unsupported narration mode: {narration_mode}")


QUALITY_FALLBACK_DIRECTIVE = (
    "High-detail cinematic clarity; stable character identity, face, clothing, "
    "and anatomy; readable facial features; no facial popping, extra limbs, "
    "object penetration, accidental cropping, distortion, logos, or watermarks."
)
LATIN_LETTER_RE = re.compile(r"[A-Za-z]")


class SegmentRuntimeError(RuntimeError):
    """Raised when Storyboard, Prompt, assets, or runtime transport disagree."""


def validate_seedance_prompt_language(prompt: str, *, label: str) -> None:
    """Require English provider instructions, allowing Arabic only inside braces."""

    depth = 0
    outside: list[str] = []
    current_dialogue: list[str] = []
    dialogue_blocks: list[str] = []
    for character in prompt:
        if character == "{":
            if depth:
                raise SegmentRuntimeError(f"{label} has nested dialogue braces")
            depth = 1
            current_dialogue = []
            outside.append(" ")
            continue
        if character == "}":
            if not depth:
                raise SegmentRuntimeError(f"{label} has an unmatched closing brace")
            depth = 0
            dialogue_blocks.append("".join(current_dialogue))
            outside.append(" ")
            continue
        if depth:
            current_dialogue.append(character)
            outside.append(" ")
        else:
            outside.append(character)
    if depth:
        raise SegmentRuntimeError(f"{label} has an unmatched opening brace")

    instruction_text = "".join(outside)
    if not LATIN_LETTER_RE.search(instruction_text):
        raise SegmentRuntimeError(f"{label} must contain English instructions")
    for character in instruction_text:
        if character.isalpha() and "LATIN" not in unicodedata.name(character, ""):
            raise SegmentRuntimeError(
                f"{label} must be English outside exact Arabic dialogue braces"
            )
    for dialogue in dialogue_blocks:
        alphabetic_names = [
            unicodedata.name(character, "")
            for character in dialogue
            if character.isalpha()
        ]
        if not alphabetic_names or not all(
            "ARABIC" in name for name in alphabetic_names
        ):
            raise SegmentRuntimeError(
                f"{label} braces may contain exact Arabic dialogue only"
            )


def read_json(path: Path, *, label: str | None = None) -> dict[str, Any]:
    return load_json_object(
        path,
        label=label or "JSON",
        error_type=SegmentRuntimeError,
    )


def write_json(path: Path, value: Any) -> None:
    write_json_sorted(path, value)


def sha256_file(path: Path) -> str:
    return _sha256_file(
        path,
        error_type=SegmentRuntimeError,
        label="required file",
    )


def token_sort_key(token: str) -> tuple[int, int]:
    match = TOKEN_RE.fullmatch(token)
    if not match:
        raise SegmentRuntimeError(f"Invalid provider token: {token}")
    return (
        {"Image": 0, "Video": 1, "Audio": 2}[match.group(1)],
        int(match.group(2)),
    )
