from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(
    0,
    str(REPOSITORY_ROOT / "skills/dubbing/scripts"),
)

from generate_elevenlabs_role_voices import (  # noqa: E402
    _speaking_characters,
    _voice_design_prompt,
    _voice_name,
    inspect_role_voices,
)
from voice_reference_generation import (  # noqa: E402
    VOICE_MAX_INTERNAL_WORD_GAP_SECONDS,
    VOICE_MAX_PUNCTUATED_WORD_GAP_SECONDS,
    VoiceAuthorityError,
    _allowed_word_gap_seconds,
    _validate_dynamic_timing,
)


class VoiceReferenceTimingTests(unittest.TestCase):
    def test_inspection_requests_previews_for_the_first_missing_voice(self) -> None:
        with (
            tempfile.TemporaryDirectory() as temporary_dir,
            patch(
                "generate_elevenlabs_role_voices.load_project_context",
                return_value={
                    "target_language": "Arabic",
                    "speech_audio_source": "elevenlabs_dubbed",
                },
            ),
            patch(
                "generate_elevenlabs_role_voices._speaking_characters",
                return_value=[{"entity_id": "narrator"}],
            ),
            patch(
                "generate_elevenlabs_role_voices._load_catalog_voice_bindings",
                return_value={},
            ),
        ):
            self.assertEqual(
                inspect_role_voices(Path(temporary_dir)),
                {
                    "status": "PREVIEW_REQUIRED",
                    "entity_id": "narrator",
                    "reason": "missing role voice",
                },
            )

    def test_voice_gender_is_authored_per_story_not_pronunciation_policy(
        self,
    ) -> None:
        for gender in ("female", "male"):
            with self.subTest(gender=gender):
                description = (
                    f"Warm adult {gender} Saudi Arabic voice with a neutral "
                    "urban Riyadh Saudi accent and story-specific timbre."
                )
                character = {
                    "entity_id": "narrator",
                    "voice_description_en": description,
                    "voice_sample_text_ar": (
                        "في صباح هادئ فوق الوادي، حملت النحلتان الصغيرتان جرة "
                        "العسل بينهما، ونظرتا إلى الأزهار التي عادت تتفتح. كان "
                        "الطريق طويلا."
                    ),
                    "voice_sample_tts_text_ar": (
                        "في صباح هادئ فوق الوادي، حملت النحلتان الصغيرتان جرة "
                        "العسل بينهما، ونظرتا إلى الأزهار التي عادت تتفتح. كان "
                        "الطريق طويلا."
                    ),
                    "voice_generation_prompt": {
                        "text_ar": (
                            "في صباح هادئ فوق الوادي، حملت النحلتان الصغيرتان جرة "
                            "العسل بينهما، ونظرتا إلى الأزهار التي عادت تتفتح. كان "
                            "الطريق طويلا."
                        ),
                        "voice_direction_en": description,
                        "delivery_en": "Use story-specific narration.",
                        "exclusions_en": [
                            "No Egyptian, Levantine, Emirati, or Kuwaiti accent drift."
                        ],
                    },
                }

                with patch(
                    "generate_elevenlabs_role_voices._load_plan",
                    return_value={"voices": [character]},
                ):
                    self.assertEqual(
                        _speaking_characters(Path("/task")),
                        [character],
                    )
                self.assertIn(
                    f"adult {gender} Saudi Arabic voice",
                    _voice_design_prompt(character),
                )

    def test_voice_name_supports_any_screenplay_speaker(self) -> None:
        self.assertEqual(
            _voice_name("narrator"),
            "Arabic Short Drama Narrator",
        )
        self.assertEqual(
            _voice_name("kind-night-bird"),
            "Arabic Short Drama Kind Night Bird",
        )

    def test_arabic_punctuation_allows_a_natural_phrase_pause(self) -> None:
        self.assertEqual(
            _allowed_word_gap_seconds("يا جدي، أرجوك أن تحكي.", 2),
            VOICE_MAX_PUNCTUATED_WORD_GAP_SECONDS,
        )

    def test_unpunctuated_words_keep_the_strict_dropout_limit(self) -> None:
        self.assertEqual(
            _allowed_word_gap_seconds("يا جدي أرجوك أن تحكي.", 2),
            VOICE_MAX_INTERNAL_WORD_GAP_SECONDS,
        )

    def test_natural_unpunctuated_arabic_pause_is_allowed(self) -> None:
        _validate_dynamic_timing(
            asset_id="uthman",
            sample_text="الضعيف ونقول",
            evidence={
                "uri": "https://example.invalid/voice.wav",
                "words": [
                    {
                        "text": "الضعيف",
                        "start_seconds": 0.0,
                        "end_seconds": 0.4,
                    },
                    {
                        "text": "ونقول",
                        "start_seconds": 1.1,
                        "end_seconds": 1.5,
                    },
                ],
            },
            audio_duration=1.6,
        )

    def test_unpunctuated_dropout_above_new_limit_is_rejected(self) -> None:
        with self.assertRaisesRegex(
            VoiceAuthorityError,
            "anomalous sample-text pause",
        ):
            _validate_dynamic_timing(
                asset_id="uthman",
                sample_text="الضعيف ونقول",
                evidence={
                    "uri": "https://example.invalid/voice.wav",
                    "words": [
                        {
                            "text": "الضعيف",
                            "start_seconds": 0.0,
                            "end_seconds": 0.4,
                        },
                        {
                            "text": "ونقول",
                            "start_seconds": 1.21,
                            "end_seconds": 1.6,
                        },
                    ],
                },
                audio_duration=1.7,
            )


if __name__ == "__main__":
    unittest.main()
