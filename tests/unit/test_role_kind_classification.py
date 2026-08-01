from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(
    0,
    str(REPOSITORY_ROOT / "skills/direct-production-design/scripts"),
)

from build_initial_production_design import _final_catalog  # noqa: E402
from production_design.contract import (  # noqa: E402
    ProductionDesignPlanError,
    load_production_design_plan,
)

from arabic_short_drama.contracts.role_scope import (  # noqa: E402
    _role_visual_type_budget,
)
from arabic_short_drama.core.contract_ids import (  # noqa: E402
    PRODUCTION_DESIGN_PLAN_CONTRACT,
    VOICE_GENERATION_AUTHORITY_CONTRACT,
)

WHITE = (
    "Seamless pure-white (#FFFFFF) studio backdrop; no environment, horizon, "
    "floor line, texture, gradient, tint, or background cast shadow."
)


def _visual_prompt(asset_type: str) -> dict[str, object]:
    character_exclusions = [
        "No text, subtitles, or typography.",
        "No logos or brand marks.",
        "No watermarks.",
        "No duplicate or repeated subject.",
        "One isolated single subject only; no multiview or collage.",
    ]
    general_exclusions = [
        "No text, subtitles, or typography.",
        "No logos or brand marks.",
        "No watermarks.",
        "No duplicate or repeated subject.",
    ]
    prompt: dict[str, object] = {
        "intent_en": "Create one reusable visual identity.",
        "subject_en": "One clearly readable neutral subject.",
        "background_en": (
            "One open room with stable neutral depth."
            if asset_type == "location_master"
            else WHITE
        ),
        "composition_en": "Centered complete presentation with clear silhouette.",
        "continuity": {
            "reference_asset_ids": [],
            "locks_en": ["Keep the authored identity and proportions."],
        },
        "style_en": "3D Healing Animation",
        "exclusions_en": (
            character_exclusions
            if asset_type == "character"
            else general_exclusions
        ),
    }
    return prompt


def _character(entity_id: str) -> dict[str, object]:
    return {
        "type": "character",
        "entity_id": entity_id,
        "actor_profile": {
            "name_en": entity_id.title(),
            "personality_en": "Calm, observant, and considerate.",
            "screen_presence_en": "Grounded posture and readable attention.",
            "acting_range_en": "Concern, resolve, relief, and warmth.",
        },
        "description_en": f"One reusable standalone human identity for {entity_id}.",
        "media_path": f"workspace/assets/characters/{entity_id}/identity.png",
        "generation_prompt": _visual_prompt("character"),
    }


def _voice_identity(entity_id: str) -> dict[str, object]:
    voice_description = "A clear measured adult English voice."
    voice_text = "Truth matters."
    return {
        "type": "voice_identity",
        "entity_id": entity_id,
        "voice_description_en": voice_description,
        "voice_sample_text_en": voice_text,
        "voice_generation_prompt": {
            "text_en": voice_text,
            "voice_direction_en": voice_description,
            "delivery_en": "Speak once with clear measured diction.",
            "exclusions_en": ["No music, singing, or added words."],
        },
    }


def _performance() -> dict[str, object]:
    entities = [
        {
            "entity_id": "speaker",
            "screenplay_character_name_en": "Speaker",
            "entity_kind": "individual",
            "narration_eligibility": "dialogue_only",
            "group_role_type_en": "none",
            "ensemble_member_types_en": [],
        },
        {
            "entity_id": "silent-guide",
            "screenplay_character_name_en": "Silent Guide",
            "entity_kind": "individual",
            "narration_eligibility": "none",
            "group_role_type_en": "none",
            "ensemble_member_types_en": [],
        },
        {
            "entity_id": "crowd",
            "screenplay_character_name_en": "Crowd",
            "entity_kind": "anonymous_ensemble",
            "narration_eligibility": "none",
            "group_role_type_en": "forest crowd",
            "ensemble_member_types_en": ["rabbits"],
        },
    ]
    return {
        "performance_entities": entities,
        "scene_segment_calls": [
            {
                "scene_id": "scene-001",
                "segment_id": "segment-001",
                "calls": [
                    {
                        "entity_id": "speaker",
                        "entity_kind": "individual",
                        "presence_mode": "on_screen",
                        "speaks": True,
                        "state_changing_action": False,
                    },
                    {
                        "entity_id": "silent-guide",
                        "entity_kind": "individual",
                        "presence_mode": "on_screen",
                        "speaks": False,
                        "state_changing_action": False,
                    },
                    {
                        "entity_id": "crowd",
                        "entity_kind": "anonymous_ensemble",
                        "presence_mode": "on_screen",
                        "speaks": False,
                        "state_changing_action": False,
                    },
                ],
            }
        ],
    }


def _screenplay() -> dict[str, object]:
    return {
        "production_information": {
            "Visual Style": "3D Healing Animation",
            "Narration Mode": "non_narration",
        },
        "characters": [
            {
                "entity_id": "speaker",
                "narration_eligibility": "dialogue_only",
            },
            {
                "entity_id": "silent-guide",
                "narration_eligibility": "none",
            },
            {
                "entity_id": "crowd",
                "narration_eligibility": "none",
            },
        ],
        "scenes": [{"scene_id": "scene-001"}],
    }


def _plan() -> dict[str, object]:
    return {
        "contract": PRODUCTION_DESIGN_PLAN_CONTRACT,
        "characters": [
            _character("speaker"),
            _character("silent-guide"),
        ],
        "voice_identities": [_voice_identity("speaker")],
        "ensemble_rosters": [
            {
                "type": "ensemble_roster",
                "asset_id": "group-forest-crowd",
                "group_role_type_en": "forest crowd",
                "description_en": "A reusable closed rabbit crowd roster.",
                "member_type_id": "rabbit-roster",
                "allowed_member_types_en": ["rabbits"],
                "variation_profile": {
                    "locked_traits_en": "Preserve the rabbit group identity.",
                    "allowed_variation_en": "Allow a neutral pose change.",
                },
                "media_path": "workspace/assets/role-groups/forest-crowd/group.png",
                "generation_prompt": _visual_prompt("ensemble_roster"),
            }
        ],
        "props": [],
        "costumes": [],
        "locations": [
            {
                "type": "location_master",
                "location_id": "loc-room",
                "scene_ids": ["scene-001"],
                "description_en": "One open neutral room without baked performers.",
                "included_prop_ids": [],
                "embedded_npc_asset_ids": [],
                "independent_performer_asset_ids": [
                    "speaker",
                    "silent-guide",
                    "group-forest-crowd",
                ],
                "fixed_set_elements_en": [],
                "environment_state_en": "Quiet open room.",
                "lighting_state_en": "Soft neutral daylight.",
                "palette_materials_en": "Warm matte neutral surfaces.",
                "topology": {
                    "fixed_obstacles": [],
                    "fixed_prop_placements": [],
                    "open_paths": ["clear center"],
                },
                "landmarks": ["open center"],
                "media_path": "workspace/assets/locations/room/master.png",
                "generation_prompt": _visual_prompt("location_master"),
            }
        ],
    }


class RoleKindClassificationTests(unittest.TestCase):
    def test_character_prompt_does_not_require_anatomy_language(self) -> None:
        plan = _plan()
        exclusions = " ".join(
            plan["characters"][0]["generation_prompt"]["exclusions_en"]
        ).casefold()
        self.assertNotIn("anatom", exclusions)

        performance = _performance()
        screenplay = _screenplay()
        with tempfile.TemporaryDirectory() as temporary:
            task_root = Path(temporary)
            plan_path = (
                task_root
                / "direct-production-design"
                / "production-design-plan.json"
            )
            plan_path.parent.mkdir(parents=True)
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            parsed = load_production_design_plan(
                task_root,
                performance=performance,
                screenplay=screenplay,
            )

        self.assertEqual(parsed["characters"][0]["entity_id"], "speaker")

    def test_legacy_body_and_ensemble_count_scaffolds_are_rejected(self) -> None:
        performance = _performance()
        screenplay = _screenplay()
        for field, mutate in (
            (
                "body_topology",
                lambda plan: plan["characters"][0].__setitem__(
                    "body_topology", {}
                ),
            ),
            (
                "subject_count",
                lambda plan: plan["ensemble_rosters"][0].__setitem__(
                    "subject_count", {"mode": "flexible"}
                ),
            ),
        ):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as temporary:
                plan = _plan()
                mutate(plan)
                task_root = Path(temporary)
                plan_path = (
                    task_root
                    / "direct-production-design"
                    / "production-design-plan.json"
                )
                plan_path.parent.mkdir(parents=True)
                plan_path.write_text(json.dumps(plan), encoding="utf-8")
                with self.assertRaisesRegex(ProductionDesignPlanError, field):
                    load_production_design_plan(
                        task_root,
                        performance=performance,
                        screenplay=screenplay,
                    )

    def test_budget_uses_kind_not_speech(self) -> None:
        budget = _role_visual_type_budget(_performance()["performance_entities"])
        self.assertEqual(budget["individual_character_type_count"], 2)
        self.assertEqual(budget["anonymous_ensemble_type_count"], 1)
        self.assertEqual(budget["total_role_visual_type_count"], 3)

    def test_initial_catalog_defers_speaking_voice_to_elevenlabs(self) -> None:
        performance = _performance()
        screenplay = _screenplay()
        with tempfile.TemporaryDirectory() as temporary:
            task_root = Path(temporary)
            plan_path = (
                task_root
                / "direct-production-design"
                / "production-design-plan.json"
            )
            plan_path.parent.mkdir(parents=True)
            plan_path.write_text(json.dumps(_plan()), encoding="utf-8")
            parsed = load_production_design_plan(
                task_root,
                performance=performance,
                screenplay=screenplay,
            )

        characters = {item["entity_id"]: item for item in parsed["characters"]}
        self.assertEqual(set(characters), {"speaker", "silent-guide"})
        self.assertEqual(
            [item["entity_id"] for item in parsed["voice_identities"]],
            ["speaker"],
        )
        self.assertNotIn("voice_generation_prompt", characters["silent-guide"])
        self.assertNotIn("verified_exact_counts", characters["speaker"])
        self.assertNotIn(
            "verified_exact_counts",
            characters["speaker"]["generation_prompt"],
        )
        self.assertEqual(
            [item["group_role_type_en"] for item in parsed["ensemble_rosters"]],
            ["forest crowd"],
        )
        visuals = {
            asset_id: {
                "path": f"workspace/assets/test/{asset_id}.png",
                "uri": f"https://example.com/{asset_id}.png",
            }
            for asset_id in (
                "speaker",
                "silent-guide",
                "group-forest-crowd",
                "loc-room",
            )
        }
        catalog = _final_catalog(
            parsed,
            visuals=visuals,
        )
        self.assertNotIn("voice", catalog["assets"]["speaker"])
        self.assertNotIn("voice", catalog["assets"]["silent-guide"])
        self.assertNotIn("verified_exact_counts", catalog["assets"]["speaker"])
        self.assertNotIn(
            "verified_exact_counts", catalog["assets"]["group-forest-crowd"]
        )

    def test_initial_catalog_preserves_existing_elevenlabs_voice(self) -> None:
        performance = _performance()
        screenplay = _screenplay()
        with tempfile.TemporaryDirectory() as temporary:
            task_root = Path(temporary)
            plan_path = (
                task_root
                / "direct-production-design"
                / "production-design-plan.json"
            )
            plan_path.parent.mkdir(parents=True)
            plan_path.write_text(json.dumps(_plan()), encoding="utf-8")
            parsed = load_production_design_plan(
                task_root,
                performance=performance,
                screenplay=screenplay,
            )

        visuals = {
            asset_id: {
                "path": f"workspace/assets/test/{asset_id}.png",
                "uri": f"https://example.com/{asset_id}.png",
            }
            for asset_id in (
                "speaker",
                "silent-guide",
                "group-forest-crowd",
                "loc-room",
            )
        }
        voice = {
            "description_en": "A clear measured adult English voice.",
            "reference": {
                "path": "workspace/assets/characters/speaker/voice.wav",
                "uri": "https://example.com/speaker.wav",
            },
            "generation": {
                "contract": VOICE_GENERATION_AUTHORITY_CONTRACT,
                "entity_id": "speaker",
                "voice_description_en": "A clear measured adult English voice.",
                "sample_text_en": "A complete voice sample.",
                "generation_prompt": {},
                "output": {},
                "evidence": {
                    "uri": "https://example.com/speaker.wav",
                    "words": [],
                },
            },
        }
        catalog = _final_catalog(
            parsed,
            visuals=visuals,
            existing_assets={"speaker": {"voice": voice}},
        )

        self.assertEqual(catalog["assets"]["speaker"]["voice"], voice)
        self.assertNotIn("voice", catalog["assets"]["silent-guide"])

    def test_omitting_silent_individual_is_rejected(self) -> None:
        performance = _performance()
        screenplay = _screenplay()
        plan = _plan()
        plan["characters"] = [plan["characters"][0]]
        with tempfile.TemporaryDirectory() as temporary:
            task_root = Path(temporary)
            plan_path = (
                task_root
                / "direct-production-design"
                / "production-design-plan.json"
            )
            plan_path.parent.mkdir(parents=True)
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(
                ProductionDesignPlanError,
                "Kind=individual",
            ):
                load_production_design_plan(
                    task_root,
                    performance=performance,
                    screenplay=screenplay,
                )


if __name__ == "__main__":
    unittest.main()
