def normalize_answer(answer: str) -> str:
    return answer.strip().lower()


def calculate_raw_score(user_answers: list[str], answer_key: list[str]) -> int:
    score = 0
    for user_ans, correct_ans in zip(user_answers, answer_key):
        if normalize_answer(user_ans) == normalize_answer(correct_ans):
            score += 1
    return score


def listening_raw_to_band(raw_score: int) -> float:
    if raw_score >= 39:
        return 9.0
    elif raw_score >= 37:
        return 8.5
    elif raw_score >= 35:
        return 8.0
    elif raw_score >= 32:
        return 7.5
    elif raw_score >= 30:
        return 7.0
    elif raw_score >= 26:
        return 6.5
    elif raw_score >= 23:
        return 6.0
    elif raw_score >= 18:
        return 5.5
    elif raw_score >= 16:
        return 5.0
    else:
        return 4.5


def reading_raw_to_band(raw_score: int) -> float:
    if raw_score >= 39:
        return 9.0
    elif raw_score >= 37:
        return 8.5
    elif raw_score >= 35:
        return 8.0
    elif raw_score >= 33:
        return 7.5
    elif raw_score >= 30:
        return 7.0
    elif raw_score >= 27:
        return 6.5
    elif raw_score >= 23:
        return 6.0
    elif raw_score >= 19:
        return 5.5
    elif raw_score >= 15:
        return 5.0
    else:
        return 4.5