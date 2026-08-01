"""Command-line control plane for starting and resuming production tasks."""

from __future__ import annotations

import argparse
import json
from typing import Any

from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.workflow.engine import (
    WorkflowEngine,
    WorkflowError,
    initialize_task_dir,
)


def _task_arguments(parser: argparse.ArgumentParser) -> None:
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--task")
    selection.add_argument("--task-dir")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arabic-short-drama workflow",
        description="Inspect and advance the deterministic production workflow.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    initialize = commands.add_parser("init")
    initialize.add_argument("--task", required=True)
    for name in ("status", "next", "continue"):
        command = commands.add_parser(name)
        _task_arguments(command)
    execute = commands.add_parser("execute")
    _task_arguments(execute)
    execute.add_argument("--action-id")
    execute.add_argument("--allow-provider", action="store_true")
    complete = commands.add_parser("complete")
    _task_arguments(complete)
    complete.add_argument("--action-id")
    complete.add_argument("--result", required=True)
    for name in ("approve", "reject"):
        decision = commands.add_parser(name)
        _task_arguments(decision)
        decision.add_argument("--action-id")
        decision.add_argument("--reason")
    return parser


def _engine(args: argparse.Namespace) -> WorkflowEngine:
    return WorkflowEngine.resolve(
        task=getattr(args, "task", None),
        task_dir=getattr(args, "task_dir", None),
    )


def _print(value: dict[str, Any]) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "init":
            paths = ProjectPaths.resolve()
            task_dir = initialize_task_dir(paths, task=args.task)
            engine = WorkflowEngine(project_paths=paths, task_dir=task_dir)
            _print(engine.inspect().to_dict())
            return 0
        engine = _engine(args)
        if args.command in {"status", "next"}:
            _print(engine.inspect().to_dict())
        elif args.command == "continue":
            _print(engine.continue_local())
        elif args.command == "execute":
            result = engine.execute_current(
                action_id=args.action_id,
                allow_provider=args.allow_provider,
            )
            _print({"execution": result, "snapshot": engine.inspect().to_dict()})
        elif args.command == "complete":
            event = engine.complete_codex_action(
                result=args.result,
                action_id=args.action_id,
            )
            _print({"event": event, "snapshot": engine.inspect().to_dict()})
        elif args.command in {"approve", "reject"}:
            event = engine.decide(
                approved=args.command == "approve",
                action_id=args.action_id,
                reason=args.reason,
            )
            _print({"event": event, "snapshot": engine.inspect().to_dict()})
        else:  # pragma: no cover - argparse owns this branch
            raise WorkflowError(f"Unknown workflow command: {args.command}")
    except WorkflowError as exc:
        _print({"status": "FAIL", "error": str(exc)})
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
