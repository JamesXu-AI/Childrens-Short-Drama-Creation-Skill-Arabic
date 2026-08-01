#!/usr/bin/env python3
"""Measure all three dubbing candidates before any listening selection."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from review.voice_identity import (
    DEFAULT_CONFIG,
    VoiceIdentityGateError,
    prepare_segment_voice_identity_gate,
)

from arabic_short_drama.core.contract_ids import (
    DUBBING_CANDIDATE_VOICE_GATES_CONTRACT,
)
from arabic_short_drama.core.json_io import write_json_atomic


def _indexed_paths(values: list[str], *, option: str) -> dict[int, Path]:
    result: dict[int, Path] = {}
    for value in values:
        index_text, separator, path_text = value.partition("=")
        try:
            index = int(index_text)
        except ValueError as exc:
            raise VoiceIdentityGateError(
                f"{option} must use INDEX=PATH."
            ) from exc
        if (
            separator != "="
            or index not in {0, 1, 2}
            or index in result
            or not path_text.strip()
        ):
            raise VoiceIdentityGateError(
                f"{option} must uniquely cover candidate indices 0, 1, and 2."
            )
        result[index] = Path(path_text).expanduser().resolve(strict=True)
    if set(result) != {0, 1, 2}:
        raise VoiceIdentityGateError(
            f"{option} must cover candidate indices 0, 1, and 2."
        )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", type=Path, required=True)
    parser.add_argument("--segment-id", required=True)
    parser.add_argument(
        "--candidate-video",
        action="append",
        default=[],
        metavar="INDEX=PATH",
    )
    parser.add_argument(
        "--candidate-record",
        action="append",
        default=[],
        metavar="INDEX=PATH",
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        videos = _indexed_paths(
            args.candidate_video,
            option="--candidate-video",
        )
        records = _indexed_paths(
            args.candidate_record,
            option="--candidate-record",
        )
        candidates = []
        for index in range(3):
            gate = prepare_segment_voice_identity_gate(
                args.task_dir,
                args.segment_id,
                video_path=videos[index],
                embedding_record_path=records[index],
                config_path=args.config,
            )
            candidates.append(
                {
                    "candidate_index": index,
                    "status": gate["status"],
                    "blocks_selection": gate["blocks_acceptance"],
                    "voice_identity_gate": gate,
                }
            )
        result = {
            "contract": DUBBING_CANDIDATE_VOICE_GATES_CONTRACT,
            "segment_id": args.segment_id,
            "candidate_count": 3,
            "eligible_candidate_indices": [
                item["candidate_index"]
                for item in candidates
                if item["status"] in {"PASS", "NOT_APPLICABLE"}
                and item["blocks_selection"] is False
            ],
            "candidates": candidates,
        }
        output = args.output.expanduser().resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(output, result, sort_keys=True)
    except (OSError, VoiceIdentityGateError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
