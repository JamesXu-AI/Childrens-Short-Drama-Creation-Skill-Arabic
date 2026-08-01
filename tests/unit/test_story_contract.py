from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SCREENPLAY_SCRIPTS = REPOSITORY_ROOT / "skills" / "screenplay-writer" / "scripts"
sys.path.insert(0, str(SCREENPLAY_SCRIPTS))

from story_contract import (  # noqa: E402
    load_story_file,
    parse_story_markdown,
    render_story_markdown,
    story_screenplay_input,
    validate_screenplay_story_requirements,
)

from arabic_short_drama.core.validation import StoryVideoError  # noqa: E402

VALID_STORY = """# The Kind Bees

## Production Requirements

| Field | Value |
| --- | --- |
| Target Country | Saudi Arabia |
| Resolution | 1080p |
| Visual Style | warm 2D watercolor storybook animation |
| Narration Mode | narration |

## Story

Two bees cross the mountains to help their sick friend.
"""


def test_parse_story_markdown_reads_complete_fixed_contract() -> None:
    parsed = parse_story_markdown(VALID_STORY)

    assert parsed == {
        "title": "The Kind Bees",
        "production_requirements": {
            "Target Country": "Saudi Arabia",
            "Resolution": "1080p",
            "Visual Style": "warm 2D watercolor storybook animation",
            "Narration Mode": "narration",
        },
        "story": "Two bees cross the mountains to help their sick friend.",
    }


def test_render_story_markdown_round_trips_escaped_style() -> None:
    markdown = render_story_markdown(
        title="The Kind Bees",
        resolution="4K",
        visual_style=r"watercolor | warm palette",
        story="The bees return with healing honey.",
    )

    parsed = parse_story_markdown(markdown)
    assert parsed["production_requirements"] == {
        "Target Country": "Saudi Arabia",
        "Resolution": "4k",
        "Visual Style": "watercolor | warm palette",
        "Narration Mode": "narration",
    }


@pytest.mark.parametrize(
    ("invalid", "message"),
    [
        (
            VALID_STORY.replace("| Resolution | 1080p |\n", ""),
            "exact ordered Field rows",
        ),
        (
            VALID_STORY.replace("Saudi Arabia", "Egypt"),
            "Target Country must be Saudi Arabia",
        ),
        (
            VALID_STORY.replace("1080p", "4K"),
            "canonical lowercase value 4k",
        ),
        (
            VALID_STORY.replace("narration", "talking_cast"),
            "Narration Mode must be one of",
        ),
        (
            VALID_STORY.replace("## Story\n\nTwo bees", "Two bees"),
            "must declare ## Story",
        ),
    ],
)
def test_parse_story_markdown_rejects_invalid_contract(
    invalid: str, message: str
) -> None:
    with pytest.raises(StoryVideoError, match=message):
        parse_story_markdown(invalid)


def test_story_screenplay_input_comes_only_from_story_file(tmp_path: Path) -> None:
    story_path = tmp_path / "story.md"
    story_path.write_text(VALID_STORY, encoding="utf-8")

    assert load_story_file(story_path)["title"] == "The Kind Bees"
    assert story_screenplay_input(tmp_path) == {
        "story": "Two bees cross the mountains to help their sick friend.",
        "story_title": "The Kind Bees",
        "target_country": "Saudi Arabia",
        "aspect_ratio": "16:9",
        "visual_style": "warm 2D watercolor storybook animation",
        "resolution": "1080p",
        "narration_mode": "narration",
    }


def test_render_story_markdown_allows_explicit_non_narration_mode() -> None:
    markdown = render_story_markdown(
        title="The Kind Bees",
        resolution="1080p",
        visual_style="warm watercolor animation",
        story="The bees speak before flying home.",
        narration_mode="non_narration",
    )

    assert parse_story_markdown(markdown)["production_requirements"][
        "Narration Mode"
    ] == "non_narration"


def test_screenplay_requirements_must_match_story() -> None:
    story = parse_story_markdown(VALID_STORY)
    screenplay = {
        "production_information": {
            "Target Country": "Saudi Arabia",
            "Resolution": "720p",
            "Visual Style": "warm 2D watercolor storybook animation",
            "Narration Mode": "narration",
        }
    }

    with pytest.raises(StoryVideoError, match="Resolution must match story.md"):
        validate_screenplay_story_requirements(story, screenplay)
