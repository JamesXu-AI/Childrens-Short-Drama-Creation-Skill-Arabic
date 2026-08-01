#!/usr/bin/env python3
"""Single entry point for repository Python commands and environment setup."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
import venv
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
VENV_DIR = REPOSITORY_ROOT / ".venv"
CACHE_DIR = REPOSITORY_ROOT / ".cache"
STATE_FILE_NAME = ".narrated-fable-environment.json"
INSTALL_EXTRAS = ("dev", "providers")
INSTALL_DECLARATION_FILES = ("pyproject.toml", "setup.cfg")
REQUIRED_DISTRIBUTIONS = (
    "create-narrated-fable-drama",
    "faster-whisper",
    "numpy",
    "Pillow",
    "pytest",
    "ruff",
    "tos",
)
STATE_SCHEMA = 1

# Every process launched through this entry point inherits the same repository-
# local cache layout.  Keep these paths absolute so child processes may safely
# change their working directory without falling back to user or source trees.
CACHE_ENVIRONMENT = {
    "XDG_CACHE_HOME": (),
    "PIP_CACHE_DIR": ("pip",),
    "PYTHONPYCACHEPREFIX": ("pycache",),
    "RUFF_CACHE_DIR": ("ruff",),
    "HF_HOME": ("huggingface",),
    "TORCH_HOME": ("torch",),
    "NUMBA_CACHE_DIR": ("numba",),
    "TMPDIR": ("tmp",),
    "TEMP": ("tmp",),
    "TMP": ("tmp",),
}

PROBE_CODE = """
import importlib.metadata
import importlib.util
import json
import sys

names = json.loads(sys.argv[1])
versions = {}
for name in names:
    try:
        versions[name] = importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        versions[name] = None
spec = importlib.util.find_spec("narrated_fable_drama")
print(json.dumps({
    "module_origin": None if spec is None else spec.origin,
    "python": list(sys.version_info[:3]),
    "versions": versions,
}))
"""


class EnvironmentError(RuntimeError):
    """Raised when the managed environment cannot be prepared."""


def configure_runtime_cache(
    repository_root: Path = REPOSITORY_ROOT,
) -> dict[str, str]:
    """Route generated runtime caches into the repository's single cache root."""

    cache_root = (repository_root / ".cache").resolve()
    configured: dict[str, str] = {}
    for name, relative_parts in CACHE_ENVIRONMENT.items():
        path = cache_root.joinpath(*relative_parts)
        path.mkdir(parents=True, exist_ok=True)
        value = str(path)
        os.environ[name] = value
        configured[name] = value
    return configured


def managed_python(venv_dir: Path = VENV_DIR) -> Path:
    """Return the platform-specific interpreter path for a virtual environment."""

    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def dependency_fingerprint(repository_root: Path = REPOSITORY_ROOT) -> str:
    """Hash all declarations that determine the managed installation."""

    digest = hashlib.sha256()
    for relative_path in INSTALL_DECLARATION_FILES:
        path = repository_root / relative_path
        digest.update(relative_path.encode("utf-8"))
        digest.update(path.read_bytes() if path.is_file() else b"<missing>")
    digest.update(json.dumps(INSTALL_EXTRAS).encode("utf-8"))
    digest.update(str(STATE_SCHEMA).encode("ascii"))
    return digest.hexdigest()


def remove_source_egg_info(repository_root: Path = REPOSITORY_ROOT) -> list[Path]:
    """Remove generated package metadata from source-controlled locations."""

    removed: list[Path] = []
    for parent in (repository_root, repository_root / "src"):
        if not parent.is_dir():
            continue
        for path in sorted(parent.glob("*.egg-info")):
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink()
            removed.append(path)
    return removed


def _load_state(venv_dir: Path) -> dict[str, object] | None:
    state_path = venv_dir / STATE_FILE_NAME
    try:
        value = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _probe(python: Path) -> tuple[dict[str, object] | None, str | None]:
    result = subprocess.run(
        [
            str(python),
            "-c",
            PROBE_CODE,
            json.dumps(REQUIRED_DISTRIBUTIONS),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        return None, detail or f"probe exited with status {result.returncode}"
    try:
        value = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        return None, f"environment probe returned invalid JSON: {exc}"
    if not isinstance(value, dict):
        return None, "environment probe returned a non-object result"
    return value, None


def environment_status(
    repository_root: Path = REPOSITORY_ROOT,
    venv_dir: Path = VENV_DIR,
) -> tuple[bool, str]:
    """Return whether the managed environment matches this checkout."""

    python = managed_python(venv_dir)
    if not python.is_file():
        return False, f"managed interpreter is missing: {python}"

    state = _load_state(venv_dir)
    if state is None:
        return False, "environment state is missing or invalid"
    if state.get("schema") != STATE_SCHEMA:
        return False, "environment state schema changed"
    if state.get("repository_root") != str(repository_root.resolve()):
        return False, "editable installation belongs to another checkout"
    if state.get("dependency_fingerprint") != dependency_fingerprint(
        repository_root
    ):
        return False, "pyproject dependencies changed"

    probe, error = _probe(python)
    if probe is None:
        return False, f"managed interpreter probe failed: {error}"
    expected_origin = (
        repository_root / "src" / "narrated_fable_drama" / "__init__.py"
    ).resolve()
    origin_value = probe.get("module_origin")
    if not isinstance(origin_value, str):
        return False, "narrated_fable_drama is not importable"
    if Path(origin_value).resolve() != expected_origin:
        return False, "editable installation points outside this checkout"

    versions = probe.get("versions")
    if not isinstance(versions, dict):
        return False, "dependency probe did not return package versions"
    missing = [name for name in REQUIRED_DISTRIBUTIONS if not versions.get(name)]
    if missing:
        return False, "missing Python distributions: " + ", ".join(missing)
    return True, "managed environment is current"


@contextmanager
def _environment_lock(venv_dir: Path) -> Iterator[None]:
    venv_dir.mkdir(parents=True, exist_ok=True)
    lock_path = venv_dir / ".narrated-fable-environment.lock"
    with lock_path.open("w", encoding="utf-8") as lock_file:
        if os.name == "posix":
            import fcntl

            fcntl.flock(lock_file, fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "posix":
                fcntl.flock(lock_file, fcntl.LOCK_UN)


def _write_state(
    repository_root: Path,
    venv_dir: Path,
    probe: dict[str, object],
) -> None:
    state = {
        "schema": STATE_SCHEMA,
        "repository_root": str(repository_root.resolve()),
        "dependency_fingerprint": dependency_fingerprint(repository_root),
        "python": probe.get("python"),
        "versions": probe.get("versions"),
    }
    state_path = venv_dir / STATE_FILE_NAME
    temporary_path = state_path.with_suffix(".tmp")
    temporary_path.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(state_path)


def synchronize_environment(
    *,
    force: bool = False,
    repository_root: Path = REPOSITORY_ROOT,
    venv_dir: Path = VENV_DIR,
) -> Path:
    """Create or repair the repository-local virtual environment."""

    with _environment_lock(venv_dir):
        remove_source_egg_info(repository_root)
        current, reason = environment_status(repository_root, venv_dir)
        if current and not force:
            return managed_python(venv_dir)

        python = managed_python(venv_dir)
        if not python.is_file():
            print(f"Creating managed environment: {venv_dir}", file=sys.stderr)
            venv.EnvBuilder(with_pip=True).create(venv_dir)
        if not python.is_file():
            raise EnvironmentError(
                f"virtual environment did not create an interpreter at {python}"
            )

        extras = ",".join(INSTALL_EXTRAS)
        install_target = f"{repository_root}[{extras}]"
        print(f"Synchronizing managed environment ({reason})...", file=sys.stderr)
        result = subprocess.run(
            [
                str(python),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--editable",
                install_target,
            ],
            cwd=repository_root,
            check=False,
        )
        if result.returncode:
            raise EnvironmentError(
                "dependency synchronization failed; review pip output above"
            )

        probe, error = _probe(python)
        if probe is None:
            raise EnvironmentError(f"installed environment probe failed: {error}")
        _write_state(repository_root, venv_dir, probe)
        current, reason = environment_status(repository_root, venv_dir)
        if not current:
            raise EnvironmentError(
                f"environment is still invalid after synchronization: {reason}"
            )
        return python


def _distribution_check(name: str) -> dict[str, Any]:
    try:
        version = importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return {"name": name, "status": "FAIL", "detail": "not installed"}
    return {"name": name, "status": "PASS", "detail": version}


def collect_doctor_checks() -> list[dict[str, Any]]:
    """Collect dependency results without exposing provider credentials."""

    checks: list[dict[str, Any]] = []
    python_ok = sys.version_info >= (3, 11)
    checks.append(
        {
            "name": "Python >= 3.11",
            "status": "PASS" if python_ok else "FAIL",
            "detail": f"{sys.version.split()[0]} ({sys.executable})",
        }
    )
    checks.extend(_distribution_check(name) for name in REQUIRED_DISTRIBUTIONS)

    try:
        from PIL import features

        raqm_ok = bool(features.check_feature("raqm"))
        raqm_detail = "available" if raqm_ok else "unavailable"
    except Exception as exc:  # pragma: no cover - depends on broken host wheels
        raqm_ok = False
        raqm_detail = str(exc)
    checks.append(
        {
            "name": "Pillow RAQM",
            "status": "PASS" if raqm_ok else "FAIL",
            "detail": raqm_detail,
        }
    )

    for binary in ("ffmpeg", "ffprobe"):
        path = shutil.which(binary)
        checks.append(
            {
                "name": binary,
                "status": "PASS" if path else "FAIL",
                "detail": path or "not found on PATH",
            }
        )
    return checks


def _print_doctor(*, as_json: bool) -> int:
    checks = collect_doctor_checks()
    passed = all(item["status"] == "PASS" for item in checks)
    if as_json:
        print(
            json.dumps(
                {"status": "PASS" if passed else "FAIL", "checks": checks},
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        for item in checks:
            print(f"{item['name']}: {item['status']} ({item['detail']})")
        print(f"environment: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Manage and run the narrated-fable repository."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    bootstrap = commands.add_parser(
        "bootstrap",
        help="create or repair .venv and install declared dependencies",
    )
    bootstrap.add_argument(
        "--force",
        action="store_true",
        help="reinstall the editable project even when the environment is current",
    )

    doctor = commands.add_parser(
        "doctor",
        help="check Python packages, RAQM, FFmpeg, and FFprobe",
    )
    doctor.add_argument("--json", action="store_true")

    commands.add_parser("validate", help="run the repository structure validator")

    run = commands.add_parser("run", help="run a repository Python script")
    run.add_argument("arguments", nargs=argparse.REMAINDER)

    module = commands.add_parser("module", help="run a Python module with -m")
    module.add_argument("arguments", nargs=argparse.REMAINDER)

    test = commands.add_parser("test", help="run pytest")
    test.add_argument("arguments", nargs=argparse.REMAINDER)

    lint = commands.add_parser("lint", help="run ruff check")
    lint.add_argument("arguments", nargs=argparse.REMAINDER)
    return parser


def _arguments(values: list[str]) -> list[str]:
    if values and values[0] == "--":
        return values[1:]
    return values


def _parse_args(
    parser: argparse.ArgumentParser,
    argv: list[str] | None,
) -> argparse.Namespace:
    values = list(sys.argv[1:] if argv is None else argv)
    passthrough_commands = {"run", "module", "test", "lint"}
    if values and values[0] in passthrough_commands:
        if len(values) == 2 and values[1] in {"-h", "--help"}:
            return parser.parse_args(values)
        return argparse.Namespace(command=values[0], arguments=values[1:])
    return parser.parse_args(values)


def _exec_managed(python: Path, arguments: list[str]) -> None:
    os.chdir(REPOSITORY_ROOT)
    os.execv(str(python), [str(python), *arguments])


def main(argv: list[str] | None = None) -> int:
    configure_runtime_cache()
    parser = _parser()
    args = _parse_args(parser, argv)
    try:
        python = synchronize_environment(
            force=args.force if args.command == "bootstrap" else False
        )
    except EnvironmentError as exc:
        print(f"managed environment: FAIL ({exc})", file=sys.stderr)
        return 1

    if args.command == "bootstrap":
        print(f"managed environment: PASS ({python})")
        return 0

    if args.command == "doctor":
        if Path(sys.executable).absolute() != python.absolute():
            command = [str(python), str(Path(__file__).resolve()), "doctor"]
            if args.json:
                command.append("--json")
            os.chdir(REPOSITORY_ROOT)
            os.execv(str(python), command)
        return _print_doctor(as_json=args.json)

    if args.command == "validate":
        _exec_managed(
            python,
            [str(REPOSITORY_ROOT / "scripts" / "validate_repository.py")],
        )

    arguments = _arguments(args.arguments)
    if args.command in {"run", "module"} and not arguments:
        parser.error(f"{args.command} requires a script or module")
    if args.command == "run":
        _exec_managed(python, arguments)
    if args.command == "module":
        _exec_managed(python, ["-m", *arguments])
    if args.command == "test":
        _exec_managed(python, ["-m", "pytest", *arguments])
    if args.command == "lint":
        targets = arguments or ["src", "skills", "scripts", "tests"]
        _exec_managed(python, ["-m", "ruff", "check", *targets])
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
