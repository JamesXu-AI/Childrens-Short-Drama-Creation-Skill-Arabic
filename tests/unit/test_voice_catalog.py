from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DUBBING_SCRIPTS = REPOSITORY_ROOT / "skills" / "dubbing" / "scripts"
sys.path.insert(0, str(DUBBING_SCRIPTS))

from voice_casting import (  # noqa: E402
    VoiceCastingError,
    elevenlabs_voice_map,
    load_voice_casting,
    load_voice_catalog,
)

from arabic_short_drama.contracts.asset_catalog import (  # noqa: E402
    load_asset_catalog,
)
from arabic_short_drama.contracts.dubbing import (  # noqa: E402
    ACCENT_LOCK_PHRASE,
)
from arabic_short_drama.core.contract_ids import (  # noqa: E402
    DUBBING_VOICE_CASTING_CONTRACT,
    DUBBING_VOICE_CATALOG_CONTRACT,
    PRODUCTION_DESIGN_ASSETS_CONTRACT,
    VOICE_GENERATION_AUTHORITY_CONTRACT,
)
from arabic_short_drama.core.validation import StoryVideoError  # noqa: E402


def _voice(entity_id: str, voice_id: str) -> dict[str, object]:
    description = f"Reusable Saudi voice for {entity_id}."
    uri = f"https://example.com/{entity_id}-voice.wav"
    return {
        "description_en": description,
        "reference": {
            "path": f"workspace/voices/{entity_id}/voice.wav",
            "uri": uri,
        },
        "generation": {
            "contract": VOICE_GENERATION_AUTHORITY_CONTRACT,
            "entity_id": entity_id,
            "voice_description_en": description,
            "sample_text_ar": "نص عربي كامل لاختبار هوية الصوت المختارة.",
            "generation_prompt": {},
            "output": {},
            "elevenlabs": {"voice_id": voice_id},
            "evidence": {"uri": uri, "words": []},
        },
    }


class VoiceCatalogTests(unittest.TestCase):
    def _repository(self, root: Path, voices: dict[str, object]) -> Path:
        voice_root = root / "workspace" / "voices"
        for entity_id in voices:
            folder = voice_root / entity_id
            folder.mkdir(parents=True)
            (folder / "voice.wav").write_bytes(b"RIFF\x00\x00\x00\x00WAVE")
        (voice_root / "voices.json").write_text(
            json.dumps(
                {
                    "contract": DUBBING_VOICE_CATALOG_CONTRACT,
                    "path_resolution": "repository_root_relative",
                    "voices": voices,
                }
            ),
            encoding="utf-8",
        )
        return root

    def test_elevenlabs_binding_is_loaded_from_dubbing_voice_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._repository(root, {"lion": _voice("lion", "voice-lion")})
            catalog = load_voice_catalog(repository_root=root)

        self.assertEqual(elevenlabs_voice_map(catalog), {"lion": "voice-lion"})

    def test_voice_casting_is_task_owned_and_covers_each_speaker(self) -> None:
        sample = "هذا نص عربي واضح لاختبار النبرة والإيقاع والتنفس الطبيعي. " * 3
        description = f"Warm Saudi Arabic narrator; {ACCENT_LOCK_PHRASE}."
        with tempfile.TemporaryDirectory() as temporary:
            task_root = Path(temporary)
            casting_root = task_root / "dubbing"
            casting_root.mkdir()
            (casting_root / "voice-casting.json").write_text(
                json.dumps(
                    {
                        "contract": DUBBING_VOICE_CASTING_CONTRACT,
                        "voices": [
                            {
                                "entity_id": "narrator",
                                "voice_description_en": description,
                                "voice_sample_text_ar": sample,
                                "voice_sample_tts_text_ar": sample,
                                "voice_generation_prompt": {
                                    "text_ar": sample,
                                    "voice_direction_en": description,
                                    "delivery_en": "Natural and expressive.",
                                    "exclusions_en": ["No theatrical exaggeration."],
                                },
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            performance = {
                "scene_segment_calls": [
                    {
                        "calls": [
                            {
                                "entity_id": "narrator",
                                "entity_kind": "individual",
                                "speaks": True,
                            },
                            {
                                "entity_id": "lion",
                                "entity_kind": "individual",
                                "speaks": False,
                            },
                        ]
                    }
                ]
            }
            with patch(
                "voice_casting.load_character_performance_map",
                return_value=performance,
            ):
                casting = load_voice_casting(task_root)

        self.assertEqual(
            [voice["entity_id"] for voice in casting["voices"]],
            ["narrator"],
        )

    def test_duplicate_elevenlabs_voice_id_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._repository(
                root,
                {
                    "lion": _voice("lion", "shared-voice"),
                    "zebra": _voice("zebra", "shared-voice"),
                },
            )
            with self.assertRaisesRegex(VoiceCastingError, "voice ID is reused"):
                load_voice_catalog(repository_root=root)

    def test_visual_asset_catalog_rejects_embedded_voice_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            asset_root = root / "workspace" / "assets"
            character_root = asset_root / "characters" / "lion"
            character_root.mkdir(parents=True)
            (character_root / "identity.png").write_bytes(b"image")
            (asset_root / "assets.json").write_text(
                json.dumps(
                    {
                        "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
                        "path_resolution": "repository_root_relative",
                        "assets": {
                            "lion": {
                                "type": "character",
                                "description_en": "A visual lion identity.",
                                "generation_prompt_en": "Visual prompt.",
                                "actor_profile": {
                                    "name_en": "Lion",
                                    "personality_en": "Calm.",
                                    "screen_presence_en": "Readable.",
                                    "acting_range_en": "Concern and relief.",
                                },
                                "visual": {
                                    "path": "workspace/assets/characters/lion/identity.png",
                                    "uri": "https://example.com/lion.png",
                                },
                                "voice": _voice("lion", "voice-lion"),
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(StoryVideoError, "unknown=voice"):
                load_asset_catalog(root, repository_root=root)

    def test_visual_asset_catalog_rejects_sound_asset_types(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            asset_root = root / "workspace" / "assets"
            asset_root.mkdir(parents=True)
            (asset_root / "assets.json").write_text(
                json.dumps(
                    {
                        "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
                        "path_resolution": "repository_root_relative",
                        "assets": {
                            "lion-voice": {
                                "type": "sound",
                                "description_en": "A forbidden sound asset.",
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(StoryVideoError, "invalid type 'sound'"):
                load_asset_catalog(root, repository_root=root)


if __name__ == "__main__":
    unittest.main()
