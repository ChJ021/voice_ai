from voice_ai.deepseek import fallback_plan, split_chinese_short_text, text_plan_from_deepseek_content


def test_split_chinese_short_text_limits_segments():
    text = "今天我想测试一下自己的声音克隆效果，希望这个系统可以自然地说出中文短句，而且不要出现奇怪停顿。"
    segments = split_chinese_short_text(text, max_chars=20)
    assert segments
    assert all(len(item) <= 20 for item in segments)


def test_fallback_plan_is_deterministic():
    plan = fallback_plan("  你好，   今天测试。 ")
    assert plan.normalized_text == "你好， 今天测试。"
    assert plan.source == "fallback"
    assert plan.segments


def test_deepseek_content_accepts_dict_segments():
    plan = text_plan_from_deepseek_content(
        {
            "normalized_text": {"text": "你好，今天测试。"},
            "segments": [{"text": "你好，今天测试。"}],
            "style_hint": {"value": "自然"},
            "pace": "normal",
            "emotion": "neutral",
            "pinyin_overrides": {"重": {"text": "zhong4"}},
        },
        fallback_text="fallback",
    )
    assert plan.normalized_text == "你好，今天测试。"
    assert plan.segments == ["你好，今天测试。"]
    assert plan.style_hint == "自然"
    assert plan.pinyin_overrides == {"重": "zhong4"}
