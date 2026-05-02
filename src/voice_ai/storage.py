from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from voice_ai.models import SynthesisResult, TextPlan, VoiceProfile, VoiceSample


class StorageError(RuntimeError):
    pass


class JsonStore:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.voices_path = data_dir / "voices.json"
        self.runs_dir = data_dir / "runs"

    def ensure(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        if not self.voices_path.exists():
            self.voices_path.write_text("{}", encoding="utf-8")

    def save_voice(self, profile: VoiceProfile) -> None:
        self.ensure()
        records = self._read_json(self.voices_path)
        records[profile.speaker_id] = asdict(profile)
        self._write_json(self.voices_path, records)

    def get_voice(self, speaker_id: str) -> VoiceProfile:
        self.ensure()
        records = self._read_json(self.voices_path)
        if speaker_id not in records:
            raise StorageError(f"Unknown speaker_id: {speaker_id}")
        item = records[speaker_id]
        return VoiceProfile(
            speaker_id=item["speaker_id"],
            consent=bool(item["consent"]),
            engine=item["engine"],
            samples=[VoiceSample(**sample) for sample in item.get("samples", [])],
            created_at=item["created_at"],
        )

    def create_run(
        self,
        speaker_id: str,
        engine: str,
        input_text: str,
        text_plan: TextPlan,
        output_path: Path,
        extra: dict[str, object] | None = None,
    ) -> Path:
        self.ensure()
        run_id = uuid4().hex
        metadata = {
            "run_id": run_id,
            "speaker_id": speaker_id,
            "engine": engine,
            "input_text": input_text,
            "text_plan": asdict(text_plan),
            "output_path": str(output_path),
            "created_at": utc_now(),
            "extra": extra or {},
        }
        path = self.runs_dir / f"{run_id}.json"
        self._write_json(path, metadata)
        return path

    def load_run(self, run_id: str) -> dict[str, object]:
        self.ensure()
        path = self.runs_dir / f"{run_id}.json"
        if not path.exists():
            raise StorageError(f"Unknown run_id: {run_id}")
        return self._read_json(path)

    @staticmethod
    def _read_json(path: Path) -> dict:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise StorageError(f"Invalid JSON store: {path}") from exc

    @staticmethod
    def _write_json(path: Path, data: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def result_from_metadata(metadata_path: Path, text_plan: TextPlan, engine: str, output_path: Path) -> SynthesisResult:
    return SynthesisResult(
        run_id=metadata_path.stem,
        output_path=output_path,
        text_plan=text_plan,
        metadata_path=metadata_path,
        engine=engine,
    )
