from pathlib import Path

from voice_ai.models import TextPlan, VoiceProfile, VoiceSample
from voice_ai.storage import JsonStore


def test_voice_profile_roundtrip(tmp_path: Path):
    store = JsonStore(tmp_path)
    profile = VoiceProfile(
        speaker_id="me",
        consent=True,
        engine="cosyvoice3",
        created_at="now",
        samples=[
            VoiceSample(
                original_path="/in.wav",
                prepared_path="/prepared.wav",
                sha256="abc",
                duration_seconds=3.2,
                prompt_text="你好",
            )
        ],
    )
    store.save_voice(profile)
    loaded = store.get_voice("me")
    assert loaded.speaker_id == "me"
    assert loaded.samples[0].prompt_text == "你好"


def test_create_run(tmp_path: Path):
    store = JsonStore(tmp_path)
    path = store.create_run(
        speaker_id="me",
        engine="mock",
        input_text="hello",
        text_plan=TextPlan(normalized_text="hello", segments=["hello"]),
        output_path=tmp_path / "out.wav",
    )
    assert path.exists()
    loaded = store.load_run(path.stem)
    assert loaded["speaker_id"] == "me"
