import unittest
from unittest.mock import patch

import numpy as np

import analyzer


class WebPitchSettingsTests(unittest.TestCase):
    def test_extract_pitch_uses_requested_resolution_and_time_step(self):
        y = np.zeros(4096, dtype=np.float32)
        expected_f0 = np.full(8, 220.0)
        expected_voiced = np.ones(8, dtype=bool)
        expected_prob = np.ones(8)

        with patch(
            "analyzer.librosa.pyin",
            return_value=(expected_f0, expected_voiced, expected_prob),
        ) as pyin:
            times, f0, voiced_prob = analyzer.extract_pitch(
                y, sr=16000, hop_length=512, resolution=0.2
            )

        self.assertEqual(pyin.call_args.kwargs["hop_length"], 512)
        self.assertEqual(pyin.call_args.kwargs["resolution"], 0.2)
        np.testing.assert_allclose(times[:2], [0.0, 512 / 16000])
        np.testing.assert_array_equal(f0, expected_f0)
        np.testing.assert_array_equal(voiced_prob, expected_prob)

    def test_default_pitch_settings_preserve_desktop_resolution(self):
        y = np.zeros(4096, dtype=np.float32)

        with patch(
            "analyzer.librosa.pyin",
            return_value=(
                np.ones(8),
                np.ones(8, dtype=bool),
                np.ones(8),
            ),
        ) as pyin:
            analyzer.extract_pitch(y)

        self.assertEqual(pyin.call_args.kwargs["hop_length"], analyzer.HOP_LENGTH)
        self.assertEqual(pyin.call_args.kwargs["resolution"], 0.1)

    def test_analyze_pair_keeps_existing_positional_call_shape(self):
        y = np.zeros(4096, dtype=np.float32)
        times = np.arange(20) * analyzer.HOP_LENGTH / 16000
        f0 = np.linspace(220, 240, 20)
        voiced_prob = np.ones(20)

        with (
            patch(
                "analyzer.extract_pitch",
                return_value=(times, f0, voiced_prob),
            ) as extract_pitch,
            patch("analyzer.compare_timbre", return_value={}),
            patch("analyzer.compare_melody", return_value=0.5),
        ):
            analyzer.analyze_pair(y, y, 16000)

        self.assertEqual(extract_pitch.call_count, 2)
        self.assertEqual(extract_pitch.call_args.kwargs["hop_length"], analyzer.HOP_LENGTH)
        self.assertEqual(extract_pitch.call_args.kwargs["resolution"], 0.1)


if __name__ == "__main__":
    unittest.main()
