from fastapi import APIRouter, Query
from app.ai.llm_gateway import generate_with_local_llm

router = APIRouter(prefix="/llm-test", tags=["LLM Test"])


@router.get("/")
def llm_test(prompt: str = Query(...)):
    result = generate_with_local_llm(prompt, enable_thinking=True)
    return {
        "prompt": prompt,
        "result": result
    }