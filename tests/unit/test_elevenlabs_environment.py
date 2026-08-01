from __future__ import annotations

import argparse
import base64
import json
import os
import unittest
from unittest import mock

from narrated_fable_drama.providers import elevenlabs


class ElevenLabsEnvironmentTests(unittest.TestCase):
    def test_fixed_tts_model_does_not_require_environment_duplication(self) -> None:
        with mock.patch.dict(
            os.environ,
            {"ELEVENLABS_API_KEY": "test-key"},
            clear=True,
        ):
            self.assertEqual(
                elevenlabs._model_id(),
                "eleven_multilingual_v2",
            )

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
            result["elevenlabs"]["tts_model_source"],
            "repository_contract",
        )
        self.assertEqual(
            result["elevenlabs"]["voice_authority_source"],
            "workspace/assets/assets.json",
        )
        self.assertNotIn("legacy_voice_map_override", result["elevenlabs"])
        self.assertNotIn(secret, json.dumps(result))

    def test_tts_uses_api_key_when_model_environment_is_absent(self) -> None:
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
                "narrated_fable_drama.providers.elevenlabs.urllib.request.urlopen",
                return_value=_Response(),
            ),
        ):
            result = elevenlabs.synthesize_arabic_speech(
                exact_text="م",
                voice_id="voice-1",
                seed=1,
            )

        self.assertEqual(result["model_id"], "eleven_multilingual_v2")


if __name__ == "__main__":
    unittest.main()
