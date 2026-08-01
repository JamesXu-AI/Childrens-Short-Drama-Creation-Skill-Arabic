from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from arabic_short_drama.core.contract_ids import (
    DUBBING_CANDIDATE_VOICE_GATES_CONTRACT,
)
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
        details={"status": "PASS", "narration_mode": "non_narration"},
    )


def _narration_gate(name: str, command: tuple[str, ...]) -> GateResult:
    return GateResult(
        name=name,
        status="PASS",
        command=command,
        exit_code=0,
        details={"status": "PASS", "narration_mode": "narration"},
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
        gate_executor=_narration_gate,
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


def test_screenplay_authoring_action_reads_narration_form_prompt(
    tmp_path: Path,
) -> None:
    paths, task_dir = _project(tmp_path)
    (task_dir / "story.md").write_text("validated story", encoding="utf-8")
    engine = WorkflowEngine(
        project_paths=paths,
        task_dir=task_dir,
        gate_executor=_narration_gate,
        stage_drivers=DEPARTMENT_STAGE_DRIVERS,
    )

    snapshot = engine.inspect()

    assert snapshot.next_action is not None
    assert snapshot.next_action.action_id == "screenplay.author-screenplay"
    assert snapshot.next_action.inputs[0].endswith("story.md")
    assert snapshot.next_action.inputs[1].endswith(
        "screenplay-writer/references/prompts/"
        "story_to_narration_screenplay_gen.md"
    )
    assert snapshot.next_action.inputs[2].endswith(
        "screenplay-writer/references/screenplay-segment-contract.md"
    )
    assert "characters perform the drama silently" in snapshot.next_action.summary


def test_screenplay_authoring_routes_non_narration_to_dialogue_prompt(
    tmp_path: Path,
) -> None:
    paths, task_dir = _project(tmp_path)
    (task_dir / "story.md").write_text("validated story", encoding="utf-8")
    screenplay_stage = next(
        driver
        for driver in DEPARTMENT_STAGE_DRIVERS
        if driver.stage_id == "screenplay"
    )

    assessment = screenplay_stage.assess(
        WorkflowContext(paths, task_dir, gate_executor=_pass_gate)
    )

    assert assessment.next_action is not None
    assert assessment.next_action.inputs[1].endswith(
        "screenplay-writer/references/prompts/"
        "story_to_character_dialogue_screenplay_gen.md"
    )
    assert "character-dialogue screenplay prompt" in (
        assessment.next_action.summary
    )


def test_screenplay_refuses_to_guess_when_story_gate_omits_mode(
    tmp_path: Path,
) -> None:
    paths, task_dir = _project(tmp_path)
    (task_dir / "story.md").write_text("validated story", encoding="utf-8")
    screenplay_stage = next(
        driver
        for driver in DEPARTMENT_STAGE_DRIVERS
        if driver.stage_id == "screenplay"
    )

    def _missing_mode(name: str, command: tuple[str, ...]) -> GateResult:
        return GateResult(
            name=name,
            status="PASS",
            command=command,
            exit_code=0,
            details={"status": "PASS"},
        )

    assessment = screenplay_stage.assess(
        WorkflowContext(paths, task_dir, gate_executor=_missing_mode)
    )

    assert assessment.reason_code == "STORY_GATE_EVIDENCE_INVALID"
    assert assessment.state == WorkflowState.FAILED


def test_storyboard_authoring_action_reads_narration_direction_contract(
    tmp_path: Path,
) -> None:
    paths, task_dir = _project(tmp_path)
    screenplay = task_dir / "screenplay-writer" / "screenplay.md"
    screenplay.parent.mkdir()
    screenplay.write_text("released screenplay", encoding="utf-8")
    plan = task_dir / "direct-production-design" / "production-design-plan.json"
    plan.parent.mkdir()
    plan.write_text("{}", encoding="utf-8")
    catalog = paths.shared_assets_root / "assets.json"
    catalog.parent.mkdir(parents=True)
    catalog.write_text("{}", encoding="utf-8")
    storyboard_stage = next(
        driver
        for driver in DEPARTMENT_STAGE_DRIVERS
        if driver.stage_id == "storyboard"
    )

    assessment = storyboard_stage.assess(WorkflowContext(paths, task_dir))

    assert assessment.next_action is not None
    assert assessment.next_action.action_id == "storyboard.author"
    assert assessment.next_action.inputs[0].endswith(
        "previsualize-cinematography/references/storyboard-contract.md"
    )
    assert "silent visual drama" in assessment.next_action.summary


def test_narration_generation_prompts_require_visual_dramatic_adaptation() -> None:
    screenplay_prompt = (
        REPOSITORY_ROOT
        / "skills/screenplay-writer/references/prompts/"
        / "story_to_narration_screenplay_gen.md"
    ).read_text(encoding="utf-8")
    normalized_screenplay_prompt = " ".join(screenplay_prompt.split())
    narration_review = (
        REPOSITORY_ROOT
        / "skills/screenplay-writer/references/prompts/"
        / "narration_dramaturgy_review.md"
    ).read_text(encoding="utf-8")
    storyboard_contract = (
        REPOSITORY_ROOT
        / "skills/previsualize-cinematography/references/storyboard-contract.md"
    ).read_text(encoding="utf-8")
    normalized_storyboard_contract = " ".join(storyboard_contract.split())

    assert "Do not treat narration as character dialogue" in (
        normalized_screenplay_prompt
    )
    assert "Build the silent visual drama" in normalized_screenplay_prompt
    assert "causal_information_order" in narration_review
    assert "arabic_oral_naturalness" in narration_review
    assert "direct a narration-led film rather than dialogue coverage" in (
        normalized_storyboard_contract
    )
    assert "must not make characters mime the narrator's words" in (
        normalized_storyboard_contract
    )


def test_narration_screenplay_requires_independent_review_before_release(
    tmp_path: Path,
) -> None:
    paths, task_dir = _project(tmp_path)
    (task_dir / "story.md").write_text("validated story", encoding="utf-8")
    screenplay = task_dir / "screenplay-writer" / "screenplay.md"
    screenplay.parent.mkdir()
    screenplay.write_text("schema-valid narration", encoding="utf-8")
    screenplay_stage = next(
        driver
        for driver in DEPARTMENT_STAGE_DRIVERS
        if driver.stage_id == "screenplay"
    )

    assessment = screenplay_stage.assess(
        WorkflowContext(paths, task_dir, gate_executor=_narration_gate)
    )

    assert assessment.state == WorkflowState.WAITING_FOR_CODEX
    assert assessment.reason_code == "NARRATION_DRAMATURGY_REVIEW_REQUIRED"
    assert assessment.next_action is not None
    assert assessment.next_action.action_id == "screenplay.review-narration"
    assert any(
        path.endswith("narration_dramaturgy_review.md")
        for path in assessment.next_action.inputs
    )

    receipt = {
        "result": "APPROVED",
        "story_fidelity": "PASS",
        "causal_information_order": "PASS",
        "line_visual_beat_function": "PASS",
        "arabic_oral_naturalness": "PASS",
        "narrator_perspective_and_arc": "PASS",
        "nonredundancy_and_speakability": "PASS",
    }
    append_event(
        task_dir,
        event="codex_action_completed",
        action_id=assessment.next_action.action_id,
        input_digest=assessment.next_action.input_digest,
        payload={"result": json.dumps(receipt)},
    )

    released = screenplay_stage.assess(
        WorkflowContext(paths, task_dir, gate_executor=_narration_gate)
    )
    assert released.state == WorkflowState.PASSED
    assert released.details["narration_dramaturgy_review"] == "APPROVED"


def test_non_narration_screenplay_bypasses_narration_review(
    tmp_path: Path,
) -> None:
    paths, task_dir = _project(tmp_path)
    (task_dir / "story.md").write_text("validated story", encoding="utf-8")
    screenplay = task_dir / "screenplay-writer" / "screenplay.md"
    screenplay.parent.mkdir()
    screenplay.write_text("schema-valid character dialogue", encoding="utf-8")
    screenplay_stage = next(
        driver
        for driver in DEPARTMENT_STAGE_DRIVERS
        if driver.stage_id == "screenplay"
    )

    assessment = screenplay_stage.assess(
        WorkflowContext(paths, task_dir, gate_executor=_pass_gate)
    )

    assert assessment.state == WorkflowState.PASSED
    assert assessment.next_action is None


def test_narration_review_failure_routes_same_screenplay_to_revision(
    tmp_path: Path,
) -> None:
    paths, task_dir = _project(tmp_path)
    (task_dir / "story.md").write_text("validated story", encoding="utf-8")
    screenplay = task_dir / "screenplay-writer" / "screenplay.md"
    screenplay.parent.mkdir()
    screenplay.write_text("schema-valid narration", encoding="utf-8")
    screenplay_stage = next(
        driver
        for driver in DEPARTMENT_STAGE_DRIVERS
        if driver.stage_id == "screenplay"
    )
    first = screenplay_stage.assess(
        WorkflowContext(paths, task_dir, gate_executor=_narration_gate)
    )
    assert first.next_action is not None
    receipt = {
        "result": "REVISE",
        "story_fidelity": "PASS",
        "causal_information_order": "FAIL",
        "line_visual_beat_function": "PASS",
        "arabic_oral_naturalness": "PASS",
        "narrator_perspective_and_arc": "PASS",
        "nonredundancy_and_speakability": "PASS",
    }
    append_event(
        task_dir,
        event="codex_action_completed",
        action_id=first.next_action.action_id,
        input_digest=first.next_action.input_digest,
        payload={"result": json.dumps(receipt)},
    )

    revision = screenplay_stage.assess(
        WorkflowContext(paths, task_dir, gate_executor=_narration_gate)
    )
    assert revision.reason_code == "NARRATION_DRAMATURGY_REVISION_REQUIRED"
    assert revision.next_action is not None
    assert revision.next_action.outputs == (
        "workspace/tasks/story-one/screenplay-writer/screenplay.md",
    )
    assert revision.next_action.metadata["forbid_narration_sidecar"] is True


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


def test_generated_visual_review_carries_semantic_reuse_decisions(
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
            (
                '{"status":"REVIEW_REQUIRED","candidates":['
                '{"target_asset_id":"location","existing_candidates":['
                '{"source_asset_id":"old-location"}]},'
                '{"target_asset_id":"hero","existing_candidates":[]}]} '
            ),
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
    semantic_review = engine.inspect().next_action
    assert semantic_review is not None
    engine.complete_codex_action(
        action_id=semantic_review.action_id,
        result=(
            '{"arguments":['
            '["--codex-reuse-asset","location=old-location"],'
            '["--codex-regenerate-visual-asset","hero"]]}'
        ),
    )
    build = engine.inspect().next_action
    assert build is not None
    engine.execute_current(action_id=build.action_id, allow_provider=True)

    visual_review = engine.inspect().next_action
    assert visual_review is not None
    engine.complete_codex_action(
        action_id=visual_review.action_id,
        result=(
            '{"arguments":['
            '["--codex-accept-generated-visual-asset","hero"]]}'
        ),
    )

    apply_review = engine.inspect().next_action
    assert apply_review is not None
    assert apply_review.command[-4:] == (
        "--codex-reuse-asset",
        "location=old-location",
        "--codex-accept-generated-visual-asset",
        "hero",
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
    storyboard = task_dir / "previsualize-cinematography" / "storyboard.md"
    storyboard.parent.mkdir()
    storyboard.write_text("storyboard", encoding="utf-8")
    casting = task_dir / "dubbing" / "voice-casting.json"
    casting.parent.mkdir()
    casting.write_text("{}", encoding="utf-8")
    dubbing_driver = next(
        driver for driver in DEPARTMENT_STAGE_DRIVERS if driver.stage_id == "dubbing"
    )
    monkeypatch.setitem(
        dubbing_driver.assess.__globals__,
        "storyboard_segment_rows",
        lambda _task_dir: [],
    )

    engine = WorkflowEngine(
        project_paths=paths,
        task_dir=task_dir,
        gate_executor=_pass_gate,
        stage_drivers=(dubbing_driver,),
    )
    results = iter(
        (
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
    assert len(result["executed"]) == 1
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
        "dubbing/references/voice-preview-review.md"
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
    assert STAGE_IDS == (
        "screenplay",
        "production-design",
        "storyboard",
        "virtual-production",
        "picture-review",
        "dubbing",
        "audio-review",
        "finish-postproduction",
    )
    assert tuple(driver.stage_id for driver in DEPARTMENT_STAGE_DRIVERS) == STAGE_IDS
    assert tuple(item.driver_path for item in STAGE_REGISTRATIONS) == (
        "skills/screenplay-writer/workflow.py",
        "skills/direct-production-design/workflow.py",
        "skills/previsualize-cinematography/workflow.py",
        "skills/virtual-production/workflow.py",
        "skills/video-review/workflow.py",
        "skills/dubbing/workflow.py",
        "skills/video-review/workflow.py",
        "skills/finish-postproduction/workflow.py",
    )


def test_dubbing_candidate_decision_accepts_only_bounded_result() -> None:
    dubbing_stage = next(
        driver
        for driver in DEPARTMENT_STAGE_DRIVERS
        if driver.stage_id == "dubbing"
    )
    candidate_decision = dubbing_stage._candidate_dubbing.__globals__[
        "_candidate_decision"
    ]
    selected = {
        "result": "SELECTED",
        "candidate_index": 2,
        "reviewed_candidate_indices": [0, 1, 2],
        "normal_speed_review_seconds": 44.0,
        "approved_reference_compared": True,
        "adjacent_continuity_compared": True,
    }
    no_candidate = dict(selected)
    no_candidate.update(
        result="NO_ACCEPTABLE_CANDIDATE",
        candidate_index=None,
    )

    assert candidate_decision(
        {"payload": {"result": json.dumps(selected)}},
        eligible_indices=(1, 2),
        minimum_review_seconds=40.0,
    ) == 2
    assert candidate_decision(
        {"payload": {"result": json.dumps(no_candidate)}},
        eligible_indices=(),
        minimum_review_seconds=40.0,
    ) is None
    selected["candidate_index"] = 0
    with pytest.raises(ValueError, match="acoustically eligible"):
        candidate_decision(
            {"payload": {"result": json.dumps(selected)}},
            eligible_indices=(1, 2),
            minimum_review_seconds=40.0,
        )
    selected["candidate_index"] = 2
    selected["normal_speed_review_seconds"] = 39.0
    with pytest.raises(ValueError, match="playback evidence"):
        candidate_decision(
            {"payload": {"result": json.dumps(selected)}},
            eligible_indices=(1, 2),
            minimum_review_seconds=40.0,
        )


def test_audio_review_no_issues_requires_complete_playback_receipt() -> None:
    audio_stage = next(
        driver
        for driver in DEPARTMENT_STAGE_DRIVERS
        if driver.stage_id == "audio-review"
    )
    audio_review_decision = audio_stage.assess.__globals__[
        "_audio_review_decision"
    ]
    receipt = {
        "result": "NO_ISSUES",
        "listen_without_picture_passes": 1,
        "watch_with_picture_passes": 2,
        "normal_speed_review_seconds": 33.0,
        "approved_reference_compared": True,
        "full_film_continuity_compared": True,
    }

    assert audio_review_decision(
        {"payload": {"result": json.dumps(receipt)}},
        minimum_review_seconds=33.0,
    )
    receipt["normal_speed_review_seconds"] = 12.0
    with pytest.raises(ValueError, match="listening evidence"):
        audio_review_decision(
            {"payload": {"result": json.dumps(receipt)}},
            minimum_review_seconds=33.0,
        )


def test_initial_dubbing_direction_requires_fresh_unique_cues() -> None:
    dubbing_stage = next(
        driver
        for driver in DEPARTMENT_STAGE_DRIVERS
        if driver.stage_id == "dubbing"
    )
    workflow_globals = dubbing_stage._candidate_dubbing.__globals__
    review_arguments = workflow_globals["_review_arguments"]
    initial_flags = workflow_globals["INITIAL_REVIEWED_FLAGS"]

    assert review_arguments(
        {
            "payload": {
                "result": (
                    '{"arguments":['
                    '["--reviewed-cue-window","L-001=0.4,4.8"],'
                    '["--reviewed-cue-speed","L-001=0.96"],'
                    '["--reviewed-cue-stability","L-001=0.66"],'
                    '["--reviewed-cue-style","L-001=0.18"]]}'
                )
            }
        },
        allowed_flags=initial_flags,
        required_line_ids=("L-001",),
    ) == (
        "--reviewed-cue-window",
        "L-001=0.4,4.8",
        "--reviewed-cue-speed",
        "L-001=0.96",
        "--reviewed-cue-stability",
        "L-001=0.66",
        "--reviewed-cue-style",
        "L-001=0.18",
    )
    with pytest.raises(ValueError, match="window, speed, stability, and style"):
        review_arguments(
            {
                "payload": {
                    "result": (
                        '{"arguments":['
                        '["--reviewed-cue-speed","L-001=0.96"]]}'
                    )
                }
            },
            allowed_flags=initial_flags,
            required_line_ids=("L-001",),
        )
    with pytest.raises(ValueError, match="unique allowed flag and line ID"):
        review_arguments(
            {
                "payload": {
                    "result": (
                        '{"arguments":[["--reviewed-cue-seed","L-001=17"]]}'
                    )
                }
            },
            allowed_flags=initial_flags,
            required_line_ids=("L-001",),
        )
    with pytest.raises(ValueError, match="unique allowed flag and line ID"):
        review_arguments(
            {
                "payload": {
                    "result": (
                        '{"arguments":['
                        '["--reviewed-cue-speed","L-001=0.96"],'
                        '["--reviewed-cue-speed","L-001=1.02"]]}'
                    )
                }
            },
            allowed_flags=initial_flags,
            required_line_ids=("L-001",),
        )


def test_dubbing_direction_must_cover_every_storyboard_line() -> None:
    dubbing_stage = next(
        driver
        for driver in DEPARTMENT_STAGE_DRIVERS
        if driver.stage_id == "dubbing"
    )
    workflow_globals = dubbing_stage._candidate_dubbing.__globals__
    review_arguments = workflow_globals["_review_arguments"]
    with pytest.raises(ValueError, match="every required line"):
        review_arguments(
            {
                "payload": {
                    "result": (
                        '{"arguments":['
                        '["--reviewed-cue-window","L-001=0.4,4.8"],'
                        '["--reviewed-cue-speed","L-001=0.96"],'
                        '["--reviewed-cue-stability","L-001=0.66"],'
                        '["--reviewed-cue-style","L-001=0.18"]]}'
                    )
                }
            },
            allowed_flags=workflow_globals["INITIAL_REVIEWED_FLAGS"],
            required_line_ids=("L-001", "L-002"),
        )


def test_candidate_gate_manifest_defines_exact_eligible_set(
    tmp_path: Path,
) -> None:
    dubbing_stage = next(
        driver
        for driver in DEPARTMENT_STAGE_DRIVERS
        if driver.stage_id == "dubbing"
    )
    gate_indices = dubbing_stage._candidate_dubbing.__globals__[
        "_candidate_gate_indices"
    ]
    manifest = {
        "contract": DUBBING_CANDIDATE_VOICE_GATES_CONTRACT,
        "segment_id": "segment-001",
        "candidate_count": 3,
        "eligible_candidate_indices": [0, 2],
        "candidates": [
            {
                "candidate_index": 0,
                "status": "PASS",
                "blocks_selection": False,
                "voice_identity_gate": {},
            },
            {
                "candidate_index": 1,
                "status": "FAIL",
                "blocks_selection": True,
                "voice_identity_gate": {},
            },
            {
                "candidate_index": 2,
                "status": "PASS",
                "blocks_selection": False,
                "voice_identity_gate": {},
            },
        ],
    }
    path = tmp_path / "candidate-voice-gates.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")

    assert gate_indices(path, segment_id="segment-001") == (0, 2)
    manifest["eligible_candidate_indices"] = [0, 1, 2]
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="eligibility is inconsistent"):
        gate_indices(path, segment_id="segment-001")


def test_registry_fails_without_searching_for_a_missing_driver(
    tmp_path: Path,
) -> None:
    with pytest.raises(StageRegistryError, match="Missing screenplay stage driver"):
        load_stage_drivers(tmp_path)
