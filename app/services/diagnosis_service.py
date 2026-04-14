from app.ai.diagnosis_agent import generate_ai_diagnosis


def generate_initial_diagnosis(
    listening_band: float | None,
    reading_band: float | None,
    writing_band: float | None = None,
    speaking_band: float | None = None
) -> dict:
    key_weaknesses = []
    recommended_focus = []

    score_map = {
        "Listening": listening_band,
        "Reading": reading_band,
        "Writing": writing_band,
        "Speaking": speaking_band
    }

    valid_scores = [s for s in score_map.values() if s is not None]
    avg_band = sum(valid_scores) / len(valid_scores) if valid_scores else 0

    for module, score in score_map.items():
        if score is not None and score < 6.0:
            key_weaknesses.append(f"{module} is below Band 6.0.")
            recommended_focus.append(f"Spend extra time improving {module.lower()}.")

    if avg_band >= 6.5:
        summary = "You are currently at an upper-intermediate IELTS level."
    elif avg_band >= 5.5:
        summary = "You are currently at a developing intermediate IELTS level."
    else:
        summary = "Your current IELTS foundation still needs strengthening."

    return {
        "current_level_summary": summary,
        "key_weaknesses": key_weaknesses,
        "recommended_focus": recommended_focus
    }


def generate_final_diagnosis(snapshot: dict) -> dict:
    try:
        ai_text = generate_ai_diagnosis(snapshot)
        return {
            "current_level_summary": ai_text,
            "key_weaknesses": [],
            "recommended_focus": []
        }
    except Exception:
        return generate_initial_diagnosis(
            listening_band=snapshot.get("listening_band"),
            reading_band=snapshot.get("reading_band"),
            writing_band=snapshot.get("writing_band"),
            speaking_band=snapshot.get("speaking_band")
        )