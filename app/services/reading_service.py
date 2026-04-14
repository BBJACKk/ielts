from app.utils.scoring import calculate_raw_score, reading_raw_to_band


def evaluate_reading(user_answers: list[str], answer_key: list[str]) -> dict:
    raw_score = calculate_raw_score(user_answers, answer_key)
    band_score = reading_raw_to_band(raw_score)

    weaknesses = []
    strengths = []

    if raw_score < 23:
        weaknesses.append("Reading foundation is weak; question type strategies need improvement.")
    if raw_score < 30:
        weaknesses.append("You need more work on locating information and handling paraphrasing.")
    if raw_score >= 30:
        strengths.append("You have a relatively stable reading ability.")
    if raw_score >= 35:
        strengths.append("Your reading performance is strong and close to advanced level.")

    return {
        "raw_score": raw_score,
        "band_score": band_score,
        "weaknesses": weaknesses,
        "strengths": strengths,
        "notes": "This is a preliminary reading diagnosis based on answer matching."
    }