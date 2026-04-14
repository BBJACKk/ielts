from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.test_record import TestRecord
from app.models.mistake_record import MistakeRecord
from app.models.diagnosis_record import DiagnosisRecord
from app.models.daily_plan import DailyPlan
from app.schemas.daily_plan import DailyPlanCreate
from app.services.daily_plan_service import generate_daily_plan_result, get_today_str

router = APIRouter(prefix="/daily-plan", tags=["Daily Plan"])


@router.post("/generate")
def generate_daily_plan(data: DailyPlanCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    plan_date = data.plan_date or get_today_str()

    latest_diag = (
        db.query(DiagnosisRecord)
        .filter(DiagnosisRecord.user_id == data.user_id)
        .order_by(DiagnosisRecord.id.desc())
        .first()
    )

    recent_mistakes = (
        db.query(MistakeRecord)
        .filter(MistakeRecord.user_id == data.user_id)
        .order_by(MistakeRecord.id.desc())
        .limit(5)
        .all()
    )

    recent_history = (
        db.query(TestRecord)
        .filter(TestRecord.user_id == data.user_id)
        .order_by(TestRecord.id.desc())
        .limit(8)
        .all()
    )

    def latest_band(module_type: str):
        record = (
            db.query(TestRecord)
            .filter(TestRecord.user_id == data.user_id, TestRecord.module_type == module_type)
            .order_by(TestRecord.id.desc())
            .first()
        )
        return record.band_score if record else None

    recent_bands = {
        "listening": latest_band("listening"),
        "reading": latest_band("reading"),
        "writing": latest_band("writing"),
        "speaking": latest_band("speaking"),
    }

    diagnosis_summary = (
        latest_diag.current_level_summary
        if latest_diag and latest_diag.current_level_summary
        else "No detailed diagnosis yet."
    )

    weaknesses = []
    if latest_diag and latest_diag.key_weaknesses:
        weaknesses = [w.strip() for w in latest_diag.key_weaknesses.split(",") if w.strip()]

    result = generate_daily_plan_result(
        target_band=user.target_band,
        diagnosis_summary=diagnosis_summary,
        weaknesses=weaknesses,
        recent_mistakes=[
            {
                "module_type": m.module_type,
                "mistake_type": m.mistake_type,
                "content": m.content,
            }
            for m in recent_mistakes
        ],
        recent_history=[
            {
                "module_type": h.module_type,
                "band_score": h.band_score,
                "weaknesses": h.weaknesses,
            }
            for h in recent_history
        ],
        recent_bands=recent_bands,
        weekly_hours=user.weekly_study_hours
    )

    existing_plan = (
        db.query(DailyPlan)
        .filter(DailyPlan.user_id == data.user_id, DailyPlan.plan_date == plan_date)
        .first()
    )

    if existing_plan:
        existing_plan.focus_module = result["focus_module"]
        existing_plan.summary = result["summary"]
        existing_plan.tasks = "\n".join(result["tasks"])
        existing_plan.review_tip = result["review_tip"]
        db.commit()
        db.refresh(existing_plan)
        saved_plan = existing_plan
    else:
        saved_plan = DailyPlan(
            user_id=data.user_id,
            plan_date=plan_date,
            focus_module=result["focus_module"],
            summary=result["summary"],
            tasks="\n".join(result["tasks"]),
            review_tip=result["review_tip"]
        )
        db.add(saved_plan)
        db.commit()
        db.refresh(saved_plan)

    return {
        "message": "Daily plan generated successfully.",
        "plan": {
            "id": saved_plan.id,
            "user_id": saved_plan.user_id,
            "plan_date": saved_plan.plan_date,
            "focus_module": saved_plan.focus_module,
            "summary": saved_plan.summary,
            "tasks": saved_plan.tasks,
            "review_tip": saved_plan.review_tip
        }
    }


@router.get("/{user_id}")
def get_latest_daily_plan(user_id: int, db: Session = Depends(get_db)):
    plan = (
        db.query(DailyPlan)
        .filter(DailyPlan.user_id == user_id)
        .order_by(DailyPlan.id.desc())
        .first()
    )

    if not plan:
        raise HTTPException(status_code=404, detail="Daily plan not found.")

    return {
        "id": plan.id,
        "user_id": plan.user_id,
        "plan_date": plan.plan_date,
        "focus_module": plan.focus_module,
        "summary": plan.summary,
        "tasks": plan.tasks,
        "review_tip": plan.review_tip
    }