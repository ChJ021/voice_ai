from __future__ import annotations

import hashlib
import shutil
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path


SUPPORTED_AUDIO_SUFFIXES = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".amr"}
SUPPORTED_SILK_SUFFIXES = {".silk", ".aud"}


class AudioError(RuntimeError):
    pass


@dataclass(frozen=True)
class AudioInfo:
    path: Path
    sample_rate: int | None
    channels: int | None
    duration_seconds: float | None
    sha256: str


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_wav(path: Path) -> AudioInfo:
    digest = sha256_file(path)
    try:
        with wave.open(str(path), "rb") as handle:
            frames = handle.getnframes()
            rate = handle.getframerate()
            channels = handle.getnchannels()
            duration = frames / float(rate) if rate else None
    except wave.Error:
        return AudioInfo(path=path, sample_rate=None, channels=None, duration_seconds=None, sha256=digest)
    return AudioInfo(path=path, sample_rate=rate, channels=channels, duration_seconds=duration, sha256=digest)


def ensure_ffmpeg() -> None:
    if not shutil.which("ffmpeg"):
        raise AudioError("ffmpeg is required for audio conversion but was not found on PATH.")


def convert_to_wav_16k_mono(input_path: Path, output_path: Path) -> Path:
    input_path = input_path.expanduser().resolve()
    output_path = output_path.expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    suffix = input_path.suffix.lower()
    if not input_path.exists():
        raise AudioError(f"Input audio does not exist: {input_path}")
    if suffix in SUPPORTED_SILK_SUFFIXES:
        pcm_path = output_path.with_suffix(".pcm")
        _decode_silk_to_pcm(input_path, pcm_path)
        _ffmpeg_pcm_to_wav(pcm_path, output_path)
        return output_path
    if suffix not in SUPPORTED_AUDIO_SUFFIXES:
        raise AudioError(f"Unsupported audio format: {suffix}")
    ensure_ffmpeg()
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        "-sample_fmt",
        "s16",
        str(output_path),
    ]
    _run(cmd)
    return output_path


def convert_wav_to_mp3(input_path: Path, output_path: Path) -> Path:
    ensure_ffmpeg()
    input_path = input_path.expanduser().resolve()
    output_path = output_path.expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    _run(["ffmpeg", "-y", "-i", str(input_path), "-codec:a", "libmp3lame", "-b:a", "128k", str(output_path)])
    return output_path


def trim_wav_duration(input_path: Path, output_path: Path, max_seconds: float) -> Path:
    ensure_ffmpeg()
    if max_seconds <= 0:
        raise AudioError("max_seconds must be greater than zero.")
    input_path = input_path.expanduser().resolve()
    output_path = output_path.expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    _run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-t",
            f"{max_seconds:.3f}",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-sample_fmt",
            "s16",
            str(output_path),
        ]
    )
    return output_path


def _decode_silk_to_pcm(input_path: Path, output_path: Path) -> None:
    try:
        import pysilk  # type: ignore
    except ImportError as exc:
        raise AudioError("SILK input requires optional dependency: uv sync --extra audio") from exc
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with input_path.open("rb") as source, output_path.open("wb") as target:
        pysilk.decode(source, target, 24000)


def _ffmpeg_pcm_to_wav(input_path: Path, output_path: Path) -> None:
    ensure_ffmpeg()
    _run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "s16le",
            "-ar",
            "24000",
            "-ac",
            "1",
            "-i",
            str(input_path),
            "-ar",
            "16000",
            "-ac",
            "1",
            str(output_path),
        ]
    )


def _run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        raise AudioError(result.stderr.strip() or f"Command failed: {' '.join(cmd)}")
