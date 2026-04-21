from zai import ZhipuAiClient
from app.config import (
    LLM_MAX_RETRIES,
    LLM_PROVIDER,
    LLM_TIMEOUT_SECONDS,
    ZHIPU_API_KEY,
    ZHIPU_MODEL,
)


def generate_with_local_llm(prompt: str, enable_thinking: bool = False) -> str:
    if LLM_PROVIDER != "zhipu":
        raise ValueError("Only zhipu provider is enabled in this version.")

    if not ZHIPU_API_KEY:
        raise ValueError("ZHIPU_API_KEY is not set.")

    client = ZhipuAiClient(
        api_key=ZHIPU_API_KEY,
        timeout=LLM_TIMEOUT_SECONDS,
        max_retries=LLM_MAX_RETRIES,
    )

    kwargs = {
        "model": ZHIPU_MODEL,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.2,
        "timeout": LLM_TIMEOUT_SECONDS,
    }

    if enable_thinking:
        kwargs["thinking"] = {"type": "enabled"}

    response = client.chat.completions.create(**kwargs)
    content = response.choices[0].message.content or ""

    return content
