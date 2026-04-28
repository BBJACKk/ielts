import hashlib
import json
import os
import random
import re
import threading
from datetime import date
from functools import lru_cache
from pathlib import Path

from sqlalchemy import case, func, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.ai.llm_gateway import generate_with_local_llm
from app.config import DATA_DIR
from app.database import Base
from app.models.daily_plan import DailyPlan
from app.models.exam import ExamQuestion
from app.models.test_record import TestRecord
from app.models.user import User
from app.utils.scoring import listening_raw_to_band, reading_raw_to_band

EXAM_QUESTIONS_SOURCE = DATA_DIR / "exams" / "rebuilt_final" / "cambridge12_20_questions.json"
READING_PASSAGES_SOURCE = DATA_DIR / "exams" / "rebuilt_final" / "cambridge12_20_reading_passages.json"
QUESTION_ASSETS_DIR = DATA_DIR / "exams" / "assets"
QUESTION_ASSETS_SOURCE = QUESTION_ASSETS_DIR / "question_assets.json"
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


@lru_cache(maxsize=1)
def _reading_passages() -> list[dict]:
    if not READING_PASSAGES_SOURCE.exists():
        return []
    with READING_PASSAGES_SOURCE.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, list):
        return []
    return sorted(
        [
            {
                "book_no": int(row["book_no"]),
                "test_no": int(row["test_no"]),
                "passage_no": int(row["passage_no"]),
                "title": _as_text(row.get("title")),
                "passage_text": _as_text(row.get("passage_text")) or "",
                "source_page": row.get("source_page"),
                "source_file": _as_text(row.get("source_file")),
            }
            for row in payload
            if row.get("passage_text")
        ],
        key=lambda row: (row["book_no"], row["test_no"], row["passage_no"]),
    )


def get_reading_passages(
    book_no: int,
    test_no: int,
    passage_no: int | None = None,
) -> list[dict]:
    rows = [
        row
        for row in _reading_passages()
        if row["book_no"] == book_no and row["test_no"] == test_no
    ]
    if passage_no is not None:
        rows = [row for row in rows if row["passage_no"] == passage_no]
    return rows


@lru_cache(maxsize=1)
def _question_assets() -> list[dict]:
    if not QUESTION_ASSETS_SOURCE.exists():
        return []
    with QUESTION_ASSETS_SOURCE.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, list):
        return []
    return sorted(
        [
            {
                "book_no": int(row["book_no"]),
                "test_no": int(row["test_no"]),
                "module": str(row["module"]),
                "question_type": _as_text(row.get("question_type")),
                "question_start": int(row["question_start"]),
                "question_end": int(row["question_end"]),
                "source_page": row.get("source_page"),
                "source_file": _as_text(row.get("source_file")),
                "file_name": str(row["file_name"]),
                "url": str(row["url"]),
            }
            for row in payload
            if row.get("file_name") and row.get("url")
        ],
        key=lambda row: (row["book_no"], row["test_no"], row["module"], row["question_start"]),
    )


def get_question_assets(
    book_no: int,
    test_no: int,
    module: str | None = None,
) -> list[dict]:
    rows = [
        row
        for row in _question_assets()
        if row["book_no"] == book_no and row["test_no"] == test_no
    ]
    if module:
        rows = [row for row in rows if row["module"] == module]
    return rows


def get_question_asset_path(file_name: str) -> Path | None:
    if Path(file_name).name != file_name:
        return None
    path = QUESTION_ASSETS_DIR / file_name
    return path if path.exists() else None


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


def get_random_exam_practice_set(db: Session, module: str) -> tuple[dict, list[ExamQuestion]]:
    sets = [
        item
        for item in get_exam_sets(db)
        if item["module"] == module and item["answered_count"] >= 40
    ]
    if not sets:
        return {}, []

    chosen = random.choice(sets)
    _total, questions = query_exam_questions(
        db,
        module=module,
        book_no=chosen["book_no"],
        test_no=chosen["test_no"],
        has_answer=True,
        limit=200,
    )
    return chosen, questions


def normalize_practice_answer(value: str) -> str:
    return (
        value.lower()
        .replace("鈥?", "")
        .replace("’", "")
        .replace("'", "")
        .replace("-", " ")
        .replace("_", " ")
        .strip()
    )


def _compact_answer(value: str) -> str:
    return re.sub(r"[^a-z0-9/ ]", " ", normalize_practice_answer(value))


def answer_variants(answer: str) -> list[str]:
    cleaned = re.sub(r"\bin either order\b", "", answer, flags=re.I).strip()
    return [
        re.sub(r"\s+", " ", _compact_answer(item)).strip()
        for item in re.split(r"\s*/\s*|/|\s+or\s+", cleaned, flags=re.I)
        if item.strip()
    ]


def is_practice_answer_correct(user_answer: str, correct_answer: str) -> bool:
    if not correct_answer.strip():
        return False

    if "in either order" in correct_answer.lower():
        expected = sorted(set(re.findall(r"\b[A-J]\b", correct_answer.upper())))
        actual = sorted(set(re.findall(r"\b[A-J]\b", user_answer.upper())))
        return bool(expected) and actual == expected

    normalized_user = re.sub(r"\s+", " ", _compact_answer(user_answer)).strip()
    return normalized_user in answer_variants(correct_answer)


def expected_letter_labels_from_text(text_value: str) -> set[str]:
    alphabet = "ABCDEFGHIJ"
    patterns = [
        r"\bA\s*[-–—]\s*([A-J])\b",
        r"\bA\s*,\s*B\s*(?:,\s*)?(?:or|and)?\s*([C-J])\b",
        r"letters?\s*,?\s*A\s*[-–—]\s*([A-J])\b",
        r"correct letter\s*,?\s*A\s*[-–—]\s*([A-J])\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, text_value or "", flags=re.I)
        if match:
            end = match.group(1).upper()
            return set(alphabet[: alphabet.index(end) + 1])
    return set()


def is_reliable_practice_answer(question) -> bool:
    answer = (question.answer or "").strip()
    if not answer:
        return False

    qtype = (question.question_type or "").lower()
    raw_text_value = f"{question.instruction or ''}\n{question.question_text or ''}"
    text_value = raw_text_value.lower()
    expected_letters = expected_letter_labels_from_text(raw_text_value)
    letter_task = (
        "correct letter" in text_value
        or "choose two" in text_value
        or "choose three" in text_value
        or "choose four" in text_value
        or "choose five" in text_value
        or "choose six" in text_value
        or qtype in {"map_labelling", "multiple_choice", "multi_select"}
    )

    if qtype == "map_labelling":
        if not re.fullmatch(r"[A-J]", answer, flags=re.I):
            return False
        return not expected_letters or answer.upper() in expected_letters

    if qtype == "multi_select":
        letters = re.findall(r"\b[A-J]\b", answer.upper())
        return bool(letters) and (not expected_letters or all(letter in expected_letters for letter in letters))

    if letter_task and qtype in {"matching", "multiple_choice"}:
        if re.fullmatch(r"[A-J]", answer, flags=re.I):
            return not expected_letters or answer.upper() in expected_letters
        if "heading" in text_value and re.fullmatch(r"i{1,3}|iv|v|vi{0,3}|ix|x", answer, flags=re.I):
            return True
        return False

    return True


def _band_for_module(module: str, raw_score: int) -> float:
    if module == "reading":
        return reading_raw_to_band(raw_score)
    return listening_raw_to_band(raw_score)


def _level_label(band_score: float) -> str:
    if band_score >= 8:
        return "高分段：准确率稳定，下一步重点是速度、细节和错题复盘。"
    if band_score >= 7:
        return "7 分附近：基础不错，但需要把易错题型和粗心失分压下去。"
    if band_score >= 6:
        return "6 分段：有一定基础，优先补定位、同义替换和听力细节。"
    return "基础巩固段：先把核心题型方法和答案规范稳定下来。"


def _feedback_for_module(
    module: str,
    *,
    raw_score: int,
    band_score: float,
    wrong_rows: list[dict],
) -> dict:
    wrong_by_type: dict[str, int] = {}
    for item in wrong_rows:
        qtype = item["question_type"] or "unknown"
        wrong_by_type[qtype] = wrong_by_type.get(qtype, 0) + 1

    common_wrong = sorted(wrong_by_type.items(), key=lambda item: item[1], reverse=True)
    strengths = [_level_label(band_score)]
    weaknesses: list[str] = []
    next_steps: list[str] = []

    if raw_score >= 30:
        strengths.append("整套题正确率已经进入可冲刺区间，适合做限时训练。")
    if raw_score >= 35:
        strengths.append("高分题稳定性不错，可以把重点放到少量错题的原因拆解。")

    if module == "reading":
        type_advice = {
            "true_false_not_given": "T/F/NG 判断容易失分：重点练原文依据和 NOT GIVEN 边界。",
            "matching_information": "段落信息匹配较弱：需要训练段落主旨定位和关键词改写。",
            "matching_headings": "标题匹配较弱：先抓段落中心句，再排除过窄/过宽选项。",
            "multiple_choice": "选择题失分：注意题干限定词和选项陷阱。",
            "sentence_completion": "句子/摘要填空失分：重点检查词性、单复数和原文定位。",
        }
        next_steps = [
            "每天 20 分钟做一组同义替换摘录：题干词 -> 原文表达。",
            "错题复盘时写下原文证据句，不只记录答案。",
            "隔天重做同一篇错题，只看题干重新定位。",
        ]
    else:
        type_advice = {
            "note_completion": "笔记填空失分：优先补数字、拼写、单复数和定位词预判。",
            "multiple_choice": "听力选择题失分：需要练排除干扰项和转折后信息。",
            "multi_select": "多选题失分：先预测选项类别，听时标记确定项。",
            "matching": "配对题失分：注意说话人态度词和选项同义替换。",
            "map_labelling": "地图题失分：先熟悉方位词，再跟路线移动。",
        }
        next_steps = [
            "每天 15 分钟精听错题所在 30-60 秒音频并跟读。",
            "整理 10 个本次没听出的定位词、转折词或拼写词。",
            "隔天重听同一套错题段落，目标是不看答案写出关键词。",
        ]

    for qtype, count in common_wrong[:3]:
        weaknesses.append(type_advice.get(qtype, f"{qtype.replace('_', ' ')} 失分较多：建议集中做同题型复盘。"))

    if not weaknesses:
        weaknesses.append("本次没有明显集中弱项，继续保持整套限时练习和错题复盘。")

    daily_tasks = [
        f"{module.title()} 复盘 25 分钟：重看本次所有错题，标注错因。",
        f"{module.title()} 专项 25 分钟：集中练 {common_wrong[0][0].replace('_', ' ') if common_wrong else '高频题型'}。",
        "词汇/表达 15 分钟：记录 10 个同义替换、拼写或定位词。",
        "回炉 10 分钟：不看答案重做今天错题。",
    ]

    return {
        "level_summary": _level_label(band_score),
        "strengths": strengths,
        "weaknesses": weaknesses,
        "next_steps": next_steps,
        "daily_plan": {
            "focus_module": module,
            "summary": f"本次 {module} 得分 {raw_score}/40，约 Band {band_score}。今天优先处理错题最多的题型。",
            "tasks": daily_tasks,
            "review_tip": "复盘时只问三件事：定位在哪里、为什么选错、下次用什么检查动作避免重复。",
        },
    }


def _extract_json_object(raw_text: str) -> dict | None:
    if not raw_text:
        return None
    text_value = raw_text.strip()
    if text_value.startswith("```"):
        text_value = re.sub(r"^```(?:json)?", "", text_value, flags=re.I).strip()
        text_value = re.sub(r"```$", "", text_value).strip()
    start = text_value.find("{")
    end = text_value.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        parsed = json.loads(text_value[start : end + 1])
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _as_string_list(value, fallback: list[str]) -> list[str]:
    if isinstance(value, list):
        items = [str(item).strip() for item in value if str(item).strip()]
        return items or fallback
    if isinstance(value, str) and value.strip():
        return [item.strip() for item in re.split(r"[\n;；]", value) if item.strip()] or fallback
    return fallback


def _generate_ai_practice_feedback(
    *,
    module: str,
    user: User,
    raw_score: int,
    band_score: float,
    total_questions: int,
    wrong_rows: list[dict],
    fallback: dict,
) -> tuple[dict, bool]:
    wrong_summary: dict[str, int] = {}
    wrong_examples = []
    for item in wrong_rows:
        qtype = item["question_type"] or "unknown"
        wrong_summary[qtype] = wrong_summary.get(qtype, 0) + 1
        if len(wrong_examples) < 10:
            wrong_examples.append(
                {
                    "question_no": item["question_no"],
                    "question_type": qtype,
                    "user_answer": item["user_answer"],
                    "correct_answer": item["correct_answer"],
                }
            )

    prompt = f"""
You are an IELTS coach. A student has just submitted one Cambridge IELTS {module} practice test.

Student:
- user_id: {user.id}
- target_band: {user.target_band or "not specified"}
- weekly_study_hours: {user.weekly_study_hours or "not specified"}

Practice result:
- module: {module}
- raw_score: {raw_score}/{total_questions}
- estimated_band: {band_score}
- wrong_count_by_question_type: {wrong_summary}
- wrong_examples: {wrong_examples}

Please judge the student's current level and generate a practical daily plan.

Return ONLY valid JSON with this exact structure:
{{
  "level_summary": "Chinese concise summary",
  "strengths": ["Chinese bullet", "Chinese bullet"],
  "weaknesses": ["Chinese bullet", "Chinese bullet"],
  "next_steps": ["Chinese bullet", "Chinese bullet", "Chinese bullet"],
  "daily_plan": {{
    "focus_module": "{module}",
    "summary": "Chinese one-sentence plan summary",
    "tasks": ["task with time", "task with time", "task with time"],
    "review_tip": "Chinese review tip"
  }}
}}

Requirements:
- Be specific to IELTS {module}.
- Mention the weakest question types when useful.
- Keep tasks realistic for one day.
- Do not use markdown fences.
"""
    try:
        raw_output = generate_with_local_llm(prompt, enable_thinking=True)
        parsed = _extract_json_object(raw_output)
        if not parsed:
            return fallback, False

        plan = parsed.get("daily_plan") if isinstance(parsed.get("daily_plan"), dict) else {}
        ai_feedback = {
            "level_summary": str(parsed.get("level_summary") or fallback["level_summary"]),
            "strengths": _as_string_list(parsed.get("strengths"), fallback["strengths"]),
            "weaknesses": _as_string_list(parsed.get("weaknesses"), fallback["weaknesses"]),
            "next_steps": _as_string_list(parsed.get("next_steps"), fallback["next_steps"]),
            "daily_plan": {
                "focus_module": str(plan.get("focus_module") or module),
                "summary": str(plan.get("summary") or fallback["daily_plan"]["summary"]),
                "tasks": _as_string_list(plan.get("tasks"), fallback["daily_plan"]["tasks"]),
                "review_tip": str(plan.get("review_tip") or fallback["daily_plan"]["review_tip"]),
            },
        }
        return ai_feedback, True
    except Exception:
        return fallback, False


def submit_exam_practice(db: Session, data) -> dict:
    ensure_exam_questions_seeded(db)
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise ValueError("User not found.")

    questions = (
        db.query(ExamQuestion)
        .filter(
            ExamQuestion.book_no == data.book_no,
            ExamQuestion.test_no == data.test_no,
            ExamQuestion.module == data.module,
            ExamQuestion.has_answer.is_(True),
        )
        .order_by(ExamQuestion.question_no)
        .all()
    )
    answer_by_id = {item.question_id: item.answer for item in data.answers}
    answer_by_no = {
        item.question_no: item.answer
        for item in data.answers
        if item.question_no is not None
    }

    result_rows = []
    raw_score = 0
    scored_questions = 0
    answered_count = 0
    for question in questions:
        user_answer = answer_by_id.get(question.id, answer_by_no.get(question.question_no, ""))
        if user_answer.strip():
            answered_count += 1
        scored = is_reliable_practice_answer(question)
        correct = is_practice_answer_correct(user_answer, question.answer or "") if scored else False
        raw_score += int(correct)
        scored_questions += int(scored)
        result_rows.append(
            {
                "question_id": question.id,
                "question_no": question.question_no,
                "question_type": question.question_type,
                "part_or_passage": question.part_or_passage,
                "user_answer": user_answer,
                "correct_answer": question.answer,
                "correct": correct,
                "scored": scored,
            }
        )

    estimated_raw_score = (
        round((raw_score / scored_questions) * 40) if scored_questions else 0
    )
    band_score = _band_for_module(data.module, estimated_raw_score)
    wrong_rows = [row for row in result_rows if row["scored"] and not row["correct"]]
    fallback_feedback = _feedback_for_module(
        data.module,
        raw_score=estimated_raw_score,
        band_score=band_score,
        wrong_rows=wrong_rows,
    )
    feedback, ai_feedback_used = _generate_ai_practice_feedback(
        module=data.module,
        user=user,
        raw_score=estimated_raw_score,
        band_score=band_score,
        total_questions=40,
        wrong_rows=wrong_rows,
        fallback=fallback_feedback,
    )

    record = TestRecord(
        user_id=data.user_id,
        module_type=data.module,
        raw_score=raw_score,
        band_score=band_score,
        weaknesses=", ".join(feedback["weaknesses"]),
        strengths=", ".join(feedback["strengths"]),
        notes=feedback["daily_plan"]["summary"],
    )
    db.add(record)
    db.flush()

    today = date.today().isoformat()
    plan = feedback["daily_plan"]
    existing_plan = (
        db.query(DailyPlan)
        .filter(DailyPlan.user_id == data.user_id, DailyPlan.plan_date == today)
        .first()
    )
    if existing_plan:
        existing_plan.focus_module = data.module
        existing_plan.summary = plan["summary"]
        existing_plan.tasks = "\n".join(plan["tasks"])
        existing_plan.review_tip = plan["review_tip"]
    else:
        db.add(
            DailyPlan(
                user_id=data.user_id,
                plan_date=today,
                focus_module=data.module,
                summary=plan["summary"],
                tasks="\n".join(plan["tasks"]),
                review_tip=plan["review_tip"],
            )
        )

    db.commit()
    db.refresh(record)

    return {
        "message": "Practice submitted successfully.",
        "record_id": record.id,
        "user_id": data.user_id,
        "module": data.module,
        "book_no": data.book_no,
        "test_no": data.test_no,
        "raw_score": raw_score,
        "estimated_raw_score": estimated_raw_score,
        "band_score": band_score,
        "total_questions": len(questions),
        "scored_questions": scored_questions,
        "unscored_count": len(questions) - scored_questions,
        "answered_count": answered_count,
        "correct_count": raw_score,
        "wrong_count": len(wrong_rows),
        "results": result_rows,
        "ai_feedback_used": ai_feedback_used,
        **feedback,
    }
