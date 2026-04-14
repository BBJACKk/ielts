from app.ai.llm_gateway import generate_with_local_llm


def answer_with_knowledge_ai(
    query: str,
    retrieved_context: str,
    user_context: str | None = None
) -> str:
    prompt = f"""
You are an IELTS tutor and English learning coach.

Answer the user's question using the knowledge context below.
If the context is insufficient, still give a helpful IELTS-related answer.

User Question:
{query}

User Context:
{user_context or "No extra user context."}

Knowledge Context:
{retrieved_context}

Requirements:
1. Explain clearly in teaching language.
2. If relevant, connect to IELTS.
3. If relevant, give examples.
4. If relevant, give 2-3 practical suggestions.
"""
    return generate_with_local_llm(prompt, enable_thinking=True)


def answer_general_ai(
    query: str,
    user_context: str | None = None
) -> str:
    prompt = f"""
You are an IELTS tutor and English learning coach.

Answer the user's question helpfully and clearly.
If it relates to IELTS or English learning, answer like a professional teacher.

User Question:
{query}

User Context:
{user_context or "No extra user context."}

Requirements:
1. Be clear and practical.
2. If relevant, connect to IELTS learning.
3. If relevant, give examples.
4. If relevant, give study suggestions.
"""
    return generate_with_local_llm(prompt, enable_thinking=True)