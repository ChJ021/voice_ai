from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from voice_ai.models import TextPlan, VoiceProfile


class TTSEngine(ABC):
    name: str

    @abstractmethod
    def synthesize(
        self,
        *,
        profile: VoiceProfile,
        text_plan: TextPlan,
        output_path: Path,
        prompt_text: str | None = None,
    ) -> Path:
        raise NotImplementedError
