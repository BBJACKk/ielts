from sqlalchemy import Column, Integer, String, Float, ForeignKey, Text
from app.database import Base


class TestRecord(Base):
    __tablename__ = "test_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    module_type = Column(String, nullable=False)  # listening / reading / writing / speaking
    raw_score = Column(Float, nullable=True)
    band_score = Column(Float, nullable=True)

    weaknesses = Column(Text, nullable=True)
    strengths = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)