from __future__ import annotations

import importlib
import shutil
import sys
from pathlib import Path

from voice_ai.audio import AudioError, inspect_wav, trim_wav_duration
from voice_ai.config import Settings
from voice_ai.models import TextPlan, VoiceProfile
from voice_ai.tts.base import TTSEngine


class CosyVoiceError(RuntimeError):
    pass


class CosyVoice3Engine(TTSEngine):
    name = "cosyvoice3"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model = None
        self._torchaudio = None

    def synthesize(
        self,
        *,
        profile: VoiceProfile,
        text_plan: TextPlan,
        output_path: Path,
        prompt_text: str | None = None,
    ) -> Path:
        if not profile.samples:
            raise CosyVoiceError("声音档案没有可用的参考音频。")
        reference = self._prepare_reference(Path(profile.samples[0].prepared_path))
        prompt = prompt_text or profile.samples[0].prompt_text
        if not prompt:
            raise CosyVoiceError(
                "CosyVoice3 需要参考文本。请在导入录音时填写“参考文本”，也就是录音里实际说了什么。"
            )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        model = self._load_model()
        torchaudio = self._load_torchaudio()
        generated_paths: list[Path] = []
        speed = _pace_to_speed(text_plan.pace)
        instruct_text = _build_instruct_text(text_plan)
        for index, segment in enumerate(text_plan.segments or [text_plan.normalized_text]):
            segment_path = output_path.with_name(f"{output_path.stem}.part{index}.wav")
            # CosyVoice3 accepts a prompt text that may include instruction prefix.
            full_prompt = prompt
            if not full_prompt.startswith("You are a helpful assistant."):
                full_prompt = f"You are a helpful assistant.<|endofprompt|>{full_prompt}"
            try:
                if instruct_text and hasattr(model, "inference_instruct2"):
                    result_iter = model.inference_instruct2(
                        segment,
                        instruct_text,
                        str(reference),
                        stream=False,
                        speed=speed,
                    )
                else:
                    result_iter = model.inference_zero_shot(
                        segment,
                        full_prompt,
                        str(reference),
                        stream=False,
                        speed=speed,
                    )
                saved = False
                for item in result_iter:
                    torchaudio.save(str(segment_path), item["tts_speech"], model.sample_rate)
                    saved = True
                    break
            except AssertionError as exc:
                raise CosyVoiceError(f"CosyVoice3 生成失败：{exc}") from exc
            except RuntimeError as exc:
                raise CosyVoiceError(f"CosyVoice3 运行失败：{exc}") from exc
            if not saved:
                raise CosyVoiceError(f"CosyVoice3 没有生成第 {index + 1} 段音频。")
            generated_paths.append(segment_path)
        if len(generated_paths) == 1:
            shutil.move(str(generated_paths[0]), str(output_path))
            return output_path
        self._concat_wavs(generated_paths, output_path)
        for path in generated_paths:
            path.unlink(missing_ok=True)
        return output_path

    def _load_model(self):
        if self._model is not None:
            return self._model
        if not self.settings.model_dir.exists():
            raise CosyVoiceError(
                f"CosyVoice3 模型目录不存在：{self.settings.model_dir}。"
                "请先运行 scripts/download_cosyvoice3.py 下载模型。"
            )
        if self.settings.cosyvoice_repo:
            repo = self.settings.cosyvoice_repo
            if not repo.exists():
                raise CosyVoiceError(f"COSYVOICE_REPO 指向的目录不存在：{repo}")
            sys.path.insert(0, str(repo))
            matcha = repo / "third_party" / "Matcha-TTS"
            if matcha.exists():
                sys.path.insert(0, str(matcha))
        try:
            module = importlib.import_module("cosyvoice.cli.cosyvoice")
        except ImportError as exc:
            raise CosyVoiceError(
                "无法导入 CosyVoice。请先克隆 CosyVoice 仓库并设置 COSYVOICE_REPO，"
                "再用 uv 安装推理依赖；如果只是测试网页流程，请在页面里选择 Mock 测试。"
            ) from exc
        auto_model = getattr(module, "AutoModel", None)
        if auto_model is None:
            raise CosyVoiceError("当前 CosyVoice 仓库中没有找到 AutoModel，请检查仓库版本。")
        self._model = auto_model(model_dir=str(self.settings.model_dir))
        return self._model

    @staticmethod
    def _prepare_reference(reference: Path) -> Path:
        if not reference.exists():
            raise CosyVoiceError(f"参考音频不存在：{reference}")
        info = inspect_wav(reference)
        if info.duration_seconds is None:
            return reference
        if info.duration_seconds <= 29:
            return reference
        trimmed = reference.with_name(f"{reference.stem}.cosyvoice29s.wav")
        try:
            trim_wav_duration(reference, trimmed, 29)
        except AudioError as exc:
            raise CosyVoiceError(str(exc)) from exc
        return trimmed

    def _load_torchaudio(self):
        if self._torchaudio is not None:
            return self._torchaudio
        try:
            self._torchaudio = importlib.import_module("torchaudio")
        except ImportError as exc:
            raise CosyVoiceError("缺少 torchaudio。请运行：env UV_CACHE_DIR=/tmp/uv-cache uv sync --extra cosyvoice --extra audio --extra api") from exc
        return self._torchaudio

    @staticmethod
    def _concat_wavs(parts: list[Path], output_path: Path) -> None:
        import wave

        with wave.open(str(parts[0]), "rb") as first:
            params = first.getparams()
            frames = [first.readframes(first.getnframes())]
        for path in parts[1:]:
            with wave.open(str(path), "rb") as current:
                if current.getparams()[:3] != params[:3]:
                    raise CosyVoiceError("生成的多段 WAV 音频参数不一致，无法拼接。")
                frames.append(current.readframes(current.getnframes()))
        with wave.open(str(output_path), "wb") as target:
            target.setparams(params)
            for chunk in frames:
                target.writeframes(chunk)


def _pace_to_speed(pace: str) -> float:
    normalized = pace.strip().lower()
    mapping = {
        "slow": 0.88,
        "slower": 0.82,
        "稍慢": 0.9,
        "慢": 0.84,
        "normal": 1.0,
        "自然": 1.0,
        "正常": 1.0,
        "fast": 1.12,
        "faster": 1.2,
        "稍快": 1.12,
        "快": 1.2,
    }
    return mapping.get(normalized, 1.0)


def _build_instruct_text(text_plan: TextPlan) -> str | None:
    emotion = text_plan.emotion.strip()
    style = text_plan.style_hint.strip()
    pace = text_plan.pace.strip()
    is_default = (
        emotion.lower() in {"", "neutral", "自然", "默认"}
        and style.lower() in {"", "neutral", "自然", "默认"}
        and pace.lower() in {"", "normal", "自然", "正常", "默认"}
    )
    if is_default:
        return None
    parts: list[str] = []
    if emotion and emotion.lower() not in {"neutral", "默认"}:
        parts.append(f"情绪：{emotion}")
    if style and style.lower() not in {"neutral", "默认"}:
        parts.append(f"风格：{style}")
    if pace and pace.lower() not in {"normal", "默认"}:
        parts.append(f"语速：{pace}")
    if not parts:
        return None
    return "请按照以下要求说话，保持参考音频的音色：" + "，".join(parts) + "。"
