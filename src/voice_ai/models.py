from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class VoiceSample:
    original_path: str
    prepared_path: str
    sha256: str
    duration_seconds: float | None
    prompt_text: str | None = None


@dataclass(frozen=True)
class VoiceProfile:
    speaker_id: str
    consent: bool
    engine: str
    samples: list[VoiceSample]
    created_at: str


@dataclass(frozen=True)
class TextPlan:
    normalized_text: str
    segments: list[str]
    style_hint: str = "neutral"
    pace: str = "normal"
    emotion: str = "neutral"
    pinyin_overrides: dict[str, str] = field(default_factory=dict)
    source: str = "fallback"


@dataclass(frozen=True)
class SynthesisRequest:
    speaker_id: str
    text: str
    output_path: Path
    engine: str = "cosyvoice3"
    prompt_text: str | None = None
    emotion: str | None = None
    pace: str | None = None
    style_hint: str | None = None
    use_deepseek: bool | None = None


@dataclass(frozen=True)
class SynthesisResult:
    run_id: str
    output_path: Path
    text_plan: TextPlan
    metadata_path: Path
    engine: str
