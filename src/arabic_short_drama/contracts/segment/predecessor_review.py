"""Exact-attempt predecessor evidence for serial Segment review."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from arabic_short_drama.contracts.segment.common import (
    SCRIPT_DIR_RELATIVE,
    SegmentRuntimeError,
    read_json,
)
from arabic_short_drama.contracts.segment.execution import load_execution_plan

OBSERVATION_ARGUMENT_RE = re.compile(
    r"^(segment-[0-9]{3,})=(segment-[0-9]{3,}__attempt-[0-9]{4,})$"
)
PREDECESSOR_PICTURE_CHECKS = (
    "complete_predecessor_video_watched",
    "provider_last_frame_compared",
    "predecessor_character_identity",
    "predecessor_character_presence_and_count",
    "predecessor_costume_and_appearance_state",
    "predecessor_location_props_and_visual_style",
)
SUCCESSOR_CONTINUITY_CHECKS = (
    "successor_character_presence_and_identity_bindings",
    "successor_action_blocking_eyeline_and_screen_direction",
    "successor_prompt_matches_observed_landing_state",
)
PREDECESSOR_REVIEW_CHECKS = (
    *PREDECESSOR_PICTURE_CHECKS,
    *SUCCESSOR_CONTINUITY_CHECKS,
)


def predecessor_review_decision(
    event: dict[str, Any], *, expected_attempt_id: str
) -> str:
    """Validate the exact structured receipt produced by Codex video review."""

    payload = event.get("payload")
    raw = payload.get("result") if isinstance(payload, dict) else None
    try:
        decision = json.loads(raw) if isinstance(raw, str) else None
    except json.JSONDecodeError as exc:
        raise ValueError("Predecessor review result is not valid JSON") from exc
    expected_keys = {
        "result",
        "source_provider_attempt_id",
        "findings",
        *PREDECESSOR_REVIEW_CHECKS,
    }
    if not isinstance(decision, dict) or set(decision) != expected_keys:
        raise ValueError(
            "Predecessor review must return the complete exact-attempt receipt"
        )
    if decision.get("source_provider_attempt_id") != expected_attempt_id:
        raise ValueError("Predecessor review receipt names a stale provider attempt")
    checks = {name: decision.get(name) for name in PREDECESSOR_REVIEW_CHECKS}
    if any(value not in {"PASS", "FAIL"} for value in checks.values()):
        raise ValueError("Every predecessor review check must be PASS or FAIL")
    failed_checks = {name for name, value in checks.items() if value == "FAIL"}
    findings = decision.get("findings")
    if not isinstance(findings, list):
        raise ValueError("Predecessor review findings must be a list")
    finding_checks: set[str] = set()
    for finding in findings:
        if not isinstance(finding, dict) or set(finding) != {
            "owner",
            "check",
            "location",
            "issue",
        }:
            raise ValueError("Every predecessor finding must use the exact shape")
        check = finding.get("check")
        if check not in failed_checks:
            raise ValueError("Predecessor finding must identify a failed check")
        if any(
            not isinstance(finding.get(field), str)
            or not str(finding[field]).strip()
            for field in ("owner", "location", "issue")
        ):
            raise ValueError("Predecessor finding fields must be non-empty text")
        finding_checks.add(str(check))
    if finding_checks != failed_checks:
        raise ValueError("Every failed predecessor check requires a finding")
    predecessor_failed = any(
        checks[name] == "FAIL" for name in PREDECESSOR_PICTURE_CHECKS
    )
    successor_failed = any(
        checks[name] == "FAIL" for name in SUCCESSOR_CONTINUITY_CHECKS
    )
    result = decision.get("result")
    if result == "NO_ISSUES" and not predecessor_failed and not successor_failed:
        return result
    if (
        result == "REVISE_SUCCESSOR_PROMPT"
        and not predecessor_failed
        and successor_failed
    ):
        return result
    if result == "REGENERATE_PREDECESSOR" and predecessor_failed:
        return result
    raise ValueError(
        "NO_ISSUES requires all PASS; REVISE_SUCCESSOR_PROMPT requires only "
        "successor continuity failures; REGENERATE_PREDECESSOR requires a "
        "predecessor picture failure"
    )


def is_npc_ensemble_asset_id(asset_id: object) -> bool:
    return isinstance(asset_id, str) and asset_id.startswith("group-")


def parse_predecessor_observations(values: list[str] | None) -> dict[str, str]:
    """Parse transient successor=predecessor-attempt review acknowledgements."""

    observations: dict[str, str] = {}
    for value in values or []:
        match = OBSERVATION_ARGUMENT_RE.fullmatch(value.strip())
        if match is None:
            raise SegmentRuntimeError(
                "--observed-predecessor must use segment-NNN=segment-MMM__attempt-NNNN"
            )
        segment_id, attempt_id = match.groups()
        if segment_id in observations:
            raise SegmentRuntimeError(
                f"Duplicate predecessor observation for {segment_id}"
            )
        observations[segment_id] = attempt_id
    return observations


def predecessor_observation_requirement(
    *,
    task_dir: Path,
    segment_id: str,
    plan: dict[str, Any],
    fallback_source_segment_id: str | None = None,
) -> dict[str, Any] | None:
    """Describe the exact prior-picture review required before a successor."""

    shooting = plan.get("shooting_plan")
    if not isinstance(shooting, dict):
        raise SegmentRuntimeError(f"{segment_id} execution plan lacks shooting_plan")
    provider_observation_required = (
        shooting.get("predecessor_review_required") is True
    )
    if not provider_observation_required and fallback_source_segment_id is None:
        return None
    if provider_observation_required:
        dependencies = shooting.get("depends_on_segment_ids")
        if (
            shooting.get("schedule_mode") != "serial_after_predecessor_review"
            or shooting.get("successor_recompile_required") is not True
            or shooting.get("shooting_plan_status") != "observed_adapted"
            or not isinstance(dependencies, list)
            or len(dependencies) != 1
        ):
            raise SegmentRuntimeError(
                f"{segment_id} predecessor-observation plan is contradictory"
            )
        source_segment_id = dependencies[0]
    else:
        source_segment_id = fallback_source_segment_id
        if (
            not isinstance(source_segment_id, str)
            or not re.fullmatch(r"segment-[0-9]{3,}", source_segment_id)
            or source_segment_id == segment_id
        ):
            raise SegmentRuntimeError(
                f"{segment_id} has an invalid adjacent handoff review source"
            )
    source_root = (
        task_dir / ".pending/virtual-production/generation-segments" / source_segment_id
    )
    source_record = read_json(
        source_root / "production-record.json",
        label="predecessor production record",
    )
    attempt_id = source_record.get("provider_attempt_id")
    predecessor_video_path = (
        source_root / "video.mp4"
        if source_record.get("status") == "GENERATED"
        else source_root / "seedance-source.mp4"
    )
    if (
        source_record.get("status") not in {"PICTURE_GENERATED", "GENERATED"}
        or source_record.get("segment_id") != source_segment_id
        or not isinstance(attempt_id, str)
        or not OBSERVATION_ARGUMENT_RE.fullmatch(f"{segment_id}={attempt_id}")
        or not predecessor_video_path.is_file()
        or not (source_root / "last-frame.png").is_file()
    ):
        raise SegmentRuntimeError(
            f"{segment_id} has no current Seedance predecessor picture to review"
        )
    runtime_attempts = {
        item.get("source_provider_attempt_id")
        for item in plan.get("media_bindings", [])
        if isinstance(item, dict) and item.get("source_kind") != "asset_catalog"
    }
    no_predecessor_media_handoff = (
        shooting.get("required_predecessor_evidence") == "none"
        and shooting.get("reference_video_scope") == "none"
    )
    expected_runtime_attempts = (
        set()
        if no_predecessor_media_handoff or not provider_observation_required
        else {attempt_id}
    )
    if runtime_attempts != expected_runtime_attempts:
        raise SegmentRuntimeError(
            f"{segment_id} is not materialized from the current predecessor attempt"
        )

    authored_by_id = {
        item.get("binding_id"): item
        for item in plan.get("authored_bindings", [])
        if isinstance(item, dict) and isinstance(item.get("binding_id"), str)
    }
    binding_summary: list[dict[str, Any]] = []
    for media in plan.get("media_bindings", []):
        if not isinstance(media, dict):
            continue
        authored = [
            authored_by_id[binding_id]
            for binding_id in media.get("binding_ids", [])
            if binding_id in authored_by_id
        ]
        binding_summary.append(
            {
                "provider_token": media.get("provider_token"),
                "provider_role": media.get("provider_role"),
                "source_kind": media.get("source_kind"),
                "asset_namespace": media.get("namespace"),
                "readable_subjects": list(
                    dict.fromkeys(
                        str(item.get("readable_subject"))
                        for item in authored
                        if isinstance(item.get("readable_subject"), str)
                        and item.get("readable_subject").strip()
                    )
                ),
            }
        )
    continuity = plan.get("continuity")
    performers = (
        continuity.get("authorized_independent_performer_asset_ids", [])
        if isinstance(continuity, dict)
        else []
    )
    character_states = (
        continuity.get("character_segment_states", [])
        if isinstance(continuity, dict)
        else []
    )
    predecessor_plan = load_execution_plan(task_dir, source_segment_id)
    predecessor_continuity = predecessor_plan.get("continuity")
    predecessor_character_states = (
        predecessor_continuity.get("character_segment_states", [])
        if isinstance(predecessor_continuity, dict)
        else []
    )
    required_visible_by_shot = {
        f"Shot {shot_number}": [
            item["character_asset_id"]
            for item in character_states
            if shot_number in item.get("required_visible_shots", [])
        ]
        for shot_number in range(1, int(plan.get("shot_count", 0)) + 1)
    }
    return {
        "segment_id": segment_id,
        "source_segment_id": source_segment_id,
        "source_provider_attempt_id": attempt_id,
        "predecessor_record_path": str(
            (source_root / "production-record.json").resolve()
        ),
        "predecessor_video_path": str(predecessor_video_path.resolve()),
        "predecessor_last_frame_path": str((source_root / "last-frame.png").resolve()),
        "segment_script_path": str(
            (task_dir / SCRIPT_DIR_RELATIVE / f"{segment_id}.md").resolve()
        ),
        "storyboard_path": str(
            (task_dir / "previsualize-cinematography/storyboard.md").resolve()
        ),
        "authorized_independent_performer_asset_ids": performers,
        "identity_reference_coverage": plan.get("identity_reference_coverage", {}),
        "identity_non_submission_roles": plan.get("identity_non_submission_roles", []),
        "character_segment_states": character_states,
        "visual_role_authority": (
            continuity.get("visual_role_authority", {})
            if isinstance(continuity, dict)
            else {}
        ),
        "predecessor_character_segment_states": predecessor_character_states,
        "required_visible_characters_by_shot": required_visible_by_shot,
        "strict_required_visible_characters_by_shot": {
            shot: [
                asset_id
                for asset_id in asset_ids
                if not is_npc_ensemble_asset_id(asset_id)
            ]
            for shot, asset_ids in required_visible_by_shot.items()
        },
        "npc_ensemble_presence_fields_by_shot": {
            shot: [
                asset_id for asset_id in asset_ids if is_npc_ensemble_asset_id(asset_id)
            ]
            for shot, asset_ids in required_visible_by_shot.items()
        },
        "npc_ensemble_review_policy": (
            "group_level_presence_only: do not audit exact NPC count, species mix, "
            "or member identity; reject only unmotivated whole-group pop-in, "
            "disappearance, duplicate crowd, allegiance change, or a missing "
            "required ensemble field"
        ),
        "resolved_reference_bindings": binding_summary,
        "required_result": "video-review:PREDECESSOR_CONTINUITY_NO_ISSUES",
        "provider_observation_required": provider_observation_required,
        "resume_argument": (
            f"{segment_id}={attempt_id}"
            if provider_observation_required
            else None
        ),
    }


def validate_predecessor_observation_gate(
    *,
    task_dir: Path,
    segment_id: str,
    plan: dict[str, Any],
    observations: dict[str, str] | None,
) -> dict[str, Any] | None:
    """Require a live exact-attempt review result without persisting approval here."""

    requirement = predecessor_observation_requirement(
        task_dir=task_dir,
        segment_id=segment_id,
        plan=plan,
    )
    if requirement is None:
        return None
    actual = (observations or {}).get(segment_id)
    expected = requirement["source_provider_attempt_id"]
    if actual != expected:
        raise SegmentRuntimeError(
            f"{segment_id} is blocked until video-review Codex observes "
            f"{requirement['predecessor_video_path']} with the current Segment and "
            "resolved character/location bindings, adjusts and rematerializes "
            "when needed, then passes "
            f"--observed-predecessor {requirement['resume_argument']} in this process"
        )
    return requirement


__all__ = [
    "OBSERVATION_ARGUMENT_RE",
    "PREDECESSOR_PICTURE_CHECKS",
    "PREDECESSOR_REVIEW_CHECKS",
    "SUCCESSOR_CONTINUITY_CHECKS",
    "is_npc_ensemble_asset_id",
    "parse_predecessor_observations",
    "predecessor_observation_requirement",
    "predecessor_review_decision",
    "validate_predecessor_observation_gate",
]
