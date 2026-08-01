#!/usr/bin/env python3
"""Run virtual-production's internal audit on compiled Segment Prompts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from arabic_short_drama.contracts.segment import (
    PROMPT_AUDIT_CHECKS,
    SegmentRuntimeError,
    prompt_audit_path,
    write_prompt_audit_record,
)
from arabic_short_drama.core.contract_ids import (
    SEEDANCE_PROMPT_INTERNAL_AUDIT_RUN_CONTRACT,
)


def audit_prompts(
    task_dir: Path,
    *,
    segment_id: str,
    checks: dict[str, str],
    review_summary: str,
) -> dict[str, object]:
    task_root = task_dir.expanduser().resolve(strict=True)
    record = write_prompt_audit_record(
        task_root,
        segment_id,
        review={
            "judgment_authority": "codex_semantic_prompt_audit",
            "review_summary": review_summary,
            "checks": checks,
        },
    )
    return {
        "contract": SEEDANCE_PROMPT_INTERNAL_AUDIT_RUN_CONTRACT,
        "status": record["status"],
        "department": "virtual-production",
        "gate": "seedance_prompt_internal_audit",
        "model_prompt_language": "English",
        "model_prompt_language_code": "en",
        "spoken_language": "Arabic",
        "spoken_language_code": "ar",
        "segment": segment_id,
        "record": str(prompt_audit_path(task_root, segment_id).resolve()),
    }


def _parse_checks(values: list[str]) -> dict[str, str]:
    checks: dict[str, str] = {}
    for value in values:
        name, separator, result = value.partition("=")
        if (
            not separator
            or name not in PROMPT_AUDIT_CHECKS
            or result not in {"PASS", "FAIL"}
            or name in checks
        ):
            raise SegmentRuntimeError(
                "Each --check must be one unique required NAME=PASS|FAIL judgment"
            )
        checks[name] = result
    if set(checks) != set(PROMPT_AUDIT_CHECKS):
        missing = sorted(set(PROMPT_AUDIT_CHECKS) - set(checks))
        raise SegmentRuntimeError(
            f"Prompt audit omitted required judgments: {missing}"
        )
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", required=True, type=Path)
    parser.add_argument("--segment", required=True)
    parser.add_argument("--review-summary", required=True)
    parser.add_argument("--check", action="append", default=[])
    args = parser.parse_args()
    try:
        result = audit_prompts(
            args.task_dir,
            segment_id=args.segment,
            checks=_parse_checks(args.check),
            review_summary=args.review_summary,
        )
    except Exception as exc:
        print(
            json.dumps(
                {"status": "FAIL", "error": str(exc)},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
