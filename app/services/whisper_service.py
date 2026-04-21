import os
from typing import Any


_model: Any | None = None


def get_model() -> Any:
    global _model
    if _model is None:
        from faster_whisper import WhisperModel

        _model = WhisperModel(
            os.getenv("WHISPER_MODEL", "base"),
            device=os.getenv("WHISPER_DEVICE", "cpu"),
            compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "int8"),
        )
    return _model


def transcribe_audio(audio_path: str) -> dict:
    segments, info = get_model().transcribe(
        audio_path,
        beam_size=5,
    )

    segment_list = list(segments)
    full_text = " ".join(segment.text.strip() for segment in segment_list).strip()

    return {
        "text": full_text,
        "language": info.language,
        "language_probability": info.language_probability,
    }
