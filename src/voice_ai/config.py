from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    import tomllib  # type: ignore[attr-defined]
except ModuleNotFoundError:  # pragma: no cover - Python 3.10
    import tomli as tomllib  # type: ignore[no-redef]


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    config_source: str
    data_dir: Path
    output_dir: Path
    temp_dir: Path
    model_dir: Path
    deepseek_api_key: str | None
    deepseek_enabled: bool
    deepseek_base_url: str
    deepseek_model: str
    cosyvoice_repo: Path | None
    default_engine: str
    default_emotion: str
    default_pace: str
    default_style_hint: str
    max_segment_chars: int


def get_settings() -> Settings:
    return load_settings(PROJECT_ROOT)


def load_settings(project_root: Path) -> Settings:
    env_path = project_root / ".env"
    config_path = project_root / "config.toml"
    load_project_env(env_path)
    config = load_toml_config(config_path)
    config_source = "config.toml" if config else ".env" if env_path.exists() else "defaults"
    data_dir = _path_value(config, "paths", "data_dir", "VOICE_AI_DATA_DIR", project_root / "data")
    output_dir = _path_value(config, "paths", "output_dir", "VOICE_AI_OUTPUT_DIR", project_root / "outputs")
    temp_dir = _path_value(config, "paths", "temp_dir", "VOICE_AI_TEMP_DIR", project_root / "tmp")
    model_dir = _path_value(
        config,
        "paths",
        "model_dir",
        "VOICE_AI_MODEL_DIR",
        project_root / "models" / "Fun-CosyVoice3-0.5B",
    )
    repo_value = _string_value(config, "paths", "cosyvoice_repo", "COSYVOICE_REPO", "")
    deepseek_api_key = _string_value(config, "deepseek", "api_key", "DEEPSEEK_API_KEY", "")
    deepseek_enabled = _bool_value(config, "deepseek", "enabled", "DEEPSEEK_ENABLED", bool(deepseek_api_key))
    return Settings(
        config_source=config_source,
        data_dir=data_dir,
        output_dir=output_dir,
        temp_dir=temp_dir,
        model_dir=model_dir,
        deepseek_api_key=deepseek_api_key or None,
        deepseek_enabled=deepseek_enabled,
        deepseek_base_url=_string_value(config, "deepseek", "base_url", "DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        deepseek_model=_string_value(config, "deepseek", "model", "DEEPSEEK_MODEL", "deepseek-v4-flash"),
        cosyvoice_repo=Path(repo_value).expanduser() if repo_value else None,
        default_engine=_string_value(config, "generation", "default_engine", "VOICE_AI_DEFAULT_ENGINE", "cosyvoice3"),
        default_emotion=_string_value(config, "generation", "default_emotion", "VOICE_AI_DEFAULT_EMOTION", "neutral"),
        default_pace=_string_value(config, "generation", "default_pace", "VOICE_AI_DEFAULT_PACE", "normal"),
        default_style_hint=_string_value(config, "generation", "default_style_hint", "VOICE_AI_DEFAULT_STYLE", "自然"),
        max_segment_chars=_int_value(config, "generation", "max_segment_chars", "VOICE_AI_MAX_SEGMENT_CHARS", 45),
    )


def load_toml_config(path: Path) -> dict[str, object]:
    if not path.exists():
        return {}
    with path.open("rb") as handle:
        parsed = tomllib.load(handle)
    return parsed if isinstance(parsed, dict) else {}


def load_project_env(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def _section(config: dict[str, object], name: str) -> dict[str, object]:
    value = config.get(name)
    return value if isinstance(value, dict) else {}


def _raw_value(
    config: dict[str, object],
    section: str,
    key: str,
    env_key: str,
    default: object,
) -> object:
    section_data = _section(config, section)
    if key in section_data:
        return section_data[key]
    return os.getenv(env_key, default)


def _string_value(config: dict[str, object], section: str, key: str, env_key: str, default: str) -> str:
    value = _raw_value(config, section, key, env_key, default)
    return str(value).strip()


def _path_value(config: dict[str, object], section: str, key: str, env_key: str, default: Path) -> Path:
    value = _raw_value(config, section, key, env_key, str(default))
    return Path(str(value)).expanduser()


def _bool_value(config: dict[str, object], section: str, key: str, env_key: str, default: bool) -> bool:
    value = _raw_value(config, section, key, env_key, default)
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on", "y"}


def _int_value(config: dict[str, object], section: str, key: str, env_key: str, default: int) -> int:
    value = _raw_value(config, section, key, env_key, default)
    try:
        return int(value)
    except (TypeError, ValueError):
        return default
