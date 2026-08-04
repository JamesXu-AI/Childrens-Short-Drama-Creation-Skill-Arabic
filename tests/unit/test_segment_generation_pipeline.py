from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
VIRTUAL_PRODUCTION_SCRIPTS = (
    REPOSITORY_ROOT / "skills" / "virtual-production" / "scripts"
)
DUBBING_SCRIPTS = REPOSITORY_ROOT / "skills" / "dubbing" / "scripts"
sys.path.insert(0, str(DUBBING_SCRIPTS))
sys.path.insert(0, str(VIRTUAL_PRODUCTION_SCRIPTS))

from generation import seedance  # noqa: E402
from generation.attempts import (  # noqa: E402
    generate_one,
)
from generation.reset import _probe_media  # noqa: E402
from generation.runner import (  # noqa: E402
    _published_picture_ready,
    _published_segment_ready,
)
from preflight_segment import (  # noqa: E402
    _require_current_asset_department_gate,
)

from arabic_short_drama.contracts.segment import (  # noqa: E402
    SegmentRuntimeError,
)
from arabic_short_drama.core.contract_ids import (  # noqa: E402
    SEEDANCE_PROMPT_INTERNAL_AUDIT_CONTRACT,
)
from arabic_short_drama.provider_runtime import SeedMediaError  # noqa: E402


class SegmentGenerationPipelineTests(unittest.TestCase):
    def test_white_model_probe_accepts_picture_only_narration_source(self) -> None:
        with patch(
            "generation.reset.probe_json",
            return_value={
                "format": {"duration": "12.0"},
                "streams": [{"codec_type": "video", "codec_name": "h264"}],
            },
        ):
            result = _probe_media(Path("picture-only-seedance-source.mp4"))

        self.assertTrue(result["has_video_stream"])
        self.assertFalse(result["has_audio_stream"])

    def test_provider_boundary_rejects_non_english_prompt_instructions(self) -> None:
        for prompt in (
            "严格编辑 @Video1 and preserve every subject.",
            "أنشئ فيديو cinematic with no extra characters.",
        ):
            with self.subTest(prompt=prompt):
                with self.assertRaisesRegex(
                    SeedMediaError,
                    "must be English outside exact Arabic dialogue braces",
                ):
                    seedance.create_video_task(
                        {"content": [{"type": "text", "text": prompt}]}
                    )

    def test_provider_boundary_rejects_non_arabic_text_hidden_in_braces(
        self,
    ) -> None:
        with self.assertRaisesRegex(
            SeedMediaError,
            "braces may contain exact Arabic dialogue only",
        ):
            seedance.create_video_task(
                {
                    "content": [
                        {
                            "type": "text",
                            "text": "Generate a close-up with {中文字幕}.",
                        }
                    ]
                }
            )

    def test_provider_boundary_allows_exact_arabic_dialogue_inside_braces(
        self,
    ) -> None:
        payload = {
            "content": [
                {
                    "type": "text",
                    "text": (
                        "Generate a close-up and preserve the exact line "
                        "{هذه جملة عربية واضحة.} as dialogue authority."
                    ),
                }
            ]
        }
        with (
            patch("generation.seedance.core.require_environment"),
            patch("generation.seedance.model_id", return_value="seedance-test"),
            patch("generation.seedance.api_key", return_value="key"),
            patch(
                "generation.seedance.core.request_json",
                return_value={"id": "task-001"},
            ),
        ):
            result = seedance.create_video_task(payload)

        self.assertEqual(result["id"], "task-001")

    def test_preflight_blocks_invalid_visual_assets(self) -> None:
        failed = Mock(
            returncode=1,
            stdout=json.dumps(
                {
                    "status": "FAIL",
                    "error": "uthman identity image is stale",
                }
            ),
            stderr="",
        )
        with patch(
            "preflight_segment.subprocess.run",
            return_value=failed,
        ):
            with self.assertRaisesRegex(
                SegmentRuntimeError,
                "Production-design asset gate failed",
            ):
                _require_current_asset_department_gate(Path("/task"))

    def test_preflight_accepts_current_visual_assets(self) -> None:
        passed = Mock(
            returncode=0,
            stdout=json.dumps(
                {
                    "status": "PASS",
                    "visual_asset_count": 6,
                }
            ),
            stderr="",
        )
        with patch(
            "preflight_segment.subprocess.run",
            return_value=passed,
        ):
            result = _require_current_asset_department_gate(Path("/task"))

        self.assertEqual(result["status"], "PASS")

    def test_picture_ready_predecessor_does_not_wait_for_dubbing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            task_dir = Path(temporary_directory)
            directory = (
                task_dir
                / ".pending"
                / "virtual-production"
                / "generation-segments"
                / "segment-001"
            )
            directory.mkdir(parents=True)
            (directory / "seedance-source.mp4").write_bytes(b"source")
            (directory / "last-frame.png").write_bytes(b"tail")
            (directory / "production-record.json").write_text(
                json.dumps(
                    {
                        "status": "PICTURE_GENERATED",
                        "segment_id": "segment-001",
                    }
                ),
                encoding="utf-8",
            )

            self.assertTrue(
                _published_picture_ready(task_dir, "segment-001")
            )
            self.assertTrue(
                _published_segment_ready(task_dir, "segment-001")
            )

    def test_generate_one_reuses_published_picture_without_audio(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            task_dir = Path(temporary_directory)
            directory = (
                task_dir
                / ".pending"
                / "virtual-production"
                / "generation-segments"
                / "segment-002"
            )
            directory.mkdir(parents=True)
            source = directory / "seedance-source.mp4"
            source.write_bytes(b"immutable picture")
            (directory / "last-frame.png").write_bytes(b"tail")
            (directory / "production-record.json").write_text(
                json.dumps(
                    {
                        "status": "PICTURE_GENERATED",
                        "segment_id": "segment-002",
                        "provider_task_id": "provider-task",
                        "provider_attempt_id": "segment-002__attempt-0001",
                        "attempt_number": 1,
                        "segment_prompt_sha256": "prompt-sha",
                        "seedance_execution_plan_sha256": "execution-sha",
                        "operation": "multimodal_reference",
                        "quality_reset": None,
                        "prompt_audit": {
                            "contract": SEEDANCE_PROMPT_INTERNAL_AUDIT_CONTRACT,
                            "status": "PASS",
                            "prompt_sha256": "prompt-sha",
                        },
                        "seedance_source_path": "seedance-source.mp4",
                        "seedance_source_bytes": source.stat().st_size,
                        "seedance_source_sha256": hashlib.sha256(
                            source.read_bytes()
                        ).hexdigest(),
                    }
                ),
                encoding="utf-8",
            )
            segment = {
                "generation_task_id": "segment-002",
                "script_sha256": "prompt-sha",
                "execution_plan_sha256": "execution-sha",
                "operation": "multimodal_reference",
                "execution_plan": {"quality_reset": None},
            }

            with patch("generation.attempts.preflight_segment") as preflight:
                result = generate_one(
                    segment,
                    task_dir=task_dir,
                    resolution="1080p",
                    ratio="16:9",
                    poll_interval=10,
                    wait_timeout=3600,
                    request_timeout=300,
                )

            self.assertEqual(result["status"], "succeeded")
            self.assertEqual(result["segment_id"], "segment-002")
            self.assertFalse((directory / "video.mp4").exists())
            preflight.assert_not_called()


if __name__ == "__main__":
    unittest.main()
