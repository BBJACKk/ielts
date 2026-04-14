from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.speaking_record import SpeakingRecord
from app.models.test_record import TestRecord
from app.services.upload_service import save_uploaded_audio
from app.services.speaking_service import evaluate_speaking
from app.services.mistake_extractor_service import save_speaking_mistakes

router = APIRouter(prefix="/speaking", tags=["Speaking"])


@router.post("/upload")
def upload_speaking_audio(
    user_id: int = Form(...),
    prompt: str = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    audio_path = save_uploaded_audio(file)
    result = evaluate_speaking(
        audio_path=audio_path,
        prompt=prompt,
        target_band=user.target_band
    )

    record = SpeakingRecord(
        user_id=user_id,
        prompt=prompt,
        audio_path=audio_path,
        transcript=result["transcript"],
        estimated_band=result["estimated_band"],
        ai_feedback=result["ai_feedback"],
        status=result["status"]
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    test_record = TestRecord(
        user_id=user_id,
        module_type="speaking",
        raw_score=None,
        band_score=float(result["estimated_band"]),
        weaknesses=result["feature_result"]["fluency_notes"],
        strengths="Speaking response processed successfully.",
        notes="Speaking evaluation completed."
    )
    db.add(test_record)
    db.commit()

    save_speaking_mistakes(
        db=db,
        user_id=user_id,
        source_record_id=record.id,
        speaking_result=result
    )

    return {
        "message": "Speaking audio uploaded and evaluated successfully.",
        "record_id": record.id,
        "result": {
            "transcript": record.transcript,
            "estimated_band": record.estimated_band,
            "ai_feedback": record.ai_feedback,
            "status": record.status,
            "feature_result": result["feature_result"],
            "language": result["language"],
            "language_probability": result["language_probability"]
        }
    }


@router.get("/history/{user_id}")
def get_speaking_history(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    records = (
        db.query(SpeakingRecord)
        .filter(SpeakingRecord.user_id == user_id)
        .order_by(SpeakingRecord.id.desc())
        .all()
    )

    return {
        "user_id": user_id,
        "records": [
            {
                "id": r.id,
                "prompt": r.prompt,
                "audio_path": r.audio_path,
                "transcript": r.transcript,
                "estimated_band": r.estimated_band,
                "ai_feedback": r.ai_feedback,
                "status": r.status
            }
            for r in records
        ]
    }