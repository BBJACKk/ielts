import argparse
import io
import json
import os
import re
import sys
import zipfile
from pathlib import Path

import fitz
import pytesseract
from PIL import Image
from pypdf import PdfReader
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BOOK_SOURCE = Path.home() / "Desktop" / "IELTS" / "Book"
DEFAULT_CAMBRIDGE20_SOURCE = Path.home() / "Desktop" / "IELTS" / "Cambridge 20"
DEFAULT_DATABASE_URL = f"sqlite:///{(ROOT / 'ielts_ai_coach.db').as_posix()}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract and import Cambridge answer keys.")
    parser.add_argument("--book-source", type=Path, default=DEFAULT_BOOK_SOURCE)
    parser.add_argument("--cambridge20-source", type=Path, default=DEFAULT_CAMBRIDGE20_SOURCE)
    parser.add_argument("--database-url", default=DEFAULT_DATABASE_URL)
    parser.add_argument("--output", type=Path, default=ROOT / "app" / "data" / "exams" / "answer_keys")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return database_url


def clean_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = text.replace("–", "-").replace("—", "-").replace("一", "-")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def compact(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def ocr_page(page, scale: float = 1.7) -> str:
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
    image = Image.open(io.BytesIO(pix.tobytes("png")))
    return pytesseract.image_to_string(image, lang="eng")


def page_text(reader: PdfReader, doc: fitz.Document, page_index: int) -> str:
    try:
        text = reader.pages[page_index].extract_text() or ""
    except Exception:
        text = ""
    if len(text.strip()) < 50:
        text = doc[page_index].get_text() or ""
    if len(text.strip()) < 50:
        text = ocr_page(doc[page_index])
    return clean_text(text)


def book_no_from_path(path: Path) -> int:
    match = re.search(r"Cambridge\s+(\d+)", str(path), re.IGNORECASE)
    if not match:
        match = re.search(r"\b(\d+)\.zip\b", path.name, re.IGNORECASE)
    if not match:
        raise ValueError(f"Cannot find book number in {path}")
    return int(match.group(1))


def read_pdf_entries(path: Path, answer_only: bool = False) -> list[tuple[str, bytes]]:
    with zipfile.ZipFile(path) as archive:
        names = [name for name in archive.namelist() if name.lower().endswith(".pdf")]
        if answer_only:
            names = [
                name
                for name in names
                if "key" in name.lower() or "answer" in name.lower() or "答案" in name
            ]
        return [(name, archive.read(name)) for name in names]


def infer_test_from_name(name: str) -> int | None:
    match = re.search(r"(?:C\d+\s*)?T\s*([1-8])\b", name, flags=re.IGNORECASE)
    if match:
        return int(match.group(1))
    match = re.search(r"\bTest\s*([1-8])\b", name, flags=re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def infer_module_from_name(name: str) -> str | None:
    low = name.lower()
    if "reading" in low or "阅读" in name:
        return "reading"
    if "listening" in low:
        return "listening"
    return None


def is_answer_key_page(text: str) -> bool:
    low = text.lower()
    return (
        "listening and reading answer" in low
        or "listening and readinganswer" in low
        or ("answer key" in low and ("listening" in low or "reading" in low))
        or ("answer keys" in low and ("listening" in low or "reading" in low))
    )


def answer_key_pages_from_book(pdf_bytes: bytes) -> list[str]:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    first_index: int | None = None
    for page_index in range(max(0, len(reader.pages) - 55), len(reader.pages)):
        text = page_text(reader, doc, page_index)
        low = text.lower()
        if "sample writing" in low or "sample answers for writing" in low:
            break
        if is_answer_key_page(text):
            first_index = page_index
            break
    if first_index is None:
        return []
    return [
        page_text(reader, doc, page_index)
        for page_index in range(first_index, min(first_index + 8, len(reader.pages)))
    ]


def extract_pdf_pages(pdf_bytes: bytes) -> list[str]:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    return [page_text(reader, doc, index) for index in range(len(reader.pages))]


def parse_answer_pairs(text: str) -> dict[int, str]:
    text = re.sub(r"^\s*\d{2,3}\s+", " ", text.strip())
    score_match = re.search(r"\bIf you score\b", text, flags=re.I)
    if score_match:
        tail = text[score_match.end() :]
        next_test = re.search(r"\bTEST\s+[1-8]\b", tail, flags=re.I)
        if next_test:
            text = text[: score_match.start()] + tail[next_test.start() :]
        else:
            text = text[: score_match.start()]
    text = compact(text)
    text = re.sub(r"Answer key with extra explanations\s+in Resource Bank", " ", text, flags=re.I)
    text = re.sub(r"\b(?:Section|Part)\s+[1-4][, ]+Questions?\s+\d+\s*[-]?\s*\d+", " ", text, flags=re.I)
    text = re.sub(r"\bReading Passage\s+[1-3][, ]+Questions?\s+\d+\s*[-]?\s*\d+", " ", text, flags=re.I)
    text = re.sub(r"\bLISTENING\b|\bREADING\b|\bTEST\s+[1-8]\b", " ", text, flags=re.I)

    qnum = r"(?:[1-9]|[1-3]\d|40)"
    pattern = re.compile(
        rf"(?<![\w/])({qnum})(?:\s*&\s*({qnum}))?[\).]?\s+"
        rf"(.+?)(?=(?<![\w/]){qnum}(?:\s*&\s*{qnum})?[\).]?\s+|$)",
        flags=re.S,
    )

    answers: dict[int, str] = {}
    for match in pattern.finditer(text):
        q1 = int(match.group(1))
        q2 = int(match.group(2) or q1)
        answer = clean_answer(match.group(3))
        if not answer or looks_like_non_answer(answer):
            continue
        if q2 < q1:
            q1, q2 = q2, q1
        for question_no in range(q1, q2 + 1):
            answers[question_no] = answer
    return answers


def clean_answer(answer: str) -> str:
    answer = compact(answer)
    answer = normalize_ocr_answer(answer)
    answer = re.sub(r"^\W+", "", answer)
    answer = re.sub(r"\s+", " ", answer)
    answer = answer.strip(" :;,.")
    if len(answer) > 120:
        answer = answer[:120].strip()
    return answer


def normalize_ocr_answer(answer: str) -> str:
    answer = re.sub(r"\bNOTGIVEN\b", "NOT GIVEN", answer, flags=re.I)
    answer = re.sub(r"\bCc\b", "C", answer)
    answer = re.sub(r"\b¢\b", "C", answer)
    answer = re.sub(r"^8B$", "B", answer)
    answer = re.sub(r"^8$", "B", answer)
    return answer


def looks_like_non_answer(answer: str) -> bool:
    low = answer.lower()
    junk = [
        "you are unlikely",
        "you may get",
        "you are likely",
        "acceptable score",
        "examination conditions",
        "listening and reading",
        "sample answer",
        "questions",
        "reading passage",
        "passage",
        "section ",
        "part ",
        "resource bank",
    ]
    if any(item in low for item in junk):
        return True
    if any(char in answer for char in ["=", "_", ">", "<", "}", "*", "皞", "怱"]):
        return True
    if len(answer) > 80:
        return True
    if len(re.findall(r"[A-Za-z]+", answer)) > 10:
        return True
    return False


def extract_answers_from_book_zip(path: Path) -> dict[tuple[int, int, str, int], str]:
    book_no = book_no_from_path(path)
    entries = read_pdf_entries(path, answer_only=False)
    if not entries:
        return {}

    _name, pdf_bytes = entries[0]
    pages = answer_key_pages_from_book(pdf_bytes)
    answers: dict[tuple[int, int, str, int], str] = {}
    for index, text in enumerate(pages[:8]):
        test_no = index // 2 + 1
        module = "listening" if index % 2 == 0 else "reading"
        for question_no, answer in parse_answer_pairs(text).items():
            answers[(book_no, test_no, module, question_no)] = answer
    return answers


def extract_answers_from_cambridge20(path: Path) -> dict[tuple[int, int, str, int], str]:
    zip_path = path / "20.zip" if path.is_dir() else path
    answers: dict[tuple[int, int, str, int], str] = {}
    for name, pdf_bytes in read_pdf_entries(zip_path, answer_only=True):
        test_no = infer_test_from_name(name)
        module = infer_module_from_name(name)
        if not test_no or not module:
            continue
        pairs: dict[int, str] = {}
        for text in extract_pdf_pages(pdf_bytes):
            pairs.update(parse_answer_pairs(text))
        for question_no, answer in pairs.items():
            answers[(20, test_no, module, question_no)] = answer
    return answers


def apply_answers(database_url: str, answers: dict[tuple[int, int, str, int], str], dry_run: bool) -> dict:
    os.environ["DATABASE_URL"] = database_url
    sys.path.insert(0, str(ROOT))

    from app.database import Base
    from app.models.exam import ExamQuestion

    engine = create_engine(
        normalize_database_url(database_url),
        connect_args={"check_same_thread": False} if database_url.startswith("sqlite") else {},
    )
    Base.metadata.create_all(bind=engine, tables=[ExamQuestion.__table__])
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    stats = {"matched": 0, "unmatched": 0}
    by_book: dict[str, int] = {}
    with SessionLocal() as session:
        for (book_no, test_no, module, question_no), answer in sorted(answers.items()):
            row = session.execute(
                select(ExamQuestion).where(
                    ExamQuestion.book_no == book_no,
                    ExamQuestion.test_no == test_no,
                    ExamQuestion.module == module,
                    ExamQuestion.question_no == question_no,
                )
            ).scalar_one_or_none()
            if not row:
                stats["unmatched"] += 1
                continue
            stats["matched"] += 1
            by_book[str(book_no)] = by_book.get(str(book_no), 0) + 1
            if not dry_run:
                row.answer = answer
                row.has_answer = True
        if not dry_run:
            session.commit()
    stats["by_book"] = by_book
    return stats


def main() -> None:
    args = parse_args()
    answers: dict[tuple[int, int, str, int], str] = {}
    for book_no in range(12, 20):
        path = args.book_source / f"Cambridge {book_no}.zip"
        print(f"Extracting answer keys from {path.name} ...", flush=True)
        answers.update(extract_answers_from_book_zip(path))

    print("Extracting answer keys from Cambridge 20 ...", flush=True)
    answers.update(extract_answers_from_cambridge20(args.cambridge20_source))

    args.output.mkdir(parents=True, exist_ok=True)
    payload = [
        {
            "book_no": key[0],
            "test_no": key[1],
            "module": key[2],
            "question_no": key[3],
            "answer": answer,
        }
        for key, answer in sorted(answers.items())
    ]
    (args.output / "cambridge12_20_answer_keys.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    stats = apply_answers(args.database_url, answers, args.dry_run)
    print(json.dumps({"extracted": len(answers), "import": stats}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
