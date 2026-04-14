from pydantic import BaseModel, ConfigDict
from typing import Optional


class DailyPlanCreate(BaseModel):
    user_id: int
    plan_date: Optional[str] = None   # 不传就默认今天


class DailyPlanResponse(BaseModel):
    id: int
    user_id: int
    plan_date: str
    focus_module: Optional[str] = None
    summary: str
    tasks: str
    review_tip: str

    model_config = ConfigDict(from_attributes=True)