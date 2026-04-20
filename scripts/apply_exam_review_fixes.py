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


def load_text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8").strip()


def part_for(module: str, question_no: int) -> str:
    if module == "listening":
        if question_no <= 10:
            return "Part 1"
        if question_no <= 20:
            return "Part 2"
        if question_no <= 30:
            return "Part 3"
        return "Part 4"
    if question_no <= 13:
        return "Passage 1"
    if question_no <= 26:
        return "Passage 2"
    return "Passage 3"


def update_question(session, ExamQuestion, key: tuple[int, int, str, int], **values) -> bool:
    book_no, test_no, module, question_no = key
    row = session.execute(
        select(ExamQuestion).where(
            ExamQuestion.book_no == book_no,
            ExamQuestion.test_no == test_no,
            ExamQuestion.module == module,
            ExamQuestion.question_no == question_no,
        )
    ).scalar_one_or_none()
    if row is None:
        return False
    for field, value in values.items():
        setattr(row, field, value)
    row.part_or_passage = part_for(module, question_no)
    row.has_answer = bool(row.answer)
    return True


def main() -> None:
    os.environ["DATABASE_URL"] = DATABASE_URL
    sys.path.insert(0, str(ROOT))

    from app.models.exam import ExamQuestion

    engine = create_engine(normalize_database_url(DATABASE_URL), connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    c20_t4_q21_24 = load_text(
        "app/data/exams/rebuilt_20_new/page_texts/cambridge20_C20T4_questions_page004_pypdf.txt"
    )
    c19_t1_q21_24 = load_text(
        "app/data/exams/rebuilt_12_19/page_texts/cambridge19_Cambridge_19_page014_ocr.txt"
    )
    c19_t4_q1_10 = load_text(
        "app/data/exams/rebuilt_12_19/page_texts/cambridge19_Cambridge_19_page079_ocr.txt"
    )
    c19_t4_q11_14 = load_text(
        "app/data/exams/rebuilt_12_19/page_texts/cambridge19_Cambridge_19_page080_ocr.txt"
    )
    c13_t3_l17_20 = load_text(
        "app/data/exams/rebuilt_12_19/page_texts/cambridge13_Cambridge_13_page055_pypdf.txt"
    )
    c13_t3_l21_24 = load_text(
        "app/data/exams/rebuilt_12_19/page_texts/cambridge13_Cambridge_13_page056_pypdf.txt"
    )
    c13_t3_l25_30 = load_text(
        "app/data/exams/rebuilt_12_19/page_texts/cambridge13_Cambridge_13_page057_pypdf.txt"
    )
    c13_t3_r32_36 = load_text(
        "app/data/exams/rebuilt_12_19/page_texts/cambridge13_Cambridge_13_page070_pypdf.txt"
    )

    fixes = []
    with SessionLocal() as session:
        # Clear low-confidence answers that were attached to placeholder rows.
        for row in session.execute(
            select(ExamQuestion).where(ExamQuestion.question_type == "needs_review")
        ).scalars():
            row.answer = None
            row.has_answer = False

        for q, answer in {21: "C", 22: "E", 23: "A", 24: "C"}.items():
            fixes.append(
                update_question(
                    session,
                    ExamQuestion,
                    (20, 4, "listening", q),
                    question_type="multiple_choice",
                    instruction="Questions 21 to 24. Choose TWO letters, A-E.",
                    question_text=c20_t4_q21_24,
                    answer=answer,
                    source_page=4,
                    source_file="20 listening/C20T4/C20T4 questions.pdf",
                )
            )

        for q, answer in {21: "IN EITHER ORDER B D", 22: "IN EITHER ORDER B D", 23: "IN EITHER ORDER A E", 24: "IN EITHER ORDER A E"}.items():
            fixes.append(
                update_question(
                    session,
                    ExamQuestion,
                    (19, 1, "listening", q),
                    question_type="multiple_choice",
                    instruction="Questions 21 and 22 / 23 and 24. Choose TWO letters, A-E.",
                    question_text=c19_t1_q21_24,
                    answer=answer,
                    source_page=14,
                    source_file="Cambridge 19.pdf",
                )
            )
        for q, answer in {29: "F", 30: "H"}.items():
            fixes.append(update_question(session, ExamQuestion, (19, 1, "listening", q), answer=answer))

        c19_t4_answers = {
            1: "Kaeden",
            2: "locker(s)",
            3: "passport",
            4: "uniform",
            5: "third / 3rd",
            6: "0412 665 903",
            7: "yellow",
            8: "plastic",
            9: "ice",
            10: "gloves",
        }
        for q, answer in c19_t4_answers.items():
            fixes.append(
                update_question(
                    session,
                    ExamQuestion,
                    (19, 4, "listening", q),
                    question_type="note_completion" if q <= 6 else "table_completion",
                    instruction="Questions 1-10. Complete the notes/table.",
                    question_text=c19_t4_q1_10,
                    answer=answer,
                    source_page=79,
                    source_file="Cambridge 19.pdf",
                )
            )
        for q, answer in {11: "IN EITHER ORDER C E", 12: "IN EITHER ORDER C E", 13: "IN EITHER ORDER A D", 14: "IN EITHER ORDER A D"}.items():
            fixes.append(
                update_question(
                    session,
                    ExamQuestion,
                    (19, 4, "listening", q),
                    question_type="multiple_choice",
                    instruction="Questions 11 and 12 / 13 and 14. Choose TWO letters, A-E.",
                    question_text=c19_t4_q11_14,
                    answer=answer,
                    source_page=80,
                    source_file="Cambridge 19.pdf",
                )
            )

        for q, answer in {17: "IN EITHER ORDER B C", 18: "IN EITHER ORDER B C", 19: "IN EITHER ORDER B D", 20: "IN EITHER ORDER B D"}.items():
            fixes.append(
                update_question(
                    session,
                    ExamQuestion,
                    (13, 3, "listening", q),
                    question_type="multiple_choice",
                    instruction="Questions 17 and 18 / 19 and 20. Choose TWO letters, A-E.",
                    question_text=c13_t3_l17_20,
                    answer=answer,
                    source_page=55,
                    source_file="Cambridge 13.pdf",
                )
            )

        for q in range(21, 25):
            fixes.append(
                update_question(
                    session,
                    ExamQuestion,
                    (13, 3, "listening", q),
                    question_type="multiple_choice",
                    instruction="Questions 21-24. Choose the correct letter, A, B or C.",
                    question_text=c13_t3_l21_24,
                    source_page=56,
                    source_file="Cambridge 13.pdf",
                )
            )
        for q in range(25, 31):
            fixes.append(
                update_question(
                    session,
                    ExamQuestion,
                    (13, 3, "listening", q),
                    question_type="matching",
                    instruction="Questions 25-30. Choose SIX answers from the box.",
                    question_text=c13_t3_l25_30,
                    source_page=57,
                    source_file="Cambridge 13.pdf",
                )
            )
        for q in range(32, 37):
            fixes.append(
                update_question(
                    session,
                    ExamQuestion,
                    (13, 3, "reading", q),
                    question_type="summary_completion",
                    instruction="Questions 32-36. Complete the summary below.",
                    question_text=c13_t3_r32_36,
                    answer=None,
                    source_page=70,
                    source_file="Cambridge 13.pdf",
                )
            )

        # Normalize listening part labels for all rows.
        for row in session.execute(select(ExamQuestion).where(ExamQuestion.module == "listening")).scalars():
            row.part_or_passage = part_for("listening", row.question_no)

        session.commit()

    print(json.dumps({"applied": sum(1 for item in fixes if item), "attempted": len(fixes)}, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
