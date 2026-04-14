from app.ai.llm_gateway import generate_with_local_llm


def generate_ai_diagnosis(score_snapshot: dict) -> str:
    prompt = f"""
You are an IELTS learning coach.

Based on the following score snapshot, generate a concise diagnosis report.

Score Snapshot:
{score_snapshot}

Please include:
- current level summary
- weakest modules
- most urgent priorities
- what the student should focus on in the next 2 weeks
"""
    return generate_with_local_llm(prompt, enable_thinking=True)