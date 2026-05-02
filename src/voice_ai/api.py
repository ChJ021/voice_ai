from __future__ import annotations

import mimetypes
import shutil
from pathlib import Path
from uuid import uuid4

try:
    from fastapi import FastAPI, File, Form, HTTPException, UploadFile
    from fastapi.responses import FileResponse, HTMLResponse
    from pydantic import BaseModel
except ImportError as exc:  # pragma: no cover
    raise RuntimeError("Install API dependencies first: uv sync --extra api") from exc

from voice_ai.config import get_settings
from voice_ai.diagnostics import run_diagnostics
from voice_ai.service import VoiceAIError, VoiceAIService
from voice_ai.storage import StorageError
from voice_ai.web import INDEX_HTML as WEB_INDEX_HTML


app = FastAPI(title="中文语音克隆", version="0.1.0")


def get_service() -> VoiceAIService:
    return VoiceAIService(get_settings())


class ImportVoiceRequest(BaseModel):
    speaker_id: str
    inputs: list[str]
    consent: bool
    prompt_text: str | None = None
    engine: str = "cosyvoice3"


class GenerateSpeechRequest(BaseModel):
    speaker_id: str
    text: str
    out: str | None = None
    engine: str = "cosyvoice3"
    prompt_text: str | None = None
    emotion: str | None = None
    pace: str | None = None
    style_hint: str | None = None
    use_deepseek: bool | None = None


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return WEB_INDEX_HTML


@app.get("/health")
def health() -> dict[str, object]:
    settings = get_settings()
    return {
        "status": "ok",
        "config_source": settings.config_source,
        "deepseek_configured": bool(settings.deepseek_api_key),
        "deepseek_enabled": settings.deepseek_enabled,
        "model_dir": str(settings.model_dir),
        "model_dir_exists": settings.model_dir.exists(),
        "cosyvoice_repo": str(settings.cosyvoice_repo) if settings.cosyvoice_repo else None,
        "cosyvoice_repo_exists": bool(settings.cosyvoice_repo and settings.cosyvoice_repo.exists()),
        "generation_defaults": {
            "default_engine": settings.default_engine,
            "default_emotion": settings.default_emotion,
            "default_pace": settings.default_pace,
            "default_style_hint": settings.default_style_hint,
            "max_segment_chars": settings.max_segment_chars,
        },
    }


@app.get("/doctor")
def doctor() -> dict[str, object]:
    return run_diagnostics(get_settings())


@app.post("/v1/voices/import")
def import_voice(request: ImportVoiceRequest) -> dict[str, object]:
    try:
        profile = get_service().import_voice(
            speaker_id=request.speaker_id,
            input_paths=[Path(item) for item in request.inputs],
            consent=request.consent,
            prompt_text=request.prompt_text,
            engine=request.engine,
        )
    except VoiceAIError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"speaker_id": profile.speaker_id, "sample_count": len(profile.samples)}


@app.post("/v1/voices/upload-import")
def upload_import_voice(
    speaker_id: str = Form(...),
    consent: bool = Form(...),
    prompt_text: str | None = Form(None),
    engine: str = Form("cosyvoice3"),
    files: list[UploadFile] = File(...),
) -> dict[str, object]:
    uploaded_paths: list[Path] = []
    upload_dir = get_settings().temp_dir / "uploads" / speaker_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    for index, upload in enumerate(files):
        filename = Path(upload.filename or f"sample_{index}.wav").name
        target = upload_dir / f"{index:03d}_{filename}"
        with target.open("wb") as handle:
            shutil.copyfileobj(upload.file, handle)
        uploaded_paths.append(target)
    try:
        profile = get_service().import_voice(
            speaker_id=speaker_id,
            input_paths=uploaded_paths,
            consent=consent,
            prompt_text=prompt_text,
            engine=engine,
        )
    except VoiceAIError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"speaker_id": profile.speaker_id, "sample_count": len(profile.samples)}


@app.post("/v1/speech/generate")
def generate_speech(request: GenerateSpeechRequest) -> dict[str, object]:
    settings = get_settings()
    output_path = Path(request.out) if request.out else settings.output_dir / f"{request.speaker_id}_{uuid4().hex}.wav"
    try:
        result = get_service().synthesize(
            speaker_id=request.speaker_id,
            text=request.text,
            output_path=output_path,
            engine=request.engine,
            prompt_text=request.prompt_text,
            emotion=request.emotion,
            pace=request.pace,
            style_hint=request.style_hint,
            use_deepseek=request.use_deepseek,
        )
    except StorageError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except VoiceAIError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "run_id": result.run_id,
        "output_path": str(result.output_path),
        "audio_url": f"/v1/audio/{result.run_id}",
        "metadata_path": str(result.metadata_path),
        "text_plan": result.text_plan.__dict__,
    }


@app.get("/v1/runs/{run_id}")
def get_run(run_id: str) -> dict[str, object]:
    try:
        return get_service().store.load_run(run_id)
    except (VoiceAIError, StorageError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/v1/audio/{run_id}")
def get_audio(run_id: str) -> FileResponse:
    try:
        run = get_service().store.load_run(run_id)
    except StorageError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    path = Path(str(run["output_path"]))
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"音频文件不存在：{path}")
    media_type = mimetypes.guess_type(path.name)[0] or "audio/wav"
    return FileResponse(path, media_type=media_type, filename=path.name)


INDEX_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>中文语音克隆</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f6f7f9;
      --panel: #ffffff;
      --text: #18202a;
      --muted: #667085;
      --line: #d7dce3;
      --accent: #0b6bcb;
      --accent-strong: #084f97;
      --danger: #b42318;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
    }
    main {
      width: min(980px, calc(100% - 32px));
      margin: 32px auto;
    }
    header {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 20px;
    }
    h1 { font-size: 28px; margin: 0; letter-spacing: 0; }
    a { color: var(--accent); text-decoration: none; }
    .grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
    }
    section {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 18px;
    }
    h2 { font-size: 18px; margin: 0 0 14px; letter-spacing: 0; }
    label {
      display: block;
      font-size: 13px;
      font-weight: 650;
      margin: 12px 0 6px;
    }
    input, textarea, select {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 10px 11px;
      font: inherit;
      background: white;
    }
    textarea { min-height: 112px; resize: vertical; }
    .check {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-top: 12px;
      font-size: 14px;
    }
    .check input { width: auto; }
    button {
      width: 100%;
      margin-top: 16px;
      border: 0;
      border-radius: 6px;
      padding: 11px 14px;
      font: inherit;
      font-weight: 700;
      color: white;
      background: var(--accent);
      cursor: pointer;
    }
    button:hover { background: var(--accent-strong); }
    button:disabled { opacity: .55; cursor: wait; }
    .status {
      margin-top: 12px;
      min-height: 22px;
      color: var(--muted);
      font-size: 14px;
      overflow-wrap: anywhere;
    }
    .error { color: var(--danger); }
    .result {
      grid-column: 1 / -1;
    }
    audio { width: 100%; margin-top: 10px; }
    pre {
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      background: #f2f4f7;
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 12px;
      max-height: 260px;
      overflow: auto;
    }
    @media (max-width: 760px) {
      .grid { grid-template-columns: 1fr; }
      header { display: block; }
    }
  </style>
</head>
<body>
  <main>
    <header>
      <h1>中文语音克隆</h1>
      <a href="/docs">接口文档</a>
    </header>

    <div class="grid">
      <section>
        <h2>1. 导入本人录音</h2>
        <form id="importForm">
          <label for="speakerIdImport">说话人 ID</label>
          <input id="speakerIdImport" name="speaker_id" value="me" pattern="[A-Za-z0-9_-]{1,64}" required>

          <label for="files">录音文件</label>
          <input id="files" name="files" type="file" accept="audio/*,.amr,.silk,.aud" multiple required>

          <label for="promptTextImport">参考文本</label>
          <textarea id="promptTextImport" name="prompt_text" placeholder="尽量填写录音里真实说了什么"></textarea>

          <label for="engineImport">引擎</label>
          <select id="engineImport" name="engine">
            <option value="cosyvoice3">CosyVoice3</option>
            <option value="mock">Mock 测试</option>
          </select>

          <label class="check">
            <input name="consent" type="checkbox" checked>
            这是我本人录制或已获授权的声音
          </label>

          <button type="submit">导入</button>
          <div id="importStatus" class="status"></div>
        </form>
      </section>

      <section>
        <h2>2. 生成中文短句</h2>
        <form id="generateForm">
          <label for="speakerIdGenerate">说话人 ID</label>
          <input id="speakerIdGenerate" name="speaker_id" value="me" pattern="[A-Za-z0-9_-]{1,64}" required>

          <label for="text">文本</label>
          <textarea id="text" name="text" required>你好，今天测试一下中文短句的声音生成效果。</textarea>

          <label for="engineGenerate">引擎</label>
          <select id="engineGenerate" name="engine">
            <option value="cosyvoice3">CosyVoice3</option>
            <option value="mock">Mock 测试</option>
          </select>

          <label for="promptTextGenerate">参考文本覆盖</label>
          <input id="promptTextGenerate" name="prompt_text" placeholder="通常留空，使用导入时的参考文本">

          <button type="submit">生成</button>
          <div id="generateStatus" class="status"></div>
        </form>
      </section>

      <section class="result">
        <h2>结果</h2>
        <audio id="player" controls></audio>
        <pre id="result">{}</pre>
      </section>
    </div>
  </main>
  <script>
    const importForm = document.getElementById("importForm");
    const generateForm = document.getElementById("generateForm");
    const importStatus = document.getElementById("importStatus");
    const generateStatus = document.getElementById("generateStatus");
    const result = document.getElementById("result");
    const player = document.getElementById("player");

    function show(el, text, isError = false) {
      el.textContent = text;
      el.className = isError ? "status error" : "status";
    }

    importForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      show(importStatus, "导入中...");
      const button = importForm.querySelector("button");
      button.disabled = true;
      try {
        const data = new FormData(importForm);
        data.set("consent", importForm.elements.consent.checked ? "true" : "false");
        const response = await fetch("/v1/voices/upload-import", { method: "POST", body: data });
        const json = await response.json();
        if (!response.ok) throw new Error(json.detail || response.statusText);
        document.getElementById("speakerIdGenerate").value = json.speaker_id;
        show(importStatus, `已导入 ${json.sample_count} 个样本`);
        result.textContent = JSON.stringify(json, null, 2);
      } catch (err) {
        show(importStatus, err.message, true);
      } finally {
        button.disabled = false;
      }
    });

    generateForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      show(generateStatus, "生成中...");
      const button = generateForm.querySelector("button");
      button.disabled = true;
      try {
        const form = new FormData(generateForm);
        const payload = Object.fromEntries(form.entries());
        if (!payload.prompt_text) delete payload.prompt_text;
        const response = await fetch("/v1/speech/generate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        const json = await response.json();
        if (!response.ok) throw new Error(json.detail || response.statusText);
        result.textContent = JSON.stringify(json, null, 2);
        player.src = `${json.audio_url}?t=${Date.now()}`;
        show(generateStatus, `完成：${json.run_id}`);
      } catch (err) {
        show(generateStatus, err.message, true);
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
"""
