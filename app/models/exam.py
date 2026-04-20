from sqlalchemy import Boolean, Column, Index, Integer, String, Text, UniqueConstraint

from app.database import Base


class ExamQuestion(Base):
    __tablename__ = "exam_questions"

    id = Column(Integer, primary_key=True, index=True)

    book_no = Column(Integer, nullable=False, index=True)
    test_no = Column(Integer, nullable=False, index=True)
    module = Column(String, nullable=False, index=True)  # listening / reading
    part_or_passage = Column(String, nullable=True, index=True)
    question_no = Column(Integer, nullable=False, index=True)
    question_type = Column(String, nullable=True, index=True)

    instruction = Column(Text, nullable=True)
    question_text = Column(Text, nullable=False)
    options = Column(Text, nullable=True)
    answer = Column(Text, nullable=True)
    has_answer = Column(Boolean, nullable=False, default=False, index=True)

    source_page = Column(Integer, nullable=True)
    source_file = Column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "book_no",
            "test_no",
            "module",
            "part_or_passage",
            "question_no",
            "question_type",
            name="uq_exam_question_source_position",
        ),
        Index("ix_exam_questions_lookup", "module", "book_no", "test_no"),
    )
