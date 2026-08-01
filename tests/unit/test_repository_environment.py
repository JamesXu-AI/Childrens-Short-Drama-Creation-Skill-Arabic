from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
ENTRY_PATH = REPOSITORY_ROOT / "scripts" / "repo.py"


def _load_entry():
    spec = importlib.util.spec_from_file_location("repo_entry", ENTRY_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_dependency_fingerprint_tracks_pyproject_and_install_extras(
    tmp_path: Path,
) -> None:
    entry = _load_entry()
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text("[project]\nname = 'one'\n", encoding="utf-8")
    first = entry.dependency_fingerprint(tmp_path)

    pyproject.write_text("[project]\nname = 'two'\n", encoding="utf-8")
    second = entry.dependency_fingerprint(tmp_path)

    assert first != second


def test_dependency_fingerprint_tracks_egg_info_configuration(
    tmp_path: Path,
) -> None:
    entry = _load_entry()
    (tmp_path / "pyproject.toml").write_text(
        "[project]\nname = 'current'\n",
        encoding="utf-8",
    )
    setup = tmp_path / "setup.cfg"
    setup.write_text("[egg_info]\negg_base = .cache\n", encoding="utf-8")
    first = entry.dependency_fingerprint(tmp_path)

    setup.write_text("[egg_info]\negg_base = elsewhere\n", encoding="utf-8")
    second = entry.dependency_fingerprint(tmp_path)

    assert first != second


def test_source_egg_info_is_removed_without_touching_cache(tmp_path: Path) -> None:
    entry = _load_entry()
    root_metadata = tmp_path / "root-package.egg-info"
    source_metadata = tmp_path / "src" / "source-package.egg-info"
    cached_metadata = tmp_path / ".cache" / "cached-package.egg-info"
    for path in (root_metadata, source_metadata, cached_metadata):
        path.mkdir(parents=True)
        (path / "PKG-INFO").write_text("generated", encoding="utf-8")

    removed = entry.remove_source_egg_info(tmp_path)

    assert removed == [root_metadata, source_metadata]
    assert not root_metadata.exists()
    assert not source_metadata.exists()
    assert cached_metadata.is_dir()


def test_runtime_cache_is_centralized_under_repository_cache(
    tmp_path: Path,
    monkeypatch,
) -> None:
    entry = _load_entry()
    for name in entry.CACHE_ENVIRONMENT:
        monkeypatch.setenv(name, str(tmp_path / "outside" / name.lower()))

    configured = entry.configure_runtime_cache(tmp_path)
    cache_root = (tmp_path / ".cache").resolve()

    assert configured == {
        name: str(cache_root.joinpath(*relative_parts))
        for name, relative_parts in entry.CACHE_ENVIRONMENT.items()
    }
    assert all(os.environ[name] == value for name, value in configured.items())
    assert all(Path(value).is_dir() for value in configured.values())


def test_environment_status_rejects_editable_install_from_old_checkout(
    tmp_path: Path,
    monkeypatch,
) -> None:
    entry = _load_entry()
    repository_root = tmp_path / "current"
    repository_root.mkdir()
    (repository_root / "pyproject.toml").write_text(
        "[project]\nname = 'current'\n",
        encoding="utf-8",
    )
    venv_dir = repository_root / ".venv"
    python = entry.managed_python(venv_dir)
    python.parent.mkdir(parents=True)
    python.touch()
    state = {
        "schema": entry.STATE_SCHEMA,
        "repository_root": str(repository_root.resolve()),
        "dependency_fingerprint": entry.dependency_fingerprint(repository_root),
    }
    (venv_dir / entry.STATE_FILE_NAME).write_text(
        json.dumps(state),
        encoding="utf-8",
    )
    old_origin = (
        tmp_path
        / "old"
        / "src"
        / "narrated_fable_drama"
        / "__init__.py"
    )
    monkeypatch.setattr(
        entry,
        "_probe",
        lambda unused_python: (
            {
                "module_origin": str(old_origin),
                "versions": {
                    name: "1.0" for name in entry.REQUIRED_DISTRIBUTIONS
                },
            },
            None,
        ),
    )

    current, reason = entry.environment_status(repository_root, venv_dir)

    assert not current
    assert reason == "editable installation points outside this checkout"


def test_single_entry_runs_repository_validation() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            str(ENTRY_PATH),
            "validate",
        ],
        cwd=REPOSITORY_ROOT.parent,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert "repository structure: PASS" in result.stdout


def test_passthrough_subcommands_preserve_leading_options() -> None:
    entry = _load_entry()
    parser = entry._parser()

    run = entry._parse_args(parser, ["run", "-c", "print('ok')"])
    test = entry._parse_args(parser, ["test", "-q"])

    assert run.arguments == ["-c", "print('ok')"]
    assert test.arguments == ["-q"]


def test_single_entry_help_uses_only_the_invoking_system_python() -> None:
    result = subprocess.run(
        [sys.executable, "-I", str(ENTRY_PATH), "--help"],
        cwd=REPOSITORY_ROOT.parent,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert "{bootstrap,doctor,validate,run,module,test,lint}" in result.stdout


def test_managed_child_inherits_centralized_runtime_cache() -> None:
    probe = """
import json
import os
import tempfile

names = json.loads(os.environ["CACHE_ENVIRONMENT_NAMES"])
print(json.dumps({
    "environment": {name: os.environ.get(name) for name in names},
    "tempdir": tempfile.gettempdir(),
}))
"""
    environment = os.environ.copy()
    environment["CACHE_ENVIRONMENT_NAMES"] = json.dumps(
        list(_load_entry().CACHE_ENVIRONMENT)
    )
    result = subprocess.run(
        [sys.executable, "-I", str(ENTRY_PATH), "run", "-c", probe],
        cwd=REPOSITORY_ROOT.parent,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    cache_root = (REPOSITORY_ROOT / ".cache").resolve()
    assert payload["environment"] == {
        name: str(cache_root.joinpath(*relative_parts))
        for name, relative_parts in _load_entry().CACHE_ENVIRONMENT.items()
    }
    assert payload["tempdir"] == str(cache_root / "tmp")
