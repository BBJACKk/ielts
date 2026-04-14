from sqlalchemy import Column, Integer, String, ForeignKey, Text
from app.database import Base


class MistakeRecord(Base):
    __tablename__ = "mistake_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    module_type = Column(String, nullable=False)       # listening / reading / writing / speaking
    source_record_id = Column(Integer, nullable=True)  # 关联 test_record / speaking_record / writing_record
    mistake_type = Column(String, nullable=False)      # vocabulary / grammar / tfng / spelling ...
    content = Column(Text, nullable=True)
    correction = Column(Text, nullable=True)
    suggestion = Column(Text, nullable=True)