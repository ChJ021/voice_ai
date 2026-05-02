from pathlib import Path

from voice_ai.config import Settings
from voice_ai.models import VoiceProfile, VoiceSample
from voice_ai.service import VoiceAIService
from voice_ai.storage import utc_now


def test_manual_generation_options_without_deepseek(tmp_path: Path):
    settings = Settings(
        config_source="test",
        data_dir=tmp_path / "data",
        output_dir=tmp_path / "outputs",
        temp_dir=tmp_path / "tmp",
        model_dir=tmp_path / "models",
        deepseek_api_key=None,
        deepseek_enabled=False,
        deepseek_base_url="https://api.deepseek.com",
        deepseek_model="deepseek-v4-flash",
        cosyvoice_repo=None,
        default_engine="mock",
        default_emotion="自然",
        default_pace="正常",
        default_style_hint="自然",
        max_segment_chars=12,
    )
    service = VoiceAIService(settings)
    service.store.save_voice(
        VoiceProfile(
            speaker_id="me",
            consent=True,
            engine="mock",
            samples=[
                VoiceSample(
                    original_path="sample.wav",
                    prepared_path="sample.wav",
                    sha256="abc",
                    duration_seconds=5.0,
                    prompt_text="你好",
                )
            ],
            created_at=utc_now(),
        )
    )

    result = service.synthesize(
        speaker_id="me",
        text="你好，今天测试一下手动设置。",
        output_path=tmp_path / "outputs" / "manual.wav",
        engine="mock",
        emotion="开心",
        pace="稍快",
        style_hint="口语",
        use_deepseek=False,
    )

    assert result.output_path.exists()
    assert result.text_plan.source == "fallback"
    assert result.text_plan.emotion == "开心"
    assert result.text_plan.pace == "稍快"
    assert result.text_plan.style_hint == "口语"
    assert all(len(item) <= 12 for item in result.text_plan.segments)
