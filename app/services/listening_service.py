from app.utils.scoring import calculate_raw_score, listening_raw_to_band


def evaluate_listening(user_answers: list[str], answer_key: list[str]) -> dict:
    raw_score = calculate_raw_score(user_answers, answer_key)
    band_score = listening_raw_to_band(raw_score)

    weaknesses = []
    strengths = []

    if raw_score < 23:
        weaknesses.append("Listening foundation is weak; basic information capture needs improvement.")
    if raw_score < 30:
        weaknesses.append("More practice is needed on accuracy, spelling, and detail listening.")
    if raw_score >= 30:
        strengths.append("You have a solid listening foundation.")
    if raw_score >= 35:
        strengths.append("Your listening accuracy is strong and approaching a high band level.")

    return {
        "raw_score": raw_score,
        "band_score": band_score,
        "weaknesses": weaknesses,
        "strengths": strengths,
        "notes": "This is a preliminary listening diagnosis based on answer matching."
    }