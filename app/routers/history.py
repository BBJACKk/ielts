from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.test_record import TestRecord

router = APIRouter(prefix="/history", tags=["History"])


@router.get("/{user_id}")
def get_user_history(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    records = (
        db.query(TestRecord)
        .filter(TestRecord.user_id == user_id)
        .order_by(TestRecord.id.desc())
        .all()
    )

    return {
        "user_id": user_id,
        "records": [
            {
                "id": record.id,
                "module_type": record.module_type,
                "raw_score": record.raw_score,
                "band_score": record.band_score,
                "weaknesses": record.weaknesses,
                "strengths": record.strengths,
                "notes": record.notes,
            }
            for record in records
        ],
    }