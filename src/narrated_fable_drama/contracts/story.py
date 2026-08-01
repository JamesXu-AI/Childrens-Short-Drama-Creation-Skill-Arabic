"""Parse and validate the fixed Markdown contract for ``story.md``."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Mapping

from narrated_fable_drama.core.project_domain import (
    ASPECT_RATIO,
    DEFAULT_NARRATION_MODE,
    NARRATION_MODES,
    TARGET_COUNTRY,
)
from narrated_fable_drama.core.validation import (
    StoryVideoError,
    normalize_video_resolution,
    require_utf8_text,
)

PRODUCTION_REQUIREMENTS_HEADING = "## Production Requirements"
STORY_HEADING = "## Story"
PRODUCTION_REQUIREMENT_FIELDS = (
    "Target Country",
    "Resolution",
    "Visual Style",
    "Narration Mode",
)


def _next_nonempty(lines: list[str], index: int) -> int:
    while index < len(lines) and not lines[index].strip():
        index += 1
    return index


def _table_cells(line: str) -> list[str]:
    stripped = line.strip()
    if not stripped.startswith("|") or not stripped.endswith("|"):
        raise StoryVideoError("story.md requirements must use Markdown table rows")
    body = stripped[1:-1]
    cells: list[str] = []
    current: list[str] = []
    cursor = 0
    while cursor < len(body):
        character = body[cursor]
        if (
            character == "\\"
            and cursor + 1 < len(body)
            and body[cursor + 1] in {"\\", "|"}
        ):
            current.append(body[cursor + 1])
            cursor += 2
            continue
        if character == "|":
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(character)
        cursor += 1
    cells.append("".join(current).strip())
    return cells


def _escape_table_cell(value: str) -> str:
    return value.replace("\\", "\\\\").replace("|", "\\|")


def parse_story_markdown(value: str) -> dict[str, Any]:
    """Return the title, fixed requirements, and story body from Markdown."""

    text = require_utf8_text(value, "story.md")
    lines = text.splitlines()
    index = _next_nonempty(lines, 0)
    if index >= len(lines):
        raise StoryVideoError("story.md must begin with one level-one title")
    title_match = re.fullmatch(r"# ([^#].*)", lines[index].strip())
    if title_match is None:
        raise StoryVideoError("story.md must begin with '# <story title>'")
    title = require_utf8_text(title_match.group(1), "story.md title")

    index = _next_nonempty(lines, index + 1)
    if index >= len(lines) or lines[index].strip() != PRODUCTION_REQUIREMENTS_HEADING:
        raise StoryVideoError(
            f"story.md must declare {PRODUCTION_REQUIREMENTS_HEADING} after its title"
        )

    index = _next_nonempty(lines, index + 1)
    if index >= len(lines) or _table_cells(lines[index]) != ["Field", "Value"]:
        raise StoryVideoError(
            "story.md Production Requirements must use exact columns Field | Value"
        )
    index += 1
    if index >= len(lines):
        raise StoryVideoError("story.md Production Requirements lacks a separator row")
    separator = _table_cells(lines[index])
    if len(separator) != 2 or any(
        re.fullmatch(r":?-{3,}:?", cell) is None for cell in separator
    ):
        raise StoryVideoError(
            "story.md Production Requirements has an invalid separator row"
        )

    index += 1
    rows: list[tuple[str, str]] = []
    while index < len(lines) and lines[index].strip().startswith("|"):
        cells = _table_cells(lines[index])
        if len(cells) != 2 or any(not cell for cell in cells):
            raise StoryVideoError(
                "story.md Production Requirements contains an invalid row"
            )
        rows.append((cells[0], cells[1]))
        index += 1
    if tuple(field for field, _ in rows) != PRODUCTION_REQUIREMENT_FIELDS:
        raise StoryVideoError(
            "story.md Production Requirements must use the exact ordered Field rows"
        )
    requirements = dict(rows)

    country = require_utf8_text(requirements["Target Country"], "Target Country")
    if country != TARGET_COUNTRY:
        raise StoryVideoError(f"Target Country must be {TARGET_COUNTRY}.")
    resolution = normalize_video_resolution(requirements["Resolution"])
    if requirements["Resolution"] != resolution:
        raise StoryVideoError(
            f"Resolution must use canonical lowercase value {resolution}."
        )
    visual_style = require_utf8_text(requirements["Visual Style"], "Visual Style")
    narration_mode = require_utf8_text(
        requirements["Narration Mode"], "Narration Mode"
    )
    if narration_mode not in NARRATION_MODES:
        raise StoryVideoError(
            "Narration Mode must be one of " + ", ".join(sorted(NARRATION_MODES))
        )

    index = _next_nonempty(lines, index)
    if index >= len(lines) or lines[index].strip() != STORY_HEADING:
        raise StoryVideoError(
            f"story.md must declare {STORY_HEADING} after Production Requirements"
        )
    story = require_utf8_text("\n".join(lines[index + 1 :]), "story.md Story")
    return {
        "title": title,
        "production_requirements": {
            "Target Country": country,
            "Resolution": resolution,
            "Visual Style": visual_style,
            "Narration Mode": narration_mode,
        },
        "story": story,
    }


def load_story_file(path: str | Path) -> dict[str, Any]:
    """Read and validate one ``story.md`` file."""

    story_path = Path(path).expanduser().resolve()
    try:
        text = story_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise StoryVideoError(f"Missing Story: {story_path}") from exc
    except UnicodeDecodeError as exc:
        raise StoryVideoError(f"Story must be valid UTF-8: {story_path}") from exc
    return parse_story_markdown(text)


def render_story_markdown(
    *,
    title: str,
    resolution: str,
    visual_style: str,
    story: str,
    target_country: str = TARGET_COUNTRY,
    narration_mode: str = DEFAULT_NARRATION_MODE,
) -> str:
    """Render canonical ``story.md`` Markdown and validate the result."""

    normalized_resolution = normalize_video_resolution(resolution)
    values = {
        "Target Country": require_utf8_text(target_country, "Target Country"),
        "Resolution": normalized_resolution,
        "Visual Style": require_utf8_text(visual_style, "Visual Style"),
        "Narration Mode": require_utf8_text(narration_mode, "Narration Mode"),
    }
    markdown = "\n".join(
        [
            f"# {require_utf8_text(title, 'story.md title')}",
            "",
            PRODUCTION_REQUIREMENTS_HEADING,
            "",
            "| Field | Value |",
            "| --- | --- |",
            *(
                f"| {field} | {_escape_table_cell(values[field])} |"
                for field in PRODUCTION_REQUIREMENT_FIELDS
            ),
            "",
            STORY_HEADING,
            "",
            require_utf8_text(story, "story.md Story"),
            "",
        ]
    )
    parse_story_markdown(markdown)
    return markdown


def validate_screenplay_story_requirements(
    story: Mapping[str, Any], screenplay: Mapping[str, Any]
) -> None:
    """Require screenplay production settings to copy ``story.md`` exactly."""

    requirements = story.get("production_requirements")
    production = screenplay.get("production_information")
    if not isinstance(requirements, Mapping) or not isinstance(production, Mapping):
        raise StoryVideoError(
            "Story and screenplay production requirements are missing"
        )
    for field in PRODUCTION_REQUIREMENT_FIELDS:
        expected = requirements.get(field)
        actual = production.get(field)
        if actual != expected:
            raise StoryVideoError(
                f"screenplay.md {field} must match story.md: "
                f"expected {expected!r}, found {actual!r}"
            )


def story_screenplay_input(task_dir: str | Path) -> dict[str, str]:
    """Return the complete screenplay intake from the sole ``story.md`` authority."""

    parsed = load_story_file(Path(task_dir) / "story.md")
    requirements = parsed["production_requirements"]
    return {
        "story": parsed["story"],
        "story_title": parsed["title"],
        "target_country": requirements["Target Country"],
        "aspect_ratio": ASPECT_RATIO,
        "visual_style": requirements["Visual Style"],
        "resolution": requirements["Resolution"],
        "narration_mode": requirements["Narration Mode"],
    }
