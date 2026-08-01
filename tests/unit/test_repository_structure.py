from __future__ import annotations

import importlib.util
import re
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
VALIDATOR_PATH = REPOSITORY_ROOT / "scripts" / "validate_repository.py"


def _load_validator():
    spec = importlib.util.spec_from_file_location(
        "repository_structure_validator",
        VALIDATOR_PATH,
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_valid_entry_layout(root: Path, departments: tuple[str, ...]) -> None:
    (root / "SKILL.md").write_text(
        (REPOSITORY_ROOT / "SKILL.md").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    standard = root / "references" / "prompt-design-standard.md"
    standard.parent.mkdir(parents=True)
    standard.write_text(
        (REPOSITORY_ROOT / standard.relative_to(root)).read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    for department in departments:
        path = root / "skills" / department / "PLAYBOOK.md"
        path.parent.mkdir(parents=True)
        path.write_text(
            "[Prompt Design Standard]"
            "(../../references/prompt-design-standard.md)\n",
            encoding="utf-8",
        )


def _write_valid_documentation_layout(root: Path) -> None:
    for name in ("README.md", "README.en.md"):
        (root / name).write_text(
            (REPOSITORY_ROOT / name).read_text(encoding="utf-8"),
            encoding="utf-8",
        )


def test_repository_has_one_public_skill_entrypoint() -> None:
    validator = _load_validator()

    assert validator.skill_entry_policy_violations(REPOSITORY_ROOT) == []


def test_model_prompts_have_single_responsibility_contracts() -> None:
    validator = _load_validator()

    assert validator.model_work_order_policy_violations(REPOSITORY_ROOT) == []


def test_model_prompt_policy_rejects_mixed_or_incomplete_work_order(
    tmp_path: Path,
) -> None:
    validator = _load_validator()
    for relative in validator.MODEL_WORK_ORDER_FILES:
        source = REPOSITORY_ROOT / relative
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    mixed_relative = next(iter(validator.FORBIDDEN_MIXED_PROMPT_MARKERS))
    mixed = tmp_path / mixed_relative
    mixed.write_text(
        mixed.read_text(encoding="utf-8")
        .replace("- **Decision:**", "- **Combined task:**", 1)
        + "\n## Revision work order\n",
        encoding="utf-8",
    )

    violations = validator.model_work_order_policy_violations(tmp_path)

    assert any("lacks **Decision:**" in item for item in violations)
    assert any("recombines separate responsibilities" in item for item in violations)


def test_repository_has_integrated_bilingual_documentation() -> None:
    validator = _load_validator()

    assert validator.documentation_layout_violations(REPOSITORY_ROOT) == []


def test_repository_has_thin_workflow_safety_protocol() -> None:
    validator = _load_validator()

    assert validator.workflow_control_plane_violations(REPOSITORY_ROOT) == []


def test_workflow_policy_rejects_missing_protocol_file(tmp_path: Path) -> None:
    validator = _load_validator()
    for relative in validator.WORKFLOW_REQUIRED_FILES:
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("control plane\n", encoding="utf-8")
    entry = tmp_path / "scripts" / "repo.py"
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(
        'command = "workflow"\nmodule = "arabic_short_drama.cli"\n',
        encoding="utf-8",
    )
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "arabic-short-drama"\n'
        "[project.scripts]\n"
        'arabic-short-drama = "arabic_short_drama.cli:main"\n',
        encoding="utf-8",
    )
    missing = tmp_path / validator.WORKFLOW_REQUIRED_FILES[-1]
    missing.unlink()

    violations = validator.workflow_control_plane_violations(tmp_path)

    assert any("missing workflow control-plane file" in item for item in violations)


def test_workflow_policy_rejects_code_owned_stage_router(tmp_path: Path) -> None:
    forbidden = tmp_path / "skills" / "screenplay-writer" / "workflow.py"
    forbidden.parent.mkdir(parents=True)
    forbidden.write_text("class StageRouter: pass\n", encoding="utf-8")

    validator = _load_validator()
    violations = validator.workflow_control_plane_violations(tmp_path)

    assert any(
        "stage routing must live in SKILL.md" in item
        and "screenplay-writer/workflow.py" in item
        for item in violations
    )


def test_workflow_policy_rejects_a_second_cli(tmp_path: Path) -> None:
    duplicate = tmp_path / "src" / "arabic_short_drama" / "workflow" / "cli.py"
    duplicate.parent.mkdir(parents=True)
    duplicate.write_text("raise SystemExit\n", encoding="utf-8")

    validator = _load_validator()
    violations = validator.workflow_control_plane_violations(tmp_path)

    assert any("only src/arabic_short_drama/cli.py" in item for item in violations)


def test_workflow_policy_rejects_department_code_in_shared_package(
    tmp_path: Path,
) -> None:
    forbidden = tmp_path / "src" / "arabic_short_drama" / "dubbing"
    forbidden.mkdir(parents=True)

    validator = _load_validator()
    violations = validator.workflow_control_plane_violations(tmp_path)

    assert any(
        "department implementation must not live in the shared package" in item
        and "dubbing" in item
        for item in violations
    )


def test_documentation_layout_rejects_docs_directory_and_split_runbook(
    tmp_path: Path,
) -> None:
    validator = _load_validator()
    _write_valid_documentation_layout(tmp_path)
    (tmp_path / "docs").mkdir()
    readme = tmp_path / "README.md"
    readme.write_text(
        readme.read_text(encoding="utf-8").replace(
            "### 八阶段运行手册", "### 外部开发者指南"
        ),
        encoding="utf-8",
    )

    violations = validator.documentation_layout_violations(tmp_path)

    assert any("docs directory is forbidden" in item for item in violations)
    assert any("lacks integrated section" in item for item in violations)


def test_readme_local_links_resolve() -> None:
    link_pattern = re.compile(r"(?<!!)\[[^]]+\]\(([^)]+)\)")
    missing: list[str] = []

    for readme in (REPOSITORY_ROOT / "README.md", REPOSITORY_ROOT / "README.en.md"):
        text = readme.read_text(encoding="utf-8")
        for target in link_pattern.findall(text):
            target = target.strip()
            if target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            path = (readme.parent / target.split("#", 1)[0]).resolve()
            if not path.exists():
                missing.append(f"{readme.name}: {target}")

    assert missing == []


def test_skill_entry_policy_accepts_root_skill_and_internal_playbooks(
    tmp_path: Path,
) -> None:
    validator = _load_validator()
    _write_valid_entry_layout(tmp_path, validator.DEPARTMENTS)

    assert validator.skill_entry_policy_violations(tmp_path) == []


def test_skill_entry_policy_rejects_nested_skill_and_interface_metadata(
    tmp_path: Path,
) -> None:
    validator = _load_validator()
    _write_valid_entry_layout(tmp_path, validator.DEPARTMENTS)
    nested_skill = tmp_path / "skills" / "nested" / "SKILL.md"
    nested_skill.parent.mkdir(parents=True)
    nested_skill.write_text("unexpected entry\n", encoding="utf-8")
    interface = (
        tmp_path / "skills" / validator.DEPARTMENTS[0] / "agents" / "openai.yaml"
    )
    interface.parent.mkdir(parents=True)
    interface.write_text("interface: {}\n", encoding="utf-8")

    violations = validator.skill_entry_policy_violations(tmp_path)

    assert any("nested Skill entrypoint" in item for item in violations)
    assert any("interface metadata" in item for item in violations)


def test_skill_entry_policy_rejects_missing_department_playbook(
    tmp_path: Path,
) -> None:
    validator = _load_validator()
    _write_valid_entry_layout(tmp_path, validator.DEPARTMENTS)
    missing = (
        tmp_path / "skills" / validator.DEPARTMENTS[-1] / validator.DEPARTMENT_PLAYBOOK
    )
    missing.unlink()

    violations = validator.skill_entry_policy_violations(tmp_path)

    assert any("missing internal department Playbook" in item for item in violations)


def test_skill_entry_policy_requires_shared_prompt_standard(tmp_path: Path) -> None:
    validator = _load_validator()
    _write_valid_entry_layout(tmp_path, validator.DEPARTMENTS)
    (tmp_path / validator.PROMPT_DESIGN_STANDARD_FILE).unlink()

    violations = validator.skill_entry_policy_violations(tmp_path)

    assert any("missing shared Prompt design standard" in item for item in violations)


def test_skill_entry_policy_rejects_oversized_root_router(tmp_path: Path) -> None:
    validator = _load_validator()
    _write_valid_entry_layout(tmp_path, validator.DEPARTMENTS)
    root_skill = tmp_path / "SKILL.md"
    root_skill.write_text(
        root_skill.read_text(encoding="utf-8")
        + (" overflow" * (validator.ROOT_SKILL_MAX_WORDS + 1)),
        encoding="utf-8",
    )

    violations = validator.skill_entry_policy_violations(tmp_path)

    assert any("router must contain between" in item for item in violations)


def test_skill_entry_policy_requires_router_sections_and_four_confirmations(
    tmp_path: Path,
) -> None:
    validator = _load_validator()
    _write_valid_entry_layout(tmp_path, validator.DEPARTMENTS)
    root_skill = tmp_path / "SKILL.md"
    text = root_skill.read_text(encoding="utf-8")
    root_skill.write_text(
        text.replace("## Stage selection", "## Missing stage selection").replace(
            "4. a release decision", "5. a release decision"
        ),
        encoding="utf-8",
    )

    violations = validator.skill_entry_policy_violations(tmp_path)

    assert any("lacks section: ## Stage selection" in item for item in violations)
    assert any("exactly four human-confirmation classes" in item for item in violations)


def test_skill_entry_policy_rejects_department_detail_in_root_router(
    tmp_path: Path,
) -> None:
    validator = _load_validator()
    _write_valid_entry_layout(tmp_path, validator.DEPARTMENTS)
    root_skill = tmp_path / "SKILL.md"
    root_skill.write_text(
        root_skill.read_text(encoding="utf-8") + "\nECU/CU/MCU\n",
        encoding="utf-8",
    )

    violations = validator.skill_entry_policy_violations(tmp_path)

    assert any("contains department detail" in item for item in violations)
