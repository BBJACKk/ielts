import json
from datetime import date

from app.ai.daily_plan_agent import generate_ai_daily_plan


def choose_focus_module(recent_bands: dict) -> str:
    valid_items = [(k, v) for k, v in recent_bands.items() if v is not None]
    if not valid_items:
        return "writing"

    valid_items.sort(key=lambda x: x[1])
    return valid_items[0][0]


def fallback_daily_plan(
    target_band: str | None,
    weaknesses: list[str],
    focus_module: str
) -> dict:
    tasks = []

    if focus_module == "reading":
        tasks = [
            "Reading (30 min): complete one T/F/NG practice set.",
            "Reading (20 min): review paraphrase pairs from wrong answers.",
            "Reading (20 min): redo 5 mistakes and explain why each answer is correct.",
            "Vocabulary (15 min): record 10 useful paraphrases from the passage."
        ]
    elif focus_module == "listening":
        tasks = [
            "Listening (25 min): do one Section 3 or 4 practice.",
            "Listening (20 min): check all wrong answers and identify why you missed them.",
            "Listening (15 min): dictation or spelling review for weak items.",
            "Review (15 min): write down 5 recurring listening mistakes."
        ]
    elif focus_module == "speaking":
        tasks = [
            "Speaking (20 min): answer 3 Part 1 questions with longer responses.",
            "Speaking (20 min): record 1 Part 2 response and replay it.",
            "Speaking (20 min): rewrite 5 repeated expressions into better alternatives.",
            "Review (10 min): note filler words and places where ideas stopped too early."
        ]
    else:
        tasks = [
            "Writing (20 min): rewrite one weak paragraph from a previous essay.",
            "Writing (25 min): practice one Task 2 introduction + one body paragraph.",
            "Writing (20 min): replace repeated basic vocabulary with better alternatives.",
            "Review (15 min): correct grammar mistakes from your recent essay."
        ]

    summary = (
        f"Today's plan focuses on {focus_module}, which appears to be your most urgent weak area. "
        f"Target band: {target_band or 'not specified'}."
    )

    review_tip = (
        "At the end of the day, write down 3 mistakes you repeated and 2 things you improved."
    )

    return {
        "focus_module": focus_module,
        "summary": summary,
        "tasks": tasks,
        "review_tip": review_tip
    }


def generate_daily_plan_result(
    target_band: str | None,
    diagnosis_summary: str,
    weaknesses: list[str],
    recent_mistakes: list[dict],
    recent_history: list[dict],
    recent_bands: dict,
    weekly_hours: int | None = None
) -> dict:
    focus_module = choose_focus_module(recent_bands)

    try:
        raw_output = generate_ai_daily_plan(
            target_band=target_band,
            diagnosis_summary=diagnosis_summary,
            weaknesses=weaknesses,
            recent_mistakes=recent_mistakes,
            recent_history=recent_history,
            weekly_hours=weekly_hours
        )
        data = json.loads(raw_output)
        return {
            "focus_module": data.get("focus_module", focus_module),
            "summary": data.get("summary", ""),
            "tasks": data.get("tasks", []),
            "review_tip": data.get("review_tip", "Review your mistakes briefly at the end of the day.")
        }
    except Exception:
        return fallback_daily_plan(
            target_band=target_band,
            weaknesses=weaknesses,
            focus_module=focus_module
        )


def get_today_str() -> str:
    return date.today().isoformat()