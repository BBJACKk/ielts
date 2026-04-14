from app.ai.llm_gateway import generate_with_local_llm


def generate_ai_study_plan(diagnosis_text: str, target_band: str, weeks: int, weekly_hours: int) -> str:
    prompt = f"""
You are an IELTS study planner.

Create a {weeks}-week IELTS study plan.

Target Band: {target_band}
Weekly Study Hours: {weekly_hours}
Diagnosis:
{diagnosis_text}

Requirements:
- weekly focus
- daily task suggestions
- module priorities
- review sessions
- realistic workload
"""
    return generate_with_local_llm(prompt)