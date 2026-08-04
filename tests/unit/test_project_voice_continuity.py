from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
FINISH_SCRIPTS = REPOSITORY_ROOT / "skills" / "finish-postproduction" / "scripts"
sys.path.insert(0, str(FINISH_SCRIPTS))

from post_timeline import (  # noqa: E402
    MediaProbe,
    SegmentRecord,
    TimelineError,
    _validate_project_voice_continuity,
)

from arabic_short_drama.core.contract_ids import (  # noqa: E402
    DUBBING_PROJECT_VOICE_CONTINUITY_GATE_CONTRACT,
)


def _record(segment_name: str) -> SegmentRecord:
    return SegmentRecord(
        segment_id=int(segment_name.removeprefix("segment-")),
        segment_name=segment_name,
        video_path=Path("video.mp4"),
        script_path=Path("segment.md"),
        probe=MediaProbe(
            duration_seconds=15.0,
            has_audio=True,
            width=1920,
            height=1080,
            frame_rate="25/1",
        ),
        fields={},
        dubbing={
            "dubbing_script_sha256": "script-sha",
            "project_voice_master_sha256": "master-sha",
        },
    )


def _write_gate(task_dir: Path, *, request_count: int = 1) -> None:
    path = (
        task_dir
        / ".pending"
        / "dubbing"
        / "project-voice-continuity-gate.json"
    )
    path.parent.mkdir(parents=True)
    segment_evidence = []
    for segment_id in ("segment-001", "segment-002"):
        embedding_path = (
            task_dir
            / ".pending"
            / "virtual-production"
            / "generation-segments"
            / segment_id
            / "arabic-embedding-record.json"
        )
        embedding_path.parent.mkdir(parents=True)
        embedding_path.write_text(segment_id, encoding="utf-8")
        segment_evidence.append(
            {
                "segment_id": segment_id,
                "embedding_record_sha256": hashlib.sha256(
                    segment_id.encode("utf-8")
                ).hexdigest(),
            }
        )
    path.write_text(
        json.dumps(
            {
                "contract": DUBBING_PROJECT_VOICE_CONTINUITY_GATE_CONTRACT,
                "status": "PASS",
                "blocks_acceptance": False,
                "dubbing_script_sha256": "script-sha",
                "project_voice_master_sha256": "master-sha",
                "speakers": [
                    {
                        "speaker_entity_id": "narrator",
                        "status": "PASS",
                        "unique_request_id_count": request_count,
                    }
                ],
                "segments": segment_evidence,
            }
        ),
        encoding="utf-8",
    )


def test_finishing_accepts_one_project_request_per_speaker(
    tmp_path: Path,
) -> None:
    _write_gate(tmp_path)
    _validate_project_voice_continuity(
        tmp_path,
        [_record("segment-001"), _record("segment-002")],
    )


def test_finishing_rejects_multiple_request_ids_for_one_speaker(
    tmp_path: Path,
) -> None:
    _write_gate(tmp_path, request_count=2)
    with pytest.raises(TimelineError, match="voice-continuity"):
        _validate_project_voice_continuity(
            tmp_path,
            [_record("segment-001"), _record("segment-002")],
        )
