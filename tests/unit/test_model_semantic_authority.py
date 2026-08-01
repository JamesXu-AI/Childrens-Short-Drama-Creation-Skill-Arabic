from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(
    0,
    str(REPOSITORY_ROOT / "skills/previsualize-cinematography/scripts"),
)

from validate_storyboard import _shot_size_counts  # noqa: E402

from arabic_short_drama.contracts.role_scope import (  # noqa: E402
    _enforce_role_visual_type_budget,
)
from arabic_short_drama.contracts.segment.common import (  # noqa: E402
    seedance_audio_directive_for_narration_mode,
)
from arabic_short_drama.contracts.segment.prompt import _validate_prompt  # noqa: E402
from arabic_short_drama.core.validation import StoryVideoError  # noqa: E402


def test_prompt_validator_leaves_semantic_structure_to_model_audit() -> None:
    directive = seedance_audio_directive_for_narration_mode("narration")
    prompt = f"A model-authored visual instruction.\n{directive}"
    row = {
        "segment_id": "segment-001",
        "narration_mode": "narration",
        "bindings": [],
        "dialogue_cues": [],
    }

    assert _validate_prompt(prompt, row, Path("segment-001.md")) == prompt


def test_storyboard_validator_reports_wide_shots_without_rejecting_aesthetics() -> None:
    headers = [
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
    ]
    separator = ["---"] * len(headers)
    rows = [
        ["Shot 1", "A-001", "wide", "x", "x", "x", "x", "x", "x", "x"],
        ["Shot 2", "A-002", "wide", "x", "x", "x", "x", "x", "x", "x"],
    ]
    table = "\n".join(
        "| " + " | ".join(row) + " |"
        for row in [headers, separator, *rows]
    )
    storyboard = (
        "## Generation Segment 1 — Model-authored coverage\n\n"
        "### Ordered Shots\n\n"
        f"{table}\n"
    )

    assert _shot_size_counts(storyboard) == {"wide": 2}


def test_role_budget_error_reports_facts_without_creative_workflow_advice() -> None:
    budget = {
        "total_role_visual_type_count": 9,
        "limit": 8,
        "individual_character_type_count": 8,
        "anonymous_ensemble_type_count": 1,
        "anonymous_ensemble_types": [
            {
                "entity_id": "crowd",
                "group_role_type_en": "crowd",
                "member_types_en": ["child"],
            }
        ],
    }

    with pytest.raises(StoryVideoError) as raised:
        _enforce_role_visual_type_budget(budget)

    message = str(raised.value)
    assert "9/8" in message
    assert "Ensemble candidates=[crowd::child (crowd)]" in message
    assert "judgment" not in message
    assert "proposal" not in message
    assert "pause" not in message
