#!/usr/bin/env python3
"""Materialize the task capability profile from policy plus the active adapter."""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any

from generation import seedance

from arabic_short_drama.core.contract_ids import (
    SEEDANCE_CAPABILITY_PROFILE_CONTRACT,
)
from arabic_short_drama.core.json_io import load_json_object, write_json_atomic
from arabic_short_drama.core.paths import ProjectPaths

REPOSITORY_ROOT = ProjectPaths.resolve(Path(__file__)).repository_root
TEMPLATE_PATH = (
    REPOSITORY_ROOT
    / "skills"
    / "virtual-production"
    / "assets"
    / "seedance-capability-profile.json"
)
ADAPTER_PATH = (
    REPOSITORY_ROOT
    / "skills"
    / "virtual-production"
    / "scripts"
    / "generation"
    / "seedance.py"
)


def refresh(task_dir: Path) -> dict[str, Any]:
    task_root = task_dir.expanduser().resolve(strict=True)
    if not ADAPTER_PATH.is_file():
        raise RuntimeError("Current repository Seedance adapter is missing")
    profile = load_json_object(
        TEMPLATE_PATH,
        label="repository Seedance capability profile template",
    )
    capabilities = profile.get("provider_capabilities")
    project_policy = profile.get("project_generation_policy")
    if (
        profile.get("contract") != SEEDANCE_CAPABILITY_PROFILE_CONTRACT
        or profile.get("provider") != "seedance"
        or not isinstance(capabilities, dict)
        or not isinstance(project_policy, dict)
    ):
        raise RuntimeError("Repository Seedance capability profile is invalid")

    model_id = seedance.model_id()
    profile.update(
        {
            "profile_status": "VERIFIED",
            "model_id": model_id,
            "verified_at": dt.datetime.now(dt.timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
            "provider_adapter_path": ADAPTER_PATH.relative_to(
                REPOSITORY_ROOT
            ).as_posix(),
        }
    )
    capabilities.update(
        {
            "maximum_reference_images": seedance.MAX_REFERENCE_IMAGES,
            "maximum_reference_videos": seedance.MAX_REFERENCE_VIDEOS,
            "maximum_reference_audios": seedance.MAX_REFERENCE_AUDIOS,
        }
    )

    output = task_root / "virtual-production" / "seedance-capability-profile.json"
    write_json_atomic(output, profile)
    return {
        "status": "PASS",
        "output": output.relative_to(task_root).as_posix(),
        "model_id": model_id,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = refresh(args.task_dir)
    except Exception as exc:
        print(
            json.dumps(
                {"status": "FAIL", "error": str(exc)},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
