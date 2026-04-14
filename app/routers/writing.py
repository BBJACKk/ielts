from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.test_record import TestRecord
from app.models.writing_record import WritingRecord
from app.schemas.writing import WritingSubmit
from app.services.writing_service import evaluate_writing
from app.services.mistake_extractor_service import save_writing_mistakes

router = APIRouter(prefix="/writing", tags=["Writing"])


@router.post("/submit")
def submit_writing(data: WritingSubmit, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    result = evaluate_writing(
        task_type=data.task_type,
        prompt=data.prompt,
        essay_text=data.essay_text,
        target_band=user.target_band
    )

    db_record = WritingRecord(
        user_id=data.user_id,
        task_type=data.task_type,
        prompt=data.prompt,
        essay_text=data.essay_text,
        task_response=result["task_response"],
        coherence_cohesion=result["coherence_cohesion"],
        lexical_resource=result["lexical_resource"],
        grammatical_range_accuracy=result["grammatical_range_accuracy"],
        overall_band=result["overall_band"],
        ai_feedback="\n".join(result.get("suggestions", [])),
        revised_essay=result.get("revised_essay", data.essay_text)
    )

    db.add(db_record)
    db.commit()
    db.refresh(db_record)

    test_record = TestRecord(
        user_id=data.user_id,
        module_type="writing",
        raw_score=None,
        band_score=float(result["overall_band"]),
        weaknesses=", ".join(result.get("weaknesses", [])),
        strengths=", ".join(result.get("strengths", [])),
        notes=result.get("notes", "")
    )
    db.add(test_record)
    db.commit()

    save_writing_mistakes(
        db=db,
        user_id=data.user_id,
        source_record_id=db_record.id,
        result=result
    )

    return {
        "message": "Writing submitted successfully.",
        "record_id": db_record.id,
        "result": result
    }