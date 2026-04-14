from sqlalchemy import Column, Integer, String, ForeignKey, Text
from app.database import Base


class DailyPlan(Base):
    __tablename__ = "daily_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    plan_date = Column(String, nullable=False)   # YYYY-MM-DD
    focus_module = Column(String, nullable=True)

    summary = Column(Text, nullable=True)
    tasks = Column(Text, nullable=True)
    review_tip = Column(Text, nullable=True)