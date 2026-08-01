#!/usr/bin/env python3
"""Read the complete fixed ``story.md`` intake before screenplay authorship."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from narrated_fable_drama.contracts.story import story_screenplay_input
from narrated_fable_drama.core.validation import StoryVideoError


def extract_story_input(
    task_dir: str | Path,
) -> dict[str, str]:
    return story_screenplay_input(task_dir)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                extract_story_input(args.task_dir),
                ensure_ascii=False,
                indent=2,
            )
        )
    except StoryVideoError as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, ensure_ascii=False))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
