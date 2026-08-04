from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DUBBING_SCRIPTS = REPOSITORY_ROOT / "skills" / "dubbing" / "scripts"
sys.path.insert(0, str(DUBBING_SCRIPTS))

import elevenlabs  # noqa: E402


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
            "eleven_v3",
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

    def test_tts_uses_api_key_and_minimal_v3_request(self) -> None:
        provider_prompt = "[warmly]\nم"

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
                            "characters": list(provider_prompt),
                            "character_start_times_seconds": [
                                index * 0.1
                                for index in range(len(provider_prompt))
                            ],
                            "character_end_times_seconds": [
                                (index + 1) * 0.1
                                for index in range(len(provider_prompt))
                            ],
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
            ) as urlopen,
        ):
            result = elevenlabs.synthesize_arabic_speech(
                exact_text="م",
                tts_text="م",
                prompt_text=provider_prompt,
                voice_id="voice-1",
            )

        body = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual(
            body,
            {
                "text": provider_prompt,
                "model_id": "eleven_v3",
                "voice_settings": {"stability": 1.0},
                "seed": result["seed"],
            },
        )
        self.assertEqual(result["model_id"], "eleven_v3")


if __name__ == "__main__":
    unittest.main()
