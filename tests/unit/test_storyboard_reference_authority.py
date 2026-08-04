from __future__ import annotations

from pathlib import Path
from unittest import mock

import pytest

from arabic_short_drama.contracts.segment import storyboard as storyboard_contract
from arabic_short_drama.contracts.segment.common import SegmentRuntimeError


@pytest.mark.parametrize(
    "direction",
    [
        {"Coverage Reset Requirement": "required: no_predecessor_media"},
        {
            "Predecessor and Evidence": (
                "segment-003 semantic route evidence; "
                "no predecessor provider media"
            )
        },
    ],
)
def test_storyboard_direction_can_forbid_predecessor_provider_media(
    direction: dict[str, str],
) -> None:
    assert storyboard_contract._direction_forbids_predecessor_media(direction)


def test_storyboard_direction_keeps_explicit_predecessor_media() -> None:
    assert not storyboard_contract._direction_forbids_predecessor_media(
        {
            "Coverage Reset Requirement": "not_required",
            "Predecessor and Evidence": "segment-004 approved final frame",
        }
    )


def _reference_plan(
    *,
    role: str,
    namespace: str,
    subject: str,
    purpose: str = "identity continuity",
    forbidden: str = "unrelated appearance",
) -> str:
    token = "@Image1" if role == "reference_image" else "@Video1"
    return "\n".join(
        [
            "### Reference Plan",
            (
                "| Provider Token | Provider Role | Asset Namespace | "
                "Readable Subject | Purpose | Shot Scope | Forbidden Inheritance |"
            ),
            "| --- | --- | --- | --- | --- | --- | --- |",
            (
                f"| {token} | {role} | {namespace} | {subject} | "
                f"{purpose} | all | {forbidden} |"
            ),
        ]
    )


def _authority(
    task_dir: Path,
    *,
    entity_id: str,
    external_narrator: bool,
) -> frozenset[str]:
    with mock.patch.object(
        storyboard_contract,
        "load_screenplay_file",
        return_value={
            "production_information": {"Narration Mode": "narration"},
            "characters": [
                {
                    "entity_id": entity_id,
                    "narration_eligibility": (
                        "storyteller" if external_narrator else "none"
                    ),
                }
            ]
        },
    ):
        return storyboard_contract._external_narrator_visual_authority(task_dir)


@pytest.mark.parametrize(
    "role",
    ["reference_image", "reference_video"],
)
def test_exact_external_narrator_namespace_fails_during_plan_compile(
    tmp_path: Path,
    role: str,
) -> None:
    authority = _authority(
        tmp_path,
        entity_id="story-voice",
        external_narrator=True,
    )

    with pytest.raises(
        SegmentRuntimeError,
        match=rf"external narrator 'story-voice'.*positive {role}",
    ):
        storyboard_contract._reference_bindings(
            tmp_path,
            "segment-001",
            _reference_plan(
                role=role,
                namespace="story-voice",
                subject="approved portrait",
            ),
            external_narrator_authority=authority,
        )


@pytest.mark.parametrize("role", ["reference_image", "reference_video"])
def test_subject_and_purpose_are_preserved_without_natural_language_judgment(
    tmp_path: Path,
    role: str,
) -> None:
    authority = _authority(
        tmp_path,
        entity_id="story-voice",
        external_narrator=True,
    )

    bindings = storyboard_contract._reference_bindings(
        tmp_path,
        "segment-001",
        _reference_plan(
            role=role,
            namespace="basma",
            subject="Portrait of Story Guide",
            purpose="preserve Story Guide external narrator appearance",
        ),
        external_narrator_authority=authority,
    )

    assert bindings[0]["asset_namespace"] == "basma"
    assert bindings[0]["readable_subject"] == "Portrait of Story Guide"
    assert bindings[0]["purpose_en"] == (
        "preserve Story Guide external narrator appearance"
    )


def test_non_narration_character_named_narrator_keeps_visual_reference(
    tmp_path: Path,
) -> None:
    authority = _authority(
        tmp_path,
        entity_id="narrator",
        external_narrator=False,
    )

    bindings = storyboard_contract._reference_bindings(
        tmp_path,
        "segment-001",
        _reference_plan(
            role="reference_image",
            namespace="narrator",
            subject="Narrator",
        ),
        external_narrator_authority=authority,
    )

    assert bindings[0]["asset_namespace"] == "narrator"
    assert bindings[0]["provider_role"] == "reference_image"
