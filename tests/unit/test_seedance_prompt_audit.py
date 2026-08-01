from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from arabic_short_drama.contracts.segment.common import SegmentRuntimeError
from arabic_short_drama.contracts.segment.prompt import (
    _prompt_dialogue_blocks,
)
from arabic_short_drama.contracts.segment.prompt_audit import (
    PROMPT_AUDIT_CHECKS,
    build_prompt_audit_record,
    require_audited_model_prompt,
    require_prompt_audit,
    write_prompt_audit_record,
)
from arabic_short_drama.core.contract_ids import (
    SEEDANCE_PROMPT_INTERNAL_AUDIT_CONTRACT,
)


def _parsed(prompt_hash: str = "prompt-current") -> dict[str, object]:
    return {
        "segment_id": "segment-001",
        "script_sha256": prompt_hash,
        "prompt": f"model prompt for {prompt_hash}",
        "seedance_audio_mode": "original_audio_dialogue_replacement",
        "metadata": {
            "source_storyboard_sha256": "storyboard-current",
            "dialogue_cues": [
                {
                    "line_id": "L-001",
                    "exact_text": "هذه جملة عربية واضحة.",
                }
            ],
        },
    }


def _review(*, failed_check: str | None = None) -> dict[str, object]:
    checks = {name: "PASS" for name in PROMPT_AUDIT_CHECKS}
    if failed_check is not None:
        checks[failed_check] = "FAIL"
    return {
        "judgment_authority": "codex_semantic_prompt_audit",
        "review_summary": "Independent semantic review completed.",
        "checks": checks,
    }


class SeedancePromptAuditTests(unittest.TestCase):
    def test_nested_or_unbalanced_dialogue_braces_are_rejected(self) -> None:
        with self.assertRaisesRegex(
            SegmentRuntimeError,
            "balanced, non-nested",
        ):
            _prompt_dialogue_blocks("{{هذه جملة عربية واضحة.}")

    def test_missing_audit_blocks_human_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(
                SegmentRuntimeError,
                "audit is missing",
            ):
                require_prompt_audit(Path(temporary), _parsed())

    def test_fresh_audit_record_unlocks_internal_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            task_dir = Path(temporary)
            parsed = _parsed()
            with mock.patch(
                "arabic_short_drama.contracts.segment.prompt_audit."
                "parse_segment_script",
                return_value=parsed,
            ):
                written = write_prompt_audit_record(
                    task_dir,
                    "segment-001",
                    review=_review(),
                )
                accepted = require_prompt_audit(task_dir, parsed)
        self.assertEqual(
            written["contract"],
            SEEDANCE_PROMPT_INTERNAL_AUDIT_CONTRACT,
        )
        self.assertEqual(accepted["status"], "PASS")
        self.assertEqual(accepted["language"], "Arabic")
        self.assertEqual(accepted["language_code"], "ar")
        self.assertEqual(
            accepted["checks"]["arabic_dialogue_only_no_latin"],
            "PASS",
        )
        self.assertEqual(accepted["model_prompt_language"], "English")
        self.assertEqual(accepted["model_prompt_language_code"], "en")
        self.assertEqual(
            accepted["checks"][
                "full_model_prompt_english_except_exact_arabic_dialogue"
            ],
            "PASS",
        )
        self.assertTrue(accepted["provider_submission_ready"])

    def test_prompt_change_invalidates_previous_audit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            task_dir = Path(temporary)
            with mock.patch(
                "arabic_short_drama.contracts.segment.prompt_audit."
                "parse_segment_script",
                return_value=_parsed("prompt-current"),
            ):
                write_prompt_audit_record(
                    task_dir,
                    "segment-001",
                    review=_review(),
                )
            changed = _parsed("prompt-changed")
            with mock.patch(
                "arabic_short_drama.contracts.segment.prompt_audit."
                "parse_segment_script",
                return_value=changed,
            ):
                with self.assertRaisesRegex(
                    SegmentRuntimeError,
                    "missing, stale, or failed",
                ):
                    require_prompt_audit(task_dir, changed)

    def test_authoring_rules_change_invalidates_previous_audit(self) -> None:
        rulesets = {"authoring": "author-current", "audit": "audit-current"}

        def ruleset_hash(path: Path) -> str:
            key = (
                "authoring"
                if "authoring-contract" in path.name
                else "audit"
            )
            return rulesets[key]

        with tempfile.TemporaryDirectory() as temporary:
            task_dir = Path(temporary)
            parsed = _parsed()
            with (
                mock.patch(
                    "arabic_short_drama.contracts.segment.prompt_audit."
                    "parse_segment_script",
                    return_value=parsed,
                ),
                mock.patch(
                    "arabic_short_drama.contracts.segment.prompt_audit."
                    "sha256_file",
                    side_effect=ruleset_hash,
                ),
            ):
                write_prompt_audit_record(
                    task_dir,
                    "segment-001",
                    review=_review(),
                )
                rulesets["authoring"] = "author-changed"
                with self.assertRaisesRegex(
                    SegmentRuntimeError,
                    "missing, stale, or failed",
                ):
                    require_prompt_audit(task_dir, parsed)

    def test_provider_prompt_must_equal_audited_model_text(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            task_dir = Path(temporary)
            parsed = _parsed()
            with mock.patch(
                "arabic_short_drama.contracts.segment.prompt_audit."
                "parse_segment_script",
                return_value=parsed,
            ):
                record = write_prompt_audit_record(
                    task_dir,
                    "segment-001",
                    review=_review(),
                )
            require_audited_model_prompt(
                record,
                str(parsed["prompt"]),
                segment_id="segment-001",
            )
            with self.assertRaisesRegex(
                SegmentRuntimeError,
                "changed after the internal audit",
            ):
                require_audited_model_prompt(
                    record,
                    "mutated provider prompt",
                    segment_id="segment-001",
                )

    def test_english_dialogue_cannot_receive_an_audit_record(self) -> None:
        parsed = _parsed()
        parsed["metadata"]["dialogue_cues"][0]["exact_text"] = (
            "This line is still English."
        )
        with tempfile.TemporaryDirectory() as temporary:
            with mock.patch(
                "arabic_short_drama.contracts.segment.prompt_audit."
                "parse_segment_script",
                return_value=parsed,
            ):
                with self.assertRaisesRegex(
                    SegmentRuntimeError,
                    "exact Arabic-only dialogue",
                ):
                    write_prompt_audit_record(
                        Path(temporary),
                        "segment-001",
                        review=_review(),
                    )

    def test_audit_builder_requires_explicit_complete_model_review(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with mock.patch(
                "arabic_short_drama.contracts.segment.prompt_audit."
                "parse_segment_script",
                return_value=_parsed(),
            ):
                with self.assertRaisesRegex(
                    SegmentRuntimeError,
                    "explicitly judge every required semantic check",
                ):
                    build_prompt_audit_record(
                        Path(temporary),
                        "segment-001",
                        review={
                            "judgment_authority": "codex_semantic_prompt_audit",
                            "review_summary": "Incomplete review.",
                            "checks": {"three_section_structure": "PASS"},
                        },
                    )

    def test_failed_model_judgment_cannot_unlock_internal_gate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            task_dir = Path(temporary)
            parsed = _parsed()
            with mock.patch(
                "arabic_short_drama.contracts.segment.prompt_audit."
                "parse_segment_script",
                return_value=parsed,
            ):
                record = write_prompt_audit_record(
                    task_dir,
                    "segment-001",
                    review=_review(failed_check="storyboard_authority_no_silent_invention"),
                )
                self.assertEqual(record["status"], "FAIL")
                with self.assertRaisesRegex(
                    SegmentRuntimeError,
                    "missing, stale, or failed",
                ):
                    require_prompt_audit(task_dir, parsed)


if __name__ == "__main__":
    unittest.main()
