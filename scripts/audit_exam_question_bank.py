import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "ielts_ai_coach.db"
OUT_DIR = ROOT / "app" / "data" / "exams" / "review"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    quality = [
        dict(row)
        for row in conn.execute(
            """
            select
              book_no,
              count(*) as total_count,
              sum(case when has_answer then 1 else 0 end) as answered_count,
              sum(case when not has_answer then 1 else 0 end) as missing_answer_count,
              sum(case when question_type = 'needs_review' then 1 else 0 end) as needs_review_count
            from exam_questions
            group by book_no
            order by book_no
            """
        )
    ]

    remaining_review = [
        dict(row)
        for row in conn.execute(
            """
            select
              id, book_no, test_no, module, part_or_passage, question_no,
              question_type, instruction, question_text, answer, source_page, source_file
            from exam_questions
            where question_type = 'needs_review'
            order by book_no, test_no, module, question_no
            """
        )
    ]

    missing_answers = [
        dict(row)
        for row in conn.execute(
            """
            select book_no, test_no, module, count(*) as missing_count
            from exam_questions
            where not has_answer
            group by book_no, test_no, module
            order by book_no, test_no, module
            """
        )
    ]

    suspicious_answers = []
    bad_markers = ("皞", "怱", "SOONM", "Qorx")
    for row in conn.execute(
        """
        select id, book_no, test_no, module, question_no, answer
        from exam_questions
        where has_answer
        order by book_no, test_no, module, question_no
        """
    ):
        answer = row["answer"] or ""
        if len(answer) > 90 or any(marker in answer for marker in bad_markers):
            suspicious_answers.append(dict(row))

    report = {
        "summary": {
            "total_questions": sum(item["total_count"] for item in quality),
            "answered_count": sum(item["answered_count"] for item in quality),
            "missing_answer_count": sum(item["missing_answer_count"] for item in quality),
            "needs_review_count": sum(item["needs_review_count"] for item in quality),
            "suspicious_answer_count": len(suspicious_answers),
        },
        "quality_by_book": quality,
        "remaining_review": remaining_review,
        "missing_answers_by_set": missing_answers,
        "suspicious_answers": suspicious_answers,
    }

    (OUT_DIR / "exam_review_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    with (OUT_DIR / "remaining_review.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "id",
                "book_no",
                "test_no",
                "module",
                "part_or_passage",
                "question_no",
                "question_type",
                "instruction",
                "question_text",
                "answer",
                "source_page",
                "source_file",
            ],
        )
        writer.writeheader()
        writer.writerows(remaining_review)

    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
