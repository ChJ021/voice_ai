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
      --bg: #f4f6f5;
      --surface: #ffffff;
      --surface-soft: #f8faf9;
      --text: #1b2420;
      --muted: #64706a;
      --line: #d9e0dc;
      --accent: #087f75;
      --accent-strong: #06665e;
      --warn: #9a6700;
      --danger: #b42318;
      --ok: #14783d;
      --shadow: 0 10px 28px rgba(20, 31, 27, .08);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      letter-spacing: 0;
    }
    main {
      width: min(1180px, calc(100% - 28px));
      margin: 22px auto 34px;
    }
    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 16px;
    }
    h1 {
      margin: 0;
      font-size: 24px;
      line-height: 1.2;
      letter-spacing: 0;
    }
    .top-actions {
      display: flex;
      gap: 10px;
      align-items: center;
    }
    a {
      color: var(--accent);
      text-decoration: none;
      font-weight: 650;
    }
    .layout {
      display: grid;
      grid-template-columns: 320px minmax(0, 1fr);
      gap: 16px;
      align-items: start;
    }
    .stack {
      display: grid;
      gap: 16px;
    }
    section {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
      padding: 16px;
    }
    h2 {
      margin: 0 0 12px;
      font-size: 16px;
      line-height: 1.3;
      letter-spacing: 0;
    }
    label {
      display: block;
      font-size: 13px;
      font-weight: 700;
      margin: 12px 0 6px;
    }
    input, textarea, select {
      width: 100%;
      min-height: 42px;
      border: 1px solid var(--line);
      border-radius: 7px;
      padding: 10px 11px;
      color: var(--text);
      background: #fff;
      font: inherit;
    }
    textarea {
      min-height: 116px;
      resize: vertical;
      line-height: 1.55;
    }
    .settings-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
    }
    .check {
      display: flex;
      align-items: center;
      gap: 9px;
      margin-top: 12px;
      font-size: 14px;
      color: var(--text);
    }
    .check input {
      width: 18px;
      min-height: 18px;
    }
    button {
      width: 100%;
      min-height: 42px;
      margin-top: 14px;
      border: 0;
      border-radius: 7px;
      padding: 10px 14px;
      color: #fff;
      background: var(--accent);
      font: inherit;
      font-weight: 750;
      cursor: pointer;
    }
    button:hover { background: var(--accent-strong); }
    button:disabled { opacity: .58; cursor: wait; }
    .status {
      min-height: 22px;
      margin-top: 10px;
      font-size: 14px;
      color: var(--muted);
      overflow-wrap: anywhere;
    }
    .error { color: var(--danger); }
    .ok { color: var(--ok); }
    .meta {
      display: grid;
      gap: 8px;
      font-size: 13px;
    }
    .meta-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 8px 0;
      border-bottom: 1px solid var(--line);
    }
    .meta-row:last-child { border-bottom: 0; }
    .pill {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 24px;
      padding: 3px 9px;
      border-radius: 999px;
      background: var(--surface-soft);
      border: 1px solid var(--line);
      color: var(--muted);
      white-space: nowrap;
    }
    .pill.good {
      color: var(--ok);
      border-color: rgba(20, 120, 61, .25);
      background: rgba(20, 120, 61, .08);
    }
    .pill.warn {
      color: var(--warn);
      border-color: rgba(154, 103, 0, .25);
      background: rgba(154, 103, 0, .08);
    }
    audio {
      width: 100%;
      margin: 4px 0 12px;
    }
    pre {
      margin: 0;
      max-height: 280px;
      overflow: auto;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      border: 1px solid var(--line);
      border-radius: 7px;
      background: var(--surface-soft);
      padding: 12px;
      font-size: 13px;
      line-height: 1.5;
    }
    .history {
      display: grid;
      gap: 8px;
    }
    .history button {
      margin: 0;
      width: 100%;
      background: var(--surface-soft);
      color: var(--text);
      border: 1px solid var(--line);
      text-align: left;
      font-weight: 650;
    }
    @media (max-width: 900px) {
      .layout { grid-template-columns: 1fr; }
      .settings-grid { grid-template-columns: 1fr; }
      .topbar { align-items: flex-start; flex-direction: column; }
    }
  </style>
</head>
<body>
  <main>
    <div class="topbar">
      <h1>中文语音克隆</h1>
      <div class="top-actions">
        <a href="/doctor">环境诊断</a>
        <a href="/docs">接口文档</a>
      </div>
    </div>

    <div class="layout">
      <div class="stack">
        <section>
          <h2>环境状态</h2>
          <div id="health" class="meta"></div>
        </section>

        <section>
          <h2>导入本人录音</h2>
          <form id="importForm">
            <label for="speakerIdImport">说话人 ID</label>
            <input id="speakerIdImport" name="speaker_id" value="me" pattern="[A-Za-z0-9_-]{1,64}" required>

            <label for="files">录音文件</label>
            <input id="files" name="files" type="file" accept="audio/*,.amr,.silk,.aud" multiple required>

            <label for="promptTextImport">参考文本</label>
            <textarea id="promptTextImport" name="prompt_text" placeholder="录音里实际说了什么"></textarea>

            <label class="check">
              <input name="consent" type="checkbox" checked>
              本人录制或已获授权
            </label>

            <button type="submit">导入录音</button>
            <div id="importStatus" class="status"></div>
          </form>
        </section>
      </div>

      <div class="stack">
        <section>
          <h2>生成语音</h2>
          <form id="generateForm">
            <div class="settings-grid">
              <div>
                <label for="speakerIdGenerate">说话人 ID</label>
                <input id="speakerIdGenerate" name="speaker_id" value="me" pattern="[A-Za-z0-9_-]{1,64}" required>
              </div>
              <div>
                <label for="engineGenerate">引擎</label>
                <select id="engineGenerate" name="engine">
                  <option value="cosyvoice3">CosyVoice3</option>
                  <option value="mock">Mock 测试</option>
                </select>
              </div>
              <div>
                <label for="emotion">情绪</label>
                <select id="emotion" name="emotion">
                  <option value="自然">自然</option>
                  <option value="开心">开心</option>
                  <option value="温柔">温柔</option>
                  <option value="平静">平静</option>
                  <option value="坚定">坚定</option>
                  <option value="活泼">活泼</option>
                  <option value="低落">低落</option>
                </select>
              </div>
              <div>
                <label for="pace">语速</label>
                <select id="pace" name="pace">
                  <option value="正常">正常</option>
                  <option value="稍慢">稍慢</option>
                  <option value="慢">慢</option>
                  <option value="稍快">稍快</option>
                  <option value="快">快</option>
                </select>
              </div>
              <div>
                <label for="styleHint">风格</label>
                <select id="styleHint" name="style_hint">
                  <option value="自然">自然</option>
                  <option value="口语">口语</option>
                  <option value="轻松">轻松</option>
                  <option value="认真">认真</option>
                  <option value="正式">正式</option>
                  <option value="低声">低声</option>
                </select>
              </div>
              <div>
                <label for="useDeepSeek">DeepSeek</label>
                <select id="useDeepSeek" name="use_deepseek">
                  <option value="false">不使用</option>
                  <option value="true">使用</option>
                </select>
              </div>
            </div>

            <label for="text">文本</label>
            <textarea id="text" name="text" required>你好，今天测试一下中文短句的声音生成效果。</textarea>

            <label for="promptTextGenerate">参考文本覆盖</label>
            <input id="promptTextGenerate" name="prompt_text" placeholder="通常留空">

            <button type="submit">生成语音</button>
            <div id="generateStatus" class="status"></div>
          </form>
        </section>

        <section>
          <h2>结果</h2>
          <audio id="player" controls></audio>
          <pre id="result">{}</pre>
        </section>

        <section>
          <h2>生成记录</h2>
          <div id="history" class="history"></div>
        </section>
      </div>
    </div>
  </main>

  <script>
    const importForm = document.getElementById("importForm");
    const generateForm = document.getElementById("generateForm");
    const importStatus = document.getElementById("importStatus");
    const generateStatus = document.getElementById("generateStatus");
    const result = document.getElementById("result");
    const player = document.getElementById("player");
    const health = document.getElementById("health");
    const history = document.getElementById("history");
    const runs = [];

    function show(el, text, isError = false) {
      el.textContent = text;
      el.className = isError ? "status error" : "status";
    }

    function pill(ok) {
      return ok ? '<span class="pill good">正常</span>' : '<span class="pill warn">未就绪</span>';
    }

    async function loadHealth() {
      try {
        const response = await fetch("/health");
        const json = await response.json();
        health.innerHTML = `
          <div class="meta-row"><span>配置来源</span><span class="pill">${json.config_source}</span></div>
          <div class="meta-row"><span>CosyVoice 仓库</span>${pill(json.cosyvoice_repo_exists)}</div>
          <div class="meta-row"><span>模型目录</span>${pill(json.model_dir_exists)}</div>
          <div class="meta-row"><span>DeepSeek</span>${json.deepseek_enabled && json.deepseek_configured ? '<span class="pill good">启用</span>' : '<span class="pill warn">关闭</span>'}</div>
        `;
      } catch (err) {
        health.innerHTML = `<div class="status error">${err.message}</div>`;
      }
    }

    function renderHistory() {
      history.innerHTML = "";
      for (const item of runs.slice(0, 6)) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = `${item.run_id} · ${item.text_plan.emotion} · ${item.text_plan.pace}`;
        button.addEventListener("click", () => {
          result.textContent = JSON.stringify(item, null, 2);
          player.src = `${item.audio_url}?t=${Date.now()}`;
        });
        history.appendChild(button);
      }
    }

    importForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      show(importStatus, "导入中...");
      const button = importForm.querySelector("button");
      button.disabled = true;
      try {
        const data = new FormData(importForm);
        data.set("engine", document.getElementById("engineGenerate").value);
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
        payload.use_deepseek = payload.use_deepseek === "true";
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
        runs.unshift(json);
        renderHistory();
        show(generateStatus, `完成：${json.run_id}`, false);
      } catch (err) {
        show(generateStatus, err.message, true);
      } finally {
        button.disabled = false;
      }
    });

    loadHealth();
  </script>
</body>
</html>
"""
