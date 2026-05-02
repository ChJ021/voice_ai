from pathlib import Path

from voice_ai.models import TextPlan, VoiceProfile, VoiceSample
from voice_ai.tts.mock import MockTTSEngine


def test_mock_tts_writes_wav(tmp_path: Path):
    engine = MockTTSEngine()
    output = tmp_path / "out.wav"
    profile = VoiceProfile(
        speaker_id="me",
        consent=True,
        engine="mock",
        samples=[
            VoiceSample(
                original_path="in.wav",
                prepared_path="prepared.wav",
                sha256="abc",
                duration_seconds=3.0,
            )
        ],
        created_at="now",
    )
    engine.synthesize(
        profile=profile,
        text_plan=TextPlan(normalized_text="你好", segments=["你好"]),
        output_path=output,
    )
    assert output.exists()
    assert output.stat().st_size > 44
