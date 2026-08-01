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

from build_segment_audio import (  # noqa: E402
    _parse_reviewed_cue_floats,
    _parse_reviewed_cue_phrase_breaks,
    _parse_reviewed_cue_seeds,
    _parse_reviewed_cue_speeds,
    _parse_reviewed_cue_texts,
)
from generation import seedance  # noqa: E402
from generation.attempts import (  # noqa: E402
    generate_one,
)
from generation.runner import (  # noqa: E402
    _published_picture_ready,
    _published_segment_ready,
)
from preflight_segment import (  # noqa: E402
    _require_current_asset_department_gate,
)
from publish_dubbing_candidate import (  # noqa: E402
    DubbingCandidatePublishError,
    publish_candidate,
)

from arabic_short_drama.contracts.segment import (  # noqa: E402
    SegmentRuntimeError,
)
from arabic_short_drama.core.contract_ids import (  # noqa: E402
    ARABIC_PRONUNCIATION_CONTRACT,
    DUBBING_CANDIDATE_VOICE_GATES_CONTRACT,
    SEEDANCE_ORIGINAL_AUDIO_DIALOGUE_REPLACEMENT_CONTRACT,
    SEEDANCE_PROMPT_INTERNAL_AUDIT_CONTRACT,
    VIDEO_REVIEW_VOICE_IDENTITY_GATE_CONTRACT,
)
from arabic_short_drama.provider_runtime import SeedMediaError  # noqa: E402


def _dubbing_record() -> dict[str, object]:
    return {
        "contract": SEEDANCE_ORIGINAL_AUDIO_DIALOGUE_REPLACEMENT_CONTRACT,
        "narration_mode": "non_narration",
        "language_code": "ar",
        "language_code_sent": False,
        "tts_model_id": "eleven_multilingual_v2",
        "accent_profile_id": "saudi_arabic_neutral_urban_riyadh_v1",
        "pronunciation_authority_policy": "model_authored_per_cue",
        "pronunciation_contract": (
            ARABIC_PRONUNCIATION_CONTRACT
        ),
        "alignment_method": (
            "seedance_detected_or_storyboard_window_natural_phrase_atempo"
        ),
        "sound_effects_audio_source": "seedance_native",
        "native_audio_full_duration": True,
        "elevenlabs_usage_scope": "arabic_dialogue_only",
        "elevenlabs_non_dialogue_request_count": 0,
        "dialogue_gap_fill_source": "digital_silence",
        "seedance_generate_audio": True,
        "seedance_audio_forbidden": False,
        "seedance_audio_in_delivery": True,
        "seedance_background_audio_retained": True,
        "seedance_speech_forbidden": True,
        "seedance_speech_in_delivery": False,
        "seedance_clean_background_speech_gate": {"status": "PASS"},
        "seedance_audio_edit": {"status": "APPLIED"},
        "picture_frames_retimed": False,
    }


class SegmentGenerationPipelineTests(unittest.TestCase):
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

    def test_reviewed_cue_speed_parser_accepts_bounded_override(self) -> None:
        self.assertEqual(
            _parse_reviewed_cue_speeds(["L-013=0.7"]),
            {"L-013": 0.7},
        )
        with self.assertRaises(ValueError):
            _parse_reviewed_cue_speeds(["L-013=0.69"])
        with self.assertRaises(ValueError):
            _parse_reviewed_cue_speeds(["L-013=0.7", "L-013=0.8"])

    def test_reviewed_cue_seed_parser_accepts_replay_seed(self) -> None:
        self.assertEqual(
            _parse_reviewed_cue_seeds(["L-013=4294967295"]),
            {"L-013": 4294967295},
        )
        with self.assertRaises(ValueError):
            _parse_reviewed_cue_seeds(["L-013=-1"])
        with self.assertRaises(ValueError):
            _parse_reviewed_cue_seeds(["L-013=1", "L-013=2"])

    def test_reviewed_performance_float_parser_enforces_bounds(self) -> None:
        self.assertEqual(
            _parse_reviewed_cue_floats(
                ["L-013=0.18"],
                option="--reviewed-cue-style",
                minimum=0.0,
                maximum=0.30,
            ),
            {"L-013": 0.18},
        )
        with self.assertRaises(ValueError):
            _parse_reviewed_cue_floats(
                ["L-013=0.31"],
                option="--reviewed-cue-style",
                minimum=0.0,
                maximum=0.30,
            )

    def test_reviewed_language_authority_parsers_preserve_model_decisions(self) -> None:
        self.assertEqual(
            _parse_reviewed_cue_texts(["L-013=أَنْتَ هنا."]),
            {"L-013": "أَنْتَ هنا."},
        )
        self.assertEqual(
            _parse_reviewed_cue_phrase_breaks(["L-013=2,5"]),
            {"L-013": [2, 5]},
        )
        with self.assertRaises(ValueError):
            _parse_reviewed_cue_texts(["L-013="])
        with self.assertRaises(ValueError):
            _parse_reviewed_cue_phrase_breaks(["L-013=2,end"])

    def test_reviewed_candidate_is_published_only_after_selection(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            candidate_video = root / "candidate-1.mp4"
            candidate_video.write_bytes(b"reviewed speech candidate")
            candidate_record = root / "candidate-1.json"
            dubbing = _dubbing_record()
            dubbing.update(
                {
                    "speech_audio_source": "elevenlabs_dubbed",
                    "source_media_probe": {"duration_seconds": 8.0},
                    "final_media_probe": {"duration_seconds": 8.0},
                }
            )
            candidate_record.write_text(
                json.dumps(dubbing),
                encoding="utf-8",
            )
            candidate_video_sha256 = hashlib.sha256(
                candidate_video.read_bytes()
            ).hexdigest()
            candidate_record_sha256 = hashlib.sha256(
                candidate_record.read_bytes()
            ).hexdigest()
            candidate_gate_manifest = root / "candidate-voice-gates.json"
            candidate_gate_manifest.write_text(
                json.dumps(
                    {
                        "contract": DUBBING_CANDIDATE_VOICE_GATES_CONTRACT,
                        "segment_id": "segment-001",
                        "candidate_count": 3,
                        "eligible_candidate_indices": [1],
                        "candidates": [
                            {
                                "candidate_index": index,
                                "status": "PASS" if index == 1 else "FAIL",
                                "blocks_selection": index != 1,
                                "voice_identity_gate": {
                                    "contract": (
                                        VIDEO_REVIEW_VOICE_IDENTITY_GATE_CONTRACT
                                    ),
                                    "segment_id": "segment-001",
                                    "status": (
                                        "PASS" if index == 1 else "FAIL"
                                    ),
                                    "blocks_acceptance": index != 1,
                                    "video_sha256": (
                                        candidate_video_sha256
                                        if index == 1
                                        else "not-selected"
                                    ),
                                    "arabic_dialogue_authority": {
                                        "embedding_record_sha256": (
                                            candidate_record_sha256
                                            if index == 1
                                            else "not-selected"
                                        )
                                    },
                                },
                            }
                            for index in range(3)
                        ],
                    }
                ),
                encoding="utf-8",
            )
            production_record = root / "production-record.json"
            production_record.write_text(
                json.dumps(
                    {
                        "segment_id": "segment-001",
                        "status": "PICTURE_GENERATED",
                    }
                ),
                encoding="utf-8",
            )
            output = root / "published" / "video.mp4"
            record_out = root / "published" / "arabic-embedding-record.json"

            blocked_manifest = json.loads(
                candidate_gate_manifest.read_text(encoding="utf-8")
            )
            blocked_manifest["eligible_candidate_indices"] = []
            candidate_gate_manifest.write_text(
                json.dumps(blocked_manifest),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                DubbingCandidatePublishError,
                "not eligible",
            ):
                publish_candidate(
                    segment_id="segment-001",
                    candidate_index=1,
                    candidate_video=candidate_video,
                    candidate_record=candidate_record,
                    candidate_gate_manifest=candidate_gate_manifest,
                    output=output,
                    record_out=record_out,
                    production_record_path=production_record,
                )
            blocked_manifest["eligible_candidate_indices"] = [1]
            candidate_gate_manifest.write_text(
                json.dumps(blocked_manifest),
                encoding="utf-8",
            )

            result = publish_candidate(
                segment_id="segment-001",
                candidate_index=1,
                candidate_video=candidate_video,
                candidate_record=candidate_record,
                candidate_gate_manifest=candidate_gate_manifest,
                output=output,
                record_out=record_out,
                production_record_path=production_record,
            )

            self.assertEqual(result["status"], "PUBLISHED")
            self.assertEqual(output.read_bytes(), candidate_video.read_bytes())
            selected = json.loads(record_out.read_text(encoding="utf-8"))
            self.assertEqual(selected["candidate_selection"]["candidate_index"], 1)
            self.assertEqual(
                selected["candidate_selection"]["candidate_voice_gate_status"],
                "PASS",
            )
            production = json.loads(production_record.read_text(encoding="utf-8"))
            self.assertEqual(production["status"], "GENERATED")
            self.assertEqual(
                production["voice_identity_gate"]["status"],
                "PENDING",
            )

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
