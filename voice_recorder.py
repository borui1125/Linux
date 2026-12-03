import math
import warnings

import numpy as np
import sounddevice as sd


def record_until_silence(
    sample_rate: int,
    max_duration: float,
    silence_duration: float = 0.8,
    block_duration: float = 0.1,
) -> bytes:
    if (
        sample_rate <= 0
        or max_duration <= 0
        or silence_duration <= 0
        or block_duration <= 0
    ):
        raise ValueError("錄音參數必須大於 0")

    block_size = max(1, round(sample_rate * block_duration))
    max_blocks = max(1, math.ceil(max_duration / block_duration))
    silence_blocks = max(1, math.ceil(silence_duration / block_duration))
    calibration_blocks = min(3, max_blocks)
    blocks = []
    levels = []
    overflow_detected = False

    with sd.InputStream(
        samplerate=sample_rate,
        channels=1,
        dtype="int16",
        blocksize=block_size,
    ) as stream:
        for _ in range(calibration_blocks):
            block, overflowed = stream.read(block_size)
            blocks.append(block.copy())
            levels.append(_rms(block))
            overflow_detected = overflow_detected or overflowed

        noise_floor = min(levels)
        threshold = max(300.0, min(noise_floor * 2.0, 1200.0))
        speech_started = False
        silent_blocks = 0

        for level in levels:
            if level > threshold:
                speech_started = True
                silent_blocks = 0
            elif speech_started:
                silent_blocks += 1

        while len(blocks) < max_blocks:
            if speech_started and silent_blocks >= silence_blocks:
                break

            block, overflowed = stream.read(block_size)
            blocks.append(block.copy())
            overflow_detected = overflow_detected or overflowed

            if _rms(block) > threshold:
                speech_started = True
                silent_blocks = 0
            elif speech_started:
                silent_blocks += 1

    if overflow_detected:
        warnings.warn(
            "麥克風錄音資料溢位，辨識結果可能不完整。",
            RuntimeWarning,
            stacklevel=2,
        )

    return np.concatenate(blocks, axis=0).tobytes()


def _rms(block: np.ndarray) -> float:
    samples = block.astype(np.float32)
    return float(np.sqrt(np.mean(np.square(samples))))
