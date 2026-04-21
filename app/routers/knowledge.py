from fastapi import APIRouter, Query, Depends
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import ENABLE_KNOWLEDGE_PROFILE_CONTEXT
from app.database import get_db
from app.models.user import User
from app.models.mistake_record import MistakeRecord
from app.services.rag_service import answer_knowledge_query, list_knowledge_sources

router = APIRouter(prefix="/knowledge", tags=["Knowledge"])


@router.get("/sources")
def get_knowledge_sources():
    return {"sources": list_knowledge_sources()}


@router.get("/ask")
def ask_knowledge(
    query: str = Query(...),
    user_id: int | None = Query(None),
    module: str | None = Query(None),
    db: Session = Depends(get_db)
):
    user_context = {}

    if user_id is not None and ENABLE_KNOWLEDGE_PROFILE_CONTEXT:
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                user_context["target_band"] = user.target_band
                user_context["weekly_study_hours"] = user.weekly_study_hours

            mistakes = (
                db.query(MistakeRecord)
                .filter(MistakeRecord.user_id == user_id)
                .order_by(MistakeRecord.id.desc())
                .limit(5)
                .all()
            )

            if mistakes:
                user_context["recent_mistakes"] = [
                    {
                        "module_type": m.module_type,
                        "mistake_type": m.mistake_type,
                        "content": m.content
                    }
                    for m in mistakes
                ]
        except SQLAlchemyError:
            user_context["profile_status"] = "unavailable"

    if module:
        user_context["requested_module"] = module

    result = answer_knowledge_query(
        query=query,
        user_context=user_context
    )

    return result
