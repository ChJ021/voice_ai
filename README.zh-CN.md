# 中文语音克隆

一个本地中文短句语音克隆工具。网页端上传本人录音后，可以输入指定中文句子生成相似音色的语音。DeepSeek 是可选的文本编排器，真正生成声音的是本地 CosyVoice3。

## 使用边界

- 只用于本人声音或已获得明确授权的声音。
- 不要用于冒充他人、诈骗、绕过身份验证或生成误导性内容。
- 生成记录会保存文本、参数、输出路径和运行元数据，便于追踪。

## 环境要求

- Linux/WSL
- Python 3.10
- `uv`
- `ffmpeg`
- 推荐 NVIDIA GPU；消费级显卡可以先使用 `Fun-CosyVoice3-0.5B`

## 安装

```bash
cd <PROJECT_DIR>

env UV_CACHE_DIR=/tmp/uv-cache uv python install 3.10
env UV_CACHE_DIR=/tmp/uv-cache uv venv --python 3.10 .venv

env UV_CACHE_DIR=/tmp/uv-cache uv pip install -e ".[api,audio]"
env UV_CACHE_DIR=/tmp/uv-cache uv pip install "setuptools<81" wheel
env UV_CACHE_DIR=/tmp/uv-cache uv pip install --index-strategy unsafe-best-match "numpy==1.26.4" "cython<3.0"
env UV_CACHE_DIR=/tmp/uv-cache uv pip install --no-build-isolation --index-strategy unsafe-best-match -r CosyVoice/requirements.txt
```

如果 `openai-whisper` 或 `pyworld` 构建失败，先确认当前环境是 Python 3.10：

```bash
env UV_CACHE_DIR=/tmp/uv-cache uv run python --version
```

## 下载模型

```bash
cd <PROJECT_DIR>
git clone --recursive https://github.com/FunAudioLLM/CosyVoice.git ./CosyVoice

env UV_CACHE_DIR=/tmp/uv-cache \
uv run --with huggingface-hub \
python scripts/download_cosyvoice3.py
```

模型默认放在：

```text
<PROJECT_DIR>/models/Fun-CosyVoice3-0.5B
```

## 配置

项目优先读取 `config.toml`，不再需要每次手动 `export`。可以从示例复制：

```bash
cp config.example.toml config.toml
```

示例：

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

读取优先级：

```text
config.toml > .env > 内置默认值
```

如果要使用 DeepSeek，把 `enabled` 改成 `true` 并填写 `api_key`。不配置 DeepSeek 也可以生成语音，系统会使用本地断句和网页手动参数。

## 启动网页

```bash
cd <PROJECT_DIR>
env UV_CACHE_DIR=/tmp/uv-cache uv run voice-ai serve
```

打开：

```text
http://127.0.0.1:8000/
```

网页里可以：

- 查看环境状态
- 上传本人录音
- 填写参考文本
- 选择情绪、语速、风格
- 选择是否使用 DeepSeek
- 生成并播放语音

## 参考音频建议

- 5 到 15 秒最稳
- 最长不要超过 30 秒；程序会自动裁剪到 29 秒
- 背景噪声越少越好
- 参考文本要尽量对应录音实际内容
- 生成短句时，参考文本也不要过长

## API 简介

```text
GET  /health
GET  /doctor
POST /v1/voices/upload-import
POST /v1/speech/generate
GET  /v1/audio/{run_id}
GET  /v1/runs/{run_id}
```

生成接口支持手动控制：

```json
{
  "speaker_id": "me",
  "text": "你好，今天测试一下中文短句。",
  "engine": "cosyvoice3",
  "emotion": "温柔",
  "pace": "稍慢",
  "style_hint": "口语",
  "use_deepseek": false
}
```

## 常见问题

`No module named 'cosyvoice'`

检查 `config.toml` 里的 `cosyvoice_repo` 是否指向 CosyVoice 仓库目录。

`do not support extract speech token for audio longer than 30s`

参考音频太长。当前程序会自动裁剪，旧数据可以重新导入一次。

`protobuf==4.25` 解析失败

使用：

```bash
env UV_CACHE_DIR=/tmp/uv-cache \
uv pip install --index-strategy unsafe-best-match -r CosyVoice/requirements.txt
```

`openai-whisper` 缺少 `pkg_resources`

使用：

```bash
env UV_CACHE_DIR=/tmp/uv-cache uv pip install "setuptools<81" wheel
```

`pyworld` 编译失败

先固定：

```bash
env UV_CACHE_DIR=/tmp/uv-cache uv pip install "numpy==1.26.4" "cython<3.0"
```

## 发布到 GitHub

- 不要提交 `config.toml`、`.env`、模型文件、录音样本和生成音频。
- 提交 `config.example.toml` 作为配置模板。
- 如果仓库体积过大，确认 `models/`、`data/`、`outputs/` 已在 `.gitignore` 中。

## 许可证说明

本项目代码按你的仓库许可证发布。CosyVoice、DeepSeek 和第三方依赖遵循各自许可证与服务条款。
