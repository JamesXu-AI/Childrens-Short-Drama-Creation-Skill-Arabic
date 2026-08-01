"""Load the single, strict production-design asset catalog.

The catalog is the only shared asset and voice authority. Reusable voice
generation evidence lives inside its visual-character or voice-only identity
record rather than in sidecars.
"""

from __future__ import annotations

import re
import stat
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlsplit

from arabic_short_drama.core.contract_ids import (
    PRODUCTION_DESIGN_ASSETS_CONTRACT,
    VOICE_GENERATION_AUTHORITY_CONTRACT,
)
from arabic_short_drama.core.json_io import load_json_object
from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.core.validation import (
    StoryVideoError,
    require_utf8_text,
)

ASSET_CATALOG_FILENAME = "assets.json"
REPOSITORY_ROOT = ProjectPaths.resolve(Path(__file__)).repository_root
ASSET_MEDIA_RELATIVE_PATH = Path("workspace/assets")
ASSET_CATALOG_RELATIVE_PATH = ASSET_MEDIA_RELATIVE_PATH / ASSET_CATALOG_FILENAME
ASSET_TYPES = frozenset(
    {
        "character",
        "costume",
        "prop",
        "location_master",
        "sound",
        "ensemble_roster",
        "voice_identity",
    }
)
ASSET_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
PROHIBITED_STYLE_SHORTCUT_RE = re.compile(
    r"\b(?:pixar|disney|dreamworks|illumination|ghibli|blender|cycles|"
    r"unreal engine|octane render)\b",
    re.IGNORECASE,
)

ROOT_KEYS = frozenset(
    {
        "contract",
        "path_resolution",
        "assets",
    }
)
COMMON_ASSET_KEYS = frozenset(
    {"type", "description_en", "generation_prompt_en", "visual"}
)
ACTOR_PROFILE_KEYS = frozenset(
    {"name_en", "personality_en", "screen_presence_en", "acting_range_en"}
)
VERIFIED_EXACT_COUNT_KEYS = frozenset({"subject_en", "count", "provenance"})
COUNT_PROVENANCE_KEYS = frozenset(
    {"source_task_path", "source_path", "exact_quote"}
)
COUNT_AUTHORITY_SOURCE_PATHS = frozenset(
    {"story.md", "screenplay-writer/screenplay.md"}
)
COSTUME_ASSET_KEYS = COMMON_ASSET_KEYS | {
    "character_id",
    "appearance_state_en",
}
LOCATION_MASTER_ASSET_KEYS = COMMON_ASSET_KEYS | {
    "included_prop_ids",
    "embedded_npc_asset_ids",
    "independent_performer_asset_ids",
    "fixed_set_elements_en",
}
SOUND_ASSET_KEYS = frozenset(
    {
        "type",
        "description_en",
        "sound_role",
        "owner_character_id",
        "audio",
    }
)
ASSET_KEYS_BY_TYPE = {
    "character": COMMON_ASSET_KEYS | {"actor_profile"},
    "costume": COSTUME_ASSET_KEYS,
    "prop": COMMON_ASSET_KEYS,
    "location_master": LOCATION_MASTER_ASSET_KEYS,
    "sound": SOUND_ASSET_KEYS,
    "ensemble_roster": frozenset(
        {
            "type",
            "description_en",
            "generation_prompt_en",
            "group_role_type_en",
            "members",
        }
    ),
    "voice_identity": frozenset({"type", "description_en", "voice"}),
}
VISUAL_KEYS = frozenset({"path", "uri"})
ROSTER_ASSET_KEYS = VISUAL_KEYS
ROSTER_MEMBER_KEYS = frozenset(
    {
        "member_type_id",
        "roster_asset",
        "allowed_member_types_en",
        "variation_profile",
    }
)
VARIATION_PROFILE_KEYS = frozenset({"locked_traits_en", "allowed_variation_en"})
VOICE_KEYS = frozenset({"description_en", "reference", "generation"})
AUDIO_REFERENCE_KEYS = frozenset({"path", "uri"})
SOUND_ROLES = frozenset(
    {"ambience", "foley", "sound_effect", "diegetic_music"}
)
STORY_BOUND_ACTOR_PROFILE_RE = re.compile(
    r"\b(?:screenplay|segment|current story|story objective|narrative function|"
    r"plot event|scene-specific)\b",
    re.IGNORECASE,
)
FORBIDDEN_TRANSPORT_FIELDS = frozenset(
    {
        "image",
        "cache",
        "bucket",
        "region",
        "endpoint",
        "image_prompt_en",
        "image_tos",
    }
)


def contains_prohibited_style_shortcut(value: Any) -> bool:
    if isinstance(value, str):
        return bool(PROHIBITED_STYLE_SHORTCUT_RE.search(value))
    if isinstance(value, dict):
        return any(
            contains_prohibited_style_shortcut(item) for item in value.values()
        )
    if isinstance(value, list):
        return any(contains_prohibited_style_shortcut(item) for item in value)
    return False


def _reject_duplicate_object_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise StoryVideoError(f"assets.json contains duplicate JSON key {key!r}.")
        result[key] = value
    return result


def _load_json(path: Path) -> dict[str, Any]:
    try:
        return load_json_object(
            path,
            label="required asset catalog",
            object_pairs_hook=_reject_duplicate_object_keys,
            error_type=StoryVideoError,
        )
    except StoryVideoError:
        raise


def _require_exact_keys(value: Any, expected: frozenset[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise StoryVideoError(f"{label} must be an object.")
    actual = set(value)
    missing = sorted(expected - actual)
    unknown = sorted(actual - expected)
    if missing or unknown:
        details: list[str] = []
        if missing:
            details.append("missing=" + ",".join(missing))
        if unknown:
            details.append("unknown=" + ",".join(unknown))
        raise StoryVideoError(f"{label} must use exact keys ({'; '.join(details)}).")
    return value


def _require_exact_optional_keys(
    value: Any,
    required: frozenset[str],
    optional: frozenset[str],
    label: str,
) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise StoryVideoError(f"{label} must be an object.")
    actual = set(value)
    missing = sorted(required - actual)
    unknown = sorted(actual - required - optional)
    if missing or unknown:
        details: list[str] = []
        if missing:
            details.append("missing=" + ",".join(missing))
        if unknown:
            details.append("unknown=" + ",".join(unknown))
        raise StoryVideoError(
            f"{label} must use current keys ({'; '.join(details)})."
        )
    return value


def _reject_transport_fields(
    value: Any,
    location: str = "workspace/assets/assets.json",
) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            if key in FORBIDDEN_TRANSPORT_FIELDS:
                raise StoryVideoError(
                    f"{location}.{key} is a forbidden provider-transport field in assets.json."
                )
            _reject_transport_fields(nested, f"{location}.{key}")
    elif isinstance(value, list):
        for index, nested in enumerate(value):
            _reject_transport_fields(nested, f"{location}[{index}]")


def _require_http_uri(value: Any, label: str) -> str:
    uri = require_utf8_text(value, label)
    parsed = urlsplit(uri)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        raise StoryVideoError(f"{label} must be an absolute HTTP(S) URI.")
    if parsed.query or parsed.fragment:
        raise StoryVideoError(
            f"{label} must be a persistent unsigned URL without query or fragment."
        )
    return uri


def _require_asset_file(
    repository_root: Path,
    asset_dir: Path,
    value: Any,
    label: str,
) -> tuple[str, Path]:
    raw = require_utf8_text(value, label)
    if "\x00" in raw:
        raise StoryVideoError(f"{label} contains a NUL byte.")
    portable = PurePosixPath(raw)
    if portable.is_absolute() or ".." in portable.parts:
        raise StoryVideoError(
            f"{label} must be repository-root-relative inside assets/."
        )
    expected_prefix = ASSET_MEDIA_RELATIVE_PATH.parts
    if portable.parts[: len(expected_prefix)] != expected_prefix:
        raise StoryVideoError(
            f"{label} must be repository-root-relative inside assets/."
        )

    declared_path = repository_root.joinpath(*portable.parts)
    try:
        resolved = declared_path.resolve(strict=True)
    except (FileNotFoundError, OSError) as exc:
        raise StoryVideoError(f"{label} does not identify an existing file: {raw}") from exc
    try:
        asset_resolved = asset_dir.resolve(strict=True)
    except (FileNotFoundError, OSError) as exc:
        raise StoryVideoError(f"Missing required asset directory: {asset_dir}") from exc
    if (
        asset_resolved != repository_root
        and repository_root not in asset_resolved.parents
    ):
        raise StoryVideoError(
            "repository_root/assets may not resolve outside the repository root."
        )
    if resolved != asset_resolved and asset_resolved not in resolved.parents:
        raise StoryVideoError(
            f"{label} escapes repository-root assets/ through a path "
            f"or symlink: {raw}"
        )
    try:
        mode = resolved.stat().st_mode
    except OSError as exc:
        raise StoryVideoError(f"{label} cannot be inspected: {raw}") from exc
    if not stat.S_ISREG(mode):
        raise StoryVideoError(f"{label} must identify a real regular file: {raw}")
    return portable.as_posix(), resolved


def _require_wav(path: Path, label: str) -> None:
    if path.suffix.casefold() != ".wav":
        raise StoryVideoError(f"{label} must identify a WAV file.")
    try:
        header = path.read_bytes()[:12]
    except OSError as exc:
        raise StoryVideoError(f"{label} cannot be read as WAV evidence.") from exc
    if len(header) != 12 or header[:4] not in {b"RIFF", b"RF64"} or header[8:] != b"WAVE":
        raise StoryVideoError(f"{label} must identify a valid RIFF/RF64 WAV file.")


def _validate_visual(
    raw: Any,
    *,
    asset_id: str,
    task_root: Path,
    asset_dir: Path,
) -> tuple[dict[str, str], Path]:
    value = _require_exact_keys(raw, VISUAL_KEYS, f"asset {asset_id} visual")
    path, resolved = _require_asset_file(
        task_root, asset_dir, value["path"], f"asset {asset_id} visual.path"
    )
    uri = _require_http_uri(value["uri"], f"asset {asset_id} visual.uri")
    return {"path": path, "uri": uri}, resolved


def _validate_count_provenance(
    raw: Any,
    *,
    label: str,
    repository_root: Path,
) -> dict[str, str]:
    value = _require_exact_keys(raw, COUNT_PROVENANCE_KEYS, label)
    source_task_path = require_utf8_text(
        value["source_task_path"], f"{label}.source_task_path"
    )
    portable_task_path = PurePosixPath(source_task_path)
    if (
        portable_task_path.is_absolute()
        or ".." in portable_task_path.parts
        or len(portable_task_path.parts) != 3
        or portable_task_path.parts[:2] != ("workspace", "tasks")
    ):
        raise StoryVideoError(
            f"{label}.source_task_path must be workspace/tasks/<task>."
        )
    source_path = require_utf8_text(value["source_path"], f"{label}.source_path")
    if source_path not in COUNT_AUTHORITY_SOURCE_PATHS:
        raise StoryVideoError(
            f"{label}.source_path must be story.md or screenplay-writer/screenplay.md."
        )
    exact_quote = require_utf8_text(value["exact_quote"], f"{label}.exact_quote")
    if len(exact_quote) > 300:
        raise StoryVideoError(
            f"{label}.exact_quote must be a narrow upstream quotation of at most 300 characters."
        )
    root = repository_root.expanduser().resolve()
    try:
        source_task_root = (root / portable_task_path).resolve(strict=True)
        source = (source_task_root / PurePosixPath(source_path)).resolve(strict=True)
    except (FileNotFoundError, OSError) as exc:
        raise StoryVideoError(
            f"{label} does not identify its persistent upstream authority."
        ) from exc
    if (
        (source != source_task_root and source_task_root not in source.parents)
        or (source_task_root != root and root not in source_task_root.parents)
        or not source.is_file()
    ):
        raise StoryVideoError(
            f"{label}.source_path must remain inside {source_task_path}."
        )
    try:
        source_text = source.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise StoryVideoError(
            f"{label}.source_path must be readable UTF-8 upstream authority."
        ) from exc
    if exact_quote not in source_text:
        raise StoryVideoError(
            f"{label}.exact_quote does not occur verbatim in "
            f"{source_task_path}/{source_path}."
        )
    return {
        "source_task_path": source_task_path,
        "source_path": source_path,
        "exact_quote": exact_quote,
    }


def _validate_verified_exact_counts(
    raw: Any,
    *,
    label: str,
    repository_root: Path,
) -> list[dict[str, Any]]:
    if not isinstance(raw, list) or not raw:
        raise StoryVideoError(f"{label} must be a non-empty array.")
    normalized: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, raw_item in enumerate(raw, start=1):
        item_label = f"{label}[{index}]"
        item = _require_exact_keys(raw_item, VERIFIED_EXACT_COUNT_KEYS, item_label)
        subject = require_utf8_text(item["subject_en"], f"{item_label}.subject_en")
        if subject.casefold() in seen:
            raise StoryVideoError(f"{label} repeats {subject!r}.")
        seen.add(subject.casefold())
        count = item["count"]
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise StoryVideoError(f"{item_label}.count must be a positive integer.")
        normalized.append(
            {
                "subject_en": subject,
                "count": count,
                "provenance": _validate_count_provenance(
                    item["provenance"],
                    label=f"{item_label}.provenance",
                    repository_root=repository_root,
                ),
            }
        )
    return normalized


def _validate_roster_members(
    raw: Any,
    *,
    asset_id: str,
    task_root: Path,
    asset_dir: Path,
) -> tuple[list[dict[str, Any]], list[tuple[dict[str, str], Path]]]:
    if not isinstance(raw, list) or not raw:
        raise StoryVideoError(f"ensemble_roster {asset_id} members must be a non-empty array.")
    normalized: list[dict[str, Any]] = []
    visual_evidence: list[tuple[dict[str, str], Path]] = []
    seen_member_types: set[str] = set()
    for index, raw_member in enumerate(raw, start=1):
        member = _require_exact_keys(
            raw_member,
            ROSTER_MEMBER_KEYS,
            f"ensemble_roster {asset_id} member {index}",
        )
        member_type_id = require_utf8_text(
            member["member_type_id"],
            f"ensemble_roster {asset_id} member {index} member_type_id",
        )
        if not ASSET_ID_RE.fullmatch(member_type_id):
            raise StoryVideoError(
                f"ensemble_roster {asset_id} member {index} has invalid member_type_id."
            )
        if member_type_id in seen_member_types:
            raise StoryVideoError(
                f"ensemble_roster {asset_id} repeats member_type_id {member_type_id}."
            )
        seen_member_types.add(member_type_id)
        roster_asset = _require_exact_keys(
            member["roster_asset"],
            ROSTER_ASSET_KEYS,
            f"ensemble_roster {asset_id} member {member_type_id} roster_asset",
        )
        visual, resolved = _validate_visual(
            {"path": roster_asset["path"], "uri": roster_asset["uri"]},
            asset_id=f"{asset_id}/{member_type_id}",
            task_root=task_root,
            asset_dir=asset_dir,
        )
        variation = _require_exact_keys(
            member["variation_profile"],
            VARIATION_PROFILE_KEYS,
            f"ensemble_roster {asset_id} member {member_type_id} variation_profile",
        )
        locked_traits = require_utf8_text(
            variation["locked_traits_en"],
            f"ensemble_roster {asset_id} member {member_type_id} locked_traits_en",
        )
        allowed_variation = require_utf8_text(
            variation["allowed_variation_en"],
            f"ensemble_roster {asset_id} member {member_type_id} allowed_variation_en",
        )
        allowed_member_types = member["allowed_member_types_en"]
        if (
            not isinstance(allowed_member_types, list)
            or not allowed_member_types
            or any(
                not isinstance(value, str) or not value.strip()
                for value in allowed_member_types
            )
            or len({value.strip().casefold() for value in allowed_member_types})
            != len(allowed_member_types)
        ):
            raise StoryVideoError(
                f"ensemble_roster {asset_id} member {member_type_id} "
                "allowed_member_types_en must be a non-empty unique text array."
            )
        normalized_allowed_member_types = [
            value.strip() for value in allowed_member_types
        ]
        normalized.append(
            {
                "member_type_id": member_type_id,
                "roster_asset": visual,
                "allowed_member_types_en": normalized_allowed_member_types,
                "variation_profile": {
                    "locked_traits_en": locked_traits,
                    "allowed_variation_en": allowed_variation,
                },
            }
        )
        visual_evidence.append((visual, resolved))
    return normalized, visual_evidence


def _validate_voice(
    raw: Any,
    *,
    asset_id: str,
    task_root: Path,
    asset_dir: Path,
) -> dict[str, Any]:
    voice = _require_exact_keys(raw, VOICE_KEYS, f"voice_identity {asset_id} voice")
    description = require_utf8_text(
        voice["description_en"], f"voice_identity {asset_id} voice.description_en"
    )
    reference = _require_exact_keys(
        voice["reference"], AUDIO_REFERENCE_KEYS, f"voice_identity {asset_id} voice.reference"
    )
    audio_path, audio_resolved = _require_asset_file(
        task_root,
        asset_dir,
        reference["path"],
        f"voice_identity {asset_id} voice.reference.path",
    )
    _require_wav(audio_resolved, f"voice_identity {asset_id} voice.reference.path")
    uri = _require_http_uri(
        reference["uri"], f"voice_identity {asset_id} voice.reference.uri"
    )
    generation = voice["generation"]
    if not isinstance(generation, dict):
        raise StoryVideoError(
            f"voice_identity {asset_id} voice.generation must be an object."
        )
    evidence = generation.get("evidence")
    if (
        generation.get("contract")
        != VOICE_GENERATION_AUTHORITY_CONTRACT
        or generation.get("entity_id") != asset_id
        or generation.get("voice_description_en") != description
        or not isinstance(evidence, dict)
        or evidence.get("uri") != uri
    ):
        raise StoryVideoError(
            f"voice_identity {asset_id} voice.generation is stale against its asset record."
        )
    return {
        "description_en": description,
        "reference": {"path": audio_path, "uri": uri},
        "generation": dict(generation),
    }


def _validate_audio_reference(
    raw: Any,
    *,
    asset_id: str,
    task_root: Path,
    asset_dir: Path,
) -> tuple[dict[str, str], Path]:
    reference = _require_exact_keys(
        raw, AUDIO_REFERENCE_KEYS, f"sound {asset_id} audio"
    )
    audio_path, audio_resolved = _require_asset_file(
        task_root,
        asset_dir,
        reference["path"],
        f"sound {asset_id} audio.path",
    )
    _require_wav(audio_resolved, f"sound {asset_id} audio.path")
    uri = _require_http_uri(reference["uri"], f"sound {asset_id} audio.uri")
    return {"path": audio_path, "uri": uri}, audio_resolved


def _validate_actor_profile(raw: Any, *, asset_id: str) -> dict[str, str]:
    """Validate a reusable casting-card profile with no story assignment."""

    value = _require_exact_keys(
        raw,
        ACTOR_PROFILE_KEYS,
        f"character {asset_id} actor_profile",
    )
    normalized: dict[str, str] = {}
    for field in sorted(ACTOR_PROFILE_KEYS):
        text = require_utf8_text(
            value[field], f"character {asset_id} actor_profile.{field}"
        )
        if STORY_BOUND_ACTOR_PROFILE_RE.search(text):
            raise StoryVideoError(
                f"character {asset_id} actor_profile.{field} must describe the reusable "
                "actor, not one screenplay assignment."
            )
        normalized[field] = text
    return normalized


def load_asset_catalog(
    task_root: Path, *, repository_root: Path | None = None
) -> dict[str, Any]:
    """Load the repository-owned ``workspace/assets/assets.json`` catalog.

    ``task_root`` remains an input only so callers keep validating one concrete
    production task. Media ownership is deliberately independent of that task.
    """

    task_root = task_root.expanduser().resolve()
    repository_root = (repository_root or REPOSITORY_ROOT).expanduser().resolve()
    asset_dir = repository_root / ASSET_MEDIA_RELATIVE_PATH
    catalog_path = repository_root / ASSET_CATALOG_RELATIVE_PATH
    if not catalog_path.is_file():
        raise StoryVideoError(f"Missing required asset catalog: {catalog_path}")
    if catalog_path.is_symlink():
        raise StoryVideoError(
            "workspace/assets/assets.json must be a real file, "
            "not a symlink."
        )

    payload = _load_json(catalog_path)
    _reject_transport_fields(payload)
    _require_exact_keys(
        payload, ROOT_KEYS, "workspace/assets/assets.json root"
    )

    fixed = {
        "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
        "path_resolution": "repository_root_relative",
    }
    invalid = [
        key
        for key, expected in fixed.items()
        if type(payload.get(key)) is not type(expected) or payload.get(key) != expected
    ]
    if invalid:
        raise StoryVideoError(
            "workspace/assets/assets.json has invalid fixed fields: "
            + ", ".join(invalid)
        )
    if contains_prohibited_style_shortcut(payload):
        raise StoryVideoError(
            "workspace/assets/assets.json contains a prohibited "
            "brand/IP visual-style shortcut."
        )

    raw_assets = payload["assets"]
    if not isinstance(raw_assets, dict) or not raw_assets:
        raise StoryVideoError(
            "workspace/assets/assets.json assets must be a non-empty "
            "object keyed by ID."
        )

    assets: dict[str, dict[str, Any]] = {}
    visual_paths: dict[Path, str] = {}
    visual_uris: dict[str, str] = {}
    audio_paths: dict[Path, str] = {}
    audio_uris: dict[str, str] = {}
    elevenlabs_voice_ids: dict[str, str] = {}
    for asset_id, raw in raw_assets.items():
        if not isinstance(asset_id, str) or not ASSET_ID_RE.fullmatch(asset_id):
            raise StoryVideoError(f"Invalid canonical asset ID: {asset_id!r}.")
        if not isinstance(raw, dict):
            raise StoryVideoError(f"asset {asset_id} must be an object.")
        asset_type = raw.get("type")
        if asset_type not in ASSET_TYPES:
            raise StoryVideoError(f"asset {asset_id} has invalid type {asset_type!r}.")
        expected_keys = ASSET_KEYS_BY_TYPE[asset_type]
        optional_keys = frozenset()
        if asset_type == "character":
            optional_keys = frozenset({"voice", "verified_exact_counts"})
        elif asset_type == "ensemble_roster":
            optional_keys = frozenset({"verified_exact_counts"})
        value = _require_exact_optional_keys(
            raw, expected_keys, optional_keys, f"asset {asset_id}"
        )
        description = require_utf8_text(
            value["description_en"], f"asset {asset_id} description_en"
        )
        normalized: dict[str, Any] = {
            "type": asset_type,
            "description_en": description,
        }
        if asset_type == "sound":
            sound_role = require_utf8_text(
                value["sound_role"], f"sound {asset_id} sound_role"
            )
            if sound_role not in SOUND_ROLES:
                raise StoryVideoError(
                    f"sound {asset_id} sound_role must be one of: "
                    + ", ".join(sorted(SOUND_ROLES))
                )
            owner_character_id = require_utf8_text(
                value["owner_character_id"], f"sound {asset_id} owner_character_id"
            )
            if owner_character_id != "none" and not ASSET_ID_RE.fullmatch(
                owner_character_id
            ):
                raise StoryVideoError(
                    f"sound {asset_id} owner_character_id must be a canonical asset ID or none."
                )
            if owner_character_id != "none":
                raise StoryVideoError(
                    f"sound {asset_id} must use owner_character_id none; named voice "
                    "authority belongs inside its character record."
                )
            audio, audio_resolved = _validate_audio_reference(
                value["audio"],
                asset_id=asset_id,
                task_root=repository_root,
                asset_dir=asset_dir,
            )
            if audio_resolved in audio_paths:
                raise StoryVideoError(
                    f"Audio media path is reused by assets {audio_paths[audio_resolved]} "
                    f"and {asset_id}."
                )
            if audio["uri"] in audio_uris:
                raise StoryVideoError(
                    f"Audio media URI is reused by assets {audio_uris[audio['uri']]} "
                    f"and {asset_id}."
                )
            audio_paths[audio_resolved] = asset_id
            audio_uris[audio["uri"]] = asset_id
            normalized.update(
                {
                    "sound_role": sound_role,
                    "owner_character_id": owner_character_id,
                    "audio": audio,
                }
            )
            assets[asset_id] = normalized
            continue
        if asset_type == "voice_identity":
            voice = _validate_voice(
                value["voice"],
                asset_id=asset_id,
                task_root=repository_root,
                asset_dir=asset_dir,
            )
            audio_path = (repository_root / voice["reference"]["path"]).resolve(
                strict=True
            )
            audio_uri = voice["reference"]["uri"]
            if audio_path in audio_paths:
                raise StoryVideoError(
                    f"Audio media path is reused by voice identities "
                    f"{audio_paths[audio_path]} and {asset_id}."
                )
            if audio_uri in audio_uris:
                raise StoryVideoError(
                    f"Audio media URI is reused by voice identities "
                    f"{audio_uris[audio_uri]} and {asset_id}."
                )
            generation = voice["generation"]
            provider = generation.get("elevenlabs")
            voice_id = provider.get("voice_id") if isinstance(provider, dict) else None
            if isinstance(voice_id, str):
                previous_owner = elevenlabs_voice_ids.get(voice_id)
                if previous_owner is not None:
                    raise StoryVideoError(
                        "ElevenLabs voice ID is reused by voice identities "
                        f"{previous_owner} and {asset_id}."
                    )
                elevenlabs_voice_ids[voice_id] = asset_id
            audio_paths[audio_path] = asset_id
            audio_uris[audio_uri] = asset_id
            normalized["voice"] = voice
            assets[asset_id] = normalized
            continue
        normalized["generation_prompt_en"] = require_utf8_text(
            value["generation_prompt_en"],
            f"asset {asset_id} generation_prompt_en",
        )
        if asset_type == "ensemble_roster":
            group_role_type = require_utf8_text(
                value["group_role_type_en"],
                f"ensemble_roster {asset_id} group_role_type_en",
            )
            members, roster_visuals = _validate_roster_members(
                value["members"],
                asset_id=asset_id,
                task_root=repository_root,
                asset_dir=asset_dir,
            )
            verified_counts = (
                _validate_verified_exact_counts(
                    value["verified_exact_counts"],
                    label=(
                        f"ensemble_roster {asset_id}.verified_exact_counts"
                    ),
                    repository_root=repository_root,
                )
                if "verified_exact_counts" in value
                else None
            )
            for member, (visual, visual_resolved) in zip(members, roster_visuals):
                label = f"{asset_id}/{member['member_type_id']}"
                if visual_resolved in visual_paths:
                    raise StoryVideoError(
                        f"Visual media path is reused by assets {visual_paths[visual_resolved]} "
                        f"and {label}."
                    )
                if visual["uri"] in visual_uris:
                    raise StoryVideoError(
                        f"Visual media URI is reused by assets {visual_uris[visual['uri']]} "
                        f"and {label}."
                    )
                visual_paths[visual_resolved] = label
                visual_uris[visual["uri"]] = label
            normalized["group_role_type_en"] = group_role_type
            normalized["members"] = members
            if verified_counts is not None:
                normalized["verified_exact_counts"] = verified_counts
            assets[asset_id] = normalized
            continue

        visual, visual_resolved = _validate_visual(
            value["visual"],
            asset_id=asset_id,
            task_root=repository_root,
            asset_dir=asset_dir,
        )
        if visual_resolved in visual_paths:
            raise StoryVideoError(
                f"Visual media path is reused by assets {visual_paths[visual_resolved]} "
                f"and {asset_id}."
            )
        if visual["uri"] in visual_uris:
            raise StoryVideoError(
                f"Visual media URI is reused by assets {visual_uris[visual['uri']]} and {asset_id}."
            )
        visual_paths[visual_resolved] = asset_id
        visual_uris[visual["uri"]] = asset_id
        normalized["visual"] = visual
        if asset_type == "costume":
            character_id = require_utf8_text(
                value["character_id"], f"costume {asset_id} character_id"
            )
            if not ASSET_ID_RE.fullmatch(character_id):
                raise StoryVideoError(
                    f"costume {asset_id} character_id must be a canonical asset ID."
                )
            appearance_state = require_utf8_text(
                value["appearance_state_en"],
                f"costume {asset_id} appearance_state_en",
            )
            normalized.update(
                {
                    "character_id": character_id,
                    "appearance_state_en": appearance_state,
                }
            )
        if asset_type == "location_master":
            included_prop_ids = value["included_prop_ids"]
            if (
                not isinstance(included_prop_ids, list)
                or any(not isinstance(item, str) for item in included_prop_ids)
                or len(included_prop_ids) != len(set(included_prop_ids))
            ):
                raise StoryVideoError(
                    f"location_master {asset_id} included_prop_ids must be a unique string array."
                )
            role_partitions: dict[str, list[str]] = {}
            for field in (
                "embedded_npc_asset_ids",
                "independent_performer_asset_ids",
            ):
                role_asset_ids = value[field]
                if (
                    not isinstance(role_asset_ids, list)
                    or any(not isinstance(item, str) for item in role_asset_ids)
                    or len(role_asset_ids) != len(set(role_asset_ids))
                ):
                    raise StoryVideoError(
                        f"location_master {asset_id} {field} must be a unique string array."
                    )
                role_partitions[field] = list(role_asset_ids)
            role_overlap = set(role_partitions["embedded_npc_asset_ids"]).intersection(
                role_partitions["independent_performer_asset_ids"]
            )
            if role_overlap:
                raise StoryVideoError(
                    f"location_master {asset_id} role partitions overlap: "
                    f"{sorted(role_overlap)}."
                )
            fixed_set_elements_en = value["fixed_set_elements_en"]
            if (
                not isinstance(fixed_set_elements_en, list)
                or any(
                    not isinstance(item, str) or not item.strip()
                    for item in fixed_set_elements_en
                )
                or len(fixed_set_elements_en)
                != len({item.strip() for item in fixed_set_elements_en})
            ):
                raise StoryVideoError(
                    f"location_master {asset_id} fixed_set_elements_en must be a "
                    "unique text array."
                )
            normalized.update(
                {
                    "included_prop_ids": list(included_prop_ids),
                    **role_partitions,
                    "fixed_set_elements_en": [
                        item.strip() for item in fixed_set_elements_en
                    ],
                }
            )
        if asset_type == "character":
            actor_profile = _validate_actor_profile(
                value["actor_profile"], asset_id=asset_id
            )
            verified_counts = (
                _validate_verified_exact_counts(
                    value["verified_exact_counts"],
                    label=f"character {asset_id}.verified_exact_counts",
                    repository_root=repository_root,
                )
                if "verified_exact_counts" in value
                else None
            )
            normalized["actor_profile"] = actor_profile
            if verified_counts is not None:
                normalized["verified_exact_counts"] = verified_counts
            if "voice" in value:
                voice = _validate_voice(
                    value["voice"],
                    asset_id=asset_id,
                    task_root=repository_root,
                    asset_dir=asset_dir,
                )
                audio_path = (
                    repository_root / voice["reference"]["path"]
                ).resolve(strict=True)
                audio_uri = voice["reference"]["uri"]
                if audio_path in audio_paths:
                    raise StoryVideoError(
                        f"Audio media path is reused by voice owners "
                        f"{audio_paths[audio_path]} and {asset_id}."
                    )
                if audio_uri in audio_uris:
                    raise StoryVideoError(
                        f"Audio media URI is reused by voice owners "
                        f"{audio_uris[audio_uri]} and {asset_id}."
                    )
                generation = voice["generation"]
                provider = generation.get("elevenlabs")
                voice_id = (
                    provider.get("voice_id") if isinstance(provider, dict) else None
                )
                if isinstance(voice_id, str):
                    previous_owner = elevenlabs_voice_ids.get(voice_id)
                    if previous_owner is not None:
                        raise StoryVideoError(
                            "ElevenLabs voice ID is reused by voice owners "
                            f"{previous_owner} and {asset_id}."
                        )
                    elevenlabs_voice_ids[voice_id] = asset_id
                audio_paths[audio_path] = asset_id
                audio_uris[audio_uri] = asset_id
                normalized["voice"] = voice
        assets[asset_id] = normalized

    for asset_id, asset in assets.items():
        asset_type = asset["type"]
        if asset_type == "costume":
            owner = assets.get(asset["character_id"])
            if not owner or owner.get("type") != "character":
                raise StoryVideoError(
                    f"costume {asset_id} character_id must reference a current character."
                )
        elif asset_type == "location_master":
            for prop_id in asset["included_prop_ids"]:
                prop = assets.get(prop_id)
                if not prop or prop.get("type") != "prop":
                    raise StoryVideoError(
                        f"location_master {asset_id} included_prop_ids contains non-prop {prop_id!r}."
                    )
            for field in (
                "embedded_npc_asset_ids",
                "independent_performer_asset_ids",
            ):
                for role_asset_id in asset[field]:
                    role_asset = assets.get(role_asset_id)
                    if not role_asset or role_asset.get("type") not in {
                        "character",
                        "ensemble_roster",
                    }:
                        raise StoryVideoError(
                            f"location_master {asset_id} {field} contains non-role "
                            f"asset {role_asset_id!r}."
                        )
        elif asset_type == "sound" and asset["owner_character_id"] != "none":
            owner = assets.get(asset["owner_character_id"])
            if not owner or owner.get("type") != "character":
                raise StoryVideoError(
                    f"sound {asset_id} owner_character_id must reference a current character."
                )

    return {
        "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
        "path_resolution": "repository_root_relative",
        "assets": assets,
    }


def elevenlabs_voice_map(catalog: dict[str, Any]) -> dict[str, str]:
    """Resolve character-to-voice bindings from the canonical asset catalog."""

    assets = catalog.get("assets")
    if not isinstance(assets, dict):
        raise StoryVideoError("Asset catalog lacks an assets object.")
    mapping: dict[str, str] = {}
    for asset_id, asset in sorted(assets.items()):
        if not isinstance(asset, dict) or asset.get("type") not in {
            "character",
            "voice_identity",
        }:
            continue
        voice = asset.get("voice")
        if not isinstance(voice, dict):
            continue
        generation = voice.get("generation")
        provider = (
            generation.get("elevenlabs")
            if isinstance(generation, dict)
            else None
        )
        voice_id = provider.get("voice_id") if isinstance(provider, dict) else None
        if voice_id is None:
            continue
        if not isinstance(asset_id, str) or not ASSET_ID_RE.fullmatch(asset_id):
            raise StoryVideoError(f"Invalid canonical asset ID: {asset_id!r}.")
        mapping[asset_id] = require_utf8_text(
            voice_id,
            f"character {asset_id} voice.generation.elevenlabs.voice_id",
        )
    if len(set(mapping.values())) != len(mapping):
        raise StoryVideoError(
            "Every character in assets.json must use a distinct ElevenLabs voice ID."
        )
    return mapping
