from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from narrated_fable_drama.contracts.asset_catalog import (
    elevenlabs_voice_map,
    load_asset_catalog,
)
from narrated_fable_drama.core.contract_ids import (
    PRODUCTION_DESIGN_ASSETS_CONTRACT,
    VOICE_GENERATION_AUTHORITY_CONTRACT,
)
from narrated_fable_drama.core.validation import StoryVideoError


def _character(entity_id: str, voice_id: str) -> dict[str, object]:
    description = f"Reusable character {entity_id}."
    voice_description = f"Reusable voice for {entity_id}."
    uri = f"https://example.com/{entity_id}-voice.wav"
    return {
        "type": "character",
        "description_en": description,
        "reuse_semantic_description_en": description,
        "actor_profile": {
            "name_en": entity_id,
            "personality_en": "Calm and friendly.",
            "screen_presence_en": "Clear readable gestures.",
            "acting_range_en": "Curiosity and delight.",
        },
        "body_topology": {
            "body_plan_en": "upright biped",
            "total_limb_count": 4,
            "limb_sets": [
                {"kind_en": "arms", "count": 2, "function_en": "gesture"},
                {"kind_en": "legs", "count": 2, "function_en": "movement"},
            ],
            "non_limb_appendages": [],
            "topology_lock_en": "One head, one torso, two arms, and two legs.",
        },
        "visual": {
            "path": f"workspace/assets/characters/{entity_id}/identity.png",
            "uri": f"https://example.com/{entity_id}.png",
        },
        "voice": {
            "description_en": voice_description,
            "reference": {
                "path": f"workspace/assets/characters/{entity_id}/voice.wav",
                "uri": uri,
            },
            "generation": {
                "contract": VOICE_GENERATION_AUTHORITY_CONTRACT,
                "entity_id": entity_id,
                "voice_description_en": voice_description,
                "sample_text_en": "A complete voice sample.",
                "speech_rate": 0,
                "generation_prompt": {},
                "output": {},
                "elevenlabs": {"voice_id": voice_id},
                "evidence": {"uri": uri, "words": []},
            },
        },
    }


class AssetCatalogVoiceTests(unittest.TestCase):
    def _repository(self, root: Path, assets: dict[str, object]) -> Path:
        asset_root = root / "workspace" / "assets"
        for entity_id in assets:
            folder = asset_root / "characters" / entity_id
            folder.mkdir(parents=True)
            (folder / "identity.png").write_bytes(b"image")
            (folder / "voice.wav").write_bytes(b"RIFF\x00\x00\x00\x00WAVE")
        (asset_root / "assets.json").write_text(
            json.dumps(
                {
                    "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
                    "path_resolution": "repository_root_relative",
                    "assets": assets,
                }
            ),
            encoding="utf-8",
        )
        return root

    def test_elevenlabs_binding_is_loaded_from_assets_json(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._repository(root, {"lion": _character("lion", "voice-lion")})
            catalog = load_asset_catalog(root, repository_root=root)

        self.assertEqual(elevenlabs_voice_map(catalog), {"lion": "voice-lion"})

    def test_duplicate_elevenlabs_voice_id_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._repository(
                root,
                {
                    "lion": _character("lion", "shared-voice"),
                    "zebra": _character("zebra", "shared-voice"),
                },
            )
            with self.assertRaisesRegex(StoryVideoError, "reused by characters"):
                load_asset_catalog(root, repository_root=root)

    def test_voice_sidecar_shape_is_not_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            character = _character("lion", "voice-lion")
            del character["voice"]["generation"]
            self._repository(root, {"lion": character})
            with self.assertRaisesRegex(StoryVideoError, "missing=generation"):
                load_asset_catalog(root, repository_root=root)


if __name__ == "__main__":
    unittest.main()
