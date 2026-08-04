#!/usr/bin/env python3
"""Run local structural checks for the Arabic short-drama monorepo."""

from __future__ import annotations

import ast
import compileall
import configparser
import json
import re
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = REPOSITORY_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from arabic_short_drama.core.contract_ids import (  # noqa: E402
    INTERNAL_CONTRACT_IDS,
)
from arabic_short_drama.core.paths import ProjectPaths  # noqa: E402

DEPARTMENTS = (
    "screenplay-writer",
    "direct-production-design",
    "previsualize-cinematography",
    "virtual-production",
    "video-review",
    "dubbing",
    "finish-postproduction",
)
DEPARTMENT_PLAYBOOK = "PLAYBOOK.md"
PROMPT_DESIGN_STANDARD_FILE = "references/prompt-design-standard.md"
PROMPT_DESIGN_STANDARD_MARKERS = (
    "## Single responsibility",
    "## Prompt shape",
    "## Code boundary",
    "Authoring",
    "Audit",
    "Repair",
    "Selection",
    "Execution",
    "Python owns deterministic facts and mechanics only",
)
MODEL_WORK_ORDER_FILES = (
    "skills/screenplay-writer/references/prompts/story_to_narration_screenplay_gen.md",
    "skills/screenplay-writer/references/prompts/story_to_character_dialogue_screenplay_gen.md",
    "skills/screenplay-writer/references/prompts/narration_dramaturgy_review.md",
    "skills/screenplay-writer/references/prompts/narration_screenplay_repair.md",
    "skills/direct-production-design/references/production-design-authoring.md",
    "skills/direct-production-design/references/asset-semantic-reuse-review.md",
    "skills/direct-production-design/references/generated-visual-review.md",
    "skills/direct-production-design/references/generated-visual-regeneration-selection.md",
    "skills/direct-production-design/references/production-design-repair.md",
    "skills/previsualize-cinematography/PLAYBOOK.md",
    "skills/virtual-production/references/seedance-2-prompt-authoring-contract.md",
    "skills/virtual-production/references/seedance-2-prompt-audit-contract.md",
    "skills/dubbing/references/voice-casting-authoring.md",
    "skills/dubbing/references/voice-preview-review.md",
    "skills/dubbing/references/dubbing-script-authoring.md",
    "skills/dubbing/references/elevenlabs-prompt-transcription.md",
    "skills/dubbing/references/dubbing-script-review.md",
    "skills/video-review/references/predecessor-continuity-review.md",
    "skills/video-review/references/picture-review.md",
    "skills/video-review/references/audio-av-review.md",
    "skills/video-review/references/final-delivery-review.md",
    "skills/finish-postproduction/references/editor-restoration-master-prompt.md",
    "skills/finish-postproduction/references/repair-candidate-review.md",
)
MODEL_WORK_ORDER_REQUIRED_MARKERS = (
    "## Work order contract",
    "**Role:**",
    "**Decision:**",
    "**Authoritative inputs:**",
    "**Output:**",
    "**Non-goals:**",
    "**Completion gate:**",
)
FORBIDDEN_MIXED_PROMPT_MARKERS = {
    "skills/screenplay-writer/references/prompts/narration_dramaturgy_review.md": (
        "## Revision work order",
    ),
    "skills/direct-production-design/references/generated-visual-review.md": (
        "REGENERATION_REQUIRED",
    ),
    "skills/finish-postproduction/references/editor-restoration-master-prompt.md": (
        "## 候选与最终选择",
    ),
}
ROOT_SKILL_MIN_WORDS = 300
ROOT_SKILL_MAX_WORDS = 450
ROOT_SKILL_REQUIRED_SECTIONS = (
    "## Authority",
    "## Stage selection",
    "## Command entry",
    "## Human confirmation",
)
ROOT_SKILL_REQUIRED_MARKERS = (
    "TASK_DIR/story.md",
    "dubbing Segment media",
    "final masters and subtitles",
    "./scripts/repo.py",
    "material creative commitment",
    "destructively overwritten",
    "Seedance video generation",
    "release decision",
    "Never retry automatically",
    "You own semantic routing",
    "references/prompt-design-standard.md",
    "workflow inspect",
    "--confirmation-class provider",
)
ROOT_SKILL_FORBIDDEN_DETAILS = (
    "ECU/CU/MCU",
    "eyeline axis",
    "position-change exception",
    "three-section",
    "eight-element",
    "hard-mute",
    "tashkeel",
    "Multilingual v2",
    "mouth-performance window",
)
CONTRACT_SCAN_ROOTS = (
    "src",
    "skills",
    "scripts",
    "tests",
    "references",
)
CONTRACT_SCAN_FILES = (
    "README.md",
    "README.en.md",
)
CONTRACT_TEXT_SUFFIXES = frozenset({".json", ".md", ".py", ".toml", ".yaml", ".yml"})
VERSIONED_INTERNAL_CONTRACT_RE = re.compile(r"[a-z][a-z0-9-]*(?:/v[0-9]+|-v[0-9]+)\b")
VERSION_FIELD_RE = re.compile(r"""["']version["']\s*:""")
CONTRACT_REGISTRY_RELATIVE = Path("src/arabic_short_drama/core/contract_ids.py")
README_REQUIRED_SECTIONS = {
    "README.md": (
        "## 普通用户指南",
        "## 开发与运行",
        "### 基本命令与环境",
        "### 权威链与部门所有权",
        "### 八阶段运行手册",
        "### Provider 配置",
        "### 开发与验证",
    ),
    "README.en.md": (
        "## User Guide",
        "## Development and Operation",
        "### Basic Commands and Environment",
        "### Authority Chain and Department Ownership",
        "### Eight-Stage Runbook",
        "### Provider Configuration",
        "### Development and Validation",
    ),
}
README_REQUIRED_MARKERS = (
    "./scripts/repo.py",
    "workflow approve",
    "skills/screenplay-writer/PLAYBOOK.md",
    "skills/direct-production-design/PLAYBOOK.md",
    "skills/previsualize-cinematography/PLAYBOOK.md",
    "skills/virtual-production/PLAYBOOK.md",
    "skills/video-review/PLAYBOOK.md",
    "skills/dubbing/PLAYBOOK.md",
    "skills/finish-postproduction/PLAYBOOK.md",
)
WORKFLOW_REQUIRED_FILES = (
    "src/arabic_short_drama/cli.py",
    "src/arabic_short_drama/workflow/__init__.py",
    "src/arabic_short_drama/workflow/engine.py",
    "src/arabic_short_drama/workflow/decisions.py",
)
PROVIDER_RUNTIME_REQUIRED_FILE = "src/arabic_short_drama/provider_runtime.py"
FORBIDDEN_DUPLICATE_CLI_FILES = ("src/arabic_short_drama/workflow/cli.py",)
FORBIDDEN_ROUTER_FILES = (
    "src/arabic_short_drama/workflow/model.py",
    "src/arabic_short_drama/workflow/registry.py",
    "src/arabic_short_drama/workflow/runtime.py",
    "src/arabic_short_drama/workflow/stage.py",
    "skills/screenplay-writer/workflow.py",
    "skills/direct-production-design/workflow.py",
    "skills/previsualize-cinematography/workflow.py",
    "skills/virtual-production/workflow.py",
    "skills/video-review/workflow.py",
    "skills/dubbing/workflow.py",
    "skills/finish-postproduction/workflow.py",
)
DEPARTMENT_OWNED_REQUIRED_FILES = (
    "skills/screenplay-writer/scripts/story_contract.py",
    "skills/screenplay-writer/scripts/build_screenplay.py",
    "skills/direct-production-design/scripts/production_design/seedream.py",
    "skills/virtual-production/scripts/generation/seedance.py",
    "skills/virtual-production/scripts/preflight_segment.py",
    "skills/dubbing/scripts/dubbing/arabic_segment.py",
    "skills/dubbing/scripts/dubbing/seedance_speech_gate.py",
    "skills/dubbing/scripts/build_segment_audio.py",
    "skills/dubbing/scripts/dubbing_script.py",
    "skills/dubbing/scripts/prepare_voice_gates.py",
    "skills/dubbing/scripts/voice_casting.py",
    "skills/dubbing/scripts/generate_elevenlabs_role_voices.py",
    "skills/dubbing/scripts/voice_reference_generation.py",
    "skills/dubbing/scripts/elevenlabs.py",
    "skills/dubbing/references/voice-casting-authoring.md",
    "skills/dubbing/references/voice-preview-review.md",
    "skills/dubbing/references/dubbing-script-authoring.md",
    "skills/dubbing/references/elevenlabs-prompt-transcription.md",
    "skills/dubbing/references/dubbing-script-review.md",
    "skills/video-review/references/audio-av-review.md",
    "skills/finish-postproduction/scripts/finish_actions.py",
)
FORBIDDEN_THIN_CLI_FILES = (
    "skills/screenplay-writer/scripts/task_input.py",
    "skills/screenplay-writer/scripts/character_performance_map.py",
    "skills/virtual-production/scripts/generate_segment_videos.py",
    "skills/dubbing/scripts/prepare_voice_identity_gate.py",
    "skills/dubbing/scripts/prepare_candidate_voice_gates.py",
    "skills/finish-postproduction/scripts/inspect_finish_media.py",
    "skills/finish-postproduction/scripts/validate_repair_plan.py",
    "skills/finish-postproduction/scripts/render_repair_candidate.py",
)
FORBIDDEN_SHARED_DEPARTMENT_PATHS = (
    "src/arabic_short_drama/contracts/story.py",
    "src/arabic_short_drama/dubbing",
    "src/arabic_short_drama/workflow/stages",
)
FORBIDDEN_PROVIDER_DIRECTORIES = (
    "src/arabic_short_drama/providers",
    "skills/direct-production-design/scripts/production_design/providers",
    "skills/dubbing/scripts/providers",
)
README_FORBIDDEN_MARKERS = (
    "docs/",
    "DEVELOPER.md",
    "DEVELOPER.en.md",
)


def _contract_files(repository_root: Path):
    for relative_path in CONTRACT_SCAN_FILES:
        path = repository_root / relative_path
        if path.is_file():
            yield path
    for relative_root in CONTRACT_SCAN_ROOTS:
        scope = repository_root / relative_root
        if not scope.is_dir():
            continue
        for path in scope.rglob("*"):
            if path.is_file() and path.suffix.casefold() in CONTRACT_TEXT_SUFFIXES:
                yield path


def documentation_layout_violations(repository_root: Path) -> list[str]:
    """Require bilingual root READMEs to own user and developer documentation."""

    violations: list[str] = []
    docs_root = repository_root / "docs"
    if docs_root.exists():
        violations.append(
            "developer documentation must be integrated into the root READMEs; "
            "the docs directory is forbidden"
        )

    for relative_path, required_sections in README_REQUIRED_SECTIONS.items():
        readme = repository_root / relative_path
        if not readme.is_file():
            violations.append(f"missing integrated documentation: {relative_path}")
            continue
        try:
            text = readme.read_text(encoding="utf-8")
        except OSError as exc:
            violations.append(f"{relative_path} is unreadable: {exc}")
            continue
        for section in required_sections:
            if section not in text:
                violations.append(
                    f"{relative_path} lacks integrated section: {section}"
                )
        for marker in README_REQUIRED_MARKERS:
            if marker not in text:
                violations.append(
                    f"{relative_path} lacks developer-runbook marker: {marker}"
                )
        for marker in README_FORBIDDEN_MARKERS:
            if marker in text:
                violations.append(
                    f"{relative_path} retains removed documentation marker: {marker}"
                )
    return violations


def _json_contract_violations(
    path: Path,
    repository_root: Path,
) -> list[str]:
    if path.suffix.casefold() != ".json" or "assets" not in path.parts:
        return []
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except OSError:
        return []
    except json.JSONDecodeError as exc:
        return [f"{path.relative_to(repository_root)}:{exc.lineno}: invalid JSON asset"]
    violations: list[str] = []
    pending = [value]
    while pending:
        current = pending.pop()
        if isinstance(current, dict):
            contract = current.get("contract")
            if isinstance(contract, str) and contract not in INTERNAL_CONTRACT_IDS:
                violations.append(
                    f"{path.relative_to(repository_root)}: unregistered JSON contract "
                    f"{contract!r}"
                )
            pending.extend(current.values())
        elif isinstance(current, list):
            pending.extend(current)
    return violations


def _python_contract_violations(
    path: Path,
    repository_root: Path,
) -> list[str]:
    if (
        path.suffix.casefold() != ".py"
        or path.resolve() == (repository_root / CONTRACT_REGISTRY_RELATIVE).resolve()
    ):
        return []
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
    except OSError:
        return []
    except SyntaxError as exc:
        return [
            f"{path.relative_to(repository_root)}:{exc.lineno or 1}: "
            "Python source cannot be parsed"
        ]
    relative = path.relative_to(repository_root)
    violations = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and node.value in INTERNAL_CONTRACT_IDS
        ):
            violations.append(
                f"{relative}:{node.lineno}: internal contract identifier is "
                "hardcoded outside core/contract_ids.py"
            )
    return violations


def contract_policy_violations(repository_root: Path) -> list[str]:
    """Return violations of the single, unversioned internal-contract policy."""

    violations: list[str] = []
    for path in _contract_files(repository_root):
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        relative = path.relative_to(repository_root)
        for line_number, line in enumerate(source.splitlines(), start=1):
            match = VERSIONED_INTERNAL_CONTRACT_RE.search(line)
            if match:
                violations.append(
                    f"{relative}:{line_number}: versioned internal contract token "
                    f"{match.group(0)!r}"
                )
            if VERSION_FIELD_RE.search(line):
                violations.append(
                    f"{relative}:{line_number}: contract artifacts must not define "
                    "a version field"
                )
        violations.extend(_python_contract_violations(path, repository_root))
        violations.extend(_json_contract_violations(path, repository_root))
    return violations


def source_egg_info_paths(repository_root: Path) -> list[Path]:
    """Return generated package metadata outside the repository cache."""

    paths: list[Path] = []
    for parent in (repository_root, repository_root / "src"):
        if parent.is_dir():
            paths.extend(sorted(parent.glob("*.egg-info")))
    return paths


def configured_egg_info_base(repository_root: Path) -> str | None:
    """Return the setuptools egg-info destination declared by the repository."""

    parser = configparser.ConfigParser()
    try:
        loaded = parser.read(repository_root / "setup.cfg", encoding="utf-8")
    except configparser.Error:
        return None
    if not loaded:
        return None
    return parser.get("egg_info", "egg_base", fallback=None)


def skill_entry_policy_violations(repository_root: Path) -> list[str]:
    """Require one compact public router and internal department Playbooks."""

    violations: list[str] = []
    root_skill = repository_root / "SKILL.md"
    if not root_skill.is_file():
        violations.append("repository root must contain the sole public SKILL.md")
        root_text = ""
    else:
        try:
            root_text = root_skill.read_text(encoding="utf-8")
        except OSError as exc:
            violations.append(f"root SKILL.md is unreadable: {exc}")
            root_text = ""

    if root_text:
        word_count = len(root_text.split())
        if not ROOT_SKILL_MIN_WORDS <= word_count <= ROOT_SKILL_MAX_WORDS:
            violations.append(
                "root SKILL.md router must contain between "
                f"{ROOT_SKILL_MIN_WORDS} and {ROOT_SKILL_MAX_WORDS} words; "
                f"found {word_count}"
            )
        for section in ROOT_SKILL_REQUIRED_SECTIONS:
            if section not in root_text:
                violations.append(f"root SKILL.md router lacks section: {section}")
        for marker in ROOT_SKILL_REQUIRED_MARKERS:
            if marker not in root_text:
                violations.append(
                    f"root SKILL.md router lacks required marker: {marker}"
                )
        for detail in ROOT_SKILL_FORBIDDEN_DETAILS:
            if detail in root_text:
                violations.append(
                    f"root SKILL.md router contains department detail: {detail}"
                )

        playbook_markers = [
            f"skills/{department}/{DEPARTMENT_PLAYBOOK}" for department in DEPARTMENTS
        ]
        playbook_positions = [root_text.find(marker) for marker in playbook_markers]
        if any(position < 0 for position in playbook_positions):
            violations.append(
                "root SKILL.md router must name every department Playbook"
            )
        elif playbook_positions != sorted(playbook_positions):
            violations.append("root SKILL.md router must list Playbooks in stage order")

        human_section = re.search(
            r"(?ms)^## Human confirmation\s*\n(?P<body>.*?)(?=^## |\Z)",
            root_text,
        )
        confirmation_numbers = (
            re.findall(r"(?m)^([0-9]+)\.\s", human_section.group("body"))
            if human_section is not None
            else []
        )
        if confirmation_numbers != ["1", "2", "3", "4"]:
            violations.append(
                "root SKILL.md router must define exactly four human-confirmation "
                "classes"
            )

    standard_path = repository_root / PROMPT_DESIGN_STANDARD_FILE
    if not standard_path.is_file():
        violations.append(
            f"missing shared Prompt design standard: {PROMPT_DESIGN_STANDARD_FILE}"
        )
    else:
        try:
            standard_text = standard_path.read_text(encoding="utf-8")
        except OSError as exc:
            violations.append(f"shared Prompt design standard is unreadable: {exc}")
            standard_text = ""
        for marker in PROMPT_DESIGN_STANDARD_MARKERS:
            if marker not in standard_text:
                violations.append(
                    f"shared Prompt design standard lacks required marker: {marker}"
                )

    skills_root = repository_root / "skills"
    for department in DEPARTMENTS:
        playbook = skills_root / department / DEPARTMENT_PLAYBOOK
        if not playbook.is_file():
            violations.append(
                f"missing internal department Playbook: "
                f"{playbook.relative_to(repository_root)}"
            )
            continue
        try:
            playbook_text = playbook.read_text(encoding="utf-8")
        except OSError as exc:
            violations.append(f"department Playbook is unreadable: {playbook}: {exc}")
            continue
        if "../../references/prompt-design-standard.md" not in playbook_text:
            violations.append(
                "department Playbook must apply the shared Prompt design standard: "
                f"{playbook.relative_to(repository_root)}"
            )

    if skills_root.is_dir():
        for nested_skill in sorted(skills_root.rglob("SKILL.md")):
            violations.append(
                "only the repository-root SKILL.md may be public; nested Skill "
                f"entrypoint is forbidden: {nested_skill.relative_to(repository_root)}"
            )
        for interface in sorted(skills_root.rglob("agents/openai.yaml")):
            violations.append(
                "internal departments may not publish Skill interface metadata: "
                f"{interface.relative_to(repository_root)}"
            )
    return violations


def model_work_order_policy_violations(repository_root: Path) -> list[str]:
    """Require real model Prompts to declare one bounded responsibility."""

    violations: list[str] = []
    for relative in MODEL_WORK_ORDER_FILES:
        path = repository_root / relative
        if not path.is_file():
            violations.append(f"missing model work-order Prompt: {relative}")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            violations.append(
                f"model work-order Prompt is unreadable: {relative}: {exc}"
            )
            continue
        for marker in MODEL_WORK_ORDER_REQUIRED_MARKERS:
            if marker not in text:
                violations.append(
                    f"model work-order Prompt lacks {marker}: {relative}"
                )
        for marker in FORBIDDEN_MIXED_PROMPT_MARKERS.get(relative, ()):
            if marker in text:
                violations.append(
                    "model work-order Prompt recombines separate responsibilities: "
                    f"{relative}: {marker}"
                )
    return violations


def workflow_control_plane_violations(repository_root: Path) -> list[str]:
    """Require a thin safety protocol and forbid code-owned stage routing."""

    violations = [
        f"missing workflow control-plane file: {relative}"
        for relative in WORKFLOW_REQUIRED_FILES
        if not (repository_root / relative).is_file()
    ]
    if not (repository_root / PROVIDER_RUNTIME_REQUIRED_FILE).is_file():
        violations.append(
            f"missing shared Provider runtime: {PROVIDER_RUNTIME_REQUIRED_FILE}"
        )
    violations.extend(
        f"missing department-owned deterministic implementation: {relative}"
        for relative in DEPARTMENT_OWNED_REQUIRED_FILES
        if not (repository_root / relative).is_file()
    )
    violations.extend(
        f"stage routing must live in SKILL.md, not code: {relative}"
        for relative in FORBIDDEN_ROUTER_FILES
        if (repository_root / relative).exists()
    )
    violations.extend(
        f"only src/arabic_short_drama/cli.py may expose a CLI: {relative}"
        for relative in FORBIDDEN_DUPLICATE_CLI_FILES
        if (repository_root / relative).exists()
    )
    violations.extend(
        f"department implementation must not live in the shared package: {relative}"
        for relative in FORBIDDEN_SHARED_DEPARTMENT_PATHS
        if (repository_root / relative).exists()
    )
    violations.extend(
        f"single-file Provider adapters must not add a directory shell: {relative}"
        for relative in FORBIDDEN_PROVIDER_DIRECTORIES
        if (repository_root / relative).exists()
    )
    violations.extend(
        f"thin department CLI must use its consolidated entrypoint: {relative}"
        for relative in FORBIDDEN_THIN_CLI_FILES
        if (repository_root / relative).exists()
    )
    for relative in (*WORKFLOW_REQUIRED_FILES, *DEPARTMENT_OWNED_REQUIRED_FILES):
        path = repository_root / relative
        if path.suffix != ".py" or not path.is_file():
            continue
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except (OSError, SyntaxError, UnicodeDecodeError) as exc:
            violations.append(f"invalid workflow implementation {relative}: {exc}")
    entry = repository_root / "scripts/repo.py"
    try:
        entry_text = entry.read_text(encoding="utf-8")
    except OSError as exc:
        violations.append(f"cannot read scripts/repo.py: {exc}")
        entry_text = ""
    for marker in (
        '"workflow"',
        '"arabic_short_drama.cli"',
    ):
        if marker not in entry_text:
            violations.append(
                "scripts/repo.py does not expose the workflow safety protocol: "
                f"{marker}"
            )
    pyproject = repository_root / "pyproject.toml"
    try:
        project_text = pyproject.read_text(encoding="utf-8")
    except OSError as exc:
        violations.append(f"cannot read pyproject.toml: {exc}")
        project_text = ""
    for marker in (
        'name = "arabic-short-drama"',
        'arabic-short-drama = "arabic_short_drama.cli:main"',
    ):
        if marker not in project_text:
            violations.append(f"pyproject.toml lacks canonical identity: {marker}")
    legacy_package = repository_root / "src" / ("narrated_" + "fable_drama")
    if legacy_package.exists():
        violations.append("legacy Python package directory is forbidden")
    return violations


def main() -> int:
    paths = ProjectPaths.resolve(Path(__file__))
    documentation_violations = documentation_layout_violations(paths.repository_root)
    if documentation_violations:
        raise SystemExit(
            "Documentation layout policy failed:\n"
            + "\n".join(documentation_violations)
        )
    skill_entry_violations = skill_entry_policy_violations(paths.repository_root)
    if skill_entry_violations:
        raise SystemExit(
            "Skill entry policy failed:\n" + "\n".join(skill_entry_violations)
        )
    prompt_violations = model_work_order_policy_violations(paths.repository_root)
    if prompt_violations:
        raise SystemExit(
            "Model work-order policy failed:\n" + "\n".join(prompt_violations)
        )
    workflow_violations = workflow_control_plane_violations(paths.repository_root)
    if workflow_violations:
        raise SystemExit(
            "Workflow control-plane policy failed:\n" + "\n".join(workflow_violations)
        )
    if configured_egg_info_base(paths.repository_root) != ".cache":
        raise SystemExit("setup.cfg must route egg-info to .cache")
    misplaced_egg_info = source_egg_info_paths(paths.repository_root)
    if misplaced_egg_info:
        raise SystemExit(
            "Generated egg-info must live under .cache: "
            + ", ".join(str(path) for path in misplaced_egg_info)
        )
    contract_violations = contract_policy_violations(paths.repository_root)
    if contract_violations:
        raise SystemExit(
            "Internal contract policy failed:\n" + "\n".join(contract_violations)
        )
    if not compileall.compile_dir(paths.repository_root / "src", quiet=1, force=False):
        raise SystemExit("Shared Python package compilation failed.")
    print("repository structure: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
