import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch

import numpy as np
import soundfile as sf

from audio_utils import load_audio
from config import SR, WEB_MAX_SECONDS
import server


class WebDurationLimitTests(unittest.TestCase):
    def test_web_limit_trims_long_audio_but_default_limit_is_unchanged(self):
        samples = np.zeros(SR * (WEB_MAX_SECONDS + 1), dtype=np.float32)

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "long_audio.wav"
            sf.write(path, samples, SR)

            web_audio, web_sr = load_audio(str(path), max_seconds=WEB_MAX_SECONDS)
            desktop_audio, desktop_sr = load_audio(str(path))

        self.assertEqual(web_sr, SR)
        self.assertEqual(desktop_sr, SR)
        self.assertEqual(len(web_audio), SR * WEB_MAX_SECONDS)
        self.assertEqual(len(desktop_audio), len(samples))

    def test_web_job_passes_duration_cap_for_both_uploads(self):
        job_id = "duration-cap-test"

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original_path = root / "original.wav"
            imitator_path = root / "imitator.wav"
            job_dir = root / "results"
            original_path.touch()
            imitator_path.touch()
            job_dir.mkdir()

            self.assertTrue(server._JOB_SLOTS.acquire(blocking=False))
            try:
                with (
                    patch(
                        "server.load_audio",
                        side_effect=[
                            (np.ones(8, dtype=np.float32), SR),
                            (np.ones(8, dtype=np.float32), SR),
                        ],
                    ) as load_audio,
                    patch("server.analyze_pair", return_value={}),
                    patch("server.export_all"),
                    patch("server.export_text"),
                    patch("server.export_json"),
                    patch("server._analysis_response", return_value={}),
                ):
                    server._run_analysis_job(
                        job_id, original_path, imitator_path, job_dir
                    )

                self.assertEqual(
                    load_audio.call_args_list,
                    [
                        call(str(original_path), max_seconds=WEB_MAX_SECONDS),
                        call(str(imitator_path), max_seconds=WEB_MAX_SECONDS),
                    ],
                )
                self.assertEqual(
                    server._JOB_STATES[job_id]["status"], "completed"
                )
            finally:
                server._JOB_STATES.pop(job_id, None)


if __name__ == "__main__":
    unittest.main()
