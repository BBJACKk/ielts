from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.mistake_record import MistakeRecord

router = APIRouter(prefix="/mistakes", tags=["Mistakes"])


@router.get("/{user_id}")
def get_mistakes(user_id: int, db: Session = Depends(get_db)):
    records = (
        db.query(MistakeRecord)
        .filter(MistakeRecord.user_id == user_id)
        .order_by(MistakeRecord.id.desc())
        .all()
    )

    return {
        "user_id": user_id,
        "mistakes": [
            {
                "id": r.id,
                "module_type": r.module_type,
                "mistake_type": r.mistake_type,
                "content": r.content,
                "correction": r.correction,
                "suggestion": r.suggestion
            }
            for r in records
        ]
    }