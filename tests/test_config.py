from pathlib import Path

from voice_ai.config import load_settings


def test_config_toml_takes_priority(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("COSYVOICE_REPO", raising=False)
    monkeypatch.delenv("DEEPSEEK_ENABLED", raising=False)
    (tmp_path / ".env").write_text("COSYVOICE_REPO=/from/env\nDEEPSEEK_ENABLED=true\n", encoding="utf-8")
    (tmp_path / "config.toml").write_text(
        """
[paths]
cosyvoice_repo = "/from/toml"
model_dir = "/models/cosy"

[deepseek]
enabled = false
api_key = ""

[generation]
default_emotion = "温柔"
max_segment_chars = 18
""",
        encoding="utf-8",
    )

    settings = load_settings(tmp_path)

    assert settings.config_source == "config.toml"
    assert settings.cosyvoice_repo == Path("/from/toml")
    assert settings.deepseek_enabled is False
    assert settings.default_emotion == "温柔"
    assert settings.max_segment_chars == 18


def test_env_fallback_when_no_config(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("COSYVOICE_REPO", raising=False)
    (tmp_path / ".env").write_text("COSYVOICE_REPO=/from/env\nVOICE_AI_DEFAULT_PACE=稍慢\n", encoding="utf-8")

    settings = load_settings(tmp_path)

    assert settings.config_source == ".env"
    assert settings.cosyvoice_repo == Path("/from/env")
    assert settings.default_pace == "稍慢"
