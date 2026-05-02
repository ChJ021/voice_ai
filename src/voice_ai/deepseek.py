from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import asdict

from voice_ai.config import Settings
from voice_ai.models import TextPlan


class DeepSeekError(RuntimeError):
    pass


class DeepSeekPlanner:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def plan(self, text: str, *, max_segment_chars: int = 45) -> TextPlan:
        cleaned = normalize_text(text)
        if not self.settings.deepseek_api_key:
            return fallback_plan(cleaned, max_segment_chars=max_segment_chars)
        try:
            return self._remote_plan(cleaned, max_segment_chars=max_segment_chars)
        except DeepSeekError:
            raise
        except Exception as exc:
            raise DeepSeekError(str(exc)) from exc

    def _remote_plan(self, text: str, *, max_segment_chars: int = 45) -> TextPlan:
        payload = {
            "model": self.settings.deepseek_model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你是中文短句语音合成的文本规划器。"
                        "只输出 JSON，不要输出解释。字段必须包含 normalized_text, segments, "
                        f"style_hint, pace, emotion, pinyin_overrides。segments 每段不超过 {max_segment_chars} 个中文字符。"
                    ),
                },
                {"role": "user", "content": text},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        }
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.settings.deepseek_base_url.rstrip('/')}/chat/completions",
            data=data,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.settings.deepseek_api_key}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise DeepSeekError(f"DeepSeek HTTP {exc.code}: {body}") from exc
        except urllib.error.URLError as exc:
            raise DeepSeekError(f"DeepSeek network error: {exc}") from exc
        parsed = json.loads(raw)
        content = parsed["choices"][0]["message"]["content"]
        return text_plan_from_deepseek_content(content, fallback_text=text, max_segment_chars=max_segment_chars)


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def split_chinese_short_text(text: str, max_chars: int = 45) -> list[str]:
    text = normalize_text(text)
    if not text:
        return []
    pieces: list[str] = []
    current = ""
    for part in re.split(r"([。！？!?；;，,])", text):
        if not part:
            continue
        candidate = current + part
        if len(candidate) <= max_chars:
            current = candidate
            if part in "。！？!?；;":
                pieces.append(current.strip())
                current = ""
            continue
        if current.strip():
            pieces.append(current.strip())
        current = part
        while len(current) > max_chars:
            pieces.append(current[:max_chars])
            current = current[max_chars:]
    if current.strip():
        pieces.append(current.strip())
    return pieces


def fallback_plan(text: str, *, max_segment_chars: int = 45) -> TextPlan:
    text = normalize_text(text)
    return TextPlan(
        normalized_text=text,
        segments=split_chinese_short_text(text, max_chars=max_segment_chars),
        style_hint="neutral",
        pace="normal",
        emotion="neutral",
        pinyin_overrides={},
        source="fallback",
    )


def plan_to_json(plan: TextPlan) -> str:
    return json.dumps(asdict(plan), ensure_ascii=False, indent=2)


def text_plan_from_deepseek_content(content: object, fallback_text: str, *, max_segment_chars: int = 45) -> TextPlan:
    plan_data = _parse_json_content(content)
    normalized = _coerce_text(plan_data.get("normalized_text"), fallback=fallback_text)
    segments = _extract_segments(plan_data.get("segments"), max_segment_chars=max_segment_chars)
    if not segments:
        segments = split_chinese_short_text(normalized, max_chars=max_segment_chars)
    return TextPlan(
        normalized_text=normalize_text(normalized),
        segments=segments,
        style_hint=_coerce_text(plan_data.get("style_hint"), fallback="neutral"),
        pace=_coerce_text(plan_data.get("pace"), fallback="normal"),
        emotion=_coerce_text(plan_data.get("emotion"), fallback="neutral"),
        pinyin_overrides=_coerce_string_dict(plan_data.get("pinyin_overrides")),
        source="deepseek",
    )


def _parse_json_content(content: object) -> dict[str, object]:
    if isinstance(content, dict):
        return content
    if isinstance(content, str):
        parsed = json.loads(content)
        if not isinstance(parsed, dict):
            raise DeepSeekError("DeepSeek 返回的 JSON 不是对象。")
        return parsed
    raise DeepSeekError(f"DeepSeek 返回了不支持的 content 类型：{type(content).__name__}")


def _extract_segments(value: object, *, max_segment_chars: int = 45) -> list[str]:
    if isinstance(value, str):
        return split_chinese_short_text(value, max_chars=max_segment_chars)
    if not isinstance(value, list):
        return []
    segments: list[str] = []
    for item in value:
        text = _coerce_text(item)
        if text:
            segments.extend(split_chinese_short_text(text, max_chars=max_segment_chars))
    return segments


def _coerce_text(value: object, fallback: str = "") -> str:
    if value is None:
        return fallback
    if isinstance(value, str):
        return normalize_text(value)
    if isinstance(value, (int, float, bool)):
        return normalize_text(str(value))
    if isinstance(value, dict):
        for key in ("text", "content", "value", "sentence"):
            if key in value:
                return _coerce_text(value[key], fallback=fallback)
        return fallback
    if isinstance(value, list):
        return normalize_text(" ".join(_coerce_text(item) for item in value if _coerce_text(item)))
    return fallback


def _coerce_string_dict(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {str(key): _coerce_text(item) for key, item in value.items() if _coerce_text(item)}
