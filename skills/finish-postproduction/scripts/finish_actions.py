#!/usr/bin/env python3
"""Inspect media, validate a repair plan, or render one finishing candidate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from assemble_segment_videos import render_picture_lock
from finishing.evidence import FinishEvidenceError, generate_evidence
from finishing.plan import RepairPlanError, ensure_renderable, load_repair_plan
from post_timeline import TimelineError, compile_timelines, discover_segments

from arabic_short_drama.core.project_context import load_project_context
from arabic_short_drama.media.ffmpeg import MediaCommandError


def inspect_media(args: argparse.Namespace) -> dict[str, object]:
    path = generate_evidence(
        args.task_dir,
        validation_through_segment_id=args.preview_through_segment,
    )
    return {
        "status": "EVIDENCE_READY",
        "manifest": str(path.resolve()),
        "decision_authority": "editor-restoration-master-model",
    }


def validate_plan(args: argparse.Namespace) -> dict[str, object]:
    records = discover_segments(args.task_dir)
    plan = load_repair_plan(
        args.repair_plan,
        args.evidence_manifest,
        records,
    )
    ensure_renderable(plan)
    return {
        "status": "PASS",
        "result": "REPAIR_PLAN_VALID",
        "segment_count": len(plan["segments"]),
        "boundary_count": len(plan["boundaries"]),
        "repair_count": sum(
            item["decision"] == "repair" for item in plan["boundaries"]
        ),
    }


def render_candidate(args: argparse.Namespace) -> dict[str, object]:
    task_dir = args.task_dir.expanduser().resolve()
    records = discover_segments(task_dir)
    plan = load_repair_plan(args.repair_plan, args.evidence_manifest, records)
    ensure_renderable(plan)
    picture_edl, audio_timeline = compile_timelines(task_dir, plan, records)
    boundary = next(
        (
            item
            for item in picture_edl["boundaries"]
            if item["boundary_id"] == args.boundary
        ),
        None,
    )
    if boundary is None:
        raise TimelineError(f"Unknown candidate boundary: {args.boundary}")
    if boundary["picture_edit"] in {"dissolve", "fade"}:
        center = (
            float(boundary["transition_start_seconds"])
            + float(boundary["transition_end_seconds"])
        ) / 2.0
    else:
        center = float(boundary["timeline_seconds"])
    start = max(0.0, center - 3.0)
    end = min(float(picture_edl["duration_seconds"]), center + 3.0)
    output = args.output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    render_picture_lock(
        records,
        output,
        load_project_context(task_dir),
        picture_edl,
        audio_timeline,
        plan,
        timeline_window=(start, end),
    )
    return {
        "status": "CANDIDATE_READY_FOR_MODEL_REVIEW",
        "boundary_id": args.boundary,
        "output": str(output),
        "timeline_start_seconds": round(start, 6),
        "timeline_end_seconds": round(end, 6),
        "decision_authority": "editor-restoration-master-model",
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    inspect = commands.add_parser("inspect")
    inspect.add_argument("--task-dir", required=True, type=Path)
    inspect.add_argument(
        "--preview-through-segment",
        help=(
            "Generate explicitly non-final prefix evidence through SEGMENT-NNN "
            "when the complete task has not been generated."
        ),
    )

    validate = commands.add_parser("validate")
    validate.add_argument("--task-dir", required=True, type=Path)
    validate.add_argument("--repair-plan", required=True, type=Path)
    validate.add_argument("--evidence-manifest", required=True, type=Path)

    candidate = commands.add_parser("render-candidate")
    candidate.add_argument("--task-dir", required=True, type=Path)
    candidate.add_argument("--repair-plan", required=True, type=Path)
    candidate.add_argument("--evidence-manifest", required=True, type=Path)
    candidate.add_argument("--boundary", required=True)
    candidate.add_argument("--output", required=True, type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    actions = {
        "inspect": inspect_media,
        "validate": validate_plan,
        "render-candidate": render_candidate,
    }
    try:
        result = actions[args.command](args)
    except (
        FinishEvidenceError,
        RepairPlanError,
        TimelineError,
        MediaCommandError,
        OSError,
    ) as exc:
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
