from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(
    0,
    str(REPOSITORY_ROOT / "skills/direct-production-design/scripts"),
)

from build_initial_production_design import (  # noqa: E402
    _final_catalog,
    _jobs_from_model_plan,
)
from production_design.contract import (  # noqa: E402
    ProductionDesignPlanError,
    _generation_prompt,
    load_production_design_plan,
    render_generation_prompt,
    validate_generation_prompt_text,
)

from arabic_short_drama.contracts import role_scope  # noqa: E402
from arabic_short_drama.contracts.asset_catalog import load_asset_catalog  # noqa: E402
from arabic_short_drama.core.contract_ids import (  # noqa: E402
    PRODUCTION_DESIGN_PLAN_CONTRACT,
)
from arabic_short_drama.core.validation import StoryVideoError  # noqa: E402

_OMIT = object()
PURE_WHITE_BACKGROUND_EN = (
    "Seamless pure-white (#FFFFFF) studio backdrop; no environment, horizon, "
    "floor line, texture, gradient, tint, or background cast shadow."
)


def _task_root(
    tmp_path: Path,
    task_name: str = "source-story",
    *,
    include_exact_counts: bool = True,
) -> Path:
    task_root = tmp_path / "workspace" / "tasks" / task_name
    (task_root / "screenplay-writer").mkdir(parents=True)
    authority_text = (
        "Basma is a kind bee.\n"
        "Basma has exactly two wings.\n"
        "Six rescue birds arrive together.\n"
        if include_exact_counts
        else "Basma is a kind bee.\nRescue birds arrive together.\n"
    )
    (task_root / "story.md").write_text(
        authority_text,
        encoding="utf-8",
    )
    (task_root / "screenplay-writer/screenplay.md").write_text(
        authority_text,
        encoding="utf-8",
    )
    return task_root


def _provenance(quote: str) -> dict[str, str]:
    return {
        "source_task_path": "workspace/tasks/source-story",
        "source_path": "story.md",
        "exact_quote": quote,
    }


def _exact_count(subject: str, count: int, quote: str) -> dict[str, object]:
    return {
        "subject_en": subject,
        "count": count,
        "provenance": _provenance(quote),
    }


def _prompt(
    *,
    subject: str,
    composition: str = "Centered complete presentation with a clear silhouette.",
    verified: object = _OMIT,
) -> dict[str, object]:
    prompt: dict[str, object] = {
        "intent_en": "Create one reusable visual identity.",
        "subject_en": subject,
        "background_en": PURE_WHITE_BACKGROUND_EN,
        "composition_en": composition,
        "continuity": {
            "reference_asset_ids": [],
            "locks_en": ["Keep the authored identity and proportions."],
        },
        "style_en": "3D Healing Animation",
        "exclusions_en": [
            "No text, subtitles, or typography.",
            "No logos or brand marks.",
            "No watermarks.",
            "No duplicate or repeated subject.",
            "One isolated single subject only; no multiview or collage.",
        ],
    }
    if verified is not _OMIT:
        prompt["verified_exact_counts"] = verified
    return prompt


def _actor_profile() -> dict[str, str]:
    return {
        "name_en": "Basma",
        "personality_en": "Kind, observant, and calm.",
        "screen_presence_en": "A warm, readable, gentle presence.",
        "acting_range_en": "Concern, focus, reassurance, and relief.",
    }


def _character(
    prompt: dict[str, object], *, verified: object = _OMIT
) -> dict[str, object]:
    result: dict[str, object] = {
        "type": "character",
        "entity_id": "basma",
        "actor_profile": _actor_profile(),
        "description_en": "A reusable seven years old two-tone bee identity.",
        "media_path": "workspace/assets/characters/basma.png",
        "generation_prompt": prompt,
    }
    if verified is not _OMIT:
        result["verified_exact_counts"] = verified
    return result


def _ensemble(
    prompt: dict[str, object], *, verified: object = _OMIT
) -> dict[str, object]:
    result: dict[str, object] = {
        "type": "ensemble_roster",
        "asset_id": "rescue-birds",
        "group_role_type_en": "rescue birds",
        "description_en": "A reusable rescue-bird group identity.",
        "member_type_id": "rescue-bird-member",
        "allowed_member_types_en": ["rescue birds"],
        "variation_profile": {
            "locked_traits_en": "Keep the shared rescue-bird design language.",
            "allowed_variation_en": "Allow qualitative pose and expression variation.",
        },
        "media_path": "workspace/assets/ensembles/rescue-birds.png",
        "generation_prompt": prompt,
    }
    if verified is not _OMIT:
        result["verified_exact_counts"] = verified
    return result


def _prop(
    asset_id: str,
    *,
    references: list[str] | None = None,
    predecessor: object = _OMIT,
) -> dict[str, object]:
    prompt = _prompt(subject=f"One reusable {asset_id} prop state.")
    prompt["continuity"]["reference_asset_ids"] = list(references or [])
    result: dict[str, object] = {
        "type": "prop",
        "asset_id": asset_id,
        "description_en": f"The reusable {asset_id} prop state.",
        "media_path": f"workspace/assets/props/{asset_id}.png",
        "generation_prompt": prompt,
    }
    if predecessor is not _OMIT:
        result["state_predecessor_asset_id"] = predecessor
    return result


def _plan(
    character: dict[str, object], ensemble: dict[str, object]
) -> dict[str, object]:
    return {
        "characters": [character],
        "ensemble_rosters": [ensemble],
        "props": [],
        "costumes": [],
        "locations": [],
    }


def _performance() -> dict[str, object]:
    return {
        "performance_entities": [
            {
                "entity_id": "basma",
                "screenplay_character_name_en": "Basma",
                "entity_kind": "individual",
                "group_role_type_en": "none",
                "ensemble_member_types_en": [],
            },
            {
                "entity_id": "rescue-bird-group",
                "screenplay_character_name_en": "Rescue Birds",
                "entity_kind": "anonymous_ensemble",
                "group_role_type_en": "rescue birds",
                "ensemble_member_types_en": ["rescue birds"],
            },
        ],
        "scene_segment_calls": [],
    }


def _screenplay() -> dict[str, object]:
    return {
        "production_information": {
            "Narration Mode": "non_narration",
            "Visual Style": "3D Healing Animation",
        },
        "characters": [
            {"entity_id": "basma", "narration_eligibility": "none"},
            {
                "entity_id": "rescue-bird-group",
                "narration_eligibility": "none",
            },
        ],
        "scenes": [],
    }


def _load_plan(
    task_root: Path,
    character: dict[str, object],
    ensemble: dict[str, object],
    *,
    props: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    payload = {
        "contract": PRODUCTION_DESIGN_PLAN_CONTRACT,
        **_plan(character, ensemble),
    }
    payload["props"] = list(props or [])
    path = task_root / "direct-production-design/production-design-plan.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    return load_production_design_plan(
        task_root,
        performance=_performance(),
        screenplay=_screenplay(),
    )


def test_prop_state_predecessor_authorizes_a_serial_generation_chain(
    tmp_path: Path,
) -> None:
    task_root = _task_root(tmp_path, include_exact_counts=False)
    base = _prop("lantern-unlit")
    lit = _prop(
        "lantern-lit",
        references=["lantern-unlit"],
        predecessor="lantern-unlit",
    )

    parsed = _load_plan(
        task_root,
        _character(_prompt(subject="A reusable bee identity.")),
        _ensemble(_prompt(subject="A reusable rescue-bird group identity.")),
        props=[base, lit],
    )

    assert parsed["props"][1]["state_predecessor_asset_id"] == "lantern-unlit"
    assert parsed["props"][1]["generation_prompt"]["continuity"][
        "reference_asset_ids"
    ] == ["lantern-unlit"]
    jobs = {job["asset_id"]: job for job in _jobs_from_model_plan(parsed)}
    assert jobs["lantern-unlit"]["generation_mode"] == "parallel"
    assert jobs["lantern-lit"]["generation_mode"] == "serial"
    assert jobs["lantern-lit"]["depends_on"] == ["lantern-unlit"]


def test_asset_state_predecessors_must_not_form_a_cycle(tmp_path: Path) -> None:
    task_root = _task_root(tmp_path, include_exact_counts=False)
    first = _prop(
        "lantern-unlit",
        references=["lantern-lit"],
        predecessor="lantern-lit",
    )
    second = _prop(
        "lantern-lit",
        references=["lantern-unlit"],
        predecessor="lantern-unlit",
    )

    with pytest.raises(ProductionDesignPlanError, match="contain a cycle"):
        _load_plan(
            task_root,
            _character(_prompt(subject="A reusable bee identity.")),
            _ensemble(_prompt(subject="A reusable rescue-bird group identity.")),
            props=[first, second],
        )


def _write_catalog(
    tmp_path: Path,
    catalog: dict[str, object],
    visuals: dict[str, dict[str, str]],
) -> None:
    for visual in visuals.values():
        path = tmp_path / visual["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"image")
    catalog_path = tmp_path / "workspace/assets/assets.json"
    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    catalog_path.write_text(json.dumps(catalog), encoding="utf-8")


def test_bee_and_birds_need_no_body_or_count_scaffold(tmp_path: Path) -> None:
    task_root = _task_root(tmp_path, include_exact_counts=False)
    character_prompt = _generation_prompt(
        _prompt(subject="A 7-year-old two-tone bee in a three-quarter 3D view."),
        label="character basma.generation_prompt",
        asset_type="character",
        task_root=task_root,
        expected_verified_exact_counts=None,
    )
    ensemble_prompt = _generation_prompt(
        _prompt(subject="A readable group of rescue birds in 4K-styled 3D rendering."),
        label="ensemble rescue-birds.generation_prompt",
        asset_type="ensemble_roster",
        task_root=task_root,
        expected_verified_exact_counts=None,
    )
    character = _character(character_prompt)
    ensemble = _ensemble(ensemble_prompt)
    visuals = {
        "basma": {
            "path": "workspace/assets/characters/basma.png",
            "uri": "https://example.com/basma.png",
        },
        "rescue-birds": {
            "path": "workspace/assets/ensembles/rescue-birds.png",
            "uri": "https://example.com/rescue-birds.png",
        },
    }

    parsed = _load_plan(task_root, character, ensemble)
    catalog = _final_catalog(parsed, visuals=visuals)
    _write_catalog(tmp_path, catalog, visuals)
    loaded = load_asset_catalog(task_root, repository_root=tmp_path)

    assert "verified_exact_counts" not in character
    assert "verified_exact_counts" not in character_prompt
    assert "verified_exact_counts" not in parsed["characters"][0]
    assert (
        "verified_exact_counts"
        not in parsed["characters"][0]["generation_prompt"]
    )
    assert "verified_exact_counts" not in loaded["assets"]["basma"]
    assert "verified_exact_counts" not in ensemble
    assert "verified_exact_counts" not in ensemble_prompt
    assert "verified_exact_counts" not in parsed["ensemble_rosters"][0]
    assert (
        "verified_exact_counts"
        not in parsed["ensemble_rosters"][0]["generation_prompt"]
    )
    assert "verified_exact_counts" not in loaded["assets"]["rescue-birds"]
    assert set(loaded["assets"]["rescue-birds"]["members"][0]["roster_asset"]) == {
        "path",
        "uri",
    }


def test_upstream_natural_language_never_forces_structured_counts(
    tmp_path: Path,
) -> None:
    task_root = _task_root(tmp_path)
    no_count_character = _character(_prompt(subject="A reusable bee identity."))
    no_count_ensemble = _ensemble(
        _prompt(subject="A reusable rescue-bird group identity.")
    )

    parsed = _load_plan(task_root, no_count_character, no_count_ensemble)

    assert "verified_exact_counts" not in parsed["characters"][0]
    assert "verified_exact_counts" not in parsed["ensemble_rosters"][0]


def test_duplicate_story_and_screenplay_facts_need_one_carried_authority(
    tmp_path: Path,
) -> None:
    task_root = _task_root(tmp_path)
    wings = _exact_count("wings", 2, "Basma has exactly two wings.")
    birds = _exact_count("rescue birds", 6, "Six rescue birds arrive together.")
    character = _character(
        _prompt(subject="A bee with two wings.", verified=[wings]),
        verified=[wings],
    )
    ensemble = _ensemble(
        _prompt(subject="Six rescue birds.", verified=[birds]),
        verified=[birds],
    )

    parsed = _load_plan(task_root, character, ensemble)

    assert parsed["characters"][0]["verified_exact_counts"] == [wings]
    assert parsed["ensemble_rosters"][0]["verified_exact_counts"] == [birds]
    visuals = {
        "basma": {
            "path": "workspace/assets/characters/basma.png",
            "uri": "https://example.com/basma.png",
        },
        "rescue-birds": {
            "path": "workspace/assets/ensembles/rescue-birds.png",
            "uri": "https://example.com/rescue-birds.png",
        },
    }
    catalog = _final_catalog(parsed, visuals=visuals)
    _write_catalog(tmp_path, catalog, visuals)
    loaded = load_asset_catalog(task_root, repository_root=tmp_path)
    assert loaded["assets"]["basma"]["verified_exact_counts"] == [wings]
    assert loaded["assets"]["rescue-birds"]["verified_exact_counts"] == [birds]


def test_body_count_with_visual_adjective_remains_explicit_authority(
    tmp_path: Path,
) -> None:
    task_root = _task_root(tmp_path, include_exact_counts=False)
    wing_quote = "Basma has exactly two translucent wings."
    bird_quote = "Six rescue birds arrive together."
    authority_text = f"{wing_quote}\n{bird_quote}\n"
    (task_root / "story.md").write_text(authority_text, encoding="utf-8")
    (task_root / "screenplay-writer/screenplay.md").write_text(
        authority_text, encoding="utf-8"
    )
    wings = _exact_count("wings", 2, wing_quote)
    birds = _exact_count("rescue birds", 6, bird_quote)
    character = _character(
        _prompt(
            subject="A bee with exactly two translucent wings.",
            verified=[wings],
        ),
        verified=[wings],
    )
    ensemble = _ensemble(
        _prompt(subject="Six rescue birds.", verified=[birds]),
        verified=[birds],
    )

    parsed = _load_plan(task_root, character, ensemble)
    visuals = {
        "basma": {
            "path": "workspace/assets/characters/basma.png",
            "uri": "https://example.com/basma.png",
        },
        "rescue-birds": {
            "path": "workspace/assets/ensembles/rescue-birds.png",
            "uri": "https://example.com/rescue-birds.png",
        },
    }
    catalog = _final_catalog(parsed, visuals=visuals)
    _write_catalog(tmp_path, catalog, visuals)
    loaded = load_asset_catalog(task_root, repository_root=tmp_path)

    assert parsed["characters"][0]["verified_exact_counts"] == [wings]
    assert loaded["assets"]["basma"]["verified_exact_counts"] == [wings]


def test_body_attribute_counts_do_not_become_body_part_authority(
    tmp_path: Path,
) -> None:
    task_root = _task_root(tmp_path, include_exact_counts=False)
    attribute_text = (
        "Basma has two wing colors.\n"
        "Basma has two wing patterns.\n"
        "Basma has two wing markings.\n"
        "Basma has two body colors.\n"
        "Rescue birds arrive together.\n"
    )
    (task_root / "story.md").write_text(attribute_text, encoding="utf-8")
    (task_root / "screenplay-writer/screenplay.md").write_text(
        attribute_text, encoding="utf-8"
    )

    parsed = _load_plan(
        task_root,
        _character(
            _prompt(
                subject=(
                    "Basma has two wing colors, two wing patterns, and two wing "
                    "markings."
                )
            )
        ),
        _ensemble(_prompt(subject="A reusable rescue-bird group identity.")),
    )

    assert "verified_exact_counts" not in parsed["characters"][0]
    assert "verified_exact_counts" not in parsed["characters"][0][
        "generation_prompt"
    ]


def test_ambiguous_nearby_counts_do_not_create_omission_authority(
    tmp_path: Path,
) -> None:
    task_root = _task_root(tmp_path, include_exact_counts=False)
    ambiguous = (
        "Basma saw two birds with wings.\n"
        "Six firefighters rescue birds.\n"
        "Basma has a 7-year-old body design with a two-tone body palette in 3D.\n"
    )
    (task_root / "story.md").write_text(ambiguous, encoding="utf-8")
    (task_root / "screenplay-writer/screenplay.md").write_text(
        ambiguous, encoding="utf-8"
    )

    parsed = _load_plan(
        task_root,
        _character(_prompt(subject="A reusable two-tone bee identity in 3D.")),
        _ensemble(_prompt(subject="A reusable rescue-bird group identity.")),
    )

    assert "verified_exact_counts" not in parsed["characters"][0]
    assert "verified_exact_counts" not in parsed["ensemble_rosters"][0]


def test_validator_does_not_parse_complex_quote_semantics(
    tmp_path: Path,
) -> None:
    task_root = _task_root(tmp_path, include_exact_counts=False)
    quote = (
        "While hovering beside the lantern, Basma visibly carries a matched set "
        "of exactly two translucent wings."
    )
    (task_root / "story.md").write_text(
        quote + "\nRescue birds arrive together.\n", encoding="utf-8"
    )
    wings = _exact_count("wings", 2, quote)

    parsed = _load_plan(
        task_root,
        _character(
            _prompt(subject="A bee with two wings.", verified=[wings]),
            verified=[wings],
        ),
        _ensemble(_prompt(subject="A reusable rescue-bird group identity.")),
    )

    assert parsed["characters"][0]["verified_exact_counts"] == [wings]


@pytest.mark.parametrize(
    ("quote", "subject", "count"),
    [
        ("Basma is a 7-year-old bee.", "bee", 7),
        ("Basma is a two-tone bee.", "bee", 2),
        ("Basma saw two birds with wings.", "wings", 2),
    ],
)
def test_structured_count_validation_does_not_interpret_quote_meaning(
    tmp_path: Path,
    quote: str,
    subject: str,
    count: int,
) -> None:
    task_root = _task_root(tmp_path, include_exact_counts=False)
    (task_root / "story.md").write_text(quote + "\n", encoding="utf-8")
    authority = _exact_count(subject, count, quote)
    character = _character(
        _prompt(subject="A reusable bee identity.", verified=[authority]),
        verified=[authority],
    )
    ensemble = _ensemble(
        _prompt(subject="A reusable rescue-bird group identity.")
    )

    parsed = _load_plan(task_root, character, ensemble)

    visuals = {
        "basma": {
            "path": "workspace/assets/characters/basma.png",
            "uri": "https://example.com/basma.png",
        },
        "rescue-birds": {
            "path": "workspace/assets/ensembles/rescue-birds.png",
            "uri": "https://example.com/rescue-birds.png",
        },
    }
    catalog = _final_catalog(parsed, visuals=visuals)
    _write_catalog(tmp_path, catalog, visuals)
    loaded = load_asset_catalog(task_root, repository_root=tmp_path)

    assert parsed["characters"][0]["verified_exact_counts"] == [authority]
    assert loaded["assets"]["basma"]["verified_exact_counts"] == [authority]


def test_ensemble_count_validator_does_not_interpret_quote_meaning(
    tmp_path: Path,
) -> None:
    task_root = _task_root(tmp_path, include_exact_counts=False)
    quote = "Six firefighters rescue birds."
    (task_root / "story.md").write_text(quote + "\n", encoding="utf-8")
    birds = _exact_count("rescue birds", 6, quote)
    character = _character(_prompt(subject="A reusable bee identity."))
    ensemble = _ensemble(
        _prompt(subject="A rescue-bird group.", verified=[birds]),
        verified=[birds],
    )

    parsed = _load_plan(task_root, character, ensemble)

    visuals = {
        "basma": {
            "path": "workspace/assets/characters/basma.png",
            "uri": "https://example.com/basma.png",
        },
        "rescue-birds": {
            "path": "workspace/assets/ensembles/rescue-birds.png",
            "uri": "https://example.com/rescue-birds.png",
        },
    }
    catalog = _final_catalog(parsed, visuals=visuals)
    _write_catalog(tmp_path, catalog, visuals)
    loaded = load_asset_catalog(task_root, repository_root=tmp_path)

    assert parsed["ensemble_rosters"][0]["verified_exact_counts"] == [birds]
    assert loaded["assets"]["rescue-birds"]["verified_exact_counts"] == [birds]


@pytest.mark.parametrize(
    "safe_phrase",
    [
        "A 7-year-old bee with a two-tone body.",
        "A seven years old bee with dual-color styling.",
        "A bee with 双色 styling in a three-quarter view.",
        "A bee designed for 2D, 3D, 4K, and 1080p output.",
        "A bee, age 7 with softly modeled wings.",
        "A bee aged seven with folded wings.",
        "A bee with two colors on the wings.",
        "A bee with two color wings.",
        "A bee with 3-D wings rendered softly.",
        "A 4 K render with wings.",
        "A 1080 p render with wings.",
        "A three quarters view with readable wings.",
        "A bee with two wing colors, two wing patterns, and two wing markings.",
    ],
)
def test_non_authority_numbers_are_not_misclassified(
    tmp_path: Path, safe_phrase: str
) -> None:
    normalized = _generation_prompt(
        _prompt(subject=safe_phrase),
        label="character basma.generation_prompt",
        asset_type="character",
        task_root=_task_root(tmp_path),
        expected_verified_exact_counts=None,
    )

    assert normalized["subject_en"] == safe_phrase
    assert "verified_exact_counts" not in normalized


@pytest.mark.parametrize(
    "phrase",
    [
        "four wings",
        "thirteen wings",
        "four translucent wings",
        "two gently folded wings",
    ],
)
def test_freeform_body_count_language_is_not_code_adjudicated(
    tmp_path: Path, phrase: str
) -> None:
    task_root = _task_root(tmp_path)
    prompt = _generation_prompt(
        _prompt(subject=f"A bee with {phrase}."),
        label="character basma.generation_prompt",
        asset_type="character",
        task_root=task_root,
        expected_verified_exact_counts=None,
    )
    character = _character(prompt)
    character["description_en"] = f"A bee with {phrase}."
    parsed = _load_plan(
        task_root,
        character,
        _ensemble(_prompt(subject="A reusable rescue-bird group identity.")),
    )
    visuals = {
        "basma": {
            "path": "workspace/assets/characters/basma.png",
            "uri": "https://example.com/basma.png",
        },
        "rescue-birds": {
            "path": "workspace/assets/ensembles/rescue-birds.png",
            "uri": "https://example.com/rescue-birds.png",
        },
    }
    catalog = _final_catalog(parsed, visuals=visuals)
    _write_catalog(tmp_path, catalog, visuals)
    loaded = load_asset_catalog(task_root, repository_root=tmp_path)

    assert "verified_exact_counts" not in parsed["characters"][0]
    assert "verified_exact_counts" not in loaded["assets"]["basma"]


def test_freeform_ensemble_count_language_is_not_code_adjudicated(
    tmp_path: Path,
) -> None:
    normalized = _generation_prompt(
        _prompt(subject="Six fully visible rescue birds."),
        label="ensemble rescue-birds.generation_prompt",
        asset_type="ensemble_roster",
        task_root=_task_root(tmp_path),
        expected_verified_exact_counts=None,
    )

    assert normalized["subject_en"] == "Six fully visible rescue birds."
    assert "verified_exact_counts" not in normalized


def test_ensemble_adjective_token_is_not_a_group_count_target(
    tmp_path: Path,
) -> None:
    normalized = _generation_prompt(
        _prompt(subject="Six rescue vehicles are used as neutral set dressing."),
        label="ensemble rescue-birds.generation_prompt",
        asset_type="ensemble_roster",
        task_root=_task_root(tmp_path),
        expected_verified_exact_counts=None,
    )

    assert normalized["subject_en"].startswith("Six rescue vehicles")
    assert "verified_exact_counts" not in normalized


def test_verified_counts_require_exact_asset_prompt_mirroring(tmp_path: Path) -> None:
    task_root = _task_root(tmp_path)
    wings = _exact_count("wings", 2, "Basma has exactly two wings.")
    birds = _exact_count("rescue birds", 6, "Six rescue birds arrive together.")

    character_prompt = _generation_prompt(
        _prompt(subject="A bee with two wings.", verified=[wings]),
        label="character basma.generation_prompt",
        asset_type="character",
        task_root=task_root,
        expected_verified_exact_counts=[wings],
    )
    ensemble_prompt = _generation_prompt(
        _prompt(subject="Six rescue birds.", verified=[birds]),
        label="ensemble rescue-birds.generation_prompt",
        asset_type="ensemble_roster",
        task_root=task_root,
        expected_verified_exact_counts=[birds],
    )
    assert character_prompt["verified_exact_counts"] == [wings]
    assert ensemble_prompt["verified_exact_counts"] == [birds]

    with pytest.raises(ProductionDesignPlanError, match="exactly mirror"):
        _generation_prompt(
            _prompt(subject="A bee with two wings."),
            label="character basma.generation_prompt",
            asset_type="character",
            task_root=task_root,
            expected_verified_exact_counts=[wings],
        )
    with pytest.raises(ProductionDesignPlanError, match="must be omitted"):
        _generation_prompt(
            _prompt(subject="A bee.", verified=[wings]),
            label="character basma.generation_prompt",
            asset_type="character",
            task_root=task_root,
            expected_verified_exact_counts=None,
        )

    rendered = render_generation_prompt(character_prompt)
    assert (
        validate_generation_prompt_text(
            rendered, asset_type="character", task_root=task_root
        )
        == rendered
    )


def test_old_body_topology_and_subject_count_are_rejected(tmp_path: Path) -> None:
    task_root = _task_root(tmp_path)
    character_prompt = _generation_prompt(
        _prompt(subject="A bee."),
        label="character basma.generation_prompt",
        asset_type="character",
        task_root=task_root,
        expected_verified_exact_counts=None,
    )
    ensemble_prompt = _generation_prompt(
        _prompt(subject="A rescue-bird group."),
        label="ensemble rescue-birds.generation_prompt",
        asset_type="ensemble_roster",
        task_root=task_root,
        expected_verified_exact_counts=None,
    )
    visuals = {
        "basma": {
            "path": "workspace/assets/characters/basma.png",
            "uri": "https://example.com/basma.png",
        },
        "rescue-birds": {
            "path": "workspace/assets/ensembles/rescue-birds.png",
            "uri": "https://example.com/rescue-birds.png",
        },
    }
    catalog = _final_catalog(
        _plan(_character(character_prompt), _ensemble(ensemble_prompt)),
        visuals=visuals,
    )
    catalog["assets"]["basma"]["body_topology"] = {}
    _write_catalog(tmp_path, catalog, visuals)
    with pytest.raises(StoryVideoError, match="unknown=body_topology"):
        load_asset_catalog(task_root, repository_root=tmp_path)

    del catalog["assets"]["basma"]["body_topology"]
    catalog["assets"]["rescue-birds"]["members"][0]["roster_asset"][
        "subject_count"
    ] = {"mode": "flexible"}
    _write_catalog(tmp_path, catalog, visuals)
    with pytest.raises(StoryVideoError, match="unknown=subject_count"):
        load_asset_catalog(task_root, repository_root=tmp_path)


def test_shared_reuse_and_catalog_retain_verified_counts(tmp_path: Path) -> None:
    task_root = _task_root(tmp_path)
    unrelated_task = _task_root(tmp_path, "unrelated-story")
    wings = _exact_count("wings", 2, "Basma has exactly two wings.")
    prompt = _generation_prompt(
        _prompt(subject="A bee with two wings.", verified=[wings]),
        label="character basma.generation_prompt",
        asset_type="character",
        task_root=task_root,
        expected_verified_exact_counts=[wings],
    )
    character = _character(prompt, verified=[wings])
    ensemble_prompt = _generation_prompt(
        _prompt(subject="A rescue-bird group."),
        label="ensemble rescue-birds.generation_prompt",
        asset_type="ensemble_roster",
        task_root=task_root,
        expected_verified_exact_counts=None,
    )
    visuals = {
        "basma": {
            "path": "workspace/assets/characters/basma.png",
            "uri": "https://example.com/basma.png",
        },
        "rescue-birds": {
            "path": "workspace/assets/ensembles/rescue-birds.png",
            "uri": "https://example.com/rescue-birds.png",
        },
    }

    catalog = _final_catalog(
        _plan(character, _ensemble(ensemble_prompt)), visuals=visuals
    )
    _write_catalog(tmp_path, catalog, visuals)
    loaded = load_asset_catalog(unrelated_task, repository_root=tmp_path)
    assert loaded["assets"]["basma"]["verified_exact_counts"] == [wings]
    assert '"verified_exact_counts"' in loaded["assets"]["basma"][
        "generation_prompt_en"
    ]
    assert "verified_exact_counts" not in loaded["assets"]["rescue-birds"]


def test_narration_narrator_is_voice_only_and_not_a_static_image_reference(
    tmp_path: Path,
) -> None:
    performance = {
        "performance_entities": [
            {
                "entity_id": "narrator",
                "screenplay_character_name_en": "Narrator",
                "entity_kind": "individual",
                "narration_eligibility": "storyteller",
            },
            {
                "entity_id": "basma",
                "screenplay_character_name_en": "Basma",
                "entity_kind": "individual",
                "narration_eligibility": "none",
            },
        ],
        "scene_segment_calls": [
            {
                "scene_id": "scene-001",
                "segment_id": "segment-001",
                "calls": [
                    {
                        "entity_id": "narrator",
                        "entity_kind": "individual",
                        "presence_mode": "voice_over",
                        "speaks": True,
                        "line_ids": ["L-001"],
                    },
                    {
                        "entity_id": "basma",
                        "entity_kind": "individual",
                        "presence_mode": "on_screen",
                        "speaks": False,
                        "line_ids": [],
                    },
                ],
            }
        ],
    }
    screenplay = {
        "production_information": {"Narration Mode": "narration"},
        "characters": [
            {"entity_id": "narrator", "narration_eligibility": "storyteller"},
            {"entity_id": "basma", "narration_eligibility": "none"},
        ],
        "environments": [
            {"environment_id": "garden", "scene_ids_json": ["scene-001"]}
        ],
        "scenes": [
            {
                "scene_id": "scene-001",
                "primary_time_en": "day",
                "primary_place_en": "garden",
                "segment_ids_json": ["segment-001"],
            }
        ],
    }
    with (
        patch.object(
            role_scope,
            "load_character_performance_map",
            return_value=performance,
        ),
        patch.object(role_scope, "load_screenplay_file", return_value=screenplay),
    ):
        result = role_scope.role_asset_scope_gate(tmp_path)

    assert [row["entity_id"] for row in result["individual_entities"]] == ["basma"]
    assert "voice_identities" not in result
    segment = result["segment_scopes"][0]
    assert segment["individual_entity_ids"] == ["basma"]
    assert "speaking_individual_entity_ids" not in segment
    assert "voice_identity_entity_ids" not in segment
    assert segment["static_reference_image_count"] == 2
    assert result["role_visual_type_budget"]["total_role_visual_type_count"] == 1
