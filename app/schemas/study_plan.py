from pydantic import BaseModel, ConfigDict
from typing import Optional


class StudyPlanCreate(BaseModel):
    user_id: int
    duration_weeks: int = 4
    target_band: Optional[str] = None


class StudyPlanResponse(BaseModel):
    id: int
    user_id: int
    duration_weeks: int
    target_band: Optional[str] = None
    summary: str
    weekly_plan: str

    model_config = ConfigDict(from_attributes=True)