#!/usr/bin/env python3
"""Inspect story input and validate screenplay-owned deterministic contracts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from story_contract import (
    load_story_file,
    story_screenplay_input,
    validate_screenplay_story_requirements,
)

from arabic_short_drama.contracts.role_scope import (
    MAP_RELATIVE_PATH,
    load_character_performance_map,
    role_asset_scope_gate,
)
from arabic_short_drama.contracts.screenplay import (
    load_screenplay_file,
    screenplay_speech_rate_gate,
)
from arabic_short_drama.core.contract_ids import ROLE_ASSET_SCOPE_GATE_CONTRACT
from arabic_short_drama.core.validation import StoryVideoError

ROOT_AUTHORITY_FILES = frozenset({"story.md"})
IGNORED_ROOT_METADATA_FILES = frozenset({".DS_Store", "Thumbs.db", "desktop.ini"})


def task_root(task_dir: str | Path) -> Path:
    root = Path(task_dir).expanduser().resolve()
    if not root.is_dir():
        raise StoryVideoError(f"Task directory does not exist: {root}")
    return root


def validate_root_files(task_dir: str | Path) -> None:
    root = task_root(task_dir)
    unexpected = sorted(
        path.name
        for path in root.iterdir()
        if path.is_file()
        and path.name not in ROOT_AUTHORITY_FILES
        and path.name not in IGNORED_ROOT_METADATA_FILES
        and not path.name.startswith("._")
    )
    if unexpected:
        raise StoryVideoError(
            "Only story.md may be a task-root creative authority; found: "
            + ", ".join(unexpected)
        )


def _require_single_release_file(output_dir: Path) -> None:
    actual = sorted(path.name for path in output_dir.iterdir() if path.is_file())
    if actual != ["screenplay.md"]:
        raise StoryVideoError(
            "screenplay-writer release directory must contain only screenplay.md; "
            f"found={actual}"
        )


def _authorities(task_dir: Path) -> tuple[Path, dict[str, Any]]:
    root = task_root(task_dir)
    validate_root_files(root)
    story = load_story_file(root / "story.md")
    screenplay_path = root / "screenplay-writer/screenplay.md"
    screenplay = load_screenplay_file(screenplay_path)
    validate_screenplay_story_requirements(story, screenplay)
    return screenplay_path, screenplay


def build_or_check(task_dir: Path, *, check_only: bool) -> dict[str, Any]:
    root = task_root(task_dir)
    screenplay_path, screenplay = _authorities(root)
    _require_single_release_file(screenplay_path.parent)
    performance = load_character_performance_map(root)
    dialogue_count = sum(
        1
        for segment in screenplay["segments"]
        for shot in segment["shots"]
        if shot["dialogue"] is not None
    )
    runtime_seconds = sum(
        segment["story_plan"]["estimated_duration_seconds"]
        for segment in screenplay["segments"]
    )
    return {
        "status": "PASS",
        "mode": "check" if check_only else "build",
        "screenplay": str(screenplay_path),
        "release_files": ["screenplay.md"],
        "segment_count": len(screenplay["segments"]),
        "planned_runtime_seconds": runtime_seconds,
        "narration_mode": screenplay["production_information"]["Narration Mode"],
        "dialogue_cue_count": dialogue_count,
        "speech_rate_gate": screenplay_speech_rate_gate(screenplay),
        "performance_entity_count": len(performance["performance_entities"]),
    }


def validate_performance_map(task_dir: Path) -> dict[str, Any]:
    """Validate the screenplay's generated performance and image-role scope."""

    value = load_character_performance_map(task_dir)
    scope = role_asset_scope_gate(task_dir)
    return {
        "status": "PASS",
        "path": str(task_dir.expanduser().resolve() / MAP_RELATIVE_PATH),
        "entity_count": len(value["performance_entities"]),
        "segment_count": len(value["scene_segment_calls"]),
        "role_asset_scope_gate": scope["status"],
        "image_asset_generation": scope["image_asset_generation"],
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in (
        "input",
        "build",
        "check",
        "validate-performance",
        "role-asset-scope",
    ):
        child = commands.add_parser(command)
        child.add_argument("--task-dir", required=True, type=Path)
    return parser


def main() -> int:
    args = _parser().parse_args()
    try:
        if args.command == "input":
            result = story_screenplay_input(args.task_dir)
        elif args.command in {"build", "check"}:
            result = build_or_check(
                args.task_dir,
                check_only=args.command == "check",
            )
        elif args.command == "validate-performance":
            result = validate_performance_map(args.task_dir)
        else:
            result = role_asset_scope_gate(args.task_dir)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        failure: dict[str, Any] = {"status": "FAIL", "error": str(exc)}
        if args.command == "role-asset-scope":
            failure.update(
                {
                    "contract": ROLE_ASSET_SCOPE_GATE_CONTRACT,
                    "image_asset_generation": "BLOCKED",
                }
            )
        print(json.dumps(failure, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
