from __future__ import annotations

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
from dubbing.arabic_segment import _source_word_spans  # noqa: E402

from arabic_short_drama.contracts.dubbing import (  # noqa: E402
    ACCENT_PROFILE_ID,
    ELEVENLABS_REQUEST_SHAPE,
    PRONUNCIATION_AUTHORITY_POLICY,
    ArabicPronunciationError,
    has_current_arabic_pronunciation_contract,
    strip_arabic_diacritics,
    validate_arabic_tts_text,
    validate_eleven_v3_prompt,
)


class ArabicPronunciationTests(unittest.TestCase):
    def test_model_authored_tashkeel_preserves_locked_dialogue(self) -> None:
        exact = "نعم، أنت محق... يا عثمان."
        compiled = validate_arabic_tts_text(
            exact_text=exact,
            tts_text="نعم، أَنْتَ محق... يا عُثْمَان.",
        )

        self.assertEqual(
            compiled["tts_text"],
            "نعم، أَنْتَ محق... يا عُثْمَان.",
        )
        self.assertEqual(strip_arabic_diacritics(compiled["tts_text"]), exact)
        self.assertEqual(compiled["accent_profile_id"], ACCENT_PROFILE_ID)
        self.assertEqual(
            compiled["applied_rules"],
            ["model_authored_reversible_tashkeel"],
        )

    def test_model_can_author_contextual_feminine_form(self) -> None:
        compiled = validate_arabic_tts_text(
            exact_text="من أنت؟",
            tts_text="من أَنْتِ؟",
        )

        self.assertEqual(compiled["tts_text"], "من أَنْتِ؟")
        self.assertEqual(strip_arabic_diacritics(compiled["tts_text"]), "من أنت؟")

    def test_authored_text_cannot_carry_provider_only_tashkeel(self) -> None:
        with self.assertRaises(ArabicPronunciationError):
            validate_arabic_tts_text(
                exact_text="أَنْتَ قوي.",
                tts_text="أَنْتَ قوي.",
            )

    def test_tts_text_may_not_change_letters_or_spacing(self) -> None:
        with self.assertRaises(ArabicPronunciationError):
            validate_arabic_tts_text(
                exact_text="أنت قوي.",
                tts_text="أَنْتِ قوية.",
            )

    def test_v3_prompt_validates_optional_english_tags_and_exact_text(self) -> None:
        plain = validate_eleven_v3_prompt(
            tts_text="أَنْتَ قوي.",
            prompt_text="أَنْتَ قوي.",
        )
        self.assertEqual(plain["audio_tags"], [])

        result = validate_eleven_v3_prompt(
            tts_text="أَنْتَ قوي.",
            prompt_text="[warmly]\nأَنْتَ قوي.",
        )
        self.assertEqual(result["audio_tags"], ["[warmly]"])

        with self.assertRaisesRegex(
            ArabicPronunciationError,
            "concise English text",
        ):
            validate_eleven_v3_prompt(
                tts_text="أَنْتَ قوي.",
                prompt_text="[بهدوء] أَنْتَ قوي.",
            )
        with self.assertRaisesRegex(
            ArabicPronunciationError,
            "changes the authored TTS",
        ):
            validate_eleven_v3_prompt(
                tts_text="أَنْتَ قوي.",
                prompt_text="[warmly] أَنْتِ قوية.",
            )

    def test_successful_rooster_narration_prompt_is_a_continuous_v3_take(
        self,
    ) -> None:
        tts_text = (
            "في قرية جبلية هادية، كان أهل بيت الشيخ نايمين بهدوء وأمان… "
            "وقبل الفجر بشوي، طلع الديك فوق السور مثل عادته كل يوم."
        )
        prompt = (
            "[warmly]\n"
            "في قرية جبلية هادية، كان أهل بيت الشيخ نايمين بهدوء وأمان…\n"
            "[short pause]\n"
            "وقبل الفجر بشوي، طلع الديك فوق السور مثل عادته كل يوم."
        )

        result = validate_eleven_v3_prompt(
            tts_text=tts_text,
            prompt_text=prompt,
        )

        self.assertEqual(
            result["audio_tags"],
            ["[warmly]", "[short pause]"],
        )

    def test_persisted_contract_requires_every_saudi_lock(self) -> None:
        compiled = validate_arabic_tts_text(
            exact_text="أنت قوي.",
            tts_text="أَنْتَ قوي.",
        )
        record = {
            "language_code": "ar",
            "language_code_sent": False,
            "tts_model_id": "eleven_v3",
            "elevenlabs_request_shape": ELEVENLABS_REQUEST_SHAPE,
            "accent_profile_id": ACCENT_PROFILE_ID,
            "pronunciation_authority_policy": PRONUNCIATION_AUTHORITY_POLICY,
            "pronunciation_contract": compiled["contract"],
        }

        self.assertTrue(has_current_arabic_pronunciation_contract(record))
        record["language_code_sent"] = True
        self.assertFalse(has_current_arabic_pronunciation_contract(record))

    def test_provider_sends_model_authored_tts_text_not_subtitle_text(self) -> None:
        tts_text = "أَنْتَ قوي."
        provider_prompt = f"[warmly]\n{tts_text}"

        class _Response:
            headers = {"request-id": "request-1"}

            def __enter__(self) -> "_Response":
                return self

            def __exit__(self, *args: object) -> None:
                return None

            def read(self) -> bytes:
                characters = list(provider_prompt)
                payload = {
                    "audio_base64": base64.b64encode(b"ID3-audio").decode(
                        "ascii"
                    ),
                    "alignment": {
                        "characters": characters,
                        "character_start_times_seconds": [
                            index * 0.1 for index in range(len(characters))
                        ],
                        "character_end_times_seconds": [
                            (index + 1) * 0.1
                            for index in range(len(characters))
                        ],
                    },
                }
                return json.dumps(payload).encode("utf-8")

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
                exact_text="أنت قوي.",
                tts_text=tts_text,
                prompt_text=provider_prompt,
                voice_id="voice-123",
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
        self.assertEqual(result["exact_text"], "أنت قوي.")
        self.assertEqual(result["tts_text"], tts_text)
        self.assertEqual(
            result["pronunciation_rules"],
            ["model_authored_reversible_tashkeel"],
        )
        self.assertEqual(result["alignment"]["characters"], list(tts_text))

    def test_diacritic_timestamps_project_back_to_exact_words(self) -> None:
        exact_text = "أنت قوي."
        tts_text = "أَنْتَ قوي."
        characters = list(tts_text)
        spans = _source_word_spans(
            exact_text=exact_text,
            tts_text=tts_text,
            alignment={
                "characters": characters,
                "character_start_times_seconds": [
                    index * 0.1 for index in range(len(characters))
                ],
                "character_end_times_seconds": [
                    (index + 1) * 0.1 for index in range(len(characters))
                ],
            },
            context="L-007",
        )

        self.assertEqual([word["text"] for word in spans], ["أنت", "قوي."])
        self.assertEqual(spans[0]["start"], 0.0)
        self.assertAlmostEqual(spans[1]["start"], 0.7)


if __name__ == "__main__":
    unittest.main()
