import unittest
from unittest.mock import patch

import numpy as np

from voice_recorder import record_until_silence


class FakeInputStream:
    def __init__(self, levels):
        self.levels = iter(levels)
        self.read_count = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self, frames):
        level = next(self.levels, 0)
        self.read_count += 1
        return np.full((frames, 1), level, dtype=np.int16), False


class RecordUntilSilenceTests(unittest.TestCase):
    def test_stops_after_speech_and_trailing_silence(self):
        stream = FakeInputStream([5000] * 4 + [0] * 20)
        with patch("voice_recorder.sd.InputStream", return_value=stream):
            audio = record_until_silence(
                sample_rate=1000,
                max_duration=2,
                silence_duration=0.3,
                block_duration=0.1,
            )

        self.assertEqual(stream.read_count, 7)
        self.assertEqual(len(audio), 7 * 100 * 2)

    def test_keeps_maximum_duration_when_no_speech_is_detected(self):
        stream = FakeInputStream([0] * 20)
        with patch("voice_recorder.sd.InputStream", return_value=stream):
            audio = record_until_silence(
                sample_rate=1000,
                max_duration=2,
                silence_duration=0.3,
                block_duration=0.1,
            )

        self.assertEqual(stream.read_count, 20)
        self.assertEqual(len(audio), 20 * 100 * 2)


if __name__ == "__main__":
    unittest.main()
