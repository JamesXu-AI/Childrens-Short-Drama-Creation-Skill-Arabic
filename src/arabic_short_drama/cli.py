"""Project-level validation entry point."""

from __future__ import annotations

import argparse
import subprocess
import sys

from arabic_short_drama.core.paths import ProjectPaths
from arabic_short_drama.workflow.cli import main as workflow_main


def _validate_repository() -> int:
    paths = ProjectPaths.resolve()
    command = [
        sys.executable,
        str(paths.repository_root / "scripts" / "validate_repository.py"),
    ]
    return subprocess.run(command, cwd=paths.repository_root, check=False).returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="arabic-short-drama",
        description="Operate the Arabic short-drama production workflow.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate-repository")
    workflow = commands.add_parser("workflow")
    workflow.add_argument("arguments", nargs=argparse.REMAINDER)
    values = list(sys.argv[1:] if argv is None else argv)
    if values and values[0] == "workflow":
        return workflow_main(values[1:])
    args = parser.parse_args(values)
    if args.command == "validate-repository":
        return _validate_repository()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
