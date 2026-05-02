from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from voice_ai.config import get_settings
from voice_ai.deepseek import plan_to_json
from voice_ai.diagnostics import run_diagnostics
from voice_ai.service import VoiceAIService


def main() -> None:
    parser = argparse.ArgumentParser(prog="voice-ai")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("health")
    sub.add_parser("doctor")

    plan_parser = sub.add_parser("plan-text")
    plan_parser.add_argument("--text", required=True)

    import_parser = sub.add_parser("import-voice")
    import_parser.add_argument("--speaker-id", required=True)
    import_parser.add_argument("--input", required=True, action="append", type=Path)
    import_parser.add_argument("--consent", action="store_true")
    import_parser.add_argument("--prompt-text")
    import_parser.add_argument("--engine", default="cosyvoice3")

    speak_parser = sub.add_parser("speak")
    speak_parser.add_argument("--speaker-id", required=True)
    speak_parser.add_argument("--text", required=True)
    speak_parser.add_argument("--out", required=True, type=Path)
    speak_parser.add_argument("--engine", default="cosyvoice3", choices=["cosyvoice3", "mock"])
    speak_parser.add_argument("--prompt-text")
    speak_parser.add_argument("--emotion")
    speak_parser.add_argument("--pace")
    speak_parser.add_argument("--style-hint")
    speak_parser.add_argument("--use-deepseek", action=argparse.BooleanOptionalAction, default=None)

    run_parser = sub.add_parser("show-run")
    run_parser.add_argument("--run-id", required=True)

    serve_parser = sub.add_parser("serve")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", default=8000, type=int)

    args = parser.parse_args()
    settings = get_settings()
    service = VoiceAIService(settings)

    if args.command == "health":
        print(
            json.dumps(
                {
                    "status": "ok",
                    "config_source": settings.config_source,
                    "data_dir": str(settings.data_dir),
                    "output_dir": str(settings.output_dir),
                    "model_dir": str(settings.model_dir),
                    "deepseek_configured": bool(settings.deepseek_api_key),
                    "deepseek_enabled": settings.deepseek_enabled,
                    "cosyvoice_repo": str(settings.cosyvoice_repo) if settings.cosyvoice_repo else None,
                    "generation_defaults": {
                        "default_engine": settings.default_engine,
                        "default_emotion": settings.default_emotion,
                        "default_pace": settings.default_pace,
                        "default_style_hint": settings.default_style_hint,
                        "max_segment_chars": settings.max_segment_chars,
                    },
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    if args.command == "doctor":
        print(json.dumps(run_diagnostics(settings), ensure_ascii=False, indent=2))
        return
    if args.command == "plan-text":
        print(plan_to_json(service.planner.plan(args.text)))
        return
    if args.command == "import-voice":
        profile = service.import_voice(
            speaker_id=args.speaker_id,
            input_paths=args.input,
            consent=args.consent,
            prompt_text=args.prompt_text,
            engine=args.engine,
        )
        print(json.dumps(asdict(profile), ensure_ascii=False, indent=2))
        return
    if args.command == "speak":
        result = service.synthesize(
            speaker_id=args.speaker_id,
            text=args.text,
            output_path=args.out,
            engine=args.engine,
            prompt_text=args.prompt_text,
            emotion=args.emotion,
            pace=args.pace,
            style_hint=args.style_hint,
            use_deepseek=args.use_deepseek,
        )
        print(json.dumps(asdict(result), ensure_ascii=False, indent=2, default=str))
        return
    if args.command == "show-run":
        print(json.dumps(service.store.load_run(args.run_id), ensure_ascii=False, indent=2))
        return
    if args.command == "serve":
        try:
            import uvicorn
        except ImportError as exc:
            raise SystemExit("Install API dependencies first: uv sync --extra api") from exc
        uvicorn.run("voice_ai.api:app", host=args.host, port=args.port, reload=False)
        return


if __name__ == "__main__":
    main()
