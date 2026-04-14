from app.ai.llm_gateway import generate_with_local_llm


def score_speaking_with_ai(
    transcript: str,
    target_band: str | None = None,
    fluency_notes: str | None = None
) -> str:
    prompt = f"""
You are an IELTS speaking examiner and coach.

Evaluate the following speaking response.

Target band: {target_band or "not specified"}
Fluency notes: {fluency_notes or "none"}

Transcript:
{transcript}

Assess:
- Fluency and Coherence
- Lexical Resource
- Grammatical Range and Accuracy
- Pronunciation (approximate, based only on transcript notes)

Return:
- estimated overall band
- sub-scores
- weaknesses
- improvement suggestions
- a stronger sample answer
"""
    return generate_with_local_llm(prompt, enable_thinking=True)