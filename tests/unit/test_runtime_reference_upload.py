from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
VIRTUAL_PRODUCTION_SCRIPTS = (
    REPOSITORY_ROOT / "skills" / "virtual-production" / "scripts"
)
sys.path.insert(0, str(VIRTUAL_PRODUCTION_SCRIPTS))

from generation.requests import _runtime_reference_media_content  # noqa: E402
from generation.reset import ensure_white_model_predecessor  # noqa: E402


class RuntimeReferenceUploadTests(unittest.TestCase):
    def test_white_model_reset_reuploads_even_when_provider_url_is_http(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            task_dir = Path(temporary_directory)
            source_dir = (
                task_dir
                / ".pending"
                / "virtual-production"
                / "generation-segments"
                / "segment-004"
            )
            source_dir.mkdir(parents=True)
            source = source_dir / "seedance-source.mp4"
            source.write_bytes(b"accepted picture-only predecessor")
            (source_dir / "production-record.json").write_text(
                json.dumps(
                    {
                        "video_source_url": (
                            "https://provider-output.example/expired-private.mp4"
                        )
                    }
                ),
                encoding="utf-8",
            )
            contract_path = task_dir / "white-model-contract.json"
            contract_path.write_text("{}", encoding="utf-8")
            segment = {
                "generation_task_id": "segment-005",
                "execution_plan": {
                    "quality_reset": {
                        "required": True,
                        "strategy": "white_model_video_edit",
                        "source_segment_id": "segment-004",
                        "contract_sha256": "contract-sha",
                    }
                },
                "seedance_parameters": {
                    "model": "seedance-test",
                    "resolution": "1080p",
                    "ratio": "16:9",
                    "execution_expires_after": 172800,
                    "priority": 0,
                },
            }
            probe = {
                "duration_seconds": 13.0,
                "has_video_stream": True,
                "has_audio_stream": False,
                "streams": [{"codec_type": "video"}],
            }

            def download(_url: str, path: Path, **_kwargs: object) -> None:
                path.write_bytes(b"provider reset")

            def strip(*, white_model_video: Path, output_video: Path) -> None:
                self.assertTrue(white_model_video.is_file())
                output_video.write_bytes(b"silent reset")

            with (
                patch(
                    "generation.reset._white_model_reset_contract",
                    return_value=(
                        contract_path,
                        {
                            "prompt_en": "Strictly edit @Video1 as a pure-white 3D model.",
                            "duration": -1,
                            "generate_audio": False,
                            "watermark": False,
                            "return_last_frame": False,
                        },
                    ),
                ),
                patch(
                    "generation.reset.sha256_file",
                    side_effect=lambda path: (
                        "contract-sha" if Path(path) == contract_path else "source-sha"
                    ),
                ),
                patch("generation.reset._probe_media", return_value=probe),
                patch(
                    "generation.reset.provider_runtime.tos_upload_path",
                    return_value={
                        "public_url": "https://project-storage.example/reset-source.mp4"
                    },
                ) as upload,
                patch(
                    "generation.reset.seedance.create_video_task",
                    return_value={"id": "reset-task", "status": "submitted"},
                ) as create,
                patch(
                    "generation.reset.provider_task_id",
                    return_value="reset-task",
                ),
                patch(
                    "generation.reset.wait_for_task",
                    return_value={
                        "status": "succeeded",
                        "content": {
                            "video_url": "https://provider-output.example/reset.mp4"
                        },
                    },
                ),
                patch(
                    "generation.reset.provider_runtime.download_url",
                    side_effect=download,
                ),
                patch(
                    "generation.reset._strip_white_model_audio",
                    side_effect=strip,
                ),
            ):
                output = ensure_white_model_predecessor(
                    segment,
                    task_dir=task_dir,
                    source_dir=source_dir,
                    source_segment_id="segment-004",
                    source_provider_attempt_id="segment-004__attempt-0002",
                    poll_interval=0.01,
                    wait_timeout=1.0,
                    request_timeout=1,
                )

            upload.assert_called_once_with(
                source,
                kind="inputs/white-model-quality-reset-source",
            )
            request = create.call_args.args[0]
            self.assertEqual(
                request["content"][1]["video_url"]["url"],
                "https://project-storage.example/reset-source.mp4",
            )
            self.assertTrue(output.is_file())

    def test_provider_last_frame_is_reuploaded_before_successor_request(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            task_dir = Path(temporary_directory)
            source_dir = (
                task_dir
                / ".pending"
                / "virtual-production"
                / "generation-segments"
                / "segment-002"
            )
            source_dir.mkdir(parents=True)
            source = source_dir / "last-frame.png"
            source.write_bytes(b"accepted-last-frame")
            (source_dir / "production-record.json").write_text(
                json.dumps(
                    {
                        "status": "PICTURE_GENERATED",
                        "provider_attempt_id": "segment-002__attempt-0001",
                        "last_frame_source_url": (
                            "https://provider-output.tos.example/expired.png"
                        ),
                    }
                ),
                encoding="utf-8",
            )
            segment = {
                "generation_task_id": "segment-003",
                "runtime_media": [
                    {
                        "provider_token": "@Image5",
                        "source_kind": "provider_last_frame",
                        "source_segment_id": "segment-002",
                        "source_provider_attempt_id": "segment-002__attempt-0001",
                    }
                ],
            }

            with patch(
                "generation.requests.provider_runtime.tos_upload_path",
                return_value={
                    "public_url": "https://project-storage.example/last-frame.png"
                },
            ) as upload:
                content = _runtime_reference_media_content(
                    segment,
                    task_dir=task_dir,
                )

            upload.assert_called_once_with(
                source,
                kind="inputs/provider-last-frame",
            )
            self.assertEqual(
                content[0]["image_url"]["url"],
                "https://project-storage.example/last-frame.png",
            )

    def test_complete_predecessor_uses_seedance_source_before_dubbing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            task_dir = Path(temporary_directory)
            source_dir = (
                task_dir
                / ".pending"
                / "virtual-production"
                / "generation-segments"
                / "segment-002"
            )
            source_dir.mkdir(parents=True)
            seedance_source = source_dir / "seedance-source.mp4"
            seedance_source.write_bytes(b"immutable Seedance source")
            (source_dir / "production-record.json").write_text(
                json.dumps(
                    {
                        "status": "PICTURE_GENERATED",
                        "provider_attempt_id": "segment-002__attempt-0001",
                    }
                ),
                encoding="utf-8",
            )
            segment = {
                "generation_task_id": "segment-003",
                "runtime_media": [
                    {
                        "provider_token": "@Video1",
                        "source_kind": "complete_predecessor_video",
                        "source_segment_id": "segment-002",
                        "source_provider_attempt_id": "segment-002__attempt-0001",
                    }
                ],
            }

            with patch(
                "generation.requests.provider_runtime.tos_upload_path",
                return_value={
                    "public_url": "https://project-storage.example/source.mp4"
                },
            ) as upload:
                content = _runtime_reference_media_content(
                    segment,
                    task_dir=task_dir,
                )

            upload.assert_called_once_with(
                seedance_source,
                kind="inputs/complete-predecessor-video",
            )
            self.assertEqual(
                content[0]["video_url"]["url"],
                "https://project-storage.example/source.mp4",
            )


if __name__ == "__main__":
    unittest.main()
