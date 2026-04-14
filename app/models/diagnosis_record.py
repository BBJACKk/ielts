from sqlalchemy import Column, Integer, String, ForeignKey, Text
from app.database import Base


class DiagnosisRecord(Base):
    __tablename__ = "diagnosis_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    listening_band = Column(String, nullable=True)
    reading_band = Column(String, nullable=True)
    writing_band = Column(String, nullable=True)
    speaking_band = Column(String, nullable=True)

    current_level_summary = Column(Text, nullable=True)
    key_weaknesses = Column(Text, nullable=True)
    recommended_focus = Column(Text, nullable=True)