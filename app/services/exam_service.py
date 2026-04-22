import hashlib
import json
import os
import threading
from functools import lru_cache
from pathlib import Path

from sqlalchemy import case, func, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import DATA_DIR
from app.database import Base
from app.models.exam import ExamQuestion

EXAM_QUESTIONS_SOURCE = DATA_DIR / "exams" / "rebuilt_final" / "cambridge12_20_questions.json"
EXAM_SEED_METADATA_KEY = "exam_questions_seed_sha256"
AUTO_REFRESH_EXAM_SEED = os.getenv("AUTO_REFRESH_EXAM_SEED", "true").lower() == "true"
_seed_lock = threading.Lock()


def _as_text(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def _load_seed_rows(source: Path = EXAM_QUESTIONS_SOURCE) -> list[dict]:
    with source.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, list):
        raise ValueError(f"Exam seed file must contain a JSON array: {source}")
    return payload


def _seed_source_hash(source: Path = EXAM_QUESTIONS_SOURCE) -> str:
    return hashlib.sha256(source.read_bytes()).hexdigest()


def _row_to_question(row: dict) -> ExamQuestion:
    answer = _as_text(row.get("answer"))
    return ExamQuestion(
        book_no=int(row["book_no"]),
        test_no=int(row["test_no"]),
        module=str(row["module"]),
        part_or_passage=_as_text(row.get("part_or_passage")),
        question_no=int(row["question_no"]),
        question_type=_as_text(row.get("question_type")),
        instruction=_as_text(row.get("instruction")),
        question_text=_as_text(row.get("question_text")) or "",
        options=_as_text(row.get("options")),
        answer=answer,
        has_answer=bool(answer),
        source_page=row.get("source_page"),
        source_file=_as_text(row.get("source_file")),
    )


def _ensure_metadata_table(db: Session) -> None:
    db.execute(
        text(
            "CREATE TABLE IF NOT EXISTS app_metadata ("
            "key VARCHAR(120) PRIMARY KEY, "
            "value TEXT NOT NULL"
            ")"
        )
    )


def _metadata_value(db: Session, key: str) -> str | None:
    return db.execute(
        text("SELECT value FROM app_metadata WHERE key = :key"),
        {"key": key},
    ).scalar_one_or_none()


def _set_metadata_value(db: Session, key: str, value: str) -> None:
    db.execute(
        text(
            "INSERT INTO app_metadata (key, value) VALUES (:key, :value) "
            "ON CONFLICT (key) DO UPDATE SET value = excluded.value"
        ),
        {"key": key, "value": value},
    )


def _row_to_output(row: dict, index: int) -> dict:
    answer = _as_text(row.get("answer"))
    return {
        "id": index + 1,
        "book_no": int(row["book_no"]),
        "test_no": int(row["test_no"]),
        "module": str(row["module"]),
        "part_or_passage": _as_text(row.get("part_or_passage")),
        "question_no": int(row["question_no"]),
        "question_type": _as_text(row.get("question_type")),
        "instruction": _as_text(row.get("instruction")),
        "question_text": _as_text(row.get("question_text")) or "",
        "options": _as_text(row.get("options")),
        "answer": answer,
        "has_answer": bool(answer),
        "source_page": row.get("source_page"),
        "source_file": _as_text(row.get("source_file")),
    }


def ensure_exam_questions_seeded(db: Session) -> None:
    with _seed_lock:
        Base.metadata.create_all(bind=db.get_bind(), tables=[ExamQuestion.__table__])
        _ensure_metadata_table(db)

        source_hash = _seed_source_hash()
        current_hash = _metadata_value(db, EXAM_SEED_METADATA_KEY)
        has_rows = db.query(ExamQuestion.id).first() is not None
        if has_rows and current_hash == source_hash:
            return
        if has_rows and current_hash is not None and not AUTO_REFRESH_EXAM_SEED:
            return

        if has_rows:
            db.query(ExamQuestion).delete()
            db.flush()

        rows = _load_seed_rows()
        db.add_all(_row_to_question(row) for row in rows)
        _set_metadata_value(db, EXAM_SEED_METADATA_KEY, source_hash)
        db.commit()


@lru_cache(maxsize=1)
def _source_questions() -> list[dict]:
    return [_row_to_output(row, index) for index, row in enumerate(_load_seed_rows())]


def _filter_source_questions(
    *,
    module: str | None = None,
    book_no: int | None = None,
    test_no: int | None = None,
    question_type: str | None = None,
    has_answer: bool | None = None,
) -> list[dict]:
    rows = _source_questions()
    if module:
        rows = [row for row in rows if row["module"] == module]
    if book_no is not None:
        rows = [row for row in rows if row["book_no"] == book_no]
    if test_no is not None:
        rows = [row for row in rows if row["test_no"] == test_no]
    if question_type:
        rows = [row for row in rows if row["question_type"] == question_type]
    if has_answer is not None:
        rows = [row for row in rows if row["has_answer"] is has_answer]
    return sorted(
        rows,
        key=lambda row: (
            row["book_no"],
            row["test_no"],
            row["module"],
            row["part_or_passage"] or "",
            row["question_no"],
        ),
    )


def query_exam_questions(
    db: Session,
    *,
    module: str | None = None,
    book_no: int | None = None,
    test_no: int | None = None,
    question_type: str | None = None,
    has_answer: bool | None = None,
    skip: int = 0,
    limit: int = 50,
) -> tuple[int, list[ExamQuestion]]:
    try:
        ensure_exam_questions_seeded(db)
        query = db.query(ExamQuestion)

        if module:
            query = query.filter(ExamQuestion.module == module)
        if book_no is not None:
            query = query.filter(ExamQuestion.book_no == book_no)
        if test_no is not None:
            query = query.filter(ExamQuestion.test_no == test_no)
        if question_type:
            query = query.filter(ExamQuestion.question_type == question_type)
        if has_answer is not None:
            query = query.filter(ExamQuestion.has_answer == has_answer)

        total = query.count()
        items = (
            query.order_by(
                ExamQuestion.book_no,
                ExamQuestion.test_no,
                ExamQuestion.module,
                ExamQuestion.part_or_passage,
                ExamQuestion.question_no,
            )
            .offset(skip)
            .limit(limit)
            .all()
        )
        return total, items
    except SQLAlchemyError:
        rows = _filter_source_questions(
            module=module,
            book_no=book_no,
            test_no=test_no,
            question_type=question_type,
            has_answer=has_answer,
        )
        return len(rows), rows[skip : skip + limit]


def get_exam_question(db: Session, question_id: int) -> ExamQuestion | None:
    try:
        ensure_exam_questions_seeded(db)
        return db.query(ExamQuestion).filter(ExamQuestion.id == question_id).first()
    except SQLAlchemyError:
        return next(
            (row for row in _source_questions() if row["id"] == question_id),
            None,
        )


def get_exam_sets(db: Session) -> list[dict]:
    try:
        ensure_exam_questions_seeded(db)
        rows = (
            db.query(
                ExamQuestion.book_no,
                ExamQuestion.test_no,
                ExamQuestion.module,
                func.count(ExamQuestion.id).label("question_count"),
                func.sum(case((ExamQuestion.has_answer.is_(True), 1), else_=0)).label(
                    "answered_count"
                ),
            )
            .group_by(ExamQuestion.book_no, ExamQuestion.test_no, ExamQuestion.module)
            .order_by(ExamQuestion.book_no, ExamQuestion.test_no, ExamQuestion.module)
            .all()
        )

        return [
            {
                "book_no": row.book_no,
                "test_no": row.test_no,
                "module": row.module,
                "question_count": row.question_count,
                "answered_count": int(row.answered_count or 0),
            }
            for row in rows
        ]
    except SQLAlchemyError:
        grouped: dict[tuple[int, int, str], dict] = {}
        for row in _source_questions():
            key = (row["book_no"], row["test_no"], row["module"])
            item = grouped.setdefault(
                key,
                {
                    "book_no": row["book_no"],
                    "test_no": row["test_no"],
                    "module": row["module"],
                    "question_count": 0,
                    "answered_count": 0,
                },
            )
            item["question_count"] += 1
            item["answered_count"] += int(row["has_answer"])
        return [grouped[key] for key in sorted(grouped)]


def get_question_type_summary(db: Session) -> list[dict]:
    try:
        ensure_exam_questions_seeded(db)
        rows = (
            db.query(
                ExamQuestion.module,
                ExamQuestion.question_type,
                func.count(ExamQuestion.id).label("question_count"),
            )
            .group_by(ExamQuestion.module, ExamQuestion.question_type)
            .order_by(ExamQuestion.module, ExamQuestion.question_type)
            .all()
        )

        return [
            {
                "module": row.module,
                "question_type": row.question_type,
                "question_count": row.question_count,
            }
            for row in rows
        ]
    except SQLAlchemyError:
        grouped: dict[tuple[str, str | None], dict] = {}
        for row in _source_questions():
            key = (row["module"], row["question_type"])
            item = grouped.setdefault(
                key,
                {
                    "module": row["module"],
                    "question_type": row["question_type"],
                    "question_count": 0,
                },
            )
            item["question_count"] += 1
        return [grouped[key] for key in sorted(grouped, key=lambda item: (item[0], item[1] or ""))]


def get_quality_summary(db: Session) -> list[dict]:
    try:
        ensure_exam_questions_seeded(db)
        rows = (
            db.query(
                ExamQuestion.book_no,
                func.count(ExamQuestion.id).label("total_count"),
                func.sum(case((ExamQuestion.has_answer.is_(True), 1), else_=0)).label(
                    "answered_count"
                ),
                func.sum(case((ExamQuestion.has_answer.is_(False), 1), else_=0)).label(
                    "missing_answer_count"
                ),
                func.sum(
                    case((ExamQuestion.question_type == "needs_review", 1), else_=0)
                ).label("needs_review_count"),
            )
            .group_by(ExamQuestion.book_no)
            .order_by(ExamQuestion.book_no)
            .all()
        )

        return [
            {
                "book_no": row.book_no,
                "total_count": row.total_count,
                "answered_count": int(row.answered_count or 0),
                "missing_answer_count": int(row.missing_answer_count or 0),
                "needs_review_count": int(row.needs_review_count or 0),
            }
            for row in rows
        ]
    except SQLAlchemyError:
        grouped: dict[int, dict] = {}
        for row in _source_questions():
            item = grouped.setdefault(
                row["book_no"],
                {
                    "book_no": row["book_no"],
                    "total_count": 0,
                    "answered_count": 0,
                    "missing_answer_count": 0,
                    "needs_review_count": 0,
                },
            )
            item["total_count"] += 1
            item["answered_count"] += int(row["has_answer"])
            item["missing_answer_count"] += int(not row["has_answer"])
            item["needs_review_count"] += int(row["question_type"] == "needs_review")
        return [grouped[key] for key in sorted(grouped)]
