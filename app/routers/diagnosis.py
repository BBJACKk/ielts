from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.test_record import TestRecord
from app.services.diagnosis_service import generate_initial_diagnosis

router = APIRouter(prefix="/diagnosis", tags=["Diagnosis"])


@router.get("/{user_id}")
def get_diagnosis(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    listening_record = (
        db.query(TestRecord)
        .filter(TestRecord.user_id == user_id, TestRecord.module_type == "listening")
        .order_by(TestRecord.id.desc())
        .first()
    )

    reading_record = (
        db.query(TestRecord)
        .filter(TestRecord.user_id == user_id, TestRecord.module_type == "reading")
        .order_by(TestRecord.id.desc())
        .first()
    )

    diagnosis = generate_initial_diagnosis(
        listening_band=listening_record.band_score if listening_record else None,
        reading_band=reading_record.band_score if reading_record else None
    )

    return diagnosis