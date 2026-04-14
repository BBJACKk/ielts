from sqlalchemy import Column, Integer, String, ForeignKey, Text
from app.database import Base


class StudyPlan(Base):
    __tablename__ = "study_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    duration_weeks = Column(Integer, nullable=False)
    target_band = Column(String, nullable=True)

    summary = Column(Text, nullable=True)
    weekly_plan = Column(Text, nullable=True)