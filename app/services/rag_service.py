import json
import os
from app.config import KNOWLEDGE_DIR
from app.ai.knowledge_agent import answer_with_knowledge_ai, answer_general_ai


def format_json_knowledge(filename: str, content: str) -> str:
    data = json.loads(content)
    if not isinstance(data, dict):
        return content

    lines = [
        f"File: {filename}",
        f"Collection: {data.get('collection', filename)}",
        f"Source title: {data.get('source_title', '')}",
        f"Language: {data.get('language', '')}",
    ]

    items = data.get("items")
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue

            title = item.get("title") or item.get("topic") or item.get("id")
            module = item.get("module") or item.get("category")
            level = item.get("level")
            tags = item.get("tags") or []
            tag_text = ", ".join(str(tag) for tag in tags)
            lines.append(
                f"- {title}; module={module}; level={level}; tags={tag_text}"
            )
            item_text = item.get("text") or item.get("content")
            if item_text:
                lines.append(str(item_text)[:1800])

    return "\n".join(line for line in lines if line)


def list_knowledge_sources() -> list[dict]:
    manifest_path = os.path.join(KNOWLEDGE_DIR, "technique_sources.json")
    if not os.path.exists(manifest_path):
        return []

    with open(manifest_path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    sources = payload.get("sources", [])
    return sources if isinstance(sources, list) else []


def load_knowledge_documents() -> list[dict]:
    docs = []

    if not os.path.exists(KNOWLEDGE_DIR):
        return docs

    for filename in os.listdir(KNOWLEDGE_DIR):
        path = os.path.join(KNOWLEDGE_DIR, filename)

        if not os.path.isfile(path):
            continue

        if not filename.lower().endswith((".txt", ".md", ".json")):
            continue

        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        if filename.lower().endswith(".json"):
            try:
                content = format_json_knowledge(filename, content)
            except json.JSONDecodeError:
                continue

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


def build_local_fallback_answer(query: str, retrieved_docs: list[dict]) -> str:
    normalized = query.lower()
    if "现在进行时" in query and "过去进行时" in query:
        return (
            "现在进行时和过去进行时的核心区别是时间点不同。\n\n"
            "1. 现在进行时：am/is/are + doing\n"
            "表示现在正在发生的动作，或最近一段时间正在进行的状态。\n"
            "Example: I am studying IELTS now. 我现在正在学雅思。\n\n"
            "2. 过去进行时：was/were + doing\n"
            "表示过去某个具体时间正在发生的动作，常和 when/while 连用。\n"
            "Example: I was studying IELTS at 8 p.m. yesterday. 昨晚八点我正在学雅思。\n\n"
            "简单判断：如果是 now/right now/these days，用现在进行时；"
            "如果是 at that time/yesterday at 8/when something happened，用过去进行时。"
        )

    if "present continuous" in normalized and "past continuous" in normalized:
        return (
            "Present continuous uses am/is/are + doing for an action happening now "
            "or around now. Past continuous uses was/were + doing for an action "
            "that was in progress at a specific time in the past.\n\n"
            "Example: I am reading now. / I was reading when you called."
        )

    source_text = ""
    if retrieved_docs:
        source_text = retrieved_docs[0]["content"][:700]

    return (
        "AI is taking too long right now, so here is a local knowledge-base fallback.\n\n"
        f"Your question: {query}\n\n"
        f"{source_text or 'I could not find a close local note for this question yet.'}"
    )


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
            return {
                "query": query,
                "answer": build_local_fallback_answer(query, retrieved_docs),
                "sources": [doc["filename"] for doc in retrieved_docs],
                "mode": "local_fallback"
            }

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
            "answer": build_local_fallback_answer(query, retrieved_docs),
            "sources": [],
            "mode": "local_fallback"
        }
