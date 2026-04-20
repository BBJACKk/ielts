import argparse
import csv
import json
import os
import sys
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE_URL = f"sqlite:///{(ROOT / 'ielts_ai_coach.db').as_posix()}"
DEFAULT_OUTPUT = ROOT / "app" / "data" / "exams" / "rebuilt_final"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Repair expected Cambridge question bank structure.")
    parser.add_argument("--database-url", default=DEFAULT_DATABASE_URL)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return database_url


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


def source_for(book_no: int) -> str:
    if book_no == 20:
        return str(Path.home() / "Desktop" / "IELTS" / "Cambridge 20" / "20.zip")
    return str(Path.home() / "Desktop" / "IELTS" / "Book" / f"Cambridge {book_no}.zip")


def row_to_dict(row) -> dict:
    return {
        "book_no": row.book_no,
        "test_no": row.test_no,
        "module": row.module,
        "part_or_passage": row.part_or_passage,
        "question_no": row.question_no,
        "question_type": row.question_type,
        "instruction": row.instruction,
        "question_text": row.question_text,
        "options": row.options,
        "answer": row.answer,
        "has_answer": bool(row.has_answer),
        "source_page": row.source_page,
        "source_file": row.source_file,
    }


def export_snapshot(session, output: Path, ExamQuestion) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    rows = session.execute(
        select(ExamQuestion).order_by(
            ExamQuestion.book_no,
            ExamQuestion.test_no,
            ExamQuestion.module,
            ExamQuestion.question_no,
            ExamQuestion.id,
        )
    ).scalars().all()
    payload = [row_to_dict(row) for row in rows]

    json_path = output / "cambridge12_20_questions.json"
    ndjson_path = output / "cambridge12_20_questions.ndjson"
    csv_path = output / "cambridge12_20_questions.csv"
    report_path = output / "cambridge12_20_report.json"

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    ndjson_path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in payload) + "\n",
        encoding="utf-8",
    )
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(payload[0].keys()) if payload else [])
        writer.writeheader()
        writer.writerows(payload)

    by_book: dict[str, int] = {}
    by_book_module: dict[str, int] = {}
    for item in payload:
        by_book[str(item["book_no"])] = by_book.get(str(item["book_no"]), 0) + 1
        key = f'{item["book_no"]}:{item["module"]}'
        by_book_module[key] = by_book_module.get(key, 0) + 1
    report = {
        "total_questions": len(payload),
        "by_book": by_book,
        "by_book_module": by_book_module,
        "snapshot": "database repaired export",
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main() -> None:
    args = parse_args()
    os.environ["DATABASE_URL"] = args.database_url
    sys.path.insert(0, str(ROOT))

    from app.database import Base
    from app.models.exam import ExamQuestion

    engine = create_engine(
        normalize_database_url(args.database_url),
        connect_args={"check_same_thread": False} if args.database_url.startswith("sqlite") else {},
    )
    Base.metadata.create_all(bind=engine, tables=[ExamQuestion.__table__])
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    stats = {"renumbered_book12": 0, "removed_book19_test7": 0, "inserted_placeholders": 0}
    with SessionLocal() as session:
        book12_rows = session.execute(select(ExamQuestion).where(ExamQuestion.book_no == 12)).scalars().all()
        for row in book12_rows:
            if 5 <= row.test_no <= 8:
                row.test_no -= 4
                stats["renumbered_book12"] += 1

        book19_test7_rows = session.execute(
            select(ExamQuestion).where(ExamQuestion.book_no == 19, ExamQuestion.test_no == 7)
        ).scalars().all()
        for row in book19_test7_rows:
            session.delete(row)
            stats["removed_book19_test7"] += 1
        session.flush()

        for row in session.execute(select(ExamQuestion).where(ExamQuestion.module == "reading")).scalars():
            row.part_or_passage = part_for("reading", row.question_no)

        for book_no in range(12, 21):
            for test_no in range(1, 5):
                for module in ("listening", "reading"):
                    for question_no in range(1, 41):
                        exists = session.execute(
                            select(ExamQuestion.id).where(
                                ExamQuestion.book_no == book_no,
                                ExamQuestion.test_no == test_no,
                                ExamQuestion.module == module,
                                ExamQuestion.question_no == question_no,
                            )
                        ).first()
                        if exists:
                            continue
                        session.add(
                            ExamQuestion(
                                book_no=book_no,
                                test_no=test_no,
                                module=module,
                                part_or_passage=part_for(module, question_no),
                                question_no=question_no,
                                question_type="needs_review",
                                instruction="Needs manual review",
                                question_text=(
                                    "Needs manual review: this question number was missing "
                                    "from the automatic PDF extraction."
                                ),
                                options=None,
                                answer=None,
                                has_answer=False,
                                source_page=None,
                                source_file=source_for(book_no),
                            )
                        )
                        stats["inserted_placeholders"] += 1
        session.commit()
        report = export_snapshot(session, args.output, ExamQuestion)

    print(json.dumps({"repair": stats, "report": report}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
