from __future__ import annotations

import importlib
import re
import sys
from pathlib import Path

from voice_ai.config import Settings


def run_diagnostics(settings: Settings) -> dict[str, object]:
    checks: list[dict[str, object]] = []
    checks.append(_python_check())
    checks.append(_path_check("模型目录", settings.model_dir))
    checks.append(_model_files_check(settings.model_dir))
    checks.append(_repo_check(settings.cosyvoice_repo))
    checks.append(_import_check(settings))
    return {
        "ok": all(item["ok"] for item in checks),
        "checks": checks,
        "summary": _summary(checks),
    }


def _python_check() -> dict[str, object]:
    major, minor = sys.version_info[:2]
    ok = (major, minor) == (3, 10)
    return {
        "name": "Python 版本",
        "ok": ok,
        "value": sys.version.split()[0],
        "message": "CosyVoice 推荐 Python 3.10；当前版本可能导致部分依赖无法安装。" if not ok else "Python 版本符合推荐。",
    }


def _path_check(name: str, path: Path) -> dict[str, object]:
    return {
        "name": name,
        "ok": path.exists(),
        "value": str(path),
        "message": "目录存在。" if path.exists() else "目录不存在。",
    }


def _model_files_check(model_dir: Path) -> dict[str, object]:
    required = ["cosyvoice3.yaml", "llm.pt", "flow.pt", "hift.pt"]
    missing = [item for item in required if not (model_dir / item).exists()]
    return {
        "name": "CosyVoice3 模型文件",
        "ok": not missing,
        "value": str(model_dir),
        "message": "模型文件完整。" if not missing else f"缺少：{', '.join(missing)}",
    }


def _repo_check(repo: Path | None) -> dict[str, object]:
    if repo is None:
        return {
            "name": "COSYVOICE_REPO",
            "ok": False,
            "value": None,
            "message": "没有设置 COSYVOICE_REPO，程序不会自动找到 CosyVoice 仓库。",
        }
    entry = repo / "cosyvoice" / "cli" / "cosyvoice.py"
    ok = entry.exists()
    return {
        "name": "CosyVoice 仓库",
        "ok": ok,
        "value": str(repo),
        "message": "仓库路径正确。" if ok else "路径存在但不像 CosyVoice 仓库。",
    }


def _import_check(settings: Settings) -> dict[str, object]:
    if settings.cosyvoice_repo:
        repo = settings.cosyvoice_repo
        if str(repo) not in sys.path:
            sys.path.insert(0, str(repo))
        matcha = repo / "third_party" / "Matcha-TTS"
        if matcha.exists() and str(matcha) not in sys.path:
            sys.path.insert(0, str(matcha))
    try:
        module = importlib.import_module("cosyvoice.cli.cosyvoice")
    except ImportError as exc:
        missing = _missing_module(str(exc))
        install_hint = f"缺少 Python 依赖：{missing}。" if missing else str(exc)
        return {
            "name": "导入 CosyVoice",
            "ok": False,
            "value": None,
            "message": install_hint,
        }
    return {
        "name": "导入 CosyVoice",
        "ok": hasattr(module, "AutoModel"),
        "value": "cosyvoice.cli.cosyvoice",
        "message": "CosyVoice 可导入。" if hasattr(module, "AutoModel") else "导入成功，但没有找到 AutoModel。",
    }


def _missing_module(message: str) -> str | None:
    match = re.search(r"No module named ['\"]([^'\"]+)['\"]", message)
    return match.group(1) if match else None


def _summary(checks: list[dict[str, object]]) -> str:
    failed = [str(item["name"]) for item in checks if not item["ok"]]
    if not failed:
        return "CosyVoice 本地环境看起来可用。"
    return "需要处理：" + "、".join(failed)
