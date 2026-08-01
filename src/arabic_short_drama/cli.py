"""Single command-line entrypoint for repository and workflow operations."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from typing import Any

from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.workflow.engine import (
    ConfirmationClass,
    SkillWorkflow,
    WorkflowError,
    initialize_task_dir,
)


def _task_arguments(parser: argparse.ArgumentParser) -> None:
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--task")
    selection.add_argument("--task-dir")


def _binding_arguments(
    parser: argparse.ArgumentParser, *, include_confirmation_class: bool
) -> None:
    _task_arguments(parser)
    parser.add_argument("--action-id", required=True)
    if include_confirmation_class:
        parser.add_argument(
            "--confirmation-class",
            required=True,
            choices=[item.value for item in ConfirmationClass],
        )
    parser.add_argument("--input", action="append", default=[])
    parser.add_argument("provider_command", nargs=argparse.REMAINDER)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arabic-short-drama",
        description="Operate the Skill-led Arabic short-drama production system.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate-repository")
    workflow = commands.add_parser(
        "workflow",
        help="Protect human decisions and Provider calls; SKILL.md owns routing.",
    )
    workflow_commands = workflow.add_subparsers(dest="workflow_command", required=True)
    initialize = workflow_commands.add_parser("init")
    initialize.add_argument("--task", required=True)
    inspect = workflow_commands.add_parser("inspect")
    _task_arguments(inspect)
    check = workflow_commands.add_parser("check")
    _binding_arguments(check, include_confirmation_class=True)
    for name in ("approve", "reject"):
        decision = workflow_commands.add_parser(name)
        _binding_arguments(decision, include_confirmation_class=True)
    execute = workflow_commands.add_parser("execute")
    _binding_arguments(execute, include_confirmation_class=False)
    execute.add_argument("--allow-provider", action="store_true")
    return parser


def _validate_repository() -> int:
    paths = ProjectPaths.resolve()
    command = [
        sys.executable,
        str(paths.repository_root / "scripts" / "validate_repository.py"),
    ]
    return subprocess.run(command, cwd=paths.repository_root, check=False).returncode


def _workflow(args: argparse.Namespace) -> SkillWorkflow:
    return SkillWorkflow.resolve(
        task=getattr(args, "task", None),
        task_dir=getattr(args, "task_dir", None),
    )


def _provider_command(args: argparse.Namespace) -> tuple[str, ...]:
    values = tuple(getattr(args, "provider_command", ()) or ())
    return values[1:] if values[:1] == ("--",) else values


def _binding(
    workflow: SkillWorkflow,
    args: argparse.Namespace,
    *,
    confirmation_class: str | None = None,
):
    return workflow.bind(
        action_id=args.action_id,
        confirmation_class=(
            confirmation_class
            if confirmation_class is not None
            else args.confirmation_class
        ),
        inputs=args.input,
        command=_provider_command(args),
    )


def _print(value: dict[str, Any]) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def _run_workflow(args: argparse.Namespace) -> int:
    if args.workflow_command == "init":
        paths = ProjectPaths.resolve()
        task_dir = initialize_task_dir(paths, task=args.task)
        _print(SkillWorkflow(project_paths=paths, task_dir=task_dir).inspect())
        return 0
    workflow = _workflow(args)
    if args.workflow_command == "inspect":
        _print(workflow.inspect())
    elif args.workflow_command == "check":
        binding = _binding(workflow, args)
        _print(workflow.inspect(binding))
    elif args.workflow_command in {"approve", "reject"}:
        binding = _binding(workflow, args)
        event = workflow.decide(
            approved=args.workflow_command == "approve", binding=binding
        )
        _print({"event": event, "state": workflow.inspect(binding)})
    elif args.workflow_command == "execute":
        binding = _binding(
            workflow, args, confirmation_class=ConfirmationClass.PROVIDER.value
        )
        execution = workflow.execute_provider(
            binding=binding, allow_provider=args.allow_provider
        )
        _print({"execution": execution, "state": workflow.inspect(binding)})
    else:  # pragma: no cover - argparse owns this branch
        raise WorkflowError(f"Unknown workflow command: {args.workflow_command}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate-repository":
            return _validate_repository()
        if args.command == "workflow":
            return _run_workflow(args)
    except WorkflowError as exc:
        _print({"status": "FAIL", "error": str(exc)})
        return 1
    return 2  # pragma: no cover - argparse owns the command set


if __name__ == "__main__":
    raise SystemExit(main())
