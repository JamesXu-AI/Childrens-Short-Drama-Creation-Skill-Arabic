#!/usr/bin/env python3
"""Generate one immutable Eleven v3 project take for every speaking voice."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
SOURCE_ROOT = REPOSITORY_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from dubbing.project_voice_master import (  # noqa: E402
    ProjectVoiceMasterError,
    default_project_voice_master_path,
    generate_project_voice_master,
    inspect_project_voice_master,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", required=True, type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--request-timeout", type=int, default=300)
    parser.add_argument(
        "--inspect",
        action="store_true",
        help="Print exact non-secret requests without calling ElevenLabs.",
    )
    args = parser.parse_args()
    task_dir = args.task_dir.expanduser().resolve(strict=True)
    output_dir = (
        args.output_dir.expanduser().resolve()
        if args.output_dir is not None
        else default_project_voice_master_path(task_dir).parent
    )
    try:
        manifest = (
            inspect_project_voice_master(task_dir, output_dir=output_dir)
            if args.inspect
            else generate_project_voice_master(
                task_dir=task_dir,
                output_dir=output_dir,
                request_timeout=args.request_timeout,
            )
        )
    except (OSError, ValueError, ProjectVoiceMasterError) as exc:
        parser.error(str(exc))
    if args.inspect:
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
        return 0
    printable = {
        key: value
        for key, value in manifest.items()
        if key not in {"manifest_path", "manifest_sha256"}
    }
    for speaker in printable["speakers"].values():
        speaker.pop("audio_path_resolved", None)
        speaker.pop("exact_text", None)
        speaker.pop("tts_text", None)
    print(json.dumps(printable, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
