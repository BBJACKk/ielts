from pydantic import BaseModel, ConfigDict, EmailStr
from typing import Optional


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    target_band: Optional[str] = None
    weekly_study_hours: Optional[int] = None


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    target_band: Optional[str] = None
    weekly_study_hours: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)