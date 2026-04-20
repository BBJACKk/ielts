from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.models.exam import ExamQuestion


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


def get_exam_question(db: Session, question_id: int) -> ExamQuestion | None:
    return db.query(ExamQuestion).filter(ExamQuestion.id == question_id).first()


def get_exam_sets(db: Session) -> list[dict]:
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


def get_question_type_summary(db: Session) -> list[dict]:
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


def get_quality_summary(db: Session) -> list[dict]:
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
