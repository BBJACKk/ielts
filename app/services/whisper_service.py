from faster_whisper import WhisperModel

# 先用 CPU 跑，最稳
# 可选模型：tiny / base / small / medium
# 建议先用 base，速度和效果比较平衡
model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)


def transcribe_audio(audio_path: str) -> dict:
    """
    返回：
    {
        "text": "...",
        "language": "en",
        "language_probability": 0.99
    }
    """
    segments, info = model.transcribe(
        audio_path,
        beam_size=5
    )

    # 官方文档说明 segments 是 generator，需要迭代后才真正开始转写
    segment_list = list(segments)

    full_text = " ".join(segment.text.strip() for segment in segment_list).strip()

    return {
        "text": full_text,
        "language": info.language,
        "language_probability": info.language_probability
    }