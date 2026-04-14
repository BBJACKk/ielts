from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.test_record import TestRecord
from app.schemas.listening import ListeningSubmit
from app.services.listening_service import evaluate_listening

router = APIRouter(prefix="/listening", tags=["Listening"])


@router.post("/submit")
def submit_listening(data: ListeningSubmit, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    result = evaluate_listening(data.user_answers, data.answer_key)

    record = TestRecord(
        user_id=data.user_id,
        module_type="listening",
        raw_score=result["raw_score"],
        band_score=result["band_score"],
        weaknesses=", ".join(result["weaknesses"]),
        strengths=", ".join(result["strengths"]),
        notes=result["notes"]
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "message": "Listening test submitted successfully.",
        "result": result
    }