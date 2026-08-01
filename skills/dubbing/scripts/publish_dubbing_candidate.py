#!/usr/bin/env python3
"""Atomically publish one reviewed dubbing candidate without changing picture."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
SOURCE_ROOT = REPOSITORY_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from arabic_short_drama.core.contract_ids import (  # noqa: E402
    DUBBING_CANDIDATE_VOICE_GATES_CONTRACT,
    VIDEO_REVIEW_VOICE_IDENTITY_GATE_CONTRACT,
)
from arabic_short_drama.core.hashing import sha256_file as _sha256  # noqa: E402
from arabic_short_drama.core.json_io import (  # noqa: E402
    load_json_object,
    write_json_atomic,
)


class DubbingCandidatePublishError(RuntimeError):
    """Raised when a reviewed candidate cannot be safely promoted."""


def _duration(probe: object, *, label: str) -> float:
    if not isinstance(probe, dict):
        raise DubbingCandidatePublishError(f"{label} media probe is missing")
    try:
        duration = float(probe["duration_seconds"])
    except (KeyError, TypeError, ValueError) as exc:
        raise DubbingCandidatePublishError(
            f"{label} media probe has no numeric duration"
        ) from exc
    if duration <= 0:
        raise DubbingCandidatePublishError(f"{label} duration must be positive")
    return duration


def _selected_gate_evidence(
    *,
    manifest_path: Path,
    segment_id: str,
    candidate_index: int,
    candidate_video: Path,
    candidate_record: Path,
) -> dict[str, str]:
    manifest_path = manifest_path.expanduser().resolve(strict=True)
    manifest = load_json_object(
        manifest_path,
        label="dubbing candidate voice gates",
        error_type=DubbingCandidatePublishError,
    )
    eligible = manifest.get("eligible_candidate_indices")
    candidates = manifest.get("candidates")
    candidate_indices = (
        [
            row.get("candidate_index")
            if isinstance(row, dict)
            else None
            for row in candidates
        ]
        if isinstance(candidates, list)
        else []
    )
    if (
        manifest.get("contract") != DUBBING_CANDIDATE_VOICE_GATES_CONTRACT
        or manifest.get("segment_id") != segment_id
        or manifest.get("candidate_count") != 3
        or not isinstance(eligible, list)
        or any(
            isinstance(index, bool)
            or not isinstance(index, int)
            or index not in {0, 1, 2}
            for index in eligible
        )
        or eligible != sorted(set(eligible))
        or candidate_index not in eligible
        or not isinstance(candidates, list)
        or len(candidates) != 3
        or candidate_indices != [0, 1, 2]
    ):
        raise DubbingCandidatePublishError(
            "selected candidate is not eligible in the matching voice-gate manifest"
        )
    selected = next(
        (
            row
            for row in candidates
            if isinstance(row, dict)
            and row.get("candidate_index") == candidate_index
        ),
        None,
    )
    gate = selected.get("voice_identity_gate") if isinstance(selected, dict) else None
    if (
        not isinstance(selected, dict)
        or selected.get("status") not in {"PASS", "NOT_APPLICABLE"}
        or selected.get("blocks_selection") is not False
        or not isinstance(gate, dict)
        or gate.get("contract") != VIDEO_REVIEW_VOICE_IDENTITY_GATE_CONTRACT
        or gate.get("segment_id") != segment_id
        or gate.get("status") != selected.get("status")
        or gate.get("blocks_acceptance") is not False
        or gate.get("video_sha256") != _sha256(candidate_video)
    ):
        raise DubbingCandidatePublishError(
            "selected candidate voice-gate evidence does not match its video"
        )
    if selected["status"] == "PASS":
        authority = gate.get("arabic_dialogue_authority")
        if (
            not isinstance(authority, dict)
            or authority.get("embedding_record_sha256")
            != _sha256(candidate_record)
        ):
            raise DubbingCandidatePublishError(
                "selected candidate voice gate does not match its dubbing record"
            )
    return {
        "candidate_voice_gates_sha256": _sha256(manifest_path),
        "candidate_voice_gate_status": str(selected["status"]),
    }


def publish_candidate(
    *,
    segment_id: str,
    candidate_index: int,
    candidate_video: Path,
    candidate_record: Path,
    candidate_gate_manifest: Path,
    output: Path,
    record_out: Path,
    production_record_path: Path,
) -> dict[str, Any]:
    if isinstance(candidate_index, bool) or candidate_index not in {0, 1, 2}:
        raise DubbingCandidatePublishError("candidate index must be 0, 1, or 2")
    candidate_video = candidate_video.expanduser().resolve(strict=True)
    candidate_record = candidate_record.expanduser().resolve(strict=True)
    production_record_path = production_record_path.expanduser().resolve(strict=True)
    if candidate_video.stat().st_size <= 0:
        raise DubbingCandidatePublishError("selected candidate video is empty")
    gate_evidence = _selected_gate_evidence(
        manifest_path=candidate_gate_manifest,
        segment_id=segment_id,
        candidate_index=candidate_index,
        candidate_video=candidate_video,
        candidate_record=candidate_record,
    )

    dubbing = load_json_object(
        candidate_record,
        label="selected dubbing candidate record",
        error_type=DubbingCandidatePublishError,
    )
    if (
        dubbing.get("picture_frames_retimed") is not False
        or dubbing.get("speech_audio_source") != "elevenlabs_dubbed"
        or dubbing.get("elevenlabs_non_dialogue_request_count") != 0
    ):
        raise DubbingCandidatePublishError(
            "selected candidate violates picture or speech ownership"
        )
    source_duration = _duration(
        dubbing.get("source_media_probe"), label="source"
    )
    final_duration = _duration(
        dubbing.get("final_media_probe"), label="candidate"
    )
    if abs(source_duration - final_duration) > 0.25:
        raise DubbingCandidatePublishError(
            "selected candidate changed picture duration beyond tolerance"
        )

    production_record = load_json_object(
        production_record_path,
        label="generated Segment production record",
        error_type=DubbingCandidatePublishError,
    )
    if (
        production_record.get("segment_id") != segment_id
        or production_record.get("status") != "PICTURE_GENERATED"
    ):
        raise DubbingCandidatePublishError(
            "production record is not the matching immutable picture handoff"
        )

    candidate_hash = _sha256(candidate_video)
    selection = {
        "candidate_index": candidate_index,
        "candidate_count": 3,
        "selection_method": (
            "acoustic_eligibility_then_codex_normal_speed_"
            "audiovisual_comparison"
        ),
        "candidate_video_sha256": candidate_hash,
        **gate_evidence,
    }
    published_dubbing = dict(dubbing)
    published_dubbing["candidate_selection"] = selection

    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_output = output.with_name(f".{output.name}.candidate-publish.part")
    shutil.copyfile(candidate_video, temporary_output)
    temporary_output.replace(output)

    record_out = record_out.expanduser().resolve()
    write_json_atomic(record_out, published_dubbing)
    production_record["status"] = "GENERATED"
    production_record["video_path"] = output.name
    production_record["dubbing"] = published_dubbing
    production_record["media_probe"] = published_dubbing["final_media_probe"]
    production_record["video_bytes"] = output.stat().st_size
    production_record["dubbing_candidate_selection"] = selection
    production_record["voice_identity_gate"] = {
        "contract": VIDEO_REVIEW_VOICE_IDENTITY_GATE_CONTRACT,
        "segment_id": segment_id,
        "language": "Arabic",
        "language_code": "ar",
        "status": "PENDING",
        "blocks_acceptance": True,
        "human_listening_review_required": True,
    }
    recovery = production_record.get("recovery")
    if not isinstance(recovery, dict):
        recovery = {}
    recovery["audio_alignment_rebuilt"] = True
    recovery["provider_retried_for_audio_alignment"] = False
    production_record["recovery"] = recovery
    write_json_atomic(production_record_path, production_record, sort_keys=True)
    return {
        "status": "PUBLISHED",
        "segment_id": segment_id,
        **selection,
        "output": str(output),
        "record_out": str(record_out),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--segment-id", required=True)
    parser.add_argument("--candidate-index", required=True, type=int)
    parser.add_argument("--candidate-video", required=True, type=Path)
    parser.add_argument("--candidate-record", required=True, type=Path)
    parser.add_argument("--candidate-voice-gates", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--record-out", required=True, type=Path)
    parser.add_argument("--production-record", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = publish_candidate(
            segment_id=args.segment_id,
            candidate_index=args.candidate_index,
            candidate_video=args.candidate_video,
            candidate_record=args.candidate_record,
            candidate_gate_manifest=args.candidate_voice_gates,
            output=args.output,
            record_out=args.record_out,
            production_record_path=args.production_record,
        )
    except (DubbingCandidatePublishError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
