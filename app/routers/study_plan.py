from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.test_record import TestRecord
from app.models.study_plan import StudyPlan
from app.schemas.study_plan import StudyPlanCreate
from app.services.study_plan_service import generate_study_plan

router = APIRouter(prefix="/study-plan", tags=["Study Plan"])


@router.post("/generate")
def create_study_plan(data: StudyPlanCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    listening_record = (
        db.query(TestRecord)
        .filter(TestRecord.user_id == data.user_id, TestRecord.module_type == "listening")
        .order_by(TestRecord.id.desc())
        .first()
    )

    reading_record = (
        db.query(TestRecord)
        .filter(TestRecord.user_id == data.user_id, TestRecord.module_type == "reading")
        .order_by(TestRecord.id.desc())
        .first()
    )

    writing_record = (
        db.query(TestRecord)
        .filter(TestRecord.user_id == data.user_id, TestRecord.module_type == "writing")
        .order_by(TestRecord.id.desc())
        .first()
    )

    result = generate_study_plan(
        target_band=data.target_band or user.target_band,
        duration_weeks=data.duration_weeks,
        listening_band=listening_record.band_score if listening_record else None,
        reading_band=reading_record.band_score if reading_record else None,
        writing_band=writing_record.band_score if writing_record else None
    )

    plan = StudyPlan(
        user_id=data.user_id,
        duration_weeks=data.duration_weeks,
        target_band=data.target_band or user.target_band,
        summary=result["summary"],
        weekly_plan=result["weekly_plan"]
    )

    db.add(plan)
    db.commit()
    db.refresh(plan)

    return {
        "message": "Study plan generated successfully.",
        "plan": {
            "id": plan.id,
            "user_id": plan.user_id,
            "duration_weeks": plan.duration_weeks,
            "target_band": plan.target_band,
            "summary": plan.summary,
            "weekly_plan": plan.weekly_plan
        }
    }


@router.get("/{user_id}")
def get_latest_study_plan(user_id: int, db: Session = Depends(get_db)):
    plan = (
        db.query(StudyPlan)
        .filter(StudyPlan.user_id == user_id)
        .order_by(StudyPlan.id.desc())
        .first()
    )

    if not plan:
        return None

    return {
        "id": plan.id,
        "user_id": plan.user_id,
        "duration_weeks": plan.duration_weeks,
        "target_band": plan.target_band,
        "summary": plan.summary,
        "weekly_plan": plan.weekly_plan
    }
