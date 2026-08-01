from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

from arabic_short_drama.provider_runtime import SeedMediaError

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DUBBING_SCRIPTS = REPOSITORY_ROOT / "skills" / "dubbing" / "scripts"
sys.path.insert(0, str(DUBBING_SCRIPTS))

import elevenlabs  # noqa: E402

VOICE_SETTINGS = {
    "stability": 0.72,
    "similarity_boost": 0.86,
    "style": 0.0,
    "use_speaker_boost": True,
    "speed": 1.0,
}


class ElevenLabsEnvironmentTests(unittest.TestCase):
    def test_config_reports_status_without_exposing_api_key(self) -> None:
        secret = "elevenlabs-secret-value"
        with mock.patch.dict(
            os.environ,
            {"ELEVENLABS_API_KEY": secret},
            clear=True,
        ):
            result = elevenlabs.command_config(argparse.Namespace())

        self.assertTrue(result["configured"])
        self.assertTrue(result["elevenlabs"]["credentials"])
        self.assertEqual(
            result["elevenlabs"]["tts_model_id"],
            "eleven_multilingual_v2",
        )
        self.assertEqual(
            result["elevenlabs"]["voice_authority_source"],
            "workspace/voices/voices.json",
        )
        self.assertEqual(
            set(result["elevenlabs"]),
            {
                "base_url",
                "credentials",
                "tts_model_id",
                "voice_design_model_id",
                "output_format",
                "voice_authority_source",
            },
        )
        self.assertNotIn(secret, json.dumps(result))

    def test_tts_voice_settings_require_complete_asset_authority(self) -> None:
        incomplete = dict(VOICE_SETTINGS)
        del incomplete["speed"]

        with self.assertRaisesRegex(SeedMediaError, r"missing=\['speed'\]"):
            elevenlabs._voice_settings(
                speed=1.0,
                approved_settings=incomplete,
            )

    def test_tts_uses_api_key_and_asset_voice_settings(self) -> None:
        class _Response:
            headers = {"request-id": "request-1"}

            def __enter__(self) -> "_Response":
                return self

            def __exit__(self, *args: object) -> None:
                return None

            def read(self) -> bytes:
                return json.dumps(
                    {
                        "audio_base64": base64.b64encode(b"ID3").decode(
                            "ascii"
                        ),
                        "alignment": {
                            "characters": ["م"],
                            "character_start_times_seconds": [0.0],
                            "character_end_times_seconds": [0.2],
                        },
                    }
                ).encode("utf-8")

        with (
            mock.patch.dict(
                os.environ,
                {"ELEVENLABS_API_KEY": "test-key"},
                clear=True,
            ),
            mock.patch(
                "elevenlabs.urllib.request.urlopen",
                return_value=_Response(),
            ),
        ):
            result = elevenlabs.synthesize_arabic_speech(
                exact_text="م",
                tts_text="م",
                voice_id="voice-1",
                seed=1,
                voice_settings=VOICE_SETTINGS,
            )

        self.assertEqual(result["model_id"], "eleven_multilingual_v2")


if __name__ == "__main__":
    unittest.main()
