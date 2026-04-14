from app.ai.llm_gateway import generate_with_local_llm


def generate_ai_daily_plan(
    target_band: str | None,
    diagnosis_summary: str,
    weaknesses: list[str],
    recent_mistakes: list[dict],
    recent_history: list[dict],
    weekly_hours: int | None = None
) -> str:
    prompt = f"""
You are an IELTS daily study coach.

Create ONE realistic daily study plan for the student.

Student Info:
- Target band: {target_band or "not specified"}
- Weekly study hours: {weekly_hours or 10}

Diagnosis Summary:
{diagnosis_summary}

Weaknesses:
{weaknesses}

Recent Mistakes:
{recent_mistakes}

Recent History:
{recent_history}

Requirements:
1. Make a practical one-day study plan.
2. Focus on the weakest and most urgent areas.
3. Include 3 to 5 tasks only.
4. Each task should be concrete and trainable.
5. Include estimated time for each task.
6. Include a short end-of-day review tip.

Return in this exact JSON structure:
{{
  "focus_module": "...",
  "summary": "...",
  "tasks": [
    "...",
    "...",
    "..."
  ],
  "review_tip": "..."
}}

Do not include markdown fences.
"""
    return generate_with_local_llm(prompt, enable_thinking=True)