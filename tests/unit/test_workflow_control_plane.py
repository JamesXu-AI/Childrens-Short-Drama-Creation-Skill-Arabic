from __future__ import annotations

import json
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from arabic_short_drama.cli import build_parser
from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.workflow.decisions import load_events
from arabic_short_drama.workflow.engine import (
    ConfirmationClass,
    SkillWorkflow,
    WorkflowError,
    initialize_task_dir,
    resolve_task_dir,
)


def _project(tmp_path: Path) -> tuple[ProjectPaths, Path, Path]:
    (tmp_path / "pyproject.toml").write_text(
        "[project]\nname='arabic-short-drama'\n",
        encoding="utf-8",
    )
    task_dir = tmp_path / "workspace" / "tasks" / "story-one"
    task_dir.mkdir(parents=True)
    story = task_dir / "story.md"
    story.write_text("current authority", encoding="utf-8")
    provider_script = (
        tmp_path
        / "skills"
        / "virtual-production"
        / "scripts"
        / "preflight_segment.py"
    )
    provider_script.parent.mkdir(parents=True)
    provider_script.write_text("print('provider')\n", encoding="utf-8")
    return ProjectPaths(tmp_path, tmp_path / "workspace"), task_dir, story


def _provider_command() -> tuple[str, ...]:
    return (
        "./scripts/repo.py",
        "run",
        "skills/virtual-production/scripts/preflight_segment.py",
        "generate",
        "--segments",
        "segment-001",
    )


def test_task_resolution_uses_one_direct_task_without_recursive_search(
    tmp_path: Path,
) -> None:
    paths, task_dir, unused_story = _project(tmp_path)

    assert resolve_task_dir(paths) == task_dir
    second = paths.tasks_root / "story-two"
    second.mkdir()

    with pytest.raises(WorkflowError, match="Multiple tasks exist"):
        resolve_task_dir(paths)
    assert resolve_task_dir(paths, task="story-two") == second


def test_init_creates_only_the_task_boundary(tmp_path: Path) -> None:
    paths = ProjectPaths(tmp_path, tmp_path / "workspace")

    task_dir = initialize_task_dir(paths, task="new-story")

    assert task_dir.is_dir()
    assert list(task_dir.iterdir()) == []


def test_inspect_reports_no_model_inferred_stage(tmp_path: Path) -> None:
    paths, task_dir, unused_story = _project(tmp_path)
    workflow = SkillWorkflow(project_paths=paths, task_dir=task_dir)

    inspected = workflow.inspect()

    assert inspected["routing_owner"] == "SKILL.md"
    assert "current_stage" not in inspected
    assert "next_action" not in inspected


def test_cli_has_no_stage_router_or_automatic_continue() -> None:
    parser = build_parser()

    for removed in ("next", "status", "continue", "complete"):
        with pytest.raises(SystemExit):
            parser.parse_args(["workflow", removed])


def test_cli_preserves_the_exact_provider_command_after_separator() -> None:
    args = build_parser().parse_args(
        [
            "workflow",
            "execute",
            "--task",
            "story-one",
            "--action-id",
            "seedance.segment-001.attempt-0001",
            "--input",
            "workspace/tasks/story-one/story.md",
            "--allow-provider",
            "--",
            *_provider_command(),
        ]
    )

    assert args.allow_provider is True
    assert tuple(args.provider_command) in {
        _provider_command(),
        ("--", *_provider_command()),
    }


def test_action_fingerprint_changes_with_input_or_command(tmp_path: Path) -> None:
    paths, task_dir, story = _project(tmp_path)
    workflow = SkillWorkflow(project_paths=paths, task_dir=task_dir)
    first = workflow.bind(
        action_id="seedance.segment-001.attempt-0001",
        confirmation_class=ConfirmationClass.PROVIDER,
        inputs=[story],
        command=_provider_command(),
    )

    story.write_text("changed authority", encoding="utf-8")
    changed_input = workflow.bind(
        action_id=first.action_id,
        confirmation_class=ConfirmationClass.PROVIDER,
        inputs=[story],
        command=_provider_command(),
    )
    changed_command = workflow.bind(
        action_id=first.action_id,
        confirmation_class=ConfirmationClass.PROVIDER,
        inputs=[story],
        command=(*_provider_command(), "--retry"),
    )

    assert changed_input.input_digest != first.input_digest
    assert changed_input.action_digest != first.action_digest
    assert changed_command.command_digest != changed_input.command_digest
    assert changed_command.action_digest != changed_input.action_digest


def test_human_decision_is_bound_to_exact_inputs_and_class(tmp_path: Path) -> None:
    paths, task_dir, story = _project(tmp_path)
    workflow = SkillWorkflow(project_paths=paths, task_dir=task_dir)
    binding = workflow.bind(
        action_id="release.picture.segment-001",
        confirmation_class=ConfirmationClass.RELEASE,
        inputs=[story],
    )

    workflow.decide(approved=True, binding=binding)

    assert workflow.inspect(binding)["decision"] == "approved"
    story.write_text("new release authority", encoding="utf-8")
    stale = workflow.bind(
        action_id=binding.action_id,
        confirmation_class=ConfirmationClass.RELEASE,
        inputs=[story],
    )
    assert workflow.inspect(stale)["decision"] == "unrecorded"


def test_rejection_is_reported_without_selecting_a_next_stage(tmp_path: Path) -> None:
    paths, task_dir, story = _project(tmp_path)
    workflow = SkillWorkflow(project_paths=paths, task_dir=task_dir)
    binding = workflow.bind(
        action_id="creative.character-look",
        confirmation_class=ConfirmationClass.CREATIVE,
        inputs=[story],
    )

    workflow.decide(approved=False, binding=binding)
    state = workflow.inspect(binding)

    assert state["decision"] == "rejected"
    assert "next_action" not in state


def test_provider_authorization_is_single_use(tmp_path: Path) -> None:
    paths, task_dir, story = _project(tmp_path)
    calls: list[list[str]] = []

    def runner(command: list[str], **unused_kwargs: object):
        calls.append(command)
        return subprocess.CompletedProcess(
            command,
            0,
            stdout='{"status":"PASS"}',
            stderr="",
        )

    workflow = SkillWorkflow(
        project_paths=paths,
        task_dir=task_dir,
        command_runner=runner,
    )
    binding = workflow.bind(
        action_id="seedance.segment-001.attempt-0001",
        confirmation_class=ConfirmationClass.PROVIDER,
        inputs=[story],
        command=_provider_command(),
    )
    workflow.decide(approved=True, binding=binding)

    result = workflow.execute_provider(binding=binding, allow_provider=True)

    assert result["output"] == {"status": "PASS"}
    assert calls == [list(_provider_command())]
    assert workflow.inspect(binding)["authorization_consumed"] is True
    with pytest.raises(WorkflowError, match="already consumed"):
        workflow.execute_provider(binding=binding, allow_provider=True)
    with pytest.raises(WorkflowError, match="new attempt action ID"):
        workflow.decide(approved=True, binding=binding)
    assert len(calls) == 1


def test_concurrent_provider_execution_claims_one_attempt(tmp_path: Path) -> None:
    paths, task_dir, story = _project(tmp_path)
    calls: list[list[str]] = []
    call_lock = threading.Lock()
    start = threading.Barrier(2)

    def runner(command: list[str], **unused_kwargs: object):
        with call_lock:
            calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="{}", stderr="")

    workflow = SkillWorkflow(
        project_paths=paths,
        task_dir=task_dir,
        command_runner=runner,
    )
    binding = workflow.bind(
        action_id="seedance.segment-001.attempt-0001",
        confirmation_class=ConfirmationClass.PROVIDER,
        inputs=[story],
        command=_provider_command(),
    )
    workflow.decide(approved=True, binding=binding)

    def execute() -> str:
        start.wait(timeout=2)
        try:
            workflow.execute_provider(binding=binding, allow_provider=True)
        except WorkflowError:
            return "blocked"
        return "executed"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _index: execute(), range(2)))

    assert sorted(outcomes) == ["blocked", "executed"]
    assert calls == [list(_provider_command())]


def test_provider_failure_consumes_approval_without_persisting_output(
    tmp_path: Path,
) -> None:
    paths, task_dir, story = _project(tmp_path)
    secret_output = "creative prompt text must not enter events"

    def runner(command: list[str], **unused_kwargs: object):
        return subprocess.CompletedProcess(
            command,
            2,
            stdout=secret_output,
            stderr="provider failed",
        )

    workflow = SkillWorkflow(
        project_paths=paths,
        task_dir=task_dir,
        command_runner=runner,
    )
    binding = workflow.bind(
        action_id="seedance.segment-001.attempt-0001",
        confirmation_class=ConfirmationClass.PROVIDER,
        inputs=[story],
        command=_provider_command(),
    )
    workflow.decide(approved=True, binding=binding)

    with pytest.raises(WorkflowError, match="Provider action failed"):
        workflow.execute_provider(binding=binding, allow_provider=True)

    encoded_events = json.dumps(load_events(task_dir), ensure_ascii=False)
    assert secret_output not in encoded_events
    assert "--segments" not in encoded_events
    assert workflow.inspect(binding)["authorization_consumed"] is True


def test_provider_execution_requires_exact_approval(tmp_path: Path) -> None:
    paths, task_dir, story = _project(tmp_path)
    workflow = SkillWorkflow(project_paths=paths, task_dir=task_dir)
    binding = workflow.bind(
        action_id="seedance.segment-001.attempt-0001",
        confirmation_class=ConfirmationClass.PROVIDER,
        inputs=[story],
        command=_provider_command(),
    )

    with pytest.raises(WorkflowError, match="explicit --allow-provider"):
        workflow.execute_provider(binding=binding, allow_provider=False)
    with pytest.raises(WorkflowError, match="no current approval"):
        workflow.execute_provider(binding=binding, allow_provider=True)


def test_provider_command_must_use_a_department_script(tmp_path: Path) -> None:
    paths, task_dir, story = _project(tmp_path)
    workflow = SkillWorkflow(project_paths=paths, task_dir=task_dir)

    with pytest.raises(WorkflowError, match="repo.py run"):
        workflow.bind(
            action_id="provider.bad-command",
            confirmation_class=ConfirmationClass.PROVIDER,
            inputs=[story],
            command=("python", "unsafe.py"),
        )
    with pytest.raises(WorkflowError, match="Only provider confirmations"):
        workflow.bind(
            action_id="release.bad-command",
            confirmation_class=ConfirmationClass.RELEASE,
            inputs=[story],
            command=_provider_command(),
        )


def test_action_inputs_must_be_direct_repository_files(tmp_path: Path) -> None:
    paths, task_dir, unused_story = _project(tmp_path)
    workflow = SkillWorkflow(project_paths=paths, task_dir=task_dir)
    outside = tmp_path.parent / "outside-authority.txt"
    outside.write_text("outside", encoding="utf-8")

    try:
        with pytest.raises(WorkflowError, match="escapes the repository"):
            workflow.bind(
                action_id="release.outside",
                confirmation_class=ConfirmationClass.RELEASE,
                inputs=[outside],
            )
    finally:
        outside.unlink()
