from app.models.mistake_record import MistakeRecord


def save_writing_mistakes(db, user_id: int, source_record_id: int, result: dict):
    weaknesses = result.get("weaknesses", [])
    suggestions = result.get("suggestions", [])

    created_records = []

    def add_mistake(mistake_type: str, content: str, suggestion: str):
        record = MistakeRecord(
            user_id=user_id,
            module_type="writing",
            source_record_id=source_record_id,
            mistake_type=mistake_type,
            content=content,
            correction=None,
            suggestion=suggestion
        )
        db.add(record)
        created_records.append(record)

    for weakness in weaknesses:
        weakness_lower = weakness.lower()

        if "word count" in weakness_lower:
            add_mistake(
                "word_count",
                weakness,
                "Increase essay length to meet IELTS task requirements."
            )
        elif "paragraph" in weakness_lower:
            add_mistake(
                "paragraph_structure",
                weakness,
                "Use clearer paragraphing with a stronger essay structure."
            )
        elif "cohesive" in weakness_lower or "linking" in weakness_lower:
            add_mistake(
                "cohesion",
                weakness,
                "Use linking devices more naturally and avoid mechanical transitions."
            )
        elif "vocabulary" in weakness_lower or "lexical" in weakness_lower:
            add_mistake(
                "vocabulary",
                weakness,
                "Use a wider range of topic-specific vocabulary and reduce repetition."
            )
        elif "grammar" in weakness_lower:
            add_mistake(
                "grammar",
                weakness,
                "Improve sentence accuracy and vary sentence structures."
            )
        else:
            add_mistake(
                "general_writing_issue",
                weakness,
                suggestions[0] if suggestions else "Review this weakness in your next writing practice."
            )

    db.commit()
    return created_records


def save_speaking_mistakes(db, user_id: int, source_record_id: int, speaking_result: dict):
    feature_result = speaking_result.get("feature_result", {})
    created_records = []

    def add_mistake(mistake_type: str, content: str, suggestion: str):
        record = MistakeRecord(
            user_id=user_id,
            module_type="speaking",
            source_record_id=source_record_id,
            mistake_type=mistake_type,
            content=content,
            correction=None,
            suggestion=suggestion
        )
        db.add(record)
        created_records.append(record)

    word_count = feature_result.get("word_count", 0)
    filler_count = feature_result.get("filler_count", 0)
    lexical_diversity = feature_result.get("lexical_diversity", 0)

    if word_count < 50:
        add_mistake(
            "short_response",
            f"Response length is too short. Current word count: {word_count}.",
            "Extend your answer with reasons, examples, and explanations."
        )

    if filler_count > 3:
        add_mistake(
            "filler_words",
            f"Too many filler words detected. Count: {filler_count}.",
            "Reduce 'um', 'uh', 'like' and practice smoother delivery."
        )

    if lexical_diversity < 0.45:
        add_mistake(
            "vocabulary_repetition",
            f"Lexical diversity is low: {lexical_diversity}.",
            "Use more varied vocabulary and avoid repeating simple expressions."
        )

    db.commit()
    return created_records