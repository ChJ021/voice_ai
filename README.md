# voice-ai

[中文文档](README.zh-CN.md)

DeepSeek-orchestrated local Chinese short-form voice cloning pipeline.

This project assumes the uploaded voice is yours or explicitly authorized. It records consent and synthesis metadata for every generated file.

## Quick Start

```bash
uv venv --python 3.10 .venv
uv sync
uv run voice-ai health
```

Install optional API dependencies:

```bash
uv sync --extra api
uv run voice-ai serve --host 127.0.0.1 --port 8000
```

Install optional audio/SILK and CosyVoice dependencies:

```bash
uv sync --extra audio --extra cosyvoice
```

## Configuration

Edit `config.toml` for local settings. Do not commit API keys.

```toml
[paths]
cosyvoice_repo = "./CosyVoice"
model_dir = "./models/Fun-CosyVoice3-0.5B"
data_dir = "./data"
output_dir = "./outputs"
temp_dir = "./tmp"

[deepseek]
enabled = false
api_key = ""
base_url = "https://api.deepseek.com"
model = "deepseek-v4-flash"

[generation]
default_engine = "cosyvoice3"
default_emotion = "neutral"
default_pace = "normal"
default_style_hint = "自然"
max_segment_chars = 45
```

The old `.env` format is still supported as a fallback when `config.toml` is absent.

## Environment

```bash
export DEEPSEEK_API_KEY="..."
export DEEPSEEK_MODEL="deepseek-v4-flash"
export VOICE_AI_MODEL_DIR="./models/Fun-CosyVoice3-0.5B"
export COSYVOICE_REPO="./CosyVoice"
```

If `DEEPSEEK_API_KEY` is absent, the text planner falls back to deterministic local segmentation.

## Commands

Import your own reference recordings:

```bash
uv run voice-ai import-voice --speaker-id me --input /path/to/recordings --consent --prompt-text "参考音频里说的文字"
```

Generate a Chinese short sentence:

```bash
uv run voice-ai speak --speaker-id me --text "今天我想测试一下自己的声音克隆效果。" --out outputs/demo.wav
```

Run with the deterministic mock TTS engine when CosyVoice is not installed:

```bash
uv run voice-ai speak --speaker-id me --text "先跑通流程。" --engine mock --out outputs/mock.wav
```

Start the HTTP API:

```bash
uv run voice-ai serve
```

## Local Model Recommendation

Default profile: `cosyvoice3-0.5b`.

For consumer NVIDIA GPUs, this is a practical default. Larger profiles such as IndexTTS2 1.5B can be added later for A/B quality checks, but they are not the default because VRAM is usually the first bottleneck.

## CosyVoice Setup Notes

CosyVoice is intentionally kept outside this package because it has a large dependency tree and model files.

```bash
git clone --recursive https://github.com/FunAudioLLM/CosyVoice.git /path/to/CosyVoice
uv run python scripts/download_cosyvoice3.py
```

Set:

```bash
export COSYVOICE_REPO="/path/to/CosyVoice"
export VOICE_AI_MODEL_DIR="./models/Fun-CosyVoice3-0.5B"
```

The official CosyVoice environment is Python 3.10. With `uv`, use:

```bash
cd <PROJECT_DIR>
uv python install 3.10
uv venv --python 3.10 .venv
env UV_CACHE_DIR=/tmp/uv-cache uv pip install -e ".[api,audio]"
env UV_CACHE_DIR=/tmp/uv-cache uv pip install --index-strategy unsafe-best-match -r CosyVoice/requirements.txt
env UV_CACHE_DIR=/tmp/uv-cache uv run voice-ai doctor
```

If `voice-ai doctor` reports missing CosyVoice dependencies, install them into the same `.venv`; downloading the repository and model files alone is not enough.

The app expects a 16 kHz mono WAV reference. It converts common formats with `ffmpeg`.
