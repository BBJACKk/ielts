import json
import os
import sys
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
DATABASE_URL = f"sqlite:///{(ROOT / 'ielts_ai_coach.db').as_posix()}"


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return database_url


REMAINING_FIXES = {
    (12, 2, "listening", 21): "C",
    (12, 3, "listening", 1): "travel / travelling",
    (12, 3, "listening", 2): "history",
    (12, 3, "listening", 21): "C",
    (12, 3, "reading", 31): "food",
    (12, 4, "listening", 1): "temporary",
    (12, 4, "listening", 2): "doctor",
    (12, 4, "listening", 21): "classification",
    (12, 4, "listening", 22): "worst",
    (12, 4, "reading", 31): "vii",
    (12, 4, "reading", 32): "i",
    (13, 2, "listening", 21): "B",
    (13, 2, "listening", 22): "A",
    (13, 3, "listening", 21): "C",
    (13, 3, "listening", 22): "A",
    (13, 4, "listening", 1): "Finance",
    (13, 4, "listening", 2): "Maths / Math / Mathematics",
    (13, 4, "listening", 21): "A",
    (13, 4, "listening", 22): "A",
    (15, 1, "reading", 21): "ownership",
    (15, 3, "listening", 31): "mud",
    (16, 1, "listening", 11): "C",
    (16, 1, "reading", 21): "city",
    (16, 1, "reading", 29): "C",
    (16, 2, "reading", 31): "D",
    (16, 3, "reading", 21): "reindeer",
    (16, 4, "listening", 11): "C",
    (19, 1, "reading", 21): "IN EITHER ORDER B D",
    (19, 2, "reading", 21): "excitement",
    (19, 2, "reading", 32): "I",
    (19, 3, "reading", 21): "ditches",
}


def main() -> None:
    os.environ["DATABASE_URL"] = DATABASE_URL
    sys.path.insert(0, str(ROOT))

    from app.models.exam import ExamQuestion

    engine = create_engine(
        normalize_database_url(DATABASE_URL),
        connect_args={"check_same_thread": False},
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    stats = {"applied": 0, "already_had_answer": 0, "missing_row": 0}
    with SessionLocal() as session:
        for (book_no, test_no, module, question_no), answer in REMAINING_FIXES.items():
            row = session.execute(
                select(ExamQuestion).where(
                    ExamQuestion.book_no == book_no,
                    ExamQuestion.test_no == test_no,
                    ExamQuestion.module == module,
                    ExamQuestion.question_no == question_no,
                )
            ).scalar_one_or_none()
            if row is None:
                stats["missing_row"] += 1
                continue
            if row.answer:
                stats["already_had_answer"] += 1
                continue
            row.answer = answer
            row.has_answer = True
            stats["applied"] += 1
        session.commit()

    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
