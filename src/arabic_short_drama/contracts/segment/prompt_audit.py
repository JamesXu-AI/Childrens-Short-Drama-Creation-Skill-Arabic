"""Create and enforce virtual-production's separate internal Prompt audit."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Mapping

from arabic_short_drama.contracts.segment.common import (
    REPOSITORY_ROOT,
    SCRIPT_DIR_RELATIVE,
    SegmentRuntimeError,
    read_json,
    sha256_file,
    sha256_json,
    write_json,
)
from arabic_short_drama.contracts.segment.prompt import parse_segment_script
from arabic_short_drama.core.contract_ids import (
    SEEDANCE_PROMPT_INTERNAL_AUDIT_CONTRACT,
)
from arabic_short_drama.core.project_domain import (
    TARGET_LANGUAGE,
    ProjectDomainError,
    validate_arabic_dialogue,
)

PROMPT_AUDIT_DIR_RELATIVE = Path(
    ".pending/virtual-production/prompt-audits"
)
PROMPT_AUDIT_RULESET_RELATIVE = Path(
    "skills/virtual-production/references/"
    "seedance-2-prompt-audit-contract.md"
)
PROMPT_AUTHORING_RULESET_RELATIVE = Path(
    "skills/virtual-production/references/"
    "seedance-2-prompt-authoring-contract.md"
)
PROMPT_AUDIT_CHECKS = (
    "three_section_structure",
    "eight_core_elements",
    "reference_mapping_and_readable_nouns",
    "one_dominant_camera_family_per_shot",
    "quality_and_anti_distortion_fallback",
    "storyboard_authority_no_silent_invention",
    "character_presence_and_lifecycle_authority",
    "eyeline_axis_and_screen_direction",
    "cue_delivery_and_mouth_motion",
    "off_camera_narrator_ownership",
    "full_model_prompt_english_except_exact_arabic_dialogue",
    "arabic_dialogue_only_no_latin",
    "exact_arabic_dialogue_once_in_literal_braces",
    "seedance_audio_mode_and_post_dialogue_replacement",
)


def prompt_audit_path(task_dir: Path, segment_id: str) -> Path:
    return task_dir / PROMPT_AUDIT_DIR_RELATIVE / f"{segment_id}.json"


def build_prompt_audit_record(
    task_dir: Path,
    segment_id: str,
    *,
    review: Mapping[str, Any],
) -> dict[str, Any]:
    if set(review) != {"judgment_authority", "review_summary", "checks"}:
        raise SegmentRuntimeError(
            "Prompt audit review must contain only judgment_authority, "
            "review_summary, and checks"
        )
    if review.get("judgment_authority") != "codex_semantic_prompt_audit":
        raise SegmentRuntimeError(
            "Prompt audit judgment_authority must be codex_semantic_prompt_audit"
        )
    review_summary = review.get("review_summary")
    if not isinstance(review_summary, str) or not review_summary.strip():
        raise SegmentRuntimeError("Prompt audit review_summary must be non-empty")
    checks = review.get("checks")
    if not isinstance(checks, Mapping) or set(checks) != set(PROMPT_AUDIT_CHECKS):
        raise SegmentRuntimeError(
            "Prompt audit must explicitly judge every required semantic check"
        )
    invalid_results = {
        name: value for name, value in checks.items() if value not in {"PASS", "FAIL"}
    }
    if invalid_results:
        raise SegmentRuntimeError(
            "Prompt audit checks must use only PASS or FAIL"
        )
    normalized_checks = {name: str(checks[name]) for name in PROMPT_AUDIT_CHECKS}
    status = (
        "PASS"
        if all(result == "PASS" for result in normalized_checks.values())
        else "FAIL"
    )
    script_path = task_dir / SCRIPT_DIR_RELATIVE / f"{segment_id}.md"
    parsed = parse_segment_script(script_path)
    if parsed["segment_id"] != segment_id:
        raise SegmentRuntimeError(
            f"Prompt audit target differs from parsed Segment: {segment_id}"
        )
    arabic_lines: list[dict[str, str]] = []
    try:
        for cue in parsed["metadata"]["dialogue_cues"]:
            exact_text = validate_arabic_dialogue(
                cue["exact_text"],
                context=f"{segment_id}/{cue['line_id']} Prompt audit",
            )
            arabic_lines.append(
                {
                    "line_id": str(cue["line_id"]),
                    "text_sha256": hashlib.sha256(
                        exact_text.encode("utf-8")
                    ).hexdigest(),
                }
            )
    except (KeyError, TypeError, ProjectDomainError) as exc:
        raise SegmentRuntimeError(
            f"{segment_id} Prompt audit requires exact Arabic-only dialogue"
        ) from exc
    ruleset_components = {
        "generation_time_authoring": {
            "path": PROMPT_AUTHORING_RULESET_RELATIVE.as_posix(),
            "sha256": sha256_file(
                REPOSITORY_ROOT / PROMPT_AUTHORING_RULESET_RELATIVE
            ),
        },
        "independent_final_audit": {
            "path": PROMPT_AUDIT_RULESET_RELATIVE.as_posix(),
            "sha256": sha256_file(
                REPOSITORY_ROOT / PROMPT_AUDIT_RULESET_RELATIVE
            ),
        },
    }
    return {
        "contract": SEEDANCE_PROMPT_INTERNAL_AUDIT_CONTRACT,
        "status": status,
        "segment_id": segment_id,
        "department": "virtual-production",
        "gate": "seedance_prompt_internal_audit",
        "language": TARGET_LANGUAGE,
        "language_code": "ar",
        "spoken_authority": "storyboard_exact_arabic_dialogue",
        "seedance_audio_mode": parsed["seedance_audio_mode"],
        "model_prompt_language": "English",
        "model_prompt_language_code": "en",
        "english_text_policy": (
            "required_except_exact_arabic_dialogue_inside_braces"
        ),
        "arabic_line_authority": arabic_lines,
        "prompt_path": str(script_path.resolve()),
        "prompt_sha256": parsed["script_sha256"],
        "model_prompt_sha256": hashlib.sha256(
            str(parsed["prompt"]).encode("utf-8")
        ).hexdigest(),
        "source_storyboard_sha256": parsed["metadata"][
            "source_storyboard_sha256"
        ],
        "ruleset_components": ruleset_components,
        "ruleset_sha256": sha256_json(ruleset_components),
        "judgment_authority": "codex_semantic_prompt_audit",
        "review_summary": review_summary.strip(),
        "checks": normalized_checks,
        "human_confirmation_ready": status == "PASS",
        "provider_submission_ready": status == "PASS",
    }


def write_prompt_audit_record(
    task_dir: Path,
    segment_id: str,
    *,
    review: Mapping[str, Any],
) -> dict[str, Any]:
    task_root = task_dir.expanduser().resolve(strict=True)
    record = build_prompt_audit_record(task_root, segment_id, review=review)
    write_json(prompt_audit_path(task_root, segment_id), record)
    return record


def require_prompt_audit(
    task_dir: Path,
    parsed: dict[str, Any],
) -> dict[str, Any]:
    task_root = task_dir.expanduser().resolve(strict=True)
    segment_id = str(parsed["segment_id"])
    try:
        record = read_json(
            prompt_audit_path(task_root, segment_id),
            label=f"{segment_id} Seedance Prompt audit",
        )
    except SegmentRuntimeError as exc:
        raise SegmentRuntimeError(
            f"{segment_id} Seedance Prompt audit is missing; run "
            "virtual-production's internal Prompt audit before human "
            "confirmation"
        ) from exc
    review = {
        "judgment_authority": record.get("judgment_authority"),
        "review_summary": record.get("review_summary"),
        "checks": record.get("checks"),
    }
    expected = build_prompt_audit_record(
        task_root,
        segment_id,
        review=review,
    )
    if record != expected or expected["status"] != "PASS":
        raise SegmentRuntimeError(
            f"{segment_id} Seedance Prompt audit is missing, stale, or failed; "
            "run virtual-production's internal Prompt audit before human "
            "confirmation"
        )
    return record


def require_audited_model_prompt(
    prompt_audit: dict[str, Any],
    model_prompt: str,
    *,
    segment_id: str,
) -> str:
    actual = hashlib.sha256(model_prompt.encode("utf-8")).hexdigest()
    if prompt_audit.get("model_prompt_sha256") != actual:
        raise SegmentRuntimeError(
            f"{segment_id} model-facing Prompt changed after the internal audit"
        )
    return actual
