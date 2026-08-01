from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest

from narrated_fable_drama.core.contract_ids import (
    INTERNAL_CONTRACT_IDS,
    ROLE_ASSET_SCOPE_GATE_CONTRACT,
    TASK_AESTHETIC_REFERENCE_CONTRACT,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
VALIDATOR_PATH = REPOSITORY_ROOT / "scripts" / "validate_repository.py"
AESTHETIC_REFERENCE_PATH = (
    REPOSITORY_ROOT
    / "skills"
    / "direct-production-design"
    / "scripts"
    / "aesthetic_reference.py"
)


def _load_validator():
    spec = importlib.util.spec_from_file_location(
        "repository_contract_validator",
        VALIDATOR_PATH,
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_internal_contract_registry_is_unique_and_unversioned() -> None:
    assert len(INTERNAL_CONTRACT_IDS) == 34
    assert all(
        re.fullmatch(r"[a-z][a-z0-9-]*", contract_id)
        for contract_id in INTERNAL_CONTRACT_IDS
    )
    assert all(
        re.search(r"(?:/v[0-9]+|-v[0-9]+)\b", contract_id) is None
        for contract_id in INTERNAL_CONTRACT_IDS
    )


def test_repository_obeys_single_unversioned_contract_policy() -> None:
    validator = _load_validator()

    assert validator.contract_policy_violations(REPOSITORY_ROOT) == []


def test_contract_policy_rejects_versions_and_local_hardcoding(
    tmp_path: Path,
) -> None:
    validator = _load_validator()
    source = tmp_path / "src" / "example.py"
    source.parent.mkdir(parents=True)
    version_prefix = "v"
    version_key = "version"
    source.write_text(
        f'VALUE = "{ROLE_ASSET_SCOPE_GATE_CONTRACT}"\n'
        f'OLD = "{ROLE_ASSET_SCOPE_GATE_CONTRACT}/{version_prefix}9"\n'
        f'MANIFEST = {{"contract": "example", {version_key!r}: 9}}\n',
        encoding="utf-8",
    )

    violations = validator.contract_policy_violations(tmp_path)

    assert any("hardcoded" in item for item in violations)
    assert any(
        f"{ROLE_ASSET_SCOPE_GATE_CONTRACT}/{version_prefix}9" in item
        for item in violations
    )
    assert any("version field" in item for item in violations)


def test_contract_policy_scans_integrated_root_readmes(tmp_path: Path) -> None:
    validator = _load_validator()
    version_prefix = "v"
    (tmp_path / "README.md").write_text(
        f"legacy-contract/{version_prefix}9\n",
        encoding="utf-8",
    )

    violations = validator.contract_policy_violations(tmp_path)

    assert any("README.md:1" in item for item in violations)


def test_aesthetic_manifest_rejects_old_version_field(tmp_path: Path) -> None:
    spec = importlib.util.spec_from_file_location(
        "aesthetic_reference_contract_test",
        AESTHETIC_REFERENCE_PATH,
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    task_root = tmp_path / "task-001"
    manifest_path = (
        task_root
        / "direct-production-design"
        / "aesthetic-reference"
        / "manifest.json"
    )
    manifest_path.parent.mkdir(parents=True)
    version_key = "version"
    manifest_path.write_text(
        json.dumps(
            {
                "contract": TASK_AESTHETIC_REFERENCE_CONTRACT,
                version_key: 1,
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(
        module.AestheticReferenceError,
        match="must not contain a version field",
    ):
        module.load_aesthetic_reference(task_root)
