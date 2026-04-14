import re
from app.ai.writing_agent import score_writing_with_ai


COMMON_LINKERS = {
    "however", "therefore", "moreover", "furthermore", "in addition",
    "for example", "for instance", "on the other hand", "in conclusion",
    "firstly", "secondly", "finally", "because", "although", "while"
}


def split_sentences(text: str) -> list[str]:
    sentences = re.split(r"[.!?]+", text)
    return [s.strip() for s in sentences if s.strip()]


def split_words(text: str) -> list[str]:
    return re.findall(r"\b[a-zA-Z']+\b", text.lower())


def count_paragraphs(text: str) -> int:
    return len([p.strip() for p in text.split("\n") if p.strip()])


def lexical_diversity(words: list[str]) -> float:
    if not words:
        return 0
    return len(set(words)) / len(words)


def count_linkers(text: str) -> int:
    text_lower = text.lower()
    return sum(1 for linker in COMMON_LINKERS if linker in text_lower)


def evaluate_writing_rule_based(task_type: str, essay_text: str) -> dict:
    words = split_words(essay_text)
    sentences = split_sentences(essay_text)

    word_count = len(words)
    sentence_count = len(sentences)
    paragraph_count = count_paragraphs(essay_text)
    diversity = lexical_diversity(words)
    linker_count = count_linkers(essay_text)

    weaknesses = []
    strengths = []
    suggestions = []

    if task_type == "task2" and word_count < 250:
        weaknesses.append("Task 2 word count is below requirement.")
        suggestions.append("Write at least 260 words for Task 2.")
    if task_type == "task1" and word_count < 150:
        weaknesses.append("Task 1 word count is below requirement.")
        suggestions.append("Write at least 170 words for Task 1.")

    if paragraph_count >= 4:
        strengths.append("Paragraph structure is acceptable.")
    else:
        weaknesses.append("Paragraph structure is weak.")
        suggestions.append("Use clearer paragraphing.")

    if linker_count >= 3:
        strengths.append("Some cohesive devices are used.")
    else:
        weaknesses.append("Limited use of cohesive devices.")
        suggestions.append("Use linking devices naturally.")

    if diversity >= 0.45:
        strengths.append("Basic lexical variety is acceptable.")
    else:
        weaknesses.append("Vocabulary repetition is noticeable.")
        suggestions.append("Use more varied vocabulary.")

    base_band = 6.0
    if word_count < 150:
        base_band = 5.0
    elif word_count < 220:
        base_band = 5.5

    return {
        "task_response": str(base_band),
        "coherence_cohesion": str(base_band),
        "lexical_resource": str(base_band),
        "grammatical_range_accuracy": str(base_band),
        "overall_band": str(base_band),
        "strengths": strengths,
        "weaknesses": weaknesses,
        "suggestions": suggestions,
        "revised_essay": essay_text,
        "word_count": word_count,
        "sentence_count": sentence_count,
        "paragraph_count": paragraph_count
    }


def evaluate_writing(task_type: str, prompt: str, essay_text: str, target_band: str | None = None) -> dict:
    rule_result = evaluate_writing_rule_based(task_type, essay_text)

    try:
        ai_result = score_writing_with_ai(prompt_text=prompt, essay_text=essay_text, target_band=target_band)
        result = {
            **rule_result,
            **ai_result,
            "notes": "Hybrid writing evaluation completed."
        }
        return result
    except Exception:
        rule_result["notes"] = "AI evaluation unavailable. Rule-based fallback used."
        return rule_result