import json
from app.ai.llm_gateway import generate_with_local_llm
from app.ai.prompt_templates import WRITING_SCORING_PROMPT


def extract_json_block(text: str) -> dict | None:
    text = text.strip()
    text = text.replace("```json", "").replace("```", "").strip()

    try:
        return json.loads(text)
    except Exception:
        pass

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except Exception:
            return None

    return None


def score_writing_with_ai(prompt_text: str, essay_text: str, target_band: str | None = None) -> dict:
    full_prompt = f"""
{WRITING_SCORING_PROMPT}

Target band: {target_band or "not specified"}

Essay Prompt:
{prompt_text}

Essay:
{essay_text}
"""

    raw_output = generate_with_local_llm(full_prompt, enable_thinking=False)
    parsed = extract_json_block(raw_output)

    if parsed:
        return parsed

    return {
        "task_response": "6.0",
        "coherence_cohesion": "6.0",
        "lexical_resource": "6.0",
        "grammatical_range_accuracy": "6.0",
        "overall_band": "6.0",
        "strengths": ["Fallback mode used."],
        "weaknesses": ["AI output could not be parsed as JSON."],
        "suggestions": ["Check model output formatting."],
        "revised_essay": essay_text
    }