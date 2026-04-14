from sqlalchemy import Column, Integer, String, ForeignKey, Text
from app.database import Base


class SpeakingRecord(Base):
    __tablename__ = "speaking_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    prompt = Column(Text, nullable=True)
    audio_path = Column(String, nullable=False)

    transcript = Column(Text, nullable=True)
    estimated_band = Column(String, nullable=True)
    ai_feedback = Column(Text, nullable=True)

    status = Column(String, default="uploaded")