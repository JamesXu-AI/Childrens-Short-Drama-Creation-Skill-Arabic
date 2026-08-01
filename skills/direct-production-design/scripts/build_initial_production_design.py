#!/usr/bin/env python3
"""Execute an exact model-authored production-design plan."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from aesthetic_reference import load_aesthetic_reference
from generate_visual_asset import (
    DEFAULT_IMAGE_SIZE,
    DEFAULT_TIMEOUT,
    generate_visual_asset,
)
from production_design.contract import (
    load_production_design_plan,
    render_generation_prompt,
)

from arabic_short_drama.contracts.asset_catalog import (
    ASSET_CATALOG_RELATIVE_PATH,
    ASSET_MEDIA_RELATIVE_PATH,
)
from arabic_short_drama.contracts.role_scope import (
    load_character_performance_map,
    role_asset_scope_gate,
)
from arabic_short_drama.contracts.screenplay import load_screenplay_file
from arabic_short_drama.core.contract_ids import (
    PRODUCTION_DESIGN_ASSETS_CONTRACT,
)
from arabic_short_drama.core.json_io import (
    load_json_object,
    write_json_atomic,
)
from arabic_short_drama.core.paths import ProjectPaths

REPOSITORY_ROOT = ProjectPaths.resolve(Path(__file__)).repository_root

CANDIDATE_STATE_CONTRACT = "generated-visual-candidate-state"
PUBLISH_TRANSACTION_CONTRACT = "asset-publish-transaction"
CANDIDATE_REVIEW_ROOT = ASSET_MEDIA_RELATIVE_PATH / ".generated-review"
CANDIDATE_RETRY_POLICY = {
    "automatic_retry": False,
    "max_generation_attempts": 2,
    "exhaustion_action": "prompt_authority_review",
}
CANDIDATE_ACTIVE_STATUSES = frozenset({"pending_review", "accepted"})
CANDIDATE_RETRY_STATUS = "retry_required"
CANDIDATE_ALL_STATUSES = frozenset(
    {
        *CANDIDATE_ACTIVE_STATUSES,
        CANDIDATE_RETRY_STATUS,
        "generation_in_progress",
        "authority_review_required",
    }
)
USER_REJECTION_CLASSIFICATIONS = frozenset(
    {"visible_defect", "prompt_mismatch", "verified_exact_count"}
)
INTERNAL_REJECTION_CLASSIFICATIONS = frozenset(
    {"generation_failure", "generation_interrupted", "prompt_authority_changed"}
)
GENERAL_REJECTION_CLASSIFICATIONS = frozenset(
    {"visible_defect", "prompt_mismatch"}
)


class InitialProductionDesignError(RuntimeError):
    pass


def _asset_repository_root(
    task_root: Path, repository_root: Path | None = None
) -> Path:
    return (repository_root or task_root).expanduser().resolve()


def _asset_catalog_path(task_root: Path, repository_root: Path | None = None) -> Path:
    return (
        _asset_repository_root(task_root, repository_root) / ASSET_CATALOG_RELATIVE_PATH
    )


def _load(path: Path, label: str) -> dict[str, Any]:
    return load_json_object(
        path,
        label=label,
        error_type=InitialProductionDesignError,
    )


def reusable_visual_candidate_from_current_record(
    *,
    root: Path,
    record: Any,
    asset_type: str,
) -> dict[str, str] | None:
    """Return usable media facts only; this function makes no reuse decision."""

    if not isinstance(record, dict) or record.get("type") != asset_type:
        return None
    visual = record.get("visual")
    if not isinstance(visual, dict) and asset_type == "ensemble_roster":
        members = record.get("members")
        if isinstance(members, list) and len(members) == 1:
            roster_asset = members[0].get("roster_asset")
            if isinstance(roster_asset, dict):
                visual = {
                    "path": roster_asset.get("path"),
                    "uri": roster_asset.get("uri"),
                }
    if (
        not isinstance(visual, dict)
        or set(visual) != {"path", "uri"}
        or not isinstance(visual.get("path"), str)
        or not visual["path"].strip()
        or not isinstance(visual.get("uri"), str)
        or not visual["uri"].strip()
        or not (root / visual["path"]).is_file()
    ):
        return None
    return {"path": visual["path"], "uri": visual["uri"]}


def _plan_asset_id(asset: dict[str, Any]) -> str:
    if asset["type"] == "character":
        return str(asset["entity_id"])
    if asset["type"] == "location_master":
        return str(asset["location_id"])
    return str(asset["asset_id"])


def _generation_mode(job: dict[str, Any]) -> str:
    return "serial" if job.get("depends_on") else "parallel"


def _jobs_from_model_plan(plan: dict[str, Any]) -> list[dict[str, Any]]:
    """Copy exact model fields into execution jobs; author no prompt or dependency."""

    groups = (
        plan["characters"],
        plan["ensemble_rosters"],
        plan["props"],
        plan["costumes"],
        plan["locations"],
    )
    jobs: list[dict[str, Any]] = []
    for assets in groups:
        for asset in assets:
            references = list(
                asset["generation_prompt"]["continuity"]["reference_asset_ids"]
            )
            job = {
                "asset_id": _plan_asset_id(asset),
                "kind": asset["type"],
                "target_asset": asset,
                "prompt": render_generation_prompt(asset["generation_prompt"]),
                "relative_path": Path(asset["media_path"]),
                "references": references,
                "depends_on": list(references),
                "generation_mode": "serial" if references else "parallel",
            }
            if "state_predecessor_asset_id" in asset:
                job["state_predecessor_asset_id"] = asset[
                    "state_predecessor_asset_id"
                ]
            if "verified_exact_counts" in asset:
                job["verified_exact_counts"] = [
                    {
                        "subject_en": authority["subject_en"],
                        "count": authority["count"],
                        "provenance": dict(authority["provenance"]),
                    }
                    for authority in asset["verified_exact_counts"]
                ]
            if asset["type"] == "ensemble_roster":
                job["group_role_type_en"] = asset["group_role_type_en"]
                job["allowed_member_types_en"] = list(
                    asset["allowed_member_types_en"]
                )
            jobs.append(job)
    return jobs


def _existing_assets(
    root: Path, *, repository_root: Path | None = None
) -> dict[str, Any]:
    path = _asset_catalog_path(root, repository_root)
    if not path.is_file():
        return {}
    catalog = _load(path, "production design asset catalog")
    if catalog.get("contract") != PRODUCTION_DESIGN_ASSETS_CONTRACT or not isinstance(
        catalog.get("assets"), dict
    ):
        raise InitialProductionDesignError(
            "assets.json must be the exact final production-design-assets contract"
        )
    return catalog["assets"]


def _catalog_visual_paths(assets: dict[str, Any]) -> set[str]:
    """Return every catalog-owned visual path without classifying semantics."""

    paths: set[str] = set()
    for record in assets.values():
        if not isinstance(record, dict):
            continue
        visual = record.get("visual")
        if isinstance(visual, dict) and isinstance(visual.get("path"), str):
            paths.add(visual["path"])
        if record.get("type") != "ensemble_roster":
            continue
        members = record.get("members")
        if not isinstance(members, list):
            continue
        for member in members:
            if not isinstance(member, dict):
                continue
            roster_asset = member.get("roster_asset")
            if isinstance(roster_asset, dict) and isinstance(
                roster_asset.get("path"), str
            ):
                paths.add(roster_asset["path"])
    return paths


def _uncatalogued_exact_path_matches(
    root: Path,
    jobs: list[dict[str, Any]],
    *,
    repository_root: Path | None = None,
) -> list[dict[str, str]]:
    """Expose planned media present in the library but absent from its catalog."""

    asset_repository_root = _asset_repository_root(root, repository_root)
    catalog_paths = _catalog_visual_paths(
        _existing_assets(root, repository_root=asset_repository_root)
    )
    matches: list[dict[str, str]] = []
    for job in jobs:
        relative_path = job["relative_path"].as_posix()
        if (
            relative_path not in catalog_paths
            and (asset_repository_root / relative_path).is_file()
        ):
            matches.append(
                {
                    "target_asset_id": job["asset_id"],
                    "asset_type": job["kind"],
                    "existing_media_path": relative_path,
                    "required_catalog_path": (ASSET_CATALOG_RELATIVE_PATH.as_posix()),
                }
            )
    return matches


def _semantic_reuse_review(
    root: Path,
    jobs: list[dict[str, Any]],
    *,
    force_regenerate: set[str],
    repository_root: Path | None = None,
) -> list[dict[str, Any]]:
    """Expose every usable same-type candidate; never infer semantic equivalence."""

    asset_repository_root = _asset_repository_root(root, repository_root)
    previous_assets = _existing_assets(root, repository_root=asset_repository_root)
    review: list[dict[str, Any]] = []
    for job in jobs:
        target_asset_id = job["asset_id"]
        if target_asset_id in force_regenerate:
            continue
        candidates: list[dict[str, Any]] = []
        for source_asset_id, source_record in sorted(previous_assets.items()):
            source_prompt = (
                source_record.get("generation_prompt_en")
                if isinstance(source_record, dict)
                else None
            )
            if (
                not isinstance(source_prompt, str)
                or not source_prompt.strip()
            ):
                continue
            visual = reusable_visual_candidate_from_current_record(
                root=asset_repository_root,
                record=source_record,
                asset_type=job["kind"],
            )
            if visual is None:
                continue
            candidates.append(
                {
                    "source_asset_id": source_asset_id,
                    "source_asset": {
                        key: value
                        for key, value in source_record.items()
                        if key != "visual"
                    },
                }
            )
        if not candidates:
            continue
        review.append(
            {
                "target_asset_id": target_asset_id,
                "asset_type": job["kind"],
                "target_asset": job["target_asset"],
                "generation_mode": _generation_mode(job),
                "depends_on": list(job["depends_on"]),
                "existing_candidates": candidates,
            }
        )
    return review


def _require_codex_semantic_decisions(
    review: list[dict[str, Any]],
    *,
    codex_reuse: dict[str, str],
    codex_regenerate_visual: set[str],
) -> None:
    review_by_target = {item["target_asset_id"]: item for item in review}
    review_ids = set(review_by_target)
    if set(codex_reuse) & codex_regenerate_visual:
        raise InitialProductionDesignError(
            "A semantic-review candidate cannot be both reused and regenerated"
        )
    invalid = (set(codex_reuse) | codex_regenerate_visual) - review_ids
    if invalid:
        raise InitialProductionDesignError(
            "Codex decisions do not match the current review candidates: "
            + ", ".join(sorted(invalid))
        )
    for target_asset_id, source_asset_id in sorted(codex_reuse.items()):
        valid_sources = {
            candidate["source_asset_id"]
            for candidate in review_by_target[target_asset_id]["existing_candidates"]
        }
        if source_asset_id not in valid_sources:
            raise InitialProductionDesignError(
                "Codex semantic reuse source is not a current inspected candidate: "
                f"{target_asset_id}={source_asset_id}"
            )
    reused_sources = list(codex_reuse.values())
    if len(set(reused_sources)) != len(reused_sources):
        raise InitialProductionDesignError(
            "One existing visual asset cannot be semantically assigned to multiple "
            "current target assets"
        )
    unresolved = review_ids - set(codex_reuse) - codex_regenerate_visual
    if unresolved:
        raise InitialProductionDesignError(
            "Codex semantic reuse decision required for: "
            + ", ".join(sorted(unresolved))
        )


def _reusable_visuals(
    root: Path,
    jobs: list[dict[str, Any]],
    *,
    force_regenerate: set[str],
    codex_reuse: dict[str, str],
    repository_root: Path | None = None,
) -> dict[str, dict[str, str]]:
    asset_repository_root = _asset_repository_root(root, repository_root)
    previous_assets = _existing_assets(root, repository_root=asset_repository_root)
    reusable: dict[str, dict[str, str]] = {}
    for job in jobs:
        target_asset_id = job["asset_id"]
        if target_asset_id in force_regenerate or target_asset_id not in codex_reuse:
            continue
        source_asset_id = codex_reuse[target_asset_id]
        visual = reusable_visual_candidate_from_current_record(
            root=asset_repository_root,
            record=previous_assets.get(source_asset_id),
            asset_type=job["kind"],
        )
        if visual is None:
            raise InitialProductionDesignError(
                "Codex-selected semantic reuse candidate is no longer usable: "
                f"{target_asset_id}={source_asset_id}"
            )
        reusable[target_asset_id] = visual
    return reusable


def _prompt_sha256(prompt: str) -> str:
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def _normalized_rejection_subject(value: str) -> str:
    return " ".join(value.split()).casefold()


def _verified_exact_count_authority(
    value: Any, *, label: str
) -> dict[str, Any]:
    if (
        not isinstance(value, dict)
        or set(value) != {"subject_en", "count", "provenance"}
        or not isinstance(value["subject_en"], str)
        or not value["subject_en"].strip()
        or isinstance(value["count"], bool)
        or not isinstance(value["count"], int)
        or value["count"] < 1
        or not isinstance(value["provenance"], dict)
        or set(value["provenance"])
        != {"source_task_path", "source_path", "exact_quote"}
        or any(
            not isinstance(value["provenance"][key], str)
            or not value["provenance"][key].strip()
            for key in ("source_task_path", "source_path", "exact_quote")
        )
    ):
        raise InitialProductionDesignError(f"{label} is invalid")
    return {
        "subject_en": value["subject_en"].strip(),
        "count": value["count"],
        "provenance": {
            key: value["provenance"][key].strip()
            for key in ("source_task_path", "source_path", "exact_quote")
        },
    }


def _validate_general_rejection_detail(
    detail: str, *, classification: str
) -> str:
    if not detail.strip():
        raise InitialProductionDesignError(
            f"Generated-visual {classification} rejection requires a detail"
        )
    return detail


def _canonical_user_rejection(
    job: dict[str, Any], evidence: dict[str, str]
) -> dict[str, Any]:
    if (
        not isinstance(evidence, dict)
        or set(evidence) != {"classification", "detail"}
        or evidence.get("classification") not in USER_REJECTION_CLASSIFICATIONS
        or not isinstance(evidence.get("detail"), str)
    ):
        raise InitialProductionDesignError(
            "Generated-visual rejection must use the current classified evidence "
            "shape"
        )
    classification = evidence["classification"]
    if classification in GENERAL_REJECTION_CLASSIFICATIONS:
        return {
            "classification": classification,
            "detail": _validate_general_rejection_detail(
                evidence["detail"], classification=classification
            ),
            "resolved_authority": None,
        }

    subject_key = _normalized_rejection_subject(evidence["detail"])
    if not subject_key:
        raise InitialProductionDesignError(
            "verified_exact_count rejection requires one authoritative SUBJECT"
        )
    authorities = job.get("verified_exact_counts")
    if not isinstance(authorities, list) or not authorities:
        raise InitialProductionDesignError(
            f"Generated visual {job['asset_id']} has no verified_exact_counts "
            "authority"
        )
    canonical_authorities = [
        _verified_exact_count_authority(
            authority,
            label=f"Generated visual {job['asset_id']} verified_exact_counts",
        )
        for authority in authorities
    ]
    matches = [
        authority
        for authority in canonical_authorities
        if _normalized_rejection_subject(authority["subject_en"]) == subject_key
    ]
    if len(matches) != 1:
        raise InitialProductionDesignError(
            f"verified_exact_count subject {evidence['detail'].strip()!r} does not "
            f"exactly resolve against {job['asset_id']} plan authority"
        )
    authority = matches[0]
    return {
        "classification": classification,
        "detail": authority["subject_en"],
        "resolved_authority": authority,
    }


def _internal_rejection(classification: str, detail: str) -> dict[str, Any]:
    if classification not in INTERNAL_REJECTION_CLASSIFICATIONS:
        raise InitialProductionDesignError(
            "Unknown internal generated-visual rejection classification: "
            f"{classification}"
        )
    normalized = detail.strip()
    if not normalized:
        raise InitialProductionDesignError(
            "Internal generated-visual rejection requires a detail"
        )
    return {
        "classification": classification,
        "detail": normalized,
        "resolved_authority": None,
    }


def _validated_rejection_evidence(value: Any, *, label: str) -> dict[str, Any]:
    if (
        not isinstance(value, dict)
        or set(value) != {"classification", "detail", "resolved_authority"}
        or value.get("classification")
        not in USER_REJECTION_CLASSIFICATIONS | INTERNAL_REJECTION_CLASSIFICATIONS
        or not isinstance(value.get("detail"), str)
        or not value["detail"].strip()
    ):
        raise InitialProductionDesignError(f"{label} is invalid")
    classification = value["classification"]
    resolved_authority = value["resolved_authority"]
    if classification == "verified_exact_count":
        authority = _verified_exact_count_authority(
            resolved_authority, label=f"{label}.resolved_authority"
        )
        if value["detail"] != authority["subject_en"]:
            raise InitialProductionDesignError(
                f"{label}.detail must be the canonical resolved subject"
            )
    else:
        if resolved_authority is not None:
            raise InitialProductionDesignError(
                f"{label}.resolved_authority must be null"
            )
        authority = None
    return {
        "classification": classification,
        "detail": value["detail"].strip(),
        "resolved_authority": authority,
    }


def _candidate_task_identity(root: Path, repository_root: Path) -> str:
    resolved_root = root.expanduser().resolve()
    resolved_repository = repository_root.expanduser().resolve()
    try:
        return resolved_root.relative_to(resolved_repository).as_posix()
    except ValueError:
        return resolved_root.as_posix()


def _candidate_session_relative_root(root: Path, repository_root: Path) -> Path:
    identity = _candidate_task_identity(root, repository_root)
    slug = re.sub(r"[^a-z0-9_-]+", "-", root.name.casefold()).strip("-")
    if not slug:
        slug = "task"
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:12]
    return CANDIDATE_REVIEW_ROOT / "sessions" / f"{slug}-{digest}"


def _candidate_state_path(root: Path, repository_root: Path) -> Path:
    return (
        repository_root.expanduser().resolve()
        / _candidate_session_relative_root(root, repository_root)
        / "state.json"
    )


def _empty_candidate_state(root: Path, repository_root: Path) -> dict[str, Any]:
    return {
        "contract": CANDIDATE_STATE_CONTRACT,
        "task_identity": _candidate_task_identity(root, repository_root),
        "retry_policy": dict(CANDIDATE_RETRY_POLICY),
        "assets": {},
    }


def _validate_candidate_state_entry(asset_id: str, entry: Any) -> None:
    required = {
        "asset_type",
        "intended_final_media_path",
        "prompt_sha256",
        "attempt_count",
        "status",
        "candidate",
        "rejected_candidates",
        "in_progress_media_path",
        "last_failure",
        "authority_review_reason",
    }
    if not isinstance(entry, dict) or set(entry) != required:
        raise InitialProductionDesignError(
            f"Generated-visual candidate state for {asset_id} has an invalid shape"
        )
    if (
        not isinstance(entry["asset_type"], str)
        or not entry["asset_type"]
        or not isinstance(entry["intended_final_media_path"], str)
        or not entry["intended_final_media_path"]
        or not isinstance(entry["prompt_sha256"], str)
        or not re.fullmatch(r"[0-9a-f]{64}", entry["prompt_sha256"])
        or isinstance(entry["attempt_count"], bool)
        or not isinstance(entry["attempt_count"], int)
        or entry["attempt_count"] < 0
        or entry["attempt_count"] > CANDIDATE_RETRY_POLICY["max_generation_attempts"]
        or entry["status"] not in CANDIDATE_ALL_STATUSES
        or not isinstance(entry["rejected_candidates"], list)
    ):
        raise InitialProductionDesignError(
            f"Generated-visual candidate state for {asset_id} is invalid"
        )
    if entry["attempt_count"] == 0 and entry["status"] != CANDIDATE_RETRY_STATUS:
        raise InitialProductionDesignError(
            f"Generated-visual candidate state for {asset_id} has no attempt "
            "but is not awaiting generation"
        )
    for nullable_key in (
        "in_progress_media_path",
        "last_failure",
        "authority_review_reason",
    ):
        value = entry[nullable_key]
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise InitialProductionDesignError(
                f"Generated-visual candidate state for {asset_id} has invalid "
                f"{nullable_key}"
            )
    candidate = entry["candidate"]
    if candidate is not None and (
        not isinstance(candidate, dict)
        or set(candidate) != {"review_media_path", "source_uri"}
        or not isinstance(candidate["review_media_path"], str)
        or not candidate["review_media_path"]
        or not isinstance(candidate["source_uri"], str)
        or not candidate["source_uri"]
    ):
        raise InitialProductionDesignError(
            f"Generated-visual candidate state for {asset_id} has an invalid candidate"
        )
    for rejected in entry["rejected_candidates"]:
        if (
            not isinstance(rejected, dict)
            or set(rejected)
            != {
                "attempt_count",
                "prompt_sha256",
                "classification",
                "detail",
                "resolved_authority",
                "review_media_path",
                "source_uri",
            }
            or isinstance(rejected["attempt_count"], bool)
            or not isinstance(rejected["attempt_count"], int)
            or rejected["attempt_count"] < 1
            or not isinstance(rejected["prompt_sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", rejected["prompt_sha256"])
        ):
            raise InitialProductionDesignError(
                f"Generated-visual rejection history for {asset_id} is invalid"
            )
        _validated_rejection_evidence(
            {
                key: rejected[key]
                for key in ("classification", "detail", "resolved_authority")
            },
            label=f"Generated-visual rejection history for {asset_id}",
        )
        for key in ("review_media_path", "source_uri"):
            value = rejected[key]
            if value is not None and (not isinstance(value, str) or not value):
                raise InitialProductionDesignError(
                    f"Generated-visual rejection history for {asset_id} has "
                    f"invalid {key}"
                )


def _load_candidate_state(root: Path, repository_root: Path) -> dict[str, Any]:
    path = _candidate_state_path(root, repository_root)
    if not path.is_file():
        return _empty_candidate_state(root, repository_root)
    state = _load(path, "generated-visual candidate state")
    if set(state) != {"contract", "task_identity", "retry_policy", "assets"}:
        raise InitialProductionDesignError(
            "Generated-visual candidate state must use the one current strict contract"
        )
    if (
        state["contract"] != CANDIDATE_STATE_CONTRACT
        or state["task_identity"] != _candidate_task_identity(root, repository_root)
        or state["retry_policy"] != CANDIDATE_RETRY_POLICY
        or not isinstance(state["assets"], dict)
    ):
        raise InitialProductionDesignError(
            "Generated-visual candidate state contract, task identity, or "
            "retry policy is invalid"
        )
    for asset_id, entry in state["assets"].items():
        if not isinstance(asset_id, str) or not asset_id:
            raise InitialProductionDesignError(
                "Generated-visual candidate state has an invalid asset ID"
            )
        _validate_candidate_state_entry(asset_id, entry)
    return state


def _write_candidate_state(
    root: Path, repository_root: Path, state: dict[str, Any]
) -> None:
    write_json_atomic(_candidate_state_path(root, repository_root), state)


def _repository_relative_file(
    repository_root: Path,
    relative_path: str,
    *,
    required_parent: Path | None = None,
) -> Path:
    relative = Path(relative_path)
    if relative.is_absolute():
        raise InitialProductionDesignError(
            f"Generated-visual state path must be repository-relative: {relative_path}"
        )
    root = repository_root.expanduser().resolve()
    resolved = (root / relative).resolve()
    if resolved == root or root not in resolved.parents:
        raise InitialProductionDesignError(
            f"Generated-visual state path escapes the repository: {relative_path}"
        )
    if required_parent is not None:
        parent = (root / required_parent).resolve()
        if resolved == parent or parent not in resolved.parents:
            raise InitialProductionDesignError(
                "Generated-visual state path escapes its review session: "
                f"{relative_path}"
            )
    return resolved


def _candidate_entry_for_job(
    job: dict[str, Any],
    *,
    attempt_count: int,
    status: str,
) -> dict[str, Any]:
    return {
        "asset_type": job["kind"],
        "intended_final_media_path": job["relative_path"].as_posix(),
        "prompt_sha256": _prompt_sha256(job["prompt"]),
        "attempt_count": attempt_count,
        "status": status,
        "candidate": None,
        "rejected_candidates": [],
        "in_progress_media_path": None,
        "last_failure": None,
        "authority_review_reason": None,
    }


def _entry_matches_job(entry: dict[str, Any], job: dict[str, Any]) -> bool:
    return (
        entry["asset_type"] == job["kind"]
        and entry["intended_final_media_path"] == job["relative_path"].as_posix()
        and entry["prompt_sha256"] == _prompt_sha256(job["prompt"])
    )


def _replace_path(source: Path, target: Path) -> None:
    source.replace(target)


def _archive_candidate(
    *,
    asset_id: str,
    entry: dict[str, Any],
    rejection: dict[str, Any],
    repository_root: Path,
    session_relative_root: Path,
) -> None:
    evidence = _validated_rejection_evidence(
        rejection, label=f"Generated-visual rejection for {asset_id}"
    )
    candidate = entry["candidate"]
    review_path_value = None
    source_uri = None
    if candidate is not None:
        source = _repository_relative_file(
            repository_root,
            candidate["review_media_path"],
            required_parent=session_relative_root,
        )
        if not source.is_file():
            raise InitialProductionDesignError(
                f"Generated-visual candidate file is missing for {asset_id}"
            )
        archive_relative = (
            session_relative_root
            / "rejected"
            / entry["asset_type"]
            / asset_id
            / f"attempt-{entry['attempt_count']:03d}.png"
        )
        archive = repository_root / archive_relative
        if archive.exists():
            raise InitialProductionDesignError(
                "Generated-visual rejected archive already exists for "
                f"{asset_id} attempt {entry['attempt_count']}"
            )
        archive.parent.mkdir(parents=True, exist_ok=True)
        _replace_path(source, archive)
        review_path_value = archive_relative.as_posix()
        source_uri = candidate["source_uri"]
    entry["rejected_candidates"].append(
        {
            "attempt_count": entry["attempt_count"],
            "prompt_sha256": entry["prompt_sha256"],
            **evidence,
            "review_media_path": review_path_value,
            "source_uri": source_uri,
        }
    )
    entry["candidate"] = None
    entry["in_progress_media_path"] = None
    entry["last_failure"] = None
    entry["authority_review_reason"] = None


def _recover_interrupted_attempts(
    *,
    state: dict[str, Any],
    repository_root: Path,
    session_relative_root: Path,
) -> bool:
    changed = False
    for asset_id, entry in state["assets"].items():
        if entry["status"] != "generation_in_progress":
            continue
        in_progress = entry["in_progress_media_path"]
        if in_progress is not None:
            path = _repository_relative_file(
                repository_root,
                in_progress,
                required_parent=session_relative_root,
            )
            if path.is_file():
                entry["candidate"] = {
                    "review_media_path": in_progress,
                    "source_uri": "unavailable-after-interrupted-generation",
                }
                _archive_candidate(
                    asset_id=asset_id,
                    entry=entry,
                    rejection=_internal_rejection(
                        "generation_interrupted",
                        (
                            "generation process ended before provider URI and "
                            "candidate state were committed"
                        ),
                    ),
                    repository_root=repository_root,
                    session_relative_root=session_relative_root,
                )
        entry["in_progress_media_path"] = None
        entry["last_failure"] = "generation process ended before completion"
        if entry["attempt_count"] >= CANDIDATE_RETRY_POLICY["max_generation_attempts"]:
            entry["status"] = "authority_review_required"
            entry["authority_review_reason"] = "generation retry budget exhausted"
        else:
            entry["status"] = CANDIDATE_RETRY_STATUS
        changed = True
    return changed


def _apply_generated_visual_decisions(
    *,
    state: dict[str, Any],
    jobs: list[dict[str, Any]],
    accepted: set[str],
    rejected: dict[str, dict[str, str]],
    regenerate: set[str],
    repository_root: Path,
    session_relative_root: Path,
) -> None:
    jobs_by_id = {job["asset_id"]: job for job in jobs}
    decision_ids = accepted | set(rejected) | regenerate
    unknown = decision_ids - set(jobs_by_id)
    if unknown:
        raise InitialProductionDesignError(
            "Generated-visual decision names unknown plan assets: "
            + ", ".join(sorted(unknown))
        )
    conflicting = (accepted & (set(rejected) | regenerate)) | (
        set(rejected) & regenerate
    )
    if conflicting:
        raise InitialProductionDesignError(
            "A generated visual has contradictory lifecycle decisions: "
            + ", ".join(sorted(conflicting))
        )

    for asset_id, raw_evidence in sorted(rejected.items()):
        entry = state["assets"].get(asset_id)
        evidence = _canonical_user_rejection(jobs_by_id[asset_id], raw_evidence)
        prior_rejections = entry.get("rejected_candidates", []) if entry else []
        prior_rejection = prior_rejections[-1] if prior_rejections else None
        replayed_rejection = bool(
            entry
            and entry["status"]
            in {CANDIDATE_RETRY_STATUS, "authority_review_required"}
            and entry.get("candidate") is None
            and isinstance(prior_rejection, dict)
            and prior_rejection.get("attempt_count") == entry["attempt_count"]
            and prior_rejection.get("prompt_sha256") == entry["prompt_sha256"]
            and all(
                prior_rejection.get(key) == value
                for key, value in evidence.items()
            )
        )
        if replayed_rejection:
            continue
        if entry is None or entry["status"] not in CANDIDATE_ACTIVE_STATUSES:
            raise InitialProductionDesignError(
                "Generated-visual rejection requires a current review "
                f"candidate for {asset_id}"
            )
        _archive_candidate(
            asset_id=asset_id,
            entry=entry,
            rejection=evidence,
            repository_root=repository_root,
            session_relative_root=session_relative_root,
        )
        if entry["attempt_count"] >= CANDIDATE_RETRY_POLICY["max_generation_attempts"]:
            entry["status"] = "authority_review_required"
            entry["authority_review_reason"] = (
                "visual rejected after the bounded generation retry"
            )
        else:
            entry["status"] = CANDIDATE_RETRY_STATUS

    for asset_id in sorted(accepted):
        job = jobs_by_id[asset_id]
        entry = state["assets"].get(asset_id)
        if entry is None or entry["status"] not in (
            *CANDIDATE_ACTIVE_STATUSES,
            "accepted",
        ):
            raise InitialProductionDesignError(
                "Generated-visual acceptance requires a current review "
                f"candidate for {asset_id}"
            )
        if not _entry_matches_job(entry, job):
            entry["status"] = "authority_review_required"
            entry["authority_review_reason"] = (
                "candidate prompt identity does not match current "
                "production-design authority"
            )
            raise InitialProductionDesignError(
                f"Generated-visual candidate for {asset_id} was produced "
                "from a different prompt identity"
            )
        candidate = entry["candidate"]
        if candidate is None:
            raise InitialProductionDesignError(
                "Generated-visual candidate state is missing media facts for "
                f"{asset_id}"
            )
        parsed = urlsplit(candidate["source_uri"])
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            raise InitialProductionDesignError(
                f"Generated-visual candidate for {asset_id} lacks its exact "
                "provider URI"
            )
        candidate_path = _repository_relative_file(
            repository_root,
            candidate["review_media_path"],
            required_parent=session_relative_root,
        )
        if not candidate_path.is_file():
            raise InitialProductionDesignError(
                f"Generated-visual candidate file is missing for {asset_id}"
            )
        entry["status"] = "accepted"

    for asset_id in sorted(regenerate):
        job = jobs_by_id[asset_id]
        entry = state["assets"].get(asset_id)
        if entry is None:
            continue
        if not _entry_matches_job(entry, job):
            if entry["candidate"] is not None:
                _archive_candidate(
                    asset_id=asset_id,
                    entry=entry,
                    rejection=_internal_rejection(
                        "prompt_authority_changed",
                        "superseded by current prompt authority",
                    ),
                    repository_root=repository_root,
                    session_relative_root=session_relative_root,
                )
            rejected_candidates = entry["rejected_candidates"]
            replacement = _candidate_entry_for_job(
                job, attempt_count=1, status=CANDIDATE_RETRY_STATUS
            )
            replacement["attempt_count"] = 0
            replacement["rejected_candidates"] = rejected_candidates
            state["assets"][asset_id] = replacement
            entry = replacement
        if entry["status"] in CANDIDATE_ACTIVE_STATUSES:
            raise InitialProductionDesignError(
                "Reject the current generated-visual candidate before "
                f"regenerating {asset_id}"
            )
        if entry["status"] == "authority_review_required":
            raise InitialProductionDesignError(
                "Prompt/authority review is required before another "
                f"generation for {asset_id}"
            )
        if entry["attempt_count"] >= CANDIDATE_RETRY_POLICY["max_generation_attempts"]:
            entry["status"] = "authority_review_required"
            entry["authority_review_reason"] = "generation retry budget exhausted"
            raise InitialProductionDesignError(
                "Prompt/authority review is required before another "
                f"generation for {asset_id}"
            )


def _candidate_visuals(
    *,
    state: dict[str, Any],
    jobs: list[dict[str, Any]],
    repository_root: Path,
    session_relative_root: Path,
) -> dict[str, dict[str, str]]:
    visuals: dict[str, dict[str, str]] = {}
    for job in jobs:
        asset_id = job["asset_id"]
        entry = state["assets"].get(asset_id)
        if entry is None or entry["status"] not in CANDIDATE_ACTIVE_STATUSES:
            continue
        if not _entry_matches_job(entry, job):
            entry["status"] = "authority_review_required"
            entry["authority_review_reason"] = (
                "candidate prompt identity does not match current "
                "production-design authority"
            )
            continue
        candidate = entry["candidate"]
        if candidate is None:
            raise InitialProductionDesignError(
                "Generated-visual candidate state is missing media facts for "
                f"{asset_id}"
            )
        media_path = _repository_relative_file(
            repository_root,
            candidate["review_media_path"],
            required_parent=session_relative_root,
        )
        if not media_path.is_file():
            raise InitialProductionDesignError(
                f"Generated-visual candidate file is missing for {asset_id}"
            )
        visuals[asset_id] = {
            "path": candidate["review_media_path"],
            "uri": candidate["source_uri"],
        }
    return visuals


def _record_generation_started(
    *,
    root: Path,
    repository_root: Path,
    session_relative_root: Path,
    state: dict[str, Any],
    job: dict[str, Any],
) -> Path:
    asset_id = job["asset_id"]
    entry = state["assets"].get(asset_id)
    if entry is None:
        entry = _candidate_entry_for_job(
            job,
            attempt_count=0,
            status=CANDIDATE_RETRY_STATUS,
        )
        state["assets"][asset_id] = entry
    if not _entry_matches_job(entry, job):
        raise InitialProductionDesignError(
            f"Prompt/authority review is required before generation for {asset_id}"
        )
    if entry["status"] != CANDIDATE_RETRY_STATUS:
        raise InitialProductionDesignError(
            f"Generated visual {asset_id} is not in a regeneratable lifecycle state"
        )
    if entry["attempt_count"] >= CANDIDATE_RETRY_POLICY["max_generation_attempts"]:
        entry["status"] = "authority_review_required"
        entry["authority_review_reason"] = "generation retry budget exhausted"
        _write_candidate_state(root, repository_root, state)
        raise InitialProductionDesignError(
            "Prompt/authority review is required before another generation "
            f"for {asset_id}"
        )
    entry["attempt_count"] += 1
    review_relative_path = (
        session_relative_root
        / "candidates"
        / job["kind"]
        / asset_id
        / f"attempt-{entry['attempt_count']:03d}.png"
    )
    target = repository_root / review_relative_path
    if target.exists():
        raise InitialProductionDesignError(
            f"Generated-visual attempt path already exists for {asset_id}: "
            f"{review_relative_path.as_posix()}"
        )
    entry["status"] = "generation_in_progress"
    entry["candidate"] = None
    entry["in_progress_media_path"] = review_relative_path.as_posix()
    entry["last_failure"] = None
    entry["authority_review_reason"] = None
    _write_candidate_state(root, repository_root, state)
    return review_relative_path


def _record_generation_succeeded(
    *,
    root: Path,
    repository_root: Path,
    session_relative_root: Path,
    state: dict[str, Any],
    asset_id: str,
    visual: dict[str, str],
) -> None:
    entry = state["assets"][asset_id]
    if entry["status"] != "generation_in_progress":
        raise InitialProductionDesignError(
            f"Generated visual {asset_id} completed outside an active attempt"
        )
    if visual["path"] != entry["in_progress_media_path"]:
        raise InitialProductionDesignError(
            f"Generated visual {asset_id} completed at an unexpected review path"
        )
    parsed = urlsplit(visual["uri"])
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        raise InitialProductionDesignError(
            f"Generated visual {asset_id} lacks an exact provider URI"
        )
    media = _repository_relative_file(
        repository_root,
        visual["path"],
        required_parent=session_relative_root,
    )
    if not media.is_file():
        raise InitialProductionDesignError(
            f"Generated visual {asset_id} completed without staged media"
        )
    entry["status"] = "pending_review"
    entry["candidate"] = {
        "review_media_path": visual["path"],
        "source_uri": visual["uri"],
    }
    entry["in_progress_media_path"] = None
    entry["last_failure"] = None
    _write_candidate_state(root, repository_root, state)


def _record_generation_failed(
    *,
    root: Path,
    repository_root: Path,
    session_relative_root: Path,
    state: dict[str, Any],
    asset_id: str,
    error: Exception,
) -> None:
    entry = state["assets"][asset_id]
    in_progress = entry["in_progress_media_path"]
    if in_progress is not None:
        path = _repository_relative_file(
            repository_root,
            in_progress,
            required_parent=session_relative_root,
        )
        if path.is_file():
            archive_relative = (
                session_relative_root
                / "rejected"
                / entry["asset_type"]
                / asset_id
                / f"attempt-{entry['attempt_count']:03d}.png"
            )
            archive = repository_root / archive_relative
            archive.parent.mkdir(parents=True, exist_ok=True)
            _replace_path(path, archive)
            evidence = _internal_rejection(
                "generation_failure",
                "generation failed after producing local media",
            )
            entry["rejected_candidates"].append(
                {
                    "attempt_count": entry["attempt_count"],
                    "prompt_sha256": entry["prompt_sha256"],
                    **evidence,
                    "review_media_path": archive_relative.as_posix(),
                    "source_uri": None,
                }
            )
    entry["candidate"] = None
    entry["in_progress_media_path"] = None
    entry["last_failure"] = str(error)
    if entry["attempt_count"] >= CANDIDATE_RETRY_POLICY["max_generation_attempts"]:
        entry["status"] = "authority_review_required"
        entry["authority_review_reason"] = "generation retry budget exhausted"
    else:
        entry["status"] = CANDIDATE_RETRY_STATUS
    _write_candidate_state(root, repository_root, state)


def _generate_job(
    root: Path,
    job: dict[str, Any],
    timeout: int,
    *,
    input_by_asset: dict[str, Path],
    review_relative_path: Path,
    repository_root: Path | None = None,
) -> dict[str, str]:
    asset_repository_root = _asset_repository_root(root, repository_root)
    target = asset_repository_root / review_relative_path
    result = generate_visual_asset(
        task_root=root,
        asset_id=job["asset_id"],
        asset_kind=job["kind"],
        asset_prompt=job["prompt"],
        output_path=target,
        reference_images=[
            str(asset_repository_root / input_by_asset[reference])
            for reference in job["references"]
        ],
        asset_root=asset_repository_root / ASSET_MEDIA_RELATIVE_PATH,
        size=DEFAULT_IMAGE_SIZE,
        timeout=timeout,
    )
    return {
        "path": review_relative_path.as_posix(),
        "uri": result["source_url"],
    }


def _run_dependency_graph(
    root: Path,
    jobs: list[dict[str, Any]],
    *,
    reusable: dict[str, dict[str, str]],
    timeout: int,
    max_workers: int,
    should_generate: Any | None = None,
    on_generation_start: Any | None = None,
    on_generation_succeeded: Any | None = None,
    on_generation_failed: Any | None = None,
    repository_root: Path | None = None,
) -> dict[str, dict[str, str]]:
    completed = dict(reusable)
    remaining = {
        job["asset_id"]: job for job in jobs if job["asset_id"] not in completed
    }
    while remaining:
        ready = [
            job
            for job in remaining.values()
            if set(job["depends_on"]).issubset(completed)
            and (should_generate is None or should_generate(job["asset_id"]))
        ]
        if not ready:
            blocked = {
                asset_id: job["depends_on"] for asset_id, job in remaining.items()
            }
            raise InitialProductionDesignError(
                f"Production-design dependency cycle or missing reference: {blocked}"
            )
        failures: list[str] = []
        input_by_asset = {
            asset_id: Path(media["path"]) for asset_id, media in completed.items()
        }
        with ThreadPoolExecutor(max_workers=min(max_workers, len(ready))) as executor:
            futures = {}
            for job in ready:
                if on_generation_start is None:
                    review_relative_path = (
                        CANDIDATE_REVIEW_ROOT
                        / "unmanaged"
                        / job["kind"]
                        / f"{job['asset_id']}.png"
                    )
                else:
                    review_relative_path = Path(on_generation_start(job))
                future = executor.submit(
                    _generate_job,
                    root,
                    job,
                    timeout,
                    input_by_asset=input_by_asset,
                    review_relative_path=review_relative_path,
                    repository_root=repository_root,
                )
                futures[future] = job["asset_id"]
            for future in as_completed(futures):
                asset_id = futures[future]
                try:
                    completed[asset_id] = future.result()
                    if on_generation_succeeded is not None:
                        on_generation_succeeded(asset_id, completed[asset_id])
                except Exception as exc:
                    if on_generation_failed is not None:
                        on_generation_failed(asset_id, exc)
                    failures.append(f"{asset_id}: {exc}")
        if failures:
            raise InitialProductionDesignError(
                "Seedream asset wave failed: " + " | ".join(sorted(failures))
            )
        for job in ready:
            remaining.pop(job["asset_id"])
    return completed


def _final_catalog(
    plan: dict[str, Any],
    *,
    visuals: dict[str, dict[str, str]],
    existing_assets: dict[str, Any] | None = None,
    reused_from: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Copy model semantic fields and attach only observed provider media facts."""

    assets: dict[str, Any] = dict(existing_assets or {})
    for target_asset_id, source_asset_id in (reused_from or {}).items():
        if target_asset_id != source_asset_id:
            assets.pop(source_asset_id, None)
    for character in plan["characters"]:
        asset_id = character["entity_id"]
        record = {
            "type": character["type"],
            "description_en": character["description_en"],
            "generation_prompt_en": render_generation_prompt(
                character["generation_prompt"]
            ),
            "actor_profile": character["actor_profile"],
            "visual": visuals[asset_id],
        }
        if "verified_exact_counts" in character:
            record["verified_exact_counts"] = character["verified_exact_counts"]
        assets[asset_id] = record
    for ensemble in plan["ensemble_rosters"]:
        asset_id = ensemble["asset_id"]
        record = {
            "type": ensemble["type"],
            "description_en": ensemble["description_en"],
            "generation_prompt_en": render_generation_prompt(
                ensemble["generation_prompt"]
            ),
            "group_role_type_en": ensemble["group_role_type_en"],
            "members": [
                {
                    "member_type_id": ensemble["member_type_id"],
                    "roster_asset": visuals[asset_id],
                    "allowed_member_types_en": ensemble["allowed_member_types_en"],
                    "variation_profile": ensemble["variation_profile"],
                }
            ],
        }
        if "verified_exact_counts" in ensemble:
            record["verified_exact_counts"] = ensemble["verified_exact_counts"]
        assets[asset_id] = record
    for prop in plan["props"]:
        asset_id = prop["asset_id"]
        assets[asset_id] = {
            "type": prop["type"],
            "description_en": prop["description_en"],
            "generation_prompt_en": render_generation_prompt(
                prop["generation_prompt"]
            ),
            "visual": visuals[asset_id],
        }
    for costume in plan["costumes"]:
        asset_id = costume["asset_id"]
        assets[asset_id] = {
            "type": costume["type"],
            "description_en": costume["description_en"],
            "generation_prompt_en": render_generation_prompt(
                costume["generation_prompt"]
            ),
            "character_id": costume["character_id"],
            "appearance_state_en": costume["appearance_state_en"],
            "visual": visuals[asset_id],
        }
    for location in plan["locations"]:
        asset_id = location["location_id"]
        assets[asset_id] = {
            "type": location["type"],
            "description_en": location["description_en"],
            "generation_prompt_en": render_generation_prompt(
                location["generation_prompt"]
            ),
            "included_prop_ids": location["included_prop_ids"],
            "embedded_npc_asset_ids": location["embedded_npc_asset_ids"],
            "independent_performer_asset_ids": location[
                "independent_performer_asset_ids"
            ],
            "fixed_set_elements_en": location["fixed_set_elements_en"],
            "visual": visuals[asset_id],
        }
    return {
        "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
        "path_resolution": "repository_root_relative",
        "assets": assets,
    }


def _accepted_candidate_visuals(
    *,
    state: dict[str, Any],
    jobs: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    """Return final catalog facts and the staged-to-final publication moves."""

    final_visuals: dict[str, dict[str, str]] = {}
    staged_visuals: dict[str, dict[str, str]] = {}
    for job in jobs:
        asset_id = job["asset_id"]
        entry = state["assets"].get(asset_id)
        if entry is None or entry["status"] != "accepted":
            continue
        if not _entry_matches_job(entry, job) or entry["candidate"] is None:
            raise InitialProductionDesignError(
                f"Accepted generated visual {asset_id} does not match "
                "current prompt authority"
            )
        candidate = entry["candidate"]
        final_path = job["relative_path"].as_posix()
        final_visuals[asset_id] = {
            "path": final_path,
            "uri": candidate["source_uri"],
        }
        staged_visuals[asset_id] = {
            "staged_path": candidate["review_media_path"],
            "final_path": final_path,
        }
    return final_visuals, staged_visuals


def _candidate_lifecycle_result(
    *,
    status: str,
    root: Path,
    repository_root: Path,
    state: dict[str, Any],
    jobs: list[dict[str, Any]],
    error: str | None = None,
) -> dict[str, Any]:
    jobs_by_id = {job["asset_id"]: job for job in jobs}
    rows: list[dict[str, Any]] = []
    for asset_id, entry in sorted(state["assets"].items()):
        job = jobs_by_id.get(asset_id)
        candidate = entry["candidate"]
        row: dict[str, Any] = {
            "asset_id": asset_id,
            "asset_type": entry["asset_type"],
            "lifecycle_status": entry["status"],
            "attempt_count": entry["attempt_count"],
            "max_generation_attempts": CANDIDATE_RETRY_POLICY[
                "max_generation_attempts"
            ],
            "intended_final_media_path": entry["intended_final_media_path"],
            "prompt_sha256": entry["prompt_sha256"],
            "review_media_path": (
                candidate["review_media_path"] if candidate is not None else None
            ),
            "source_uri": (candidate["source_uri"] if candidate is not None else None),
            "last_failure": entry["last_failure"],
            "authority_review_reason": entry["authority_review_reason"],
            "rejected_candidates": list(entry["rejected_candidates"]),
        }
        if job is not None and _entry_matches_job(entry, job):
            row["current_generation_prompt"] = job["prompt"]
            row["generation_mode"] = _generation_mode(job)
            row["depends_on_asset_ids"] = list(job["depends_on"])
            if "state_predecessor_asset_id" in job:
                row["state_predecessor_asset_id"] = job[
                    "state_predecessor_asset_id"
                ]
        rows.append(row)
    result: dict[str, Any] = {
        "status": status,
        "review_authority": "codex_direct_generated_visual_judgment",
        "review_prompt": (
            "direct-production-design/references/generated-visual-review.md"
        ),
        "candidate_state_contract": CANDIDATE_STATE_CONTRACT,
        "candidate_state_path": _candidate_state_path(root, repository_root)
        .relative_to(repository_root)
        .as_posix(),
        "retry_policy": dict(CANDIDATE_RETRY_POLICY),
        "generated_visual_candidates": rows,
    }
    if error is not None:
        result["error"] = error
    return result


def _committed_cleanup_root(session_root: Path) -> Path:
    return session_root.with_name(f".{session_root.name}.committed-cleanup")


def _finish_committed_publish_cleanup(
    *, repository_root: Path, session_relative_root: Path
) -> bool:
    session_root = repository_root.expanduser().resolve() / session_relative_root
    cleanup_root = _committed_cleanup_root(session_root)
    if not cleanup_root.exists():
        return False
    try:
        shutil.rmtree(cleanup_root)
    except Exception as exc:
        raise InitialProductionDesignError(
            "A committed asset publication still needs automatic cleanup: "
            f"{cleanup_root}: {exc}"
        ) from exc
    return True


def _load_publish_transaction_manifest(transaction_root: Path) -> dict[str, Any]:
    manifest = _load(
        transaction_root / "transaction.json",
        "asset publication transaction",
    )
    if set(manifest) != {"contract", "catalog_existed", "moves"} or (
        manifest["contract"] != PUBLISH_TRANSACTION_CONTRACT
        or not isinstance(manifest["catalog_existed"], bool)
        or not isinstance(manifest["moves"], list)
    ):
        raise InitialProductionDesignError(
            "Asset publication transaction must use the one current strict contract"
        )
    required_move_keys = {
        "asset_id",
        "staged_path",
        "final_path",
        "final_existed",
        "backup_path",
    }
    for move in manifest["moves"]:
        if (
            not isinstance(move, dict)
            or set(move) != required_move_keys
            or not isinstance(move["asset_id"], str)
            or not move["asset_id"]
            or not isinstance(move["staged_path"], str)
            or not move["staged_path"]
            or not isinstance(move["final_path"], str)
            or not move["final_path"]
            or not isinstance(move["final_existed"], bool)
            or not isinstance(move["backup_path"], str)
            or not move["backup_path"]
        ):
            raise InitialProductionDesignError(
                "Asset publication transaction contains an invalid media move"
            )
    return manifest


def _recover_publish_transaction(
    *, repository_root: Path, session_relative_root: Path
) -> bool:
    """Deterministically roll an interrupted publication back to staged state."""

    repository_root = repository_root.expanduser().resolve()
    session_root = repository_root / session_relative_root
    transaction_root = session_root / ".publish-transaction"
    if not transaction_root.exists():
        return False
    manifest_path = transaction_root / "transaction.json"
    if not manifest_path.is_file():
        # The current protocol writes its manifest before the first media or catalog
        # mutation. A directory without that committed manifest is preparation only.
        try:
            shutil.rmtree(transaction_root)
        except Exception as exc:
            raise InitialProductionDesignError(
                "Failed to clear an unstarted asset publication transaction: "
                f"{transaction_root}: {exc}"
            ) from exc
        return True

    manifest = _load_publish_transaction_manifest(transaction_root)
    recovery_errors: list[str] = []
    for move in reversed(manifest["moves"]):
        try:
            source = _repository_relative_file(
                repository_root,
                move["staged_path"],
                required_parent=session_relative_root,
            )
            final = _repository_relative_file(repository_root, move["final_path"])
            backup = _repository_relative_file(
                repository_root,
                move["backup_path"],
                required_parent=session_relative_root,
            )
            if not source.exists():
                if not final.is_file():
                    raise InitialProductionDesignError(
                        "Both staged and published media are missing for "
                        f"{move['asset_id']}"
                    )
                source.parent.mkdir(parents=True, exist_ok=True)
                _replace_path(final, source)
            if move["final_existed"]:
                if backup.is_file():
                    if final.exists():
                        raise InitialProductionDesignError(
                            "Cannot restore occupied final media for "
                            f"{move['asset_id']}"
                        )
                    final.parent.mkdir(parents=True, exist_ok=True)
                    _replace_path(backup, final)
                elif not final.is_file():
                    raise InitialProductionDesignError(
                        f"Original final media is missing for {move['asset_id']}"
                    )
            elif final.exists():
                raise InitialProductionDesignError(
                    f"Unexpected final media remains for {move['asset_id']}"
                )
        except Exception as exc:
            recovery_errors.append(f"{move['asset_id']}: {exc}")

    catalog_path = repository_root / ASSET_CATALOG_RELATIVE_PATH
    catalog_ready = transaction_root / "assets.json.ready"
    catalog_backup = transaction_root / "catalog.backup.json"
    try:
        if catalog_backup.is_file():
            if catalog_path.exists():
                catalog_path.unlink()
            catalog_path.parent.mkdir(parents=True, exist_ok=True)
            _replace_path(catalog_backup, catalog_path)
        elif manifest["catalog_existed"]:
            if not catalog_path.is_file():
                raise InitialProductionDesignError(
                    "Original asset catalog is missing during publication recovery"
                )
        elif not catalog_ready.exists() and catalog_path.exists():
            # No original catalog existed and the ready file has been consumed, so
            # the current catalog is the interrupted transaction's new catalog.
            catalog_path.unlink()
    except Exception as exc:
        recovery_errors.append(f"asset catalog: {exc}")

    if recovery_errors:
        raise InitialProductionDesignError(
            "Automatic asset publication recovery failed: "
            + " | ".join(recovery_errors)
        )
    try:
        shutil.rmtree(transaction_root)
    except Exception as exc:
        raise InitialProductionDesignError(
            "Asset publication was rolled back but transaction cleanup must be "
            f"retried automatically: {transaction_root}: {exc}"
        ) from exc
    return True


def _publish_asset_transaction(
    *,
    repository_root: Path,
    session_relative_root: Path,
    catalog: dict[str, Any],
    staged_visuals: dict[str, dict[str, str]],
) -> None:
    """Publish media and catalog together, restoring all inputs on failure."""

    repository_root = repository_root.expanduser().resolve()
    session_root = repository_root / session_relative_root
    catalog_path = repository_root / ASSET_CATALOG_RELATIVE_PATH
    transaction_root = session_root / ".publish-transaction"
    _finish_committed_publish_cleanup(
        repository_root=repository_root,
        session_relative_root=session_relative_root,
    )
    _recover_publish_transaction(
        repository_root=repository_root,
        session_relative_root=session_relative_root,
    )

    moves: list[tuple[str, Path, Path]] = []
    seen_sources: set[Path] = set()
    seen_finals: set[Path] = set()
    for asset_id, move in sorted(staged_visuals.items()):
        if set(move) != {"staged_path", "final_path"}:
            raise InitialProductionDesignError(
                f"Asset publication move for {asset_id} has an invalid shape"
            )
        source = _repository_relative_file(
            repository_root,
            move["staged_path"],
            required_parent=session_relative_root,
        )
        final = _repository_relative_file(repository_root, move["final_path"])
        review_root = repository_root / CANDIDATE_REVIEW_ROOT
        if review_root in final.parents or final == catalog_path:
            raise InitialProductionDesignError(
                f"Final media path is invalid for {asset_id}: {move['final_path']}"
            )
        if not source.is_file():
            raise InitialProductionDesignError(
                f"Accepted staged media is missing for {asset_id}: "
                f"{move['staged_path']}"
            )
        if source in seen_sources or final in seen_finals:
            raise InitialProductionDesignError(
                "Asset publication contains duplicate staged or final media paths"
            )
        seen_sources.add(source)
        seen_finals.add(final)
        moves.append((asset_id, source, final))

    transaction_root.mkdir(parents=True)
    catalog_ready = transaction_root / "assets.json.ready"
    catalog_backup = transaction_root / "catalog.backup.json"
    manifest_moves = []
    for index, (asset_id, source, final) in enumerate(moves, start=1):
        backup = (
            transaction_root / "media-backups" / f"{index:03d}-{asset_id}{final.suffix}"
        )
        manifest_moves.append(
            {
                "asset_id": asset_id,
                "staged_path": source.relative_to(repository_root).as_posix(),
                "final_path": final.relative_to(repository_root).as_posix(),
                "final_existed": final.exists(),
                "backup_path": backup.relative_to(repository_root).as_posix(),
            }
        )
    manifest = {
        "contract": PUBLISH_TRANSACTION_CONTRACT,
        "catalog_existed": catalog_path.exists(),
        "moves": manifest_moves,
    }
    try:
        write_json_atomic(transaction_root / "transaction.json", manifest)
        write_json_atomic(catalog_ready, catalog)
        for move in manifest_moves:
            source = repository_root / move["staged_path"]
            final = repository_root / move["final_path"]
            backup = repository_root / move["backup_path"]
            final.parent.mkdir(parents=True, exist_ok=True)
            if move["final_existed"]:
                backup.parent.mkdir(parents=True, exist_ok=True)
                _replace_path(final, backup)
            _replace_path(source, final)
        if manifest["catalog_existed"]:
            _replace_path(catalog_path, catalog_backup)
        _replace_path(catalog_ready, catalog_path)
    except Exception as exc:
        try:
            _recover_publish_transaction(
                repository_root=repository_root,
                session_relative_root=session_relative_root,
            )
        except Exception as recovery_exc:
            raise InitialProductionDesignError(
                f"Atomic asset publication failed: {exc}; automatic rollback "
                f"also failed and will be retried: {recovery_exc}"
            ) from exc
        raise InitialProductionDesignError(
            f"Atomic asset publication failed and was rolled back: {exc}"
        ) from exc

    cleanup_root = _committed_cleanup_root(session_root)
    try:
        _replace_path(session_root, cleanup_root)
    except Exception as exc:
        try:
            _recover_publish_transaction(
                repository_root=repository_root,
                session_relative_root=session_relative_root,
            )
        except Exception as recovery_exc:
            raise InitialProductionDesignError(
                "Asset publication committed but cleanup initialization and "
                f"automatic rollback failed: {exc}; {recovery_exc}"
            ) from exc
        raise InitialProductionDesignError(
            f"Asset publication cleanup failed and the commit was rolled back: {exc}"
        ) from exc
    try:
        shutil.rmtree(cleanup_root)
    except Exception as exc:
        raise InitialProductionDesignError(
            "Asset publication committed, but cleanup is pending and will be "
            f"retried automatically: {cleanup_root}: {exc}"
        ) from exc


def _inspect_reuse(
    root: Path,
    jobs: list[dict[str, Any]],
    candidate_state: dict[str, Any],
    *,
    codex_reuse: dict[str, str],
    codex_regenerate: set[str],
    decision_ids: set[str],
    inspect_only: bool,
) -> dict[str, Any]:
    job_ids = {job["asset_id"] for job in jobs}
    state_asset_ids = set(candidate_state["assets"])
    if set(codex_reuse) & state_asset_ids:
        raise InitialProductionDesignError(
            "An asset with generated-visual lifecycle state cannot switch "
            "to library reuse"
        )
    review = _semantic_reuse_review(
        root,
        jobs,
        force_regenerate=state_asset_ids,
        repository_root=REPOSITORY_ROOT,
    )
    uncatalogued = _uncatalogued_exact_path_matches(
        root,
        jobs,
        repository_root=REPOSITORY_ROOT,
    )
    if inspect_only:
        if decision_ids:
            raise InitialProductionDesignError(
                "--inspect-semantic-reuse cannot be combined with asset decisions"
            )
        return {
            "result": {
                "status": "REVIEW_REQUIRED" if review or uncatalogued else "PASS",
                "review_authority": (
                    "codex_asset_library_recovery"
                    if uncatalogued
                    else "codex_direct_semantic_judgment"
                ),
                "review_prompt": (
                    "direct-production-design/references/"
                    "asset-semantic-reuse-review.md"
                ),
                "asset_library_root": ASSET_MEDIA_RELATIVE_PATH.as_posix(),
                "asset_catalog_path": ASSET_CATALOG_RELATIVE_PATH.as_posix(),
                "uncatalogued_exact_path_matches": uncatalogued,
                "candidates": review,
                "generated_visual_state_path": (
                    _candidate_state_path(root, REPOSITORY_ROOT)
                    .relative_to(REPOSITORY_ROOT)
                    .as_posix()
                    if candidate_state["assets"]
                    else None
                ),
            }
        }
    if uncatalogued:
        details = ", ".join(
            f"{item['target_asset_id']}={item['existing_media_path']}"
            for item in uncatalogued
        )
        raise InitialProductionDesignError(
            "Asset-library recovery required before generation. Planned visual "
            "media already exists under workspace/assets but is absent from "
            f"workspace/assets/assets.json: {details}. Recover and validate its "
            "catalog semantics and provider URI; do not regenerate or overwrite it."
        )
    return {
        "result": None,
        "review": review,
        "state_asset_ids": state_asset_ids,
        "semantic_regenerate": codex_regenerate - state_asset_ids,
        "stale_state_ids": state_asset_ids - job_ids,
    }


def _advance_candidates(
    root: Path,
    jobs: list[dict[str, Any]],
    candidate_state: dict[str, Any],
    inspection: dict[str, Any],
    *,
    session_relative_root: Path,
    codex_reuse: dict[str, str],
    codex_regenerate: set[str],
    codex_accept_generated: set[str],
    codex_reject_generated: dict[str, dict[str, str]],
    timeout: int,
    max_workers: int,
) -> tuple[dict[str, Any] | None, dict[str, dict[str, str]]]:
    try:
        _apply_generated_visual_decisions(
            state=candidate_state,
            jobs=jobs,
            accepted=codex_accept_generated,
            rejected=codex_reject_generated,
            regenerate=codex_regenerate,
            repository_root=REPOSITORY_ROOT,
            session_relative_root=session_relative_root,
        )
    finally:
        if candidate_state["assets"]:
            _write_candidate_state(root, REPOSITORY_ROOT, candidate_state)
    _require_codex_semantic_decisions(
        inspection["review"],
        codex_reuse=codex_reuse,
        codex_regenerate_visual=inspection["semantic_regenerate"],
    )
    reusable = _reusable_visuals(
        root,
        jobs,
        force_regenerate=(
            inspection["state_asset_ids"] | inspection["semantic_regenerate"]
        ),
        codex_reuse=codex_reuse,
        repository_root=REPOSITORY_ROOT,
    )
    staged_candidates = _candidate_visuals(
        state=candidate_state,
        jobs=jobs,
        repository_root=REPOSITORY_ROOT,
        session_relative_root=session_relative_root,
    )
    stale_state_ids = inspection["stale_state_ids"]
    if stale_state_ids:
        return (
            _candidate_lifecycle_result(
                status="AUTHORITY_REVIEW_REQUIRED",
                root=root,
                repository_root=REPOSITORY_ROOT,
                state=candidate_state,
                jobs=jobs,
                error=(
                    "Generated-visual state contains assets absent from the "
                    "current plan: " + ", ".join(sorted(stale_state_ids))
                ),
            ),
            reusable,
        )
    authority_blockers = {
        asset_id
        for asset_id, entry in candidate_state["assets"].items()
        if entry["status"] == "authority_review_required"
    }
    if authority_blockers:
        _write_candidate_state(root, REPOSITORY_ROOT, candidate_state)
        return (
            _candidate_lifecycle_result(
                status="AUTHORITY_REVIEW_REQUIRED",
                root=root,
                repository_root=REPOSITORY_ROOT,
                state=candidate_state,
                jobs=jobs,
                error=(
                    "Prompt/authority review required for: "
                    + ", ".join(sorted(authority_blockers))
                ),
            ),
            reusable,
        )
    retry_blockers = {
        asset_id
        for asset_id, entry in candidate_state["assets"].items()
        if entry["status"] == CANDIDATE_RETRY_STATUS
        and asset_id not in codex_regenerate
    }
    if retry_blockers:
        return (
            _candidate_lifecycle_result(
                status="REGENERATION_REQUIRED",
                root=root,
                repository_root=REPOSITORY_ROOT,
                state=candidate_state,
                jobs=jobs,
                error=(
                    "Explicit regeneration decision required for: "
                    + ", ".join(sorted(retry_blockers))
                ),
            ),
            reusable,
        )

    completed_visuals = {**reusable, **staged_candidates}
    try:
        _run_dependency_graph(
            root,
            jobs,
            reusable=completed_visuals,
            timeout=timeout,
            max_workers=max_workers,
            should_generate=lambda asset_id: (
                asset_id not in candidate_state["assets"]
                or asset_id in codex_regenerate
            ),
            on_generation_start=lambda job: _record_generation_started(
                root=root,
                repository_root=REPOSITORY_ROOT,
                session_relative_root=session_relative_root,
                state=candidate_state,
                job=job,
            ),
            on_generation_succeeded=lambda asset_id, visual: (
                _record_generation_succeeded(
                    root=root,
                    repository_root=REPOSITORY_ROOT,
                    session_relative_root=session_relative_root,
                    state=candidate_state,
                    asset_id=asset_id,
                    visual=visual,
                )
            ),
            on_generation_failed=lambda asset_id, exc: _record_generation_failed(
                root=root,
                repository_root=REPOSITORY_ROOT,
                session_relative_root=session_relative_root,
                state=candidate_state,
                asset_id=asset_id,
                error=exc,
            ),
            repository_root=REPOSITORY_ROOT,
        )
    except InitialProductionDesignError as exc:
        failed_statuses = {
            entry["status"] for entry in candidate_state["assets"].values()
        } & {CANDIDATE_RETRY_STATUS, "authority_review_required"}
        if not failed_statuses:
            raise
        status = (
            "AUTHORITY_REVIEW_REQUIRED"
            if "authority_review_required" in failed_statuses
            else "REGENERATION_REQUIRED"
        )
        return (
            _candidate_lifecycle_result(
                status=status,
                root=root,
                repository_root=REPOSITORY_ROOT,
                state=candidate_state,
                jobs=jobs,
                error=str(exc),
            ),
            reusable,
        )
    if any(
        entry["status"] == "pending_review"
        for entry in candidate_state["assets"].values()
    ):
        return (
            _candidate_lifecycle_result(
                status="REVIEW_REQUIRED",
                root=root,
                repository_root=REPOSITORY_ROOT,
                state=candidate_state,
                jobs=jobs,
            ),
            reusable,
        )
    return None, reusable


def _publish_assets(
    root: Path,
    plan: dict[str, Any],
    jobs: list[dict[str, Any]],
    candidate_state: dict[str, Any],
    reusable: dict[str, dict[str, str]],
    *,
    session_relative_root: Path,
    codex_reuse: dict[str, str],
    codex_regenerate: set[str],
    role_scope: dict[str, Any],
    aesthetic_reference: dict[str, Any] | None,
    max_workers: int,
) -> dict[str, Any]:
    accepted_visuals, staged_publication = _accepted_candidate_visuals(
        state=candidate_state,
        jobs=jobs,
    )
    final_visuals = {**reusable, **accepted_visuals}
    job_ids = {job["asset_id"] for job in jobs}
    if set(final_visuals) != job_ids:
        raise InitialProductionDesignError(
            "Every current asset must be resolved before publication: "
            + ", ".join(sorted(job_ids - set(final_visuals)))
        )
    catalog = _final_catalog(
        plan,
        visuals=final_visuals,
        existing_assets=_existing_assets(root, repository_root=REPOSITORY_ROOT),
        reused_from=codex_reuse,
    )
    accepted_asset_ids = sorted(accepted_visuals)
    _publish_asset_transaction(
        repository_root=REPOSITORY_ROOT,
        session_relative_root=session_relative_root,
        catalog=catalog,
        staged_visuals=staged_publication,
    )
    return {
        "status": "PASS",
        "role_asset_scope_gate": role_scope["status"],
        "asset_count": len(catalog["assets"]),
        "seedream_asset_job_count": len(jobs),
        "aesthetic_reference_frame_count": (
            aesthetic_reference["reference_count"]
            if aesthetic_reference is not None
            else 0
        ),
        "max_workers": max_workers,
        "asset_generation_schedule": {
            "parallel_asset_ids": sorted(
                job["asset_id"] for job in jobs if not job["depends_on"]
            ),
            "serial_asset_ids": sorted(
                job["asset_id"] for job in jobs if job["depends_on"]
            ),
            "depends_on_asset_ids": {
                job["asset_id"]: list(job["depends_on"])
                for job in sorted(jobs, key=lambda item: item["asset_id"])
            },
        },
        "codex_semantic_reuse_sources": {
            target: codex_reuse[target] for target in sorted(codex_reuse)
        },
        "codex_semantic_visual_regeneration_asset_ids": sorted(codex_regenerate),
        "codex_accepted_generated_visual_asset_ids": accepted_asset_ids,
    }


def build_task(
    task_dir: Path,
    *,
    timeout: int = DEFAULT_TIMEOUT,
    max_workers: int = 4,
    codex_reuse_asset_ids: dict[str, str] | None = None,
    codex_regenerate_visual_asset_ids: set[str] | None = None,
    codex_accept_generated_visual_asset_ids: set[str] | None = None,
    codex_reject_generated_visual_assets: dict[str, dict[str, str]] | None = None,
    inspect_semantic_reuse: bool = False,
) -> dict[str, Any]:
    root = task_dir.expanduser().resolve(strict=True)
    if not 1 <= max_workers <= 8:
        raise InitialProductionDesignError("max_workers must be 1-8")
    session_relative_root = _candidate_session_relative_root(root, REPOSITORY_ROOT)
    _finish_committed_publish_cleanup(
        repository_root=REPOSITORY_ROOT,
        session_relative_root=session_relative_root,
    )
    _recover_publish_transaction(
        repository_root=REPOSITORY_ROOT,
        session_relative_root=session_relative_root,
    )
    role_scope = role_asset_scope_gate(root)
    performance = load_character_performance_map(root)
    screenplay_path = root / "screenplay-writer" / "screenplay.md"
    screenplay = load_screenplay_file(screenplay_path)
    plan = load_production_design_plan(
        root, performance=performance, screenplay=screenplay
    )
    # Validate optional aesthetic evidence. Its authored translation must already be
    # inside each model prompt; Python never appends it.
    aesthetic_reference = load_aesthetic_reference(root)
    jobs = _jobs_from_model_plan(plan)
    job_ids = {job["asset_id"] for job in jobs}
    codex_reuse = dict(codex_reuse_asset_ids or {})
    codex_regenerate = set(codex_regenerate_visual_asset_ids or set())
    codex_accept_generated = set(codex_accept_generated_visual_asset_ids or set())
    codex_reject_generated = dict(codex_reject_generated_visual_assets or {})
    decision_ids = (
        set(codex_reuse)
        | codex_regenerate
        | codex_accept_generated
        | set(codex_reject_generated)
    )
    if decision_ids - job_ids:
        raise InitialProductionDesignError("Asset decision names an unknown plan asset")
    if (
        set(codex_reuse)
        & (codex_regenerate | codex_accept_generated | set(codex_reject_generated))
        or codex_accept_generated & (codex_regenerate | set(codex_reject_generated))
        or set(codex_reject_generated) & codex_regenerate
    ):
        raise InitialProductionDesignError("An asset has contradictory decisions")

    candidate_state = _load_candidate_state(root, REPOSITORY_ROOT)
    if _recover_interrupted_attempts(
        state=candidate_state,
        repository_root=REPOSITORY_ROOT,
        session_relative_root=session_relative_root,
    ):
        _write_candidate_state(root, REPOSITORY_ROOT, candidate_state)
    inspection = _inspect_reuse(
        root,
        jobs,
        candidate_state,
        codex_reuse=codex_reuse,
        codex_regenerate=codex_regenerate,
        decision_ids=decision_ids,
        inspect_only=inspect_semantic_reuse,
    )
    if inspection["result"] is not None:
        return inspection["result"]
    lifecycle_result, reusable = _advance_candidates(
        root,
        jobs,
        candidate_state,
        inspection,
        session_relative_root=session_relative_root,
        codex_reuse=codex_reuse,
        codex_regenerate=codex_regenerate,
        codex_accept_generated=codex_accept_generated,
        codex_reject_generated=codex_reject_generated,
        timeout=timeout,
        max_workers=max_workers,
    )
    if lifecycle_result is not None:
        return lifecycle_result
    return _publish_assets(
        root,
        plan,
        jobs,
        candidate_state,
        reusable,
        session_relative_root=session_relative_root,
        codex_reuse=codex_reuse,
        codex_regenerate=codex_regenerate,
        role_scope=role_scope,
        aesthetic_reference=aesthetic_reference,
        max_workers=max_workers,
    )


def _parse_codex_reuse_decisions(values: list[str]) -> dict[str, str]:
    decisions: dict[str, str] = {}
    for value in values:
        target_asset_id, separator, source_asset_id = value.partition("=")
        if (
            separator != "="
            or not target_asset_id.strip()
            or not source_asset_id.strip()
            or "=" in source_asset_id
        ):
            raise InitialProductionDesignError(
                "--codex-reuse-asset must use TARGET_ASSET_ID=SOURCE_ASSET_ID"
            )
        target_asset_id = target_asset_id.strip()
        source_asset_id = source_asset_id.strip()
        if target_asset_id in decisions:
            raise InitialProductionDesignError(
                f"Duplicate Codex reuse decision for {target_asset_id}"
            )
        decisions[target_asset_id] = source_asset_id
    return decisions


def _parse_generated_visual_acceptances(values: list[str]) -> set[str]:
    acceptances: set[str] = set()
    for value in values:
        asset_id = value.strip()
        if not asset_id or "=" in asset_id:
            raise InitialProductionDesignError(
                "--codex-accept-generated-visual-asset must use one ASSET_ID"
            )
        if asset_id in acceptances:
            raise InitialProductionDesignError(
                f"Duplicate generated-visual acceptance for {asset_id}"
            )
        acceptances.add(asset_id)
    return acceptances


def _parse_generated_visual_rejections(
    values: list[str],
) -> dict[str, dict[str, str]]:
    rejections: dict[str, dict[str, str]] = {}
    for value in values:
        asset_id, separator, payload = value.partition("=")
        asset_id = asset_id.strip()
        classification, class_separator, detail = payload.partition(":")
        classification = classification.strip()
        if (
            separator != "="
            or class_separator != ":"
            or not asset_id
            or classification not in USER_REJECTION_CLASSIFICATIONS
            or not detail.strip()
        ):
            raise InitialProductionDesignError(
                "--codex-reject-generated-visual-asset must use exactly one of "
                "ASSET_ID=visible_defect:REASON, "
                "ASSET_ID=prompt_mismatch:REASON, or "
                "ASSET_ID=verified_exact_count:SUBJECT"
            )
        if asset_id in rejections:
            raise InitialProductionDesignError(
                f"Duplicate generated-visual rejection for {asset_id}"
            )
        if classification in GENERAL_REJECTION_CLASSIFICATIONS:
            detail = _validate_general_rejection_detail(
                detail, classification=classification
            )
        rejections[asset_id] = {
            "classification": classification,
            "detail": detail,
        }
    return rejections


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", required=True, type=Path)
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    parser.add_argument("--max-workers", type=int, default=4)
    parser.add_argument("--inspect-semantic-reuse", action="store_true")
    parser.add_argument(
        "--codex-reuse-asset",
        action="append",
        default=[],
        metavar="TARGET=SOURCE",
    )
    parser.add_argument("--codex-regenerate-visual-asset", action="append", default=[])
    parser.add_argument(
        "--codex-accept-generated-visual-asset",
        action="append",
        default=[],
        metavar="ASSET_ID",
    )
    parser.add_argument(
        "--codex-reject-generated-visual-asset",
        action="append",
        default=[],
        metavar="ASSET_ID=CLASS:DETAIL",
    )
    args = parser.parse_args()
    try:
        codex_reuse = _parse_codex_reuse_decisions(args.codex_reuse_asset)
        codex_accept_generated = _parse_generated_visual_acceptances(
            args.codex_accept_generated_visual_asset
        )
        codex_reject_generated = _parse_generated_visual_rejections(
            args.codex_reject_generated_visual_asset
        )
        result = build_task(
            args.task_dir,
            timeout=args.timeout,
            max_workers=args.max_workers,
            codex_reuse_asset_ids=codex_reuse,
            codex_regenerate_visual_asset_ids=set(args.codex_regenerate_visual_asset),
            codex_accept_generated_visual_asset_ids=codex_accept_generated,
            codex_reject_generated_visual_assets=codex_reject_generated,
            inspect_semantic_reuse=args.inspect_semantic_reuse,
        )
    except Exception as exc:
        print(
            json.dumps(
                {"status": "FAIL", "error": str(exc)}, ensure_ascii=False, indent=2
            )
        )
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return (
        0
        if result["status"]
        in {
            "PASS",
            "REVIEW_REQUIRED",
            "REGENERATION_REQUIRED",
            "AUTHORITY_REVIEW_REQUIRED",
        }
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
