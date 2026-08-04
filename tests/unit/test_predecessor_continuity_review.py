from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from arabic_short_drama.contracts.segment import (
    PREDECESSOR_PICTURE_CHECKS,
    PREDECESSOR_REVIEW_CHECKS,
    SUCCESSOR_CONTINUITY_CHECKS,
    predecessor_observation_requirement,
    predecessor_review_decision,
    validate_predecessor_observation_gate,
)
from arabic_short_drama.contracts.segment.common import SegmentRuntimeError


def _source_picture(task_dir: Path) -> str:
    attempt_id = "segment-001__attempt-0001"
    source_root = (
        task_dir
        / ".pending"
        / "virtual-production"
        / "generation-segments"
        / "segment-001"
    )
    source_root.mkdir(parents=True)
    (source_root / "production-record.json").write_text(
        json.dumps(
            {
                "status": "PICTURE_GENERATED",
                "segment_id": "segment-001",
                "provider_attempt_id": attempt_id,
            }
        ),
        encoding="utf-8",
    )
    (source_root / "seedance-source.mp4").write_bytes(b"prior picture")
    (source_root / "last-frame.png").write_bytes(b"prior last frame")
    return attempt_id


def _plan(*, dependent: bool, attempt_id: str) -> dict[str, object]:
    return {
        "shooting_plan": {
            "predecessor_review_required": dependent,
            "schedule_mode": (
                "serial_after_predecessor_review" if dependent else "independent"
            ),
            "successor_recompile_required": dependent,
            "shooting_plan_status": ("observed_adapted" if dependent else "authored"),
            "depends_on_segment_ids": ["segment-001"] if dependent else [],
            "seam_class": "continuous" if dependent else "independent",
            "required_predecessor_evidence": "last_frame" if dependent else "none",
        },
        "media_bindings": (
            [
                {
                    "source_kind": "provider_predecessor",
                    "source_provider_attempt_id": attempt_id,
                    "binding_ids": [],
                }
            ]
            if dependent
            else [
                {
                    "binding_ids": ["segment-002-binding-01"],
                    "namespace": "hero",
                    "provider_role": "reference_image",
                    "provider_token": "@Image1",
                    "source_kind": "asset_catalog",
                }
            ]
        ),
        "authored_bindings": [
            {
                "binding_id": "segment-002-binding-01",
                "readable_subject": "Hero",
            }
        ],
        "continuity": {
            "authorized_independent_performer_asset_ids": ["hero"],
            "character_segment_states": [
                {"character_asset_id": "hero", "required_visible_shots": [1]}
            ],
        },
        "identity_reference_coverage": {"hero": ["@Image1"]},
        "identity_non_submission_roles": [],
        "shot_count": 1,
    }


def _receipt(
    *,
    result: str = "NO_ISSUES",
    attempt_id: str = "segment-001__attempt-0001",
    failed: str | None = None,
) -> dict[str, Any]:
    receipt = {
        "result": result,
        "source_provider_attempt_id": attempt_id,
        "findings": [],
        **{check: "PASS" for check in PREDECESSOR_REVIEW_CHECKS},
    }
    if failed is not None:
        receipt[failed] = "FAIL"
        receipt["findings"] = [
            {
                "owner": "virtual-production",
                "check": failed,
                "location": "segment-002/Shot 1",
                "issue": "Observed continuity mismatch.",
            }
        ]
    return receipt


def test_independent_handoff_review_never_becomes_provider_media(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    task_dir = tmp_path / "workspace" / "tasks" / "story-one"
    attempt_id = _source_picture(task_dir)
    monkeypatch.setattr(
        "arabic_short_drama.contracts.segment.predecessor_review.load_execution_plan",
        lambda _task_dir, _segment_id: {"continuity": {}},
    )

    requirement = predecessor_observation_requirement(
        task_dir=task_dir,
        segment_id="segment-002",
        plan=_plan(dependent=False, attempt_id=attempt_id),
        fallback_source_segment_id="segment-001",
    )

    assert requirement is not None
    assert requirement["source_provider_attempt_id"] == attempt_id
    assert requirement["provider_observation_required"] is False
    assert requirement["resume_argument"] is None
    assert requirement["resolved_reference_bindings"] == [
        {
            "provider_token": "@Image1",
            "provider_role": "reference_image",
            "source_kind": "asset_catalog",
            "asset_namespace": "hero",
            "readable_subjects": ["Hero"],
        }
    ]


def test_dependent_successor_requires_transient_exact_attempt_observation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    task_dir = tmp_path / "workspace" / "tasks" / "story-one"
    attempt_id = _source_picture(task_dir)
    plan = _plan(dependent=True, attempt_id=attempt_id)
    monkeypatch.setattr(
        "arabic_short_drama.contracts.segment.predecessor_review.load_execution_plan",
        lambda _task_dir, _segment_id: {"continuity": {}},
    )

    with pytest.raises(SegmentRuntimeError, match="blocked until video-review"):
        validate_predecessor_observation_gate(
            task_dir=task_dir,
            segment_id="segment-002",
            plan=plan,
            observations={},
        )

    requirement = validate_predecessor_observation_gate(
        task_dir=task_dir,
        segment_id="segment-002",
        plan=plan,
        observations={"segment-002": attempt_id},
    )
    assert requirement is not None
    assert requirement["resume_argument"] == f"segment-002={attempt_id}"


def test_adjacent_coverage_reset_requires_review_but_no_provider_media(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    task_dir = tmp_path / "workspace" / "tasks" / "story-one"
    attempt_id = _source_picture(task_dir)
    plan = _plan(dependent=True, attempt_id=attempt_id)
    shooting = plan["shooting_plan"]
    assert isinstance(shooting, dict)
    shooting.update(
        {
            "seam_class": "adjacent coverage reset with no predecessor media",
            "required_predecessor_evidence": "none",
            "reference_video_scope": "none",
        }
    )
    plan["media_bindings"] = [
        {
            "binding_ids": ["segment-002-binding-01"],
            "namespace": "hero",
            "provider_role": "reference_image",
            "provider_token": "@Image1",
            "source_kind": "asset_catalog",
        }
    ]
    monkeypatch.setattr(
        "arabic_short_drama.contracts.segment.predecessor_review.load_execution_plan",
        lambda _task_dir, _segment_id: {"continuity": {}},
    )

    requirement = predecessor_observation_requirement(
        task_dir=task_dir,
        segment_id="segment-002",
        plan=plan,
    )

    assert requirement is not None
    assert requirement["source_provider_attempt_id"] == attempt_id
    assert requirement["provider_observation_required"] is True
    assert requirement["resume_argument"] == f"segment-002={attempt_id}"
    assert all(
        binding["source_kind"] == "asset_catalog"
        for binding in requirement["resolved_reference_bindings"]
    )


def test_predecessor_review_receipt_rejects_automatic_or_stale_claims() -> None:
    event = {"payload": {"result": "NO_ISSUES"}}
    with pytest.raises(ValueError, match="not valid JSON"):
        predecessor_review_decision(
            event,
            expected_attempt_id="segment-001__attempt-0001",
        )

    stale = _receipt(attempt_id="segment-001__attempt-9999")
    with pytest.raises(ValueError, match="stale provider attempt"):
        predecessor_review_decision(
            {"payload": {"result": json.dumps(stale)}},
            expected_attempt_id="segment-001__attempt-0001",
        )

    missing_findings = _receipt(
        result="REVISE_SUCCESSOR_PROMPT",
        failed=SUCCESSOR_CONTINUITY_CHECKS[0],
    )
    missing_findings["findings"] = []
    with pytest.raises(ValueError, match="requires a finding"):
        predecessor_review_decision(
            {"payload": {"result": json.dumps(missing_findings)}},
            expected_attempt_id="segment-001__attempt-0001",
        )

    contradictory = _receipt(
        result="REVISE_SUCCESSOR_PROMPT",
        failed=PREDECESSOR_PICTURE_CHECKS[0],
    )
    with pytest.raises(ValueError, match="REGENERATE_PREDECESSOR"):
        predecessor_review_decision(
            {"payload": {"result": json.dumps(contradictory)}},
            expected_attempt_id="segment-001__attempt-0001",
        )

    successor_failure = _receipt(
        result="REVISE_SUCCESSOR_PROMPT",
        failed=SUCCESSOR_CONTINUITY_CHECKS[0],
    )
    assert (
        predecessor_review_decision(
            {"payload": {"result": json.dumps(successor_failure)}},
            expected_attempt_id="segment-001__attempt-0001",
        )
        == "REVISE_SUCCESSOR_PROMPT"
    )
