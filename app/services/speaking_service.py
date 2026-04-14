import re
from app.services.whisper_service import transcribe_audio
from app.ai.speaking_agent import score_speaking_with_ai


FILLER_WORDS = {"um", "uh", "you know", "like", "actually", "basically"}


def split_words(text: str) -> list[str]:
    return re.findall(r"\b[a-zA-Z']+\b", text.lower())


def count_fillers(text: str) -> int:
    text_lower = text.lower()
    count = 0
    for filler in FILLER_WORDS:
        count += text_lower.count(filler)
    return count


def analyze_fluency_features(transcript: str) -> dict:
    words = split_words(transcript)
    word_count = len(words)
    unique_count = len(set(words))
    lexical_diversity = unique_count / word_count if word_count > 0 else 0
    filler_count = count_fillers(transcript)

    fluency_notes = []
    if word_count < 50:
        fluency_notes.append("Response length is short.")
    if filler_count > 3:
        fluency_notes.append("Too many filler words detected.")
    if lexical_diversity < 0.45:
        fluency_notes.append("Vocabulary repetition is noticeable.")

    return {
        "word_count": word_count,
        "lexical_diversity": round(lexical_diversity, 3),
        "filler_count": filler_count,
        "fluency_notes": "; ".join(fluency_notes) if fluency_notes else "Basic fluency looks acceptable."
    }


def evaluate_speaking(audio_path: str, prompt: str | None = None, target_band: str | None = None) -> dict:
    transcription = transcribe_audio(audio_path)
    transcript = transcription["text"]

    feature_result = analyze_fluency_features(transcript)

    try:
        ai_feedback = score_speaking_with_ai(
            transcript=transcript,
            target_band=target_band,
            fluency_notes=feature_result["fluency_notes"]
        )
    except Exception:
        ai_feedback = "AI speaking evaluation unavailable. Fallback analysis only."

    if feature_result["word_count"] >= 70 and feature_result["lexical_diversity"] >= 0.45:
        estimated_band = "6.0"
    elif feature_result["word_count"] >= 45:
        estimated_band = "5.5"
    else:
        estimated_band = "5.0"

    return {
        "transcript": transcript,
        "language": transcription["language"],
        "language_probability": transcription["language_probability"],
        "estimated_band": estimated_band,
        "ai_feedback": ai_feedback,
        "feature_result": feature_result,
        "status": "evaluated"
    }