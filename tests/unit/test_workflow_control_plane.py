from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.workflow.decisions import append_event, load_events
from arabic_short_drama.workflow.engine import (
    WorkflowEngine,
    WorkflowError,
    initialize_task_dir,
    resolve_task_dir,
)
from arabic_short_drama.workflow.model import ActionKind, GateResult, WorkflowState
from arabic_short_drama.workflow.registry import (
    STAGE_IDS,
    STAGE_REGISTRATIONS,
    StageRegistryError,
    load_stage_drivers,
)
from arabic_short_drama.workflow.runtime import WorkflowContext, _compact_gate_details

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DEPARTMENT_STAGE_DRIVERS = load_stage_drivers(REPOSITORY_ROOT)


def _project(tmp_path: Path) -> tuple[ProjectPaths, Path]:
    (tmp_path / "pyproject.toml").write_text(
        "[project]\nname='arabic-short-drama'\n",
        encoding="utf-8",
    )
    (tmp_path / "SKILL.md").write_text("workflow\n", encoding="utf-8")
    task_dir = tmp_path / "workspace" / "tasks" / "story-one"
    task_dir.mkdir(parents=True)
    return ProjectPaths(tmp_path, tmp_path / "workspace"), task_dir


def _pass_gate(name: str, command: tuple[str, ...]) -> GateResult:
    return GateResult(
        name=name,
        status="PASS",
        command=command,
        exit_code=0,
        details={"status": "PASS"},
    )


def test_task_resolution_uses_one_direct_task_without_recursive_search(
    tmp_path: Path,
) -> None:
    paths, task_dir = _project(tmp_path)

    assert resolve_task_dir(paths) == task_dir
    nested = paths.tasks_root / "story-two"
    nested.mkdir()

    with pytest.raises(WorkflowError, match="Multiple tasks exist"):
        resolve_task_dir(paths)
    assert resolve_task_dir(paths, task="story-two") == nested


def test_engine_returns_one_codex_work_order_for_missing_story(
    tmp_path: Path,
) -> None:
    paths, task_dir = _project(tmp_path)
    engine = WorkflowEngine(
        project_paths=paths,
        task_dir=task_dir,
        gate_executor=_pass_gate,
        stage_drivers=DEPARTMENT_STAGE_DRIVERS,
    )

    snapshot = engine.inspect()

    assert snapshot.current_stage == "screenplay"
    assert snapshot.state == WorkflowState.WAITING_FOR_CODEX
    assert snapshot.reason_code == "STORY_MISSING"
    assert snapshot.next_action is not None
    assert snapshot.next_action.kind == ActionKind.CODEX_WORK_ORDER
    assert snapshot.next_action.outputs == (
        "workspace/tasks/story-one/story.md",
    )


def test_init_creates_only_the_task_boundary(tmp_path: Path) -> None:
    paths, existing = _project(tmp_path)
    existing.rmdir()

    created = initialize_task_dir(paths, task="new-story")

    assert created == paths.tasks_root / "new-story"
    assert list(created.iterdir()) == []
    with pytest.raises(WorkflowError, match="already exists"):
        initialize_task_dir(paths, task="new-story")


def test_continue_executes_only_safe_local_action_then_stops_at_provider(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    paths, task_dir = _project(tmp_path)
    (task_dir / "story.md").write_text("story", encoding="utf-8")
    screenplay = task_dir / "screenplay-writer" / "screenplay.md"
    screenplay.parent.mkdir()
    screenplay.write_text("screenplay", encoding="utf-8")
    plan = task_dir / "direct-production-design" / "production-design-plan.json"
    plan.parent.mkdir()
    plan.write_text("{}", encoding="utf-8")
    engine = WorkflowEngine(
        project_paths=paths,
        task_dir=task_dir,
        gate_executor=_pass_gate,
        stage_drivers=DEPARTMENT_STAGE_DRIVERS,
    )
    first = engine.inspect()
    assert first.next_action is not None
    assert first.next_action.action_id == (
        "production-design.inspect-semantic-reuse"
    )

    monkeypatch.setattr(
        "arabic_short_drama.workflow.engine.subprocess.run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args=args,
            returncode=0,
            stdout='{"status":"PASS"}',
            stderr="",
        ),
    )

    result = engine.continue_local()

    assert len(result["executed"]) == 1
    snapshot = result["snapshot"]
    assert snapshot["current_stage"] == "production-design"
    assert snapshot["state"] == "WAITING_FOR_PROVIDER"
    assert snapshot["next_action"]["action_id"] == (
        "production-design.build-assets"
    )


def test_completed_semantic_reuse_review_advances_to_asset_build(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    paths, task_dir = _project(tmp_path)
    (task_dir / "story.md").write_text("story", encoding="utf-8")
    screenplay = task_dir / "screenplay-writer" / "screenplay.md"
    screenplay.parent.mkdir()
    screenplay.write_text("screenplay", encoding="utf-8")
    plan = task_dir / "direct-production-design" / "production-design-plan.json"
    plan.parent.mkdir()
    plan.write_text("{}", encoding="utf-8")
    engine = WorkflowEngine(
        project_paths=paths,
        task_dir=task_dir,
        gate_executor=_pass_gate,
        stage_drivers=DEPARTMENT_STAGE_DRIVERS,
    )

    monkeypatch.setattr(
        "arabic_short_drama.workflow.engine.subprocess.run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args=args,
            returncode=0,
            stdout=(
                '{"status":"REVIEW_REQUIRED","candidates":['
                '{"target_asset_id":"hero","existing_candidates":['
                '{"source_asset_id":"old-hero"}]}]}'
            ),
            stderr="",
        ),
    )
    engine.continue_local()
    review = engine.inspect().next_action
    assert review is not None
    assert review.action_id.startswith("production-design.review.")
    assert review.inputs[0].endswith(
        "direct-production-design/references/asset-semantic-reuse-review.md"
    )

    engine.complete_codex_action(
        action_id=review.action_id,
        result=(
            '{"arguments":['
            '["--codex-reuse-asset","hero=old-hero"]]}'
        ),
    )

    next_action = engine.inspect().next_action
    assert next_action is not None
    assert next_action.action_id.startswith("production-design.execute.")
    assert next_action.kind == ActionKind.PROVIDER_ACTION
    assert next_action.command[-2:] == (
        "--codex-reuse-asset",
        "hero=old-hero",
    )


def test_generated_visual_result_is_routed_through_codex_prompt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    paths, task_dir = _project(tmp_path)
    (task_dir / "story.md").write_text("story", encoding="utf-8")
    screenplay = task_dir / "screenplay-writer" / "screenplay.md"
    screenplay.parent.mkdir()
    screenplay.write_text("screenplay", encoding="utf-8")
    plan = task_dir / "direct-production-design" / "production-design-plan.json"
    plan.parent.mkdir()
    plan.write_text("{}", encoding="utf-8")
    engine = WorkflowEngine(
        project_paths=paths,
        task_dir=task_dir,
        gate_executor=_pass_gate,
        stage_drivers=DEPARTMENT_STAGE_DRIVERS,
    )
    results = iter(
        (
            '{"status":"PASS","generated_visual_state_path":"state.json"}',
            (
                '{"status":"REVIEW_REQUIRED","generated_visual_candidates":['
                '{"asset_id":"hero","lifecycle_status":"pending_review",'
                '"review_media_path":"review/hero.png",'
                '"current_generation_prompt":"one hero"}]}'
            ),
        )
    )
    monkeypatch.setattr(
        "arabic_short_drama.workflow.engine.subprocess.run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args=args,
            returncode=0,
            stdout=next(results),
            stderr="",
        ),
    )

    engine.continue_local()
    build = engine.inspect().next_action
    assert build is not None
    assert build.action_id == "production-design.build-assets"
    engine.execute_current(action_id=build.action_id, allow_provider=True)

    review = engine.inspect().next_action
    assert review is not None
    assert review.kind == ActionKind.CODEX_WORK_ORDER
    assert review.inputs[0].endswith(
        "direct-production-design/references/generated-visual-review.md"
    )
    engine.complete_codex_action(
        action_id=review.action_id,
        result=(
            '{"arguments":[["--codex-reject-generated-visual-asset",'
            '"hero=visible_defect:fused form"]]}'
        ),
    )

    apply_review = engine.inspect().next_action
    assert apply_review is not None
    assert apply_review.kind == ActionKind.PROVIDER_ACTION
    assert apply_review.command[-2:] == (
        "--codex-reject-generated-visual-asset",
        "hero=visible_defect:fused form",
    )


def test_role_voice_is_selected_by_codex_after_three_previews(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    paths, task_dir = _project(tmp_path)
    (task_dir / "story.md").write_text("story", encoding="utf-8")
    screenplay = task_dir / "screenplay-writer" / "screenplay.md"
    screenplay.parent.mkdir()
    screenplay.write_text("screenplay", encoding="utf-8")
    plan = task_dir / "direct-production-design" / "production-design-plan.json"
    plan.parent.mkdir()
    plan.write_text("{}", encoding="utf-8")
    paths.shared_assets_root.mkdir(parents=True)
    (paths.shared_assets_root / "assets.json").write_text("{}", encoding="utf-8")

    def gates(name: str, command: tuple[str, ...]) -> GateResult:
        if name == "production-design":
            return GateResult(
                name=name,
                status="FAIL",
                command=command,
                exit_code=1,
                details={"status": "FAIL", "error": "missing ElevenLabs voice"},
            )
        return _pass_gate(name, command)

    engine = WorkflowEngine(
        project_paths=paths,
        task_dir=task_dir,
        gate_executor=gates,
        stage_drivers=DEPARTMENT_STAGE_DRIVERS,
    )
    results = iter(
        (
            '{"status":"PASS"}',
            (
                '{"status":"PREVIEW_REQUIRED","entity_id":"narrator",'
                '"reason":"missing role voice"}'
            ),
            (
                '{"status":"AWAITING_SELECTION","entity_id":"narrator",'
                '"metadata_path":"selection.json","previews":[]}'
            ),
        )
    )
    monkeypatch.setattr(
        "arabic_short_drama.workflow.engine.subprocess.run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args=args,
            returncode=0,
            stdout=next(results),
            stderr="",
        ),
    )

    result = engine.continue_local()
    assert len(result["executed"]) == 2
    preview = engine.inspect().next_action
    assert preview is not None
    assert preview.kind == ActionKind.PROVIDER_ACTION
    assert "--preview-only" in preview.command
    assert preview.command[-4:-2] == ("--entity-id", "narrator")
    engine.execute_current(action_id=preview.action_id, allow_provider=True)

    review = engine.inspect().next_action
    assert review is not None
    assert review.kind == ActionKind.CODEX_WORK_ORDER
    assert review.inputs[0].endswith(
        "direct-production-design/references/voice-preview-review.md"
    )
    assert sum(path.endswith(".mp3") for path in review.inputs) == 3
    engine.complete_codex_action(
        action_id=review.action_id,
        result='{"arguments":[["--preview-index","2"]]}',
    )

    selection = engine.inspect().next_action
    assert selection is not None
    assert selection.kind == ActionKind.PROVIDER_ACTION
    assert selection.command[-2:] == ("--preview-index", "2")
    assert "--select-preview" in selection.command


def test_decision_events_are_bound_to_the_exact_input_digest(
    tmp_path: Path,
) -> None:
    unused_paths, task_dir = _project(tmp_path)
    append_event(
        task_dir,
        event="decision_approved",
        action_id="virtual-production.authorize-generation.segment-001",
        input_digest="old-digest",
    )

    events = load_events(task_dir)

    assert len(events) == 1
    assert events[0]["input_digest"] == "old-digest"
    assert not any(
        event["input_digest"] == "new-digest" for event in events
    )


def test_provider_authorization_is_single_use(tmp_path: Path) -> None:
    paths, task_dir = _project(tmp_path)
    approval = append_event(
        task_dir,
        event="decision_approved",
        action_id="virtual-production.authorize-generation.segment-001",
        input_digest="digest",
    )
    context = WorkflowContext(paths, task_dir)
    assert context.decision(
        "virtual-production.authorize-generation.segment-001", "digest"
    ) == approval

    append_event(
        task_dir,
        event="provider_authorization_consumed",
        action_id="virtual-production.authorize-generation.segment-001",
        input_digest="digest",
        payload={"authorization_event_id": approval["event_id"]},
    )
    context = WorkflowContext(paths, task_dir)

    assert context.decision(
        "virtual-production.authorize-generation.segment-001", "digest"
    ) is None


def test_gate_summary_excludes_creative_source_text() -> None:
    compact = _compact_gate_details(
        {
            "status": "PASS",
            "story": "a very long creative source",
            "story_title": "title",
            "segment_count": 10,
            "speech_rate_gate": {"status": "PASS"},
        }
    )

    assert compact == {
        "status": "PASS",
        "segment_count": 10,
        "speech_rate_gate": {"status": "PASS"},
    }


def test_registry_loads_the_fixed_department_owned_stage_order() -> None:
    assert tuple(driver.stage_id for driver in DEPARTMENT_STAGE_DRIVERS) == STAGE_IDS
    assert tuple(item.driver_path for item in STAGE_REGISTRATIONS) == (
        "skills/screenplay-writer/workflow.py",
        "skills/direct-production-design/workflow.py",
        "skills/previsualize-cinematography/workflow.py",
        "skills/virtual-production/workflow.py",
        "skills/video-review/workflow.py",
        "skills/finish-postproduction/workflow.py",
    )


def test_registry_fails_without_searching_for_a_missing_driver(
    tmp_path: Path,
) -> None:
    with pytest.raises(StageRegistryError, match="Missing screenplay stage driver"):
        load_stage_drivers(tmp_path)
