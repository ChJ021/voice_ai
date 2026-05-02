from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

from voice_ai.models import TextPlan, VoiceProfile
from voice_ai.tts.base import TTSEngine


class MockTTSEngine(TTSEngine):
    name = "mock"

    def synthesize(
        self,
        *,
        profile: VoiceProfile,
        text_plan: TextPlan,
        output_path: Path,
        prompt_text: str | None = None,
    ) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        duration = max(0.5, min(8.0, len(text_plan.normalized_text) * 0.08))
        sample_rate = 24000
        frames = int(duration * sample_rate)
        frequency = 220 + (sum(ord(ch) for ch in profile.speaker_id) % 180)
        with wave.open(str(output_path), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(sample_rate)
            for index in range(frames):
                env = min(1.0, index / 800) * min(1.0, (frames - index) / 800)
                value = int(9000 * env * math.sin(2 * math.pi * frequency * index / sample_rate))
                handle.writeframes(struct.pack("<h", value))
        return output_path
