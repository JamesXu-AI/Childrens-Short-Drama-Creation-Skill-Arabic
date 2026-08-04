#!/usr/bin/env python3
"""Prepare approved-reference voice evidence for one directly published Segment."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from review.voice_identity import (
    DEFAULT_CONFIG,
    VoiceIdentityGateError,
    prepare_project_voice_continuity_gate,
    prepare_segment_voice_identity_gate,
)

from arabic_short_drama.core.json_io import (
    load_json_object,
    write_json_atomic,
)


def prepare_identity(args: argparse.Namespace) -> dict[str, object]:
    result = prepare_segment_voice_identity_gate(
        args.task_dir,
        args.segment,
        video_path=args.video,
        embedding_record_path=args.embedding_record,
        config_path=args.config,
    )
    if args.record_out:
        write_json_atomic(
            args.record_out.expanduser().resolve(),
            result,
            sort_keys=True,
        )
    if args.production_record:
        production_record_path = args.production_record.expanduser().resolve(
            strict=True
        )
        production_record = load_json_object(
            production_record_path,
            label="generated Segment production record",
            error_type=VoiceIdentityGateError,
        )
        if production_record.get("segment_id") != args.segment:
            raise VoiceIdentityGateError(
                "Production record does not identify the reviewed Segment"
            )
        production_record["voice_identity_gate"] = result
        write_json_atomic(
            production_record_path,
            production_record,
            sort_keys=True,
        )
    return result


def prepare_project_continuity(
    args: argparse.Namespace,
) -> dict[str, object]:
    result = prepare_project_voice_continuity_gate(args.task_dir)
    output = args.output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(output, result, sort_keys=True)
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    identity = commands.add_parser("identity")
    identity.add_argument("--task-dir", type=Path, required=True)
    identity.add_argument("--segment", required=True)
    identity.add_argument("--video", type=Path)
    identity.add_argument("--embedding-record", type=Path)
    identity.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    identity.add_argument("--record-out", type=Path)
    identity.add_argument("--production-record", type=Path)
    continuity = commands.add_parser("project-continuity")
    continuity.add_argument("--task-dir", type=Path, required=True)
    continuity.add_argument("--output", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = (
            prepare_identity(args)
            if args.command == "identity"
            else prepare_project_continuity(args)
        )
    except (OSError, VoiceIdentityGateError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
