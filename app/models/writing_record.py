from sqlalchemy import Column, Integer, String, ForeignKey, Text
from app.database import Base


class WritingRecord(Base):
    __tablename__ = "writing_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    task_type = Column(String, nullable=False)
    prompt = Column(Text, nullable=False)
    essay_text = Column(Text, nullable=False)

    task_response = Column(String, nullable=True)
    coherence_cohesion = Column(String, nullable=True)
    lexical_resource = Column(String, nullable=True)
    grammatical_range_accuracy = Column(String, nullable=True)
    overall_band = Column(String, nullable=True)

    ai_feedback = Column(Text, nullable=True)
    revised_essay = Column(Text, nullable=True)