import os
from app.config import KNOWLEDGE_DIR
from app.ai.knowledge_agent import answer_with_knowledge_ai, answer_general_ai


def load_knowledge_documents() -> list[dict]:
    docs = []

    if not os.path.exists(KNOWLEDGE_DIR):
        return docs

    for filename in os.listdir(KNOWLEDGE_DIR):
        path = os.path.join(KNOWLEDGE_DIR, filename)

        if not os.path.isfile(path):
            continue

        if not filename.lower().endswith((".txt", ".md")):
            continue

        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        docs.append({
            "filename": filename,
            "content": content
        })

    return docs


def score_document(query: str, content: str) -> int:
    query_terms = [term.strip().lower() for term in query.split() if term.strip()]
    content_lower = content.lower()
    return sum(content_lower.count(term) for term in query_terms)


def retrieve_relevant_knowledge(query: str, top_k: int = 3) -> list[dict]:
    docs = load_knowledge_documents()

    scored_docs = []
    for doc in docs:
        score = score_document(query, doc["content"])
        if score > 0:
            scored_docs.append({
                "filename": doc["filename"],
                "content": doc["content"],
                "score": score
            })

    scored_docs.sort(key=lambda x: x["score"], reverse=True)
    return scored_docs[:top_k]


def build_context_text(retrieved_docs: list[dict]) -> str:
    if not retrieved_docs:
        return "No relevant local knowledge found."

    blocks = []
    for doc in retrieved_docs:
        blocks.append(f"[Source: {doc['filename']}]\n{doc['content'][:2000]}")
    return "\n\n".join(blocks)


def format_user_context(user_context: dict | None) -> str:
    if not user_context:
        return "No user context."

    return "\n".join(f"{k}: {v}" for k, v in user_context.items())


def answer_knowledge_query(query: str, user_context: dict | None = None) -> dict:
    retrieved_docs = retrieve_relevant_knowledge(query=query, top_k=3)
    context_text = build_context_text(retrieved_docs)
    user_context_text = format_user_context(user_context)

    if retrieved_docs:
        try:
            answer = answer_with_knowledge_ai(
                query=query,
                retrieved_context=context_text,
                user_context=user_context_text
            )
            return {
                "query": query,
                "answer": answer,
                "sources": [doc["filename"] for doc in retrieved_docs],
                "mode": "ai_rag"
            }
        except Exception:
            pass

    try:
        answer = answer_general_ai(
            query=query,
            user_context=user_context_text
        )
        return {
            "query": query,
            "answer": answer,
            "sources": [],
            "mode": "ai_general"
        }
    except Exception:
        return {
            "query": query,
            "answer": "AI is currently unavailable.",
            "sources": [],
            "mode": "fallback_error"
        }