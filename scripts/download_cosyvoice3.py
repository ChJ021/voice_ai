from __future__ import annotations

import os
from pathlib import Path

from huggingface_hub import snapshot_download


def main() -> None:
    target = Path(os.getenv("VOICE_AI_MODEL_DIR", "models/Fun-CosyVoice3-0.5B"))
    target.parent.mkdir(parents=True, exist_ok=True)
    snapshot_download("FunAudioLLM/Fun-CosyVoice3-0.5B-2512", local_dir=str(target))
    snapshot_download("FunAudioLLM/CosyVoice-ttsfrd", local_dir=str(target.parent / "CosyVoice-ttsfrd"))
    print(f"Downloaded CosyVoice3 assets to {target}")


if __name__ == "__main__":
    main()
