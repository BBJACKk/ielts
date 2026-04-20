import json
import os
import sys
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
DATABASE_URL = f"sqlite:///{(ROOT / 'ielts_ai_coach.db').as_posix()}"
SOURCE_FILE = r"C:\Users\BBJACK\Desktop\IELTS-Cambridge-13.pdf"


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return database_url


C13_T3_SECTION1 = """SECTION 1 Questions 1-10
Complete the notes below.
Write ONE WORD AND/OR A NUMBER for each answer.

Moving to Banford City
Example
Linda recommends living in suburb of: Dalton

Accommodation
Average rent: GBP 1 ______ a month

Transport
Linda travels to work by 2 ______
Limited 3 ______ in city centre
Trains to London every 4 ______ minutes
Poor train service at 5 ______

Advantages of living in Banford
New 6 ______ opened recently
7 ______ has excellent reputation
Good 8 ______ on Bridge Street

Meet Linda
Meet Linda on 9 ______ after 5.30 pm
In the 10 ______ opposite the station"""


C13_T3_SECTION2_OPTIONS = """A not dependent on season
B enjoyable
C low risk of injury
D fitness level unimportant
E sociable
F fast results
G motivating"""


C13_T3_SECTION2 = f"""SECTION 2 Questions 11-20
Questions 11-16
What advantage does the speaker mention for each of the following physical activities?

Choose SIX answers from the box and write the correct letter, A-G, next to Questions 11-16.

Advantages
{C13_T3_SECTION2_OPTIONS}

Physical activities
11 using a gym
12 running
13 swimming
14 cycling
15 doing yoga
16 training with a personal trainer"""


def update_question(session, ExamQuestion, question_no: int, **values) -> bool:
    row = session.execute(
        select(ExamQuestion).where(
            ExamQuestion.book_no == 13,
            ExamQuestion.test_no == 3,
            ExamQuestion.module == "listening",
            ExamQuestion.question_no == question_no,
        )
    ).scalar_one_or_none()
    if row is None:
        return False

    for field, value in values.items():
        setattr(row, field, value)
    row.part_or_passage = "Part 1" if question_no <= 10 else "Part 2"
    row.has_answer = bool(row.answer)
    row.source_file = SOURCE_FILE
    return True


def main() -> None:
    os.environ["DATABASE_URL"] = DATABASE_URL
    sys.path.insert(0, str(ROOT))

    from app.models.exam import ExamQuestion

    engine = create_engine(
        normalize_database_url(DATABASE_URL),
        connect_args={"check_same_thread": False},
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    section1_answers = {
        1: "850",
        2: "bike / bicycle",
        3: "parking",
        4: "30 / thirty",
        5: "weekend(s)",
        6: "cinema",
        7: "hospital",
        8: "dentist",
        9: "Thursday",
        10: "cafe",
    }
    section2_answers = {
        11: "F",
        12: "D",
        13: "A",
        14: "B",
        15: "C",
        16: "G",
    }

    applied = []
    with SessionLocal() as session:
        for question_no, answer in section1_answers.items():
            applied.append(
                update_question(
                    session,
                    ExamQuestion,
                    question_no,
                    question_type="note_completion",
                    instruction=(
                        "Questions 1-10. Complete the notes below. "
                        "Write ONE WORD AND/OR A NUMBER for each answer."
                    ),
                    question_text=C13_T3_SECTION1,
                    options=None,
                    answer=answer,
                    source_page=53,
                )
            )

        for question_no, answer in section2_answers.items():
            applied.append(
                update_question(
                    session,
                    ExamQuestion,
                    question_no,
                    question_type="matching",
                    instruction=(
                        "Questions 11-16. Choose SIX answers from the box and "
                        "write the correct letter, A-G."
                    ),
                    question_text=C13_T3_SECTION2,
                    options=C13_T3_SECTION2_OPTIONS,
                    answer=answer,
                    source_page=54,
                )
            )

        session.commit()

    print(
        json.dumps(
            {
                "applied": sum(1 for item in applied if item),
                "attempted": len(applied),
                "source_file": SOURCE_FILE,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
