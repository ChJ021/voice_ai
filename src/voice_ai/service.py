from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

from voice_ai.audio import AudioError, convert_to_wav_16k_mono, inspect_wav, trim_wav_duration
from voice_ai.config import Settings
from voice_ai.deepseek import DeepSeekError, DeepSeekPlanner, fallback_plan
from voice_ai.models import TextPlan, VoiceProfile, VoiceSample
from voice_ai.storage import JsonStore, result_from_metadata, utc_now
from voice_ai.tts.cosyvoice import CosyVoice3Engine, CosyVoiceError
from voice_ai.tts.mock import MockTTSEngine


class VoiceAIError(RuntimeError):
    pass


class VoiceAIService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.store = JsonStore(settings.data_dir)
        self.planner = DeepSeekPlanner(settings)

    def import_voice(
        self,
        *,
        speaker_id: str,
        input_paths: list[Path],
        consent: bool,
        prompt_text: str | None = None,
        engine: str = "cosyvoice3",
    ) -> VoiceProfile:
        _validate_speaker_id(speaker_id)
        if not consent:
            raise VoiceAIError("必须确认声音为本人录制或已获得授权。")
        if not input_paths:
            raise VoiceAIError("至少需要上传一个录音文件。")
        prepared_dir = self.settings.data_dir / "voices" / speaker_id
        samples: list[VoiceSample] = []
        for index, source in enumerate(_expand_inputs(input_paths)):
            prepared = prepared_dir / f"sample_{index:03d}.wav"
            try:
                convert_to_wav_16k_mono(source, prepared)
            except AudioError as exc:
                raise VoiceAIError(str(exc)) from exc
            info = inspect_wav(prepared)
            if engine == "cosyvoice3" and info.duration_seconds and info.duration_seconds > 29:
                trimmed = prepared.with_name(f"{prepared.stem}.trimmed.wav")
                try:
                    trim_wav_duration(prepared, trimmed, 29)
                except AudioError as exc:
                    raise VoiceAIError(str(exc)) from exc
                trimmed.replace(prepared)
                info = inspect_wav(prepared)
            samples.append(
                VoiceSample(
                    original_path=str(source.resolve()),
                    prepared_path=str(prepared),
                    sha256=info.sha256,
                    duration_seconds=info.duration_seconds,
                    prompt_text=prompt_text,
                )
            )
        total_duration = sum(sample.duration_seconds or 0 for sample in samples)
        if total_duration < 3:
            raise VoiceAIError("参考音频太短。至少提供 3 秒，建议 10-30 秒以上。")
        profile = VoiceProfile(
            speaker_id=speaker_id,
            consent=True,
            engine=engine,
            samples=samples,
            created_at=utc_now(),
        )
        self.store.save_voice(profile)
        return profile

    def synthesize(
        self,
        *,
        speaker_id: str,
        text: str,
        output_path: Path,
        engine: str = "cosyvoice3",
        prompt_text: str | None = None,
        emotion: str | None = None,
        pace: str | None = None,
        style_hint: str | None = None,
        use_deepseek: bool | None = None,
    ):
        _validate_speaker_id(speaker_id)
        profile = self.store.get_voice(speaker_id)
        if not profile.consent:
            raise VoiceAIError("该声音档案缺少授权确认。")
        text_plan = self._build_text_plan(
            text=text,
            emotion=emotion,
            pace=pace,
            style_hint=style_hint,
            use_deepseek=use_deepseek,
        )
        tts = self._engine(engine)
        output_path = output_path.expanduser().resolve()
        try:
            generated = tts.synthesize(
                profile=profile,
                text_plan=text_plan,
                output_path=output_path,
                prompt_text=prompt_text,
            )
        except CosyVoiceError as exc:
            raise VoiceAIError(str(exc)) from exc
        metadata_path = self.store.create_run(
            speaker_id=speaker_id,
            engine=engine,
            input_text=text,
            text_plan=text_plan,
            output_path=generated,
            extra={
                "prompt_text_provided": bool(prompt_text),
                "emotion": emotion,
                "pace": pace,
                "style_hint": style_hint,
                "use_deepseek": use_deepseek,
            },
        )
        return result_from_metadata(metadata_path, text_plan, engine, generated)

    def _engine(self, engine: str):
        if engine == "mock":
            return MockTTSEngine()
        if engine == "cosyvoice3":
            return CosyVoice3Engine(self.settings)
        raise VoiceAIError(f"未知语音引擎：{engine}")

    def _build_text_plan(
        self,
        *,
        text: str,
        emotion: str | None,
        pace: str | None,
        style_hint: str | None,
        use_deepseek: bool | None,
    ) -> TextPlan:
        should_use_deepseek = self.settings.deepseek_enabled if use_deepseek is None else use_deepseek
        if should_use_deepseek and self.settings.deepseek_enabled and self.settings.deepseek_api_key:
            try:
                plan = self.planner.plan(text, max_segment_chars=self.settings.max_segment_chars)
            except DeepSeekError as exc:
                raise VoiceAIError(f"DeepSeek 文本规划失败：{exc}") from exc
        else:
            plan = fallback_plan(text, max_segment_chars=self.settings.max_segment_chars)
        return replace(
            plan,
            emotion=_clean_choice(emotion) or self.settings.default_emotion or plan.emotion,
            pace=_clean_choice(pace) or self.settings.default_pace or plan.pace,
            style_hint=_clean_choice(style_hint) or self.settings.default_style_hint or plan.style_hint,
        )


def _expand_inputs(paths: list[Path]) -> list[Path]:
    expanded: list[Path] = []
    for path in paths:
        path = path.expanduser()
        if path.is_dir():
            expanded.extend(sorted(item for item in path.iterdir() if item.is_file()))
        else:
            expanded.append(path)
    return expanded


def _validate_speaker_id(speaker_id: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", speaker_id):
        raise VoiceAIError("说话人 ID 只能包含英文字母、数字、下划线和连字符。")


def _clean_choice(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None
