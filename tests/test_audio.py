import math
import struct
import wave
from pathlib import Path

from voice_ai.audio import inspect_wav, trim_wav_duration


def test_trim_wav_duration_limits_length(tmp_path: Path):
    source = tmp_path / "source.wav"
    target = tmp_path / "target.wav"
    sample_rate = 16000
    with wave.open(str(source), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        for index in range(sample_rate * 2):
            value = int(5000 * math.sin(2 * math.pi * 220 * index / sample_rate))
            handle.writeframes(struct.pack("<h", value))

    trim_wav_duration(source, target, 1.0)

    info = inspect_wav(target)
    assert info.duration_seconds is not None
    assert 0.95 <= info.duration_seconds <= 1.05
