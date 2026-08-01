from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(
    0,
    str(REPOSITORY_ROOT / "skills/previsualize-cinematography/scripts"),
)

from validate_storyboard import (  # noqa: E402
    StoryboardValidationError,
    _validate_shot_size_authority,
)

from arabic_short_drama.contracts.screenplay.boundaries import (  # noqa: E402
    _validate_shot_scale_grammar,
)
from arabic_short_drama.contracts.segment.common import (  # noqa: E402
    QUALITY_FALLBACK_DIRECTIVE,
    SEEDANCE_DIALOGUE_REPLACEMENT_DIRECTIVE,
    SEEDANCE_NARRATION_REPLACEMENT_DIRECTIVE,
    SegmentRuntimeError,
)
from arabic_short_drama.contracts.segment.prompt import (  # noqa: E402
    _validate_prompt,
)
from arabic_short_drama.core.validation import StoryVideoError  # noqa: E402


def _shot(
    shot_id: str,
    scale: str,
    blocking: str = "holds the established mark",
) -> dict:
    return {
        "shot_id": shot_id,
        "scale_view": scale,
        "blocking_movement_en": blocking,
    }


def _segments(*shots: dict) -> list[dict]:
    return [
        {
            "story_plan": {"scene_id": "scene-001"},
            "shots": list(shots),
        }
    ]


def _prompt_row() -> dict:
    economy = "Fox is the only visible active character; Owl remains off-crop."
    axis = (
        "The eyeline axis runs between Fox and Owl; Fox holds screen-left and "
        "looks right, Owl holds screen-right and looks left, and the camera "
        "remains on the north side of the axis."
    )
    size_policy = (
        "Extreme close-ups, close-ups, and medium close-ups dominate; wider "
        "framing is limited to the shortest labeled position-change exception."
    )
    return {
        "segment_id": "segment-001",
        "operation": "multimodal_reference",
        "visual_style": "Test Style",
        "bindings": [],
        "dialogue_cues": [],
        "prompt_contract": {
            "authoring_ruleset": (
                "skills/virtual-production/references/"
                "seedance-2-prompt-authoring-contract.md"
            ),
            "missing_or_conflicting_information_policy": (
                "return_to_owning_upstream_department_without_silent_modification"
            ),
            "engineered_prompt_sections": [
                "Global Setup and Reference Map:",
                "Shot N: <Storyboard-authorized English shot size>.",
                "Quality and Constraints:",
            ],
            "single_dominant_camera_move_per_shot": True,
            "reference_noun_after_every_token": True,
            "model_prompt_language": "English",
            "english_text_policy": (
                "required_except_exact_arabic_dialogue_inside_braces"
            ),
            "shot_element_labels": [
                "Dominant Camera Behavior:",
                "Subject and Action:",
                "Setting and Environment:",
                "Lighting and Tone:",
            ],
            "shot_authority_labels": [
                "Storyboard Transition and Camera Authority:",
                "Character Presence:",
                "Persistent Anchors:",
                "Landing and Edit:",
            ],
            "visible_character_economy_source_en": economy,
            "eyeline_axis_and_screen_direction_source_en": axis,
            "shot_size_policy_en": size_policy,
            "visual_style_instruction_en": "test cinematic style",
            "seedance_audio_directive": SEEDANCE_DIALOGUE_REPLACEMENT_DIRECTIVE,
            "quality_and_fallback_directive": QUALITY_FALLBACK_DIRECTIVE,
        },
        "presence_requirements_by_shot": {
            "Shot 1": "Fox remains clearly visible in this shot without duplication",
            "Shot 2": "Fox remains clearly visible in this shot without duplication",
        },
        "ordered_shots": [
            [
                "Shot 1",
                "A-001",
                "wide",
                "locked camera",
                "Fox crosses between authored marks.",
                "Forest path with Owl outside the crop.",
                "Moonlit tree",
                "Soft moonlight with a calm dramatic tone.",
                "none; forest ambience",
                "Fox lands at the stone mark.",
            ],
            [
                "Shot 2",
                "A-002",
                "close_up",
                "locked camera",
                "Hold on Fox's eyes and settled breath.",
                "Preserve the same forest path.",
                "Moonlit tree",
                "Preserve the soft moonlight.",
                "none; soft wind",
                "Fox holds the final eyeline.",
            ],
        ],
    }


def _prompt(
    *,
    include_wide_exception: bool,
    camera_behavior: str = "locked camera",
) -> str:
    row = _prompt_row()
    contract = row["prompt_contract"]
    economy = contract["visible_character_economy_source_en"]
    axis = contract["eyeline_axis_and_screen_direction_source_en"]
    size_policy = contract["shot_size_policy_en"]
    exception = (
        "Position-change exception: Fox crosses from the tree mark to the stone "
        "mark, lands opposite Owl, then coverage returns to Fox's eyes.\n"
        if include_wide_exception
        else "Fox remains visible in the forest.\n"
    )
    return (
        "Global Setup and Reference Map:\n"
        "Operation: multimodal reference generation. Create a 16:9 video in "
        "test cinematic style.\n"
        "Visible Character Economy: "
        f"{economy}\n"
        "Eyeline Axis and Screen Direction: "
        f"{axis}\n"
        "Close-up-led Coverage: "
        f"{size_policy}\n"
        f"{SEEDANCE_DIALOGUE_REPLACEMENT_DIRECTIVE}\n"
        "Shot 1: wide shot.\n"
        f"Dominant Camera Behavior: {camera_behavior}\n"
        "Storyboard Transition and Camera Authority: locked camera.\n"
        "Character Presence: Fox remains clearly visible in this shot without "
        "duplication\n"
        "Subject and Action: Fox crosses between the authored marks.\n"
        "Setting and Environment: forest path with Owl outside the crop.\n"
        "Persistent Anchors: moonlit tree.\n"
        "Lighting and Tone: soft moonlight with a calm dramatic tone.\n"
        "Landing and Edit: Fox lands at the stone mark.\n"
        f"{exception}"
        "Shot 2: close-up.\n"
        "Dominant Camera Behavior: locked camera\n"
        "Storyboard Transition and Camera Authority: locked camera.\n"
        "Character Presence: Fox remains clearly visible in this shot without "
        "duplication\n"
        "Subject and Action: hold on Fox's eyes and settled breath.\n"
        "Setting and Environment: preserve the same forest path.\n"
        "Persistent Anchors: moonlit tree.\n"
        "Lighting and Tone: preserve the soft moonlight.\n"
        "Landing and Edit: Fox holds the final eyeline.\n"
        "Quality and Constraints:\n"
        f"{contract['quality_and_fallback_directive']}"
    )


def _storyboard_shot_row(
    number: int,
    screenplay_shot: str,
    size: str,
    space: str,
) -> str:
    return (
        f"| Shot {number} | {screenplay_shot} | {size} | locked camera | "
        f"readable action | {space} | tree | soft light | none; ambience | "
        "settled landing |"
    )


def _storyboard_text(*rows: str) -> str:
    separator = "| " + " | ".join(["---"] * 10) + " |"
    return "\n".join(
        [
            "## Generation Segment 1 — Test",
            "### Ordered Shots",
            (
                "| Shot | Screenplay Shot | Shot Size | Transition and Camera | "
                "Subject Action and Expression | Space, Blocking and Gaze | "
                "Persistent Anchors | Lighting and Color | Dialogue and Dubbing "
                "Audio | Landing and Edit |"
            ),
            separator,
            *rows,
        ]
    )


def _write_screenplay_shot_stub(task_dir: Path, scales: list[str]) -> None:
    screenplay_dir = task_dir / "screenplay-writer"
    screenplay_dir.mkdir()
    rows = [
        f"| A-{index:03d} | BEAT-{index:03d} | {scale} |"
        for index, scale in enumerate(scales, start=1)
    ]
    (screenplay_dir / "screenplay.md").write_text(
        "\n".join(rows),
        encoding="utf-8",
    )


class CloseupVisualDoctrineTests(unittest.TestCase):
    def test_screenplay_wide_requires_position_change_exception(self) -> None:
        with self.assertRaisesRegex(
            StoryVideoError, "position-change exception"
        ):
            _validate_shot_scale_grammar(
                _segments(
                    _shot("A-001", "wide"),
                    _shot("A-002", "close_up"),
                    _shot("A-003", "reaction"),
                )
            )

    def test_screenplay_rejects_consecutive_wide_shots(self) -> None:
        with self.assertRaisesRegex(StoryVideoError, "consecutive"):
            _validate_shot_scale_grammar(
                _segments(
                    _shot(
                        "A-001",
                        "wide",
                        "position-change exception: Fox crosses to the door mark.",
                    ),
                    _shot(
                        "A-002",
                        "establishing",
                        "position-change exception: Owl exits through the door.",
                    ),
                    _shot("A-003", "close_up"),
                    _shot("A-004", "reaction"),
                    _shot("A-005", "insert"),
                )
            )

    def test_screenplay_requires_tight_attention_majority(self) -> None:
        with self.assertRaisesRegex(StoryVideoError, "must outnumber"):
            _validate_shot_scale_grammar(
                _segments(
                    _shot("A-001", "medium"),
                    _shot("A-002", "close_up"),
                )
            )

    def test_screenplay_accepts_tight_majority_and_one_brief_wide(self) -> None:
        _validate_shot_scale_grammar(
            _segments(
                _shot(
                    "A-001",
                    "wide",
                    "position-change exception: Fox crosses and lands by Owl.",
                ),
                _shot("A-002", "close_up"),
                _shot("A-003", "reaction"),
            )
        )

    def test_segment_prompt_requires_wide_exception_inside_wide_shot(self) -> None:
        with self.assertRaisesRegex(SegmentRuntimeError, "wider framing"):
            _validate_prompt(
                _prompt(include_wide_exception=False),
                _prompt_row(),
                Path("segment-001.md"),
            )

    def test_segment_prompt_accepts_explicit_visual_doctrine(self) -> None:
        validated = _validate_prompt(
            _prompt(include_wide_exception=True),
            _prompt_row(),
            Path("segment-001.md"),
        )
        self.assertIn("Shot 2: close-up.", validated)

    def test_segment_prompt_rejects_weakened_character_presence_lock(self) -> None:
        prompt = _prompt(include_wide_exception=True).replace(
            (
                "Character Presence: Fox remains clearly visible in this shot "
                "without duplication\nSubject and Action: hold on Fox's eyes"
            ),
            (
                "Character Presence: Fox may appear when convenient\n"
                "Subject and Action: hold on Fox's eyes"
            ),
        )

        with self.assertRaisesRegex(
            SegmentRuntimeError,
            "exact compiled Character Presence lock",
        ):
            _validate_prompt(prompt, _prompt_row(), Path("segment-001.md"))

    def test_segment_prompt_uses_narration_audio_directive(self) -> None:
        row = _prompt_row()
        row["narration_mode"] = "narration"
        row["prompt_contract"]["seedance_audio_directive"] = (
            SEEDANCE_NARRATION_REPLACEMENT_DIRECTIVE
        )
        prompt = _prompt(include_wide_exception=True).replace(
            SEEDANCE_DIALOGUE_REPLACEMENT_DIRECTIVE,
            SEEDANCE_NARRATION_REPLACEMENT_DIRECTIVE,
        )

        validated = _validate_prompt(prompt, row, Path("segment-001.md"))

        self.assertIn("Seedance audio: disabled", validated)
        self.assertIn("every visible character keeps a closed mouth", validated)

    def test_segment_prompt_rejects_dialogue_directive_in_narration_mode(self) -> None:
        row = _prompt_row()
        row["narration_mode"] = "narration"

        with self.assertRaisesRegex(SegmentRuntimeError, "Narration Mode"):
            _validate_prompt(
                _prompt(include_wide_exception=True),
                row,
                Path("segment-001.md"),
            )

    def test_segment_prompt_rejects_arabic_instruction_outside_dialogue_braces(
        self,
    ) -> None:
        prompt = _prompt(include_wide_exception=True).replace(
            "Create a 16:9 video",
            "أنشئ فيديو",
        )
        with self.assertRaisesRegex(
            SegmentRuntimeError,
            "must be English outside exact Arabic dialogue braces",
        ):
            _validate_prompt(
                prompt,
                _prompt_row(),
                Path("segment-001.md"),
            )

    def test_segment_prompt_rejects_two_camera_families_in_one_shot(self) -> None:
        with self.assertRaisesRegex(
            SegmentRuntimeError,
            "exactly one dominant camera family",
        ):
            _validate_prompt(
                _prompt(
                    include_wide_exception=True,
                    camera_behavior="pan while the camera dollies inward",
                ),
                _prompt_row(),
                Path("segment-001.md"),
            )

    def test_segment_prompt_accepts_english_dolly_push(self) -> None:
        validated = _validate_prompt(
            _prompt(
                include_wide_exception=True,
                camera_behavior="slow dolly push in",
            ),
            _prompt_row(),
            Path("segment-001.md"),
        )
        self.assertIn(
            "Dominant Camera Behavior: slow dolly push in",
            validated,
        )

    def test_segment_prompt_rejects_token_without_readable_noun(self) -> None:
        row = _prompt_row()
        row["bindings"] = [
            {
                "provider_token": "@Image1",
                "readable_subject": "Fox",
            }
        ]
        prompt = _prompt(include_wide_exception=True).replace(
            "Create a 16:9 video in test cinematic style.",
            "@Image1 (Fox) is the approved identity reference.\n"
            "Create a 16:9 video in test cinematic style.",
        ).replace(
            "Subject and Action: hold on Fox's eyes",
            "Subject and Action: @Image1 hold on Fox's eyes",
        )
        with self.assertRaisesRegex(
            SegmentRuntimeError,
            "followed immediately by the same English readable noun",
        ):
            _validate_prompt(prompt, row, Path("segment-001.md"))

    def test_segment_prompt_rejects_silent_storyboard_rewrite(self) -> None:
        prompt = _prompt(include_wide_exception=True).replace(
            "Lighting and Tone: preserve the soft moonlight.\n",
            "",
        )
        with self.assertRaisesRegex(
            SegmentRuntimeError,
            "must state each engineered element exactly once",
        ):
            _validate_prompt(
                prompt,
                _prompt_row(),
                Path("segment-001.md"),
            )

    def test_storyboard_wide_requires_literal_position_change_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            task_dir = Path(temporary)
            _write_screenplay_shot_stub(
                task_dir, ["wide", "close_up", "reaction"]
            )
            storyboard = _storyboard_text(
                _storyboard_shot_row(
                    1, "A-001", "wide", "Fox crosses to Owl."
                ),
                _storyboard_shot_row(
                    2, "A-002", "close_up", "Fox holds screen-left."
                ),
                _storyboard_shot_row(
                    3, "A-003", "medium_close_up", "Owl holds screen-right."
                ),
            )
            with self.assertRaisesRegex(
                StoryboardValidationError, "position-change exception"
            ):
                _validate_shot_size_authority(task_dir, storyboard)

    def test_storyboard_wide_returns_directly_to_tight_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            task_dir = Path(temporary)
            _write_screenplay_shot_stub(
                task_dir, ["wide", "medium", "close_up", "reaction", "insert"]
            )
            storyboard = _storyboard_text(
                _storyboard_shot_row(
                    1,
                    "A-001",
                    "wide",
                    (
                        "position-change exception: Fox crosses from tree to "
                        "stone and lands opposite Owl."
                    ),
                ),
                _storyboard_shot_row(
                    2, "A-002", "medium", "Fox and Owl hold their marks."
                ),
                _storyboard_shot_row(
                    3, "A-003", "close_up", "Fox holds screen-left."
                ),
                _storyboard_shot_row(
                    4, "A-004", "medium_close_up", "Owl holds screen-right."
                ),
                _storyboard_shot_row(
                    5, "A-005", "extreme_close_up", "Fox's eyes hold right."
                ),
            )
            with self.assertRaisesRegex(
                StoryboardValidationError, "return directly"
            ):
                _validate_shot_size_authority(task_dir, storyboard)


if __name__ == "__main__":
    unittest.main()
