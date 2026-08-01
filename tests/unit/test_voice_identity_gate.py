from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DUBBING_SCRIPTS = REPOSITORY_ROOT / "skills" / "dubbing" / "scripts"
sys.path.insert(0, str(DUBBING_SCRIPTS))

from review.voice_identity import (  # noqa: E402
    _reviewed_window_within_visual_authority,
    acoustic_profile,
    compare_profiles,
    load_config,
)


class VoiceIdentityGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = load_config()

    def test_stable_synthetic_voice_produces_a_profile(self) -> None:
        sample_rate = int(self.config["sample_rate_hz"])
        seconds = np.arange(sample_rate * 2) / sample_rate
        samples = (
            np.sin(2 * np.pi * 180 * seconds)
            + 0.4 * np.sin(2 * np.pi * 360 * seconds)
            + 0.2 * np.sin(2 * np.pi * 540 * seconds)
        )
        profile = acoustic_profile(samples, config=self.config)
        self.assertGreater(profile["voiced_frame_count"], 8)
        self.assertAlmostEqual(profile["median_pitch_hz"], 180, delta=8)
        self.assertEqual(
            len(profile["mean_log_mel_spectral_envelope"]),
            26,
        )

    def test_spectral_envelope_mismatch_blocks(self) -> None:
        reference = {
            "median_pitch_hz": 150.0,
            "median_spectral_centroid_hz": 500.0,
            "mean_log_mel_spectral_envelope": [
                float(index) for index in range(26)
            ],
        }
        candidate = {
            "median_pitch_hz": 170.0,
            "median_spectral_centroid_hz": 550.0,
            "mean_log_mel_spectral_envelope": [
                float(index) for index in reversed(range(26))
            ],
        }
        comparison = compare_profiles(
            reference,
            candidate,
            config=self.config,
        )
        self.assertEqual(comparison["status"], "FAIL")
        self.assertIn(
            "spectral_envelope_similarity is below",
            comparison["failure_reasons"][0],
        )

    def test_strong_envelope_allows_moderate_centroid_variance(self) -> None:
        envelope = [float(index) for index in range(26)]
        reference = {
            "median_pitch_hz": 150.0,
            "median_spectral_centroid_hz": 300.0,
            "mean_log_mel_spectral_envelope": envelope,
        }
        candidate = {
            "median_pitch_hz": 170.0,
            "median_spectral_centroid_hz": 420.0,
            "mean_log_mel_spectral_envelope": envelope,
        }
        comparison = compare_profiles(
            reference,
            candidate,
            config=self.config,
        )
        self.assertEqual(comparison["status"], "PASS")
        self.assertTrue(
            comparison["strong_envelope_centroid_variance"]
        )

    def test_excessive_centroid_variance_still_blocks(self) -> None:
        envelope = [float(index) for index in range(26)]
        reference = {
            "median_pitch_hz": 150.0,
            "median_spectral_centroid_hz": 300.0,
            "mean_log_mel_spectral_envelope": envelope,
        }
        candidate = {
            "median_pitch_hz": 170.0,
            "median_spectral_centroid_hz": 700.0,
            "mean_log_mel_spectral_envelope": envelope,
        }
        comparison = compare_profiles(
            reference,
            candidate,
            config=self.config,
        )
        self.assertEqual(comparison["status"], "FAIL")
        self.assertIn(
            "spectral_centroid_ratio exceeds",
            comparison["failure_reasons"][0],
        )

    def test_observed_narrator_pitch_drift_blocks(self) -> None:
        envelope = [float(index) for index in range(26)]
        comparison = compare_profiles(
            {
                "median_pitch_hz": 219.2,
                "median_spectral_centroid_hz": 555.0,
                "mean_log_mel_spectral_envelope": envelope,
            },
            {
                "median_pitch_hz": 175.8,
                "median_spectral_centroid_hz": 555.0,
                "mean_log_mel_spectral_envelope": envelope,
            },
            config=self.config,
        )
        self.assertEqual(comparison["status"], "FAIL")
        self.assertTrue(
            any(
                "median_pitch_ratio exceeds" in reason
                for reason in comparison["failure_reasons"]
            )
        )

    def test_observed_narrator_spectral_brightness_drift_blocks(self) -> None:
        envelope = [float(index) for index in range(26)]
        comparison = compare_profiles(
            {
                "median_pitch_hz": 219.2,
                "median_spectral_centroid_hz": 555.0,
                "mean_log_mel_spectral_envelope": envelope,
            },
            {
                "median_pitch_hz": 219.2,
                "median_spectral_centroid_hz": 848.0,
                "mean_log_mel_spectral_envelope": envelope,
            },
            config=self.config,
        )
        self.assertEqual(comparison["status"], "FAIL")
        self.assertTrue(
            any(
                "spectral_centroid_ratio exceeds" in reason
                for reason in comparison["failure_reasons"]
            )
        )

    def test_reviewed_window_can_keep_earlier_detected_mouth_onset(
        self,
    ) -> None:
        self.assertTrue(
            _reviewed_window_within_visual_authority(
                storyboard_start=0.6,
                storyboard_end=7.0,
                detected_start=0.0,
                reviewed_start=0.0,
                reviewed_end=5.82,
            )
        )
        self.assertFalse(
            _reviewed_window_within_visual_authority(
                storyboard_start=0.6,
                storyboard_end=7.0,
                detected_start=0.0,
                reviewed_start=-0.1,
                reviewed_end=5.82,
            )
        )

if __name__ == "__main__":
    unittest.main()
