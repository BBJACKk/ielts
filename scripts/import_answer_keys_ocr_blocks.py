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
from PIL import Image, ImageOps
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BOOK_SOURCE = Path.home() / "Desktop" / "IELTS" / "Book"
DEFAULT_CAMBRIDGE13_PDF = Path.home() / "Desktop" / "IELTS-Cambridge-13.pdf"
DEFAULT_PDF_SOURCE = Path.home() / "Desktop"
DEFAULT_DATABASE_URL = f"sqlite:///{(ROOT / 'ielts_ai_coach.db').as_posix()}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract Cambridge answer keys by OCRing each answer-key block."
    )
    parser.add_argument("--book-source", type=Path, default=DEFAULT_BOOK_SOURCE)
    parser.add_argument("--cambridge13-pdf", type=Path, default=DEFAULT_CAMBRIDGE13_PDF)
    parser.add_argument(
        "--pdf-source",
        type=Path,
        default=DEFAULT_PDF_SOURCE,
        help="Folder containing Cambridge-IELTS-*.pdf files.",
    )
    parser.add_argument("--database-url", default=DEFAULT_DATABASE_URL)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "app" / "data" / "exams" / "answer_keys_ocr_blocks",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing answers. By default only missing answers are filled.",
    )
    parser.add_argument(
        "--books",
        default="12,13,14,15,16,17,18,19,20",
        help="Comma-separated Cambridge book numbers to process.",
    )
    return parser.parse_args()


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return database_url


def main_pdf_bytes_from_zip(path: Path) -> bytes:
    with zipfile.ZipFile(path) as archive:
        pdfs = [name for name in archive.namelist() if name.lower().endswith(".pdf")]
        if not pdfs:
            raise FileNotFoundError(f"No PDF found in {path}")
        return archive.read(pdfs[0])


def direct_pdf_path(pdf_source: Path, book_no: int) -> Path | None:
    candidates = [
        pdf_source / f"Cambridge-IELTS-{book_no}.pdf",
        pdf_source / f"Cambridge IELTS {book_no}.pdf",
        pdf_source / f"Cambridge {book_no}.pdf",
        pdf_source / f"IELTS-Cambridge-{book_no}.pdf",
    ]
    return next((path for path in candidates if path.exists()), None)


def clean_ocr_text(text: str) -> str:
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00a0": " ",
        "\u00a2": "C",
        "\u20ac": "E",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def compact(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def ocr_image(image: Image.Image, *, psm: int = 6) -> str:
    image = ImageOps.grayscale(image)
    image = ImageOps.autocontrast(image)
    image = image.resize((image.width * 2, image.height * 2))
    return clean_ocr_text(
        pytesseract.image_to_string(image, lang="eng", config=f"--psm {psm}")
    )


def find_answer_key_start(doc: fitz.Document) -> int | None:
    start = max(0, doc.page_count - 60)
    for page_index in range(start, doc.page_count):
        page = doc[page_index]
        text = page.get_text() or ""
        low = text.lower()
        if "sample answers for writing" in low or "sample writing" in low:
            return None
        if is_answer_key_page(text):
            return page_index

        pix = page.get_pixmap(matrix=fitz.Matrix(1.2, 1.2), alpha=False)
        image = Image.open(io.BytesIO(pix.tobytes("png")))
        text = ocr_image(image, psm=6)
        low = text.lower()
        if "sample answers for writing" in low or "sample writing" in low:
            return None
        if is_answer_key_page(text):
            return page_index
    return None


def is_answer_key_page(text: str) -> bool:
    low = text.lower()
    return (
        "listening and reading answer" in low
        or "listening and readinganswer" in low
        or ("answer key" in low and ("listening" in low or "reading" in low))
        or ("answer keys" in low and ("listening" in low or "reading" in low))
    )


def block_boxes(width: int, height: int, book_no: int) -> dict[int, tuple[int, int, int, int]]:
    # Cambridge answer-key pages use a stable four-block layout:
    # left top, left bottom, right top, right bottom.
    if book_no != 15:
        return {
            1: (int(width * 0.070), int(height * 0.235), int(width * 0.405), int(height * 0.455)),
            2: (int(width * 0.070), int(height * 0.410), int(width * 0.405), int(height * 0.675)),
            3: (int(width * 0.415), int(height * 0.235), int(width * 0.895), int(height * 0.455)),
            4: (int(width * 0.415), int(height * 0.410), int(width * 0.895), int(height * 0.675)),
        }
    return {
        1: (int(width * 0.075), int(height * 0.300), int(width * 0.475), int(height * 0.555)),
        2: (int(width * 0.075), int(height * 0.500), int(width * 0.475), int(height * 0.735)),
        3: (int(width * 0.455), int(height * 0.300), int(width * 0.880), int(height * 0.555)),
        4: (int(width * 0.455), int(height * 0.500), int(width * 0.880), int(height * 0.735)),
    }


def reading_boxes(width: int, height: int, book_no: int) -> list[tuple[tuple[int, int, int, int], int, int]]:
    if book_no == 15:
        return [
            ((int(width * 0.075), int(height * 0.300), int(width * 0.480), int(height * 0.735)), 1, 20),
            ((int(width * 0.455), int(height * 0.300), int(width * 0.895), int(height * 0.735)), 20, 40),
        ]
    return [
        ((int(width * 0.060), int(height * 0.120), int(width * 0.430), int(height * 0.620)), 1, 20),
        ((int(width * 0.415), int(height * 0.120), int(width * 0.895), int(height * 0.620)), 20, 40),
    ]


def clean_answer(answer: str) -> str:
    answer = clean_ocr_text(compact(answer))
    answer = re.sub(r"^[^\w(/]+", "", answer)
    answer = re.sub(r"\bNOTGIVEN\b", "NOT GIVEN", answer, flags=re.I)
    answer = re.sub(r"\bINEITHER\b", "IN EITHER", answer, flags=re.I)
    answer = re.sub(r"\bORDER\b", "ORDER", answer, flags=re.I)
    answer = re.sub(r"\s*/\s*", " / ", answer)
    answer = re.sub(r"\s+", " ", answer)
    answer = answer.strip(" :;,.")

    single_letter_fixes = {
        "Cc": "C",
        "c": "C",
        "¢": "C",
        "€": "E",
        "£": "E",
        "0": "D",
        "O": "D",
        "4": "A",
        "8": "B",
        "6": "G",
    }
    if answer in single_letter_fixes:
        return single_letter_fixes[answer]
    noisy_letter = re.fullmatch(r"[oO0gG8€£¢]([A-I])", answer)
    if noisy_letter:
        return noisy_letter.group(1).upper()
    if re.fullmatch(r"[a-h]", answer):
        return answer.upper()
    return answer


def looks_like_answer(value: str) -> bool:
    value = clean_answer(value)
    if not value:
        return False
    low = value.lower()
    bad = [
        "part ",
        "passage",
        "questions",
        "answer key",
        "resource bank",
        "if you score",
        "acceptable score",
        "you are unlikely",
        "you may get",
        "you are likely",
    ]
    if any(item in low for item in bad):
        return False
    if len(value) > 95:
        return False
    return True


def normalize_line(line: str) -> str:
    line = clean_ocr_text(line)
    line = line.replace("|", "I")
    line = re.sub(r"^(\d{1,2})[\s.]+&", r"\1&", line)
    line = re.sub(r"^(\d{2})8&(\d{2})", r"\1&\2", line)
    line = re.sub(r"^(\d{2})8(\d{2})\b", r"\1&\2", line)
    line = re.sub(r"\bIN\s*EITHER\s*ORDER\b", "IN EITHER ORDER", line, flags=re.I)
    line = re.sub(r"\bINEITHER\s+ORDER\b", "IN EITHER ORDER", line, flags=re.I)
    return compact(line)


def line_question_match(line: str, q_start: int, q_end: int):
    line = normalize_line(line)
    if not line:
        return None

    range_match = re.match(
        r"^(\d{1,2})\s*(?:&|and)\s*(\d{1,2})\s*[\).]?\s*(.*)$",
        line,
        flags=re.I,
    )
    if range_match:
        q1 = int(range_match.group(1))
        q2 = int(range_match.group(2))
        if q_start <= q1 <= q_end and q_start <= q2 <= q_end:
            return q1, q2, range_match.group(3)

    single_match = re.match(r"^(\d{1,2})\s*[\).]?\s+(.+)$", line)
    if single_match:
        q = int(single_match.group(1))
        if q_start <= q <= q_end:
            return q, q, single_match.group(2)
        if q_start >= 11 and 0 <= q <= 10:
            decade = (q_start // 10) * 10
            mapped_q = decade + (10 if q == 0 else q)
            if q_start <= mapped_q <= q_end:
                return mapped_q, mapped_q, single_match.group(2)
    return None


def parse_block(text: str, q_start: int, q_end: int) -> dict[int, str]:
    lines = [normalize_line(line) for line in text.splitlines()]
    lines = [line for line in lines if line]
    answers: dict[int, str] = {}
    index = 0
    while index < len(lines):
        match = line_question_match(lines[index], q_start, q_end)
        if not match:
            index += 1
            continue

        q1, q2, answer = match
        answer = clean_answer(answer)
        consumed = 1

        if not looks_like_answer(answer) or "IN EITHER ORDER" in answer.upper():
            extras: list[str] = []
            if answer and "IN EITHER ORDER" not in answer.upper() and looks_like_answer(answer):
                extras.append(answer)
            lookahead = index + 1
            while lookahead < len(lines):
                if line_question_match(lines[lookahead], q_start, q_end):
                    break
                candidate = clean_answer(lines[lookahead])
                if looks_like_answer(candidate):
                    extras.append(candidate)
                lookahead += 1
            consumed = max(1, lookahead - index)
            if "IN EITHER ORDER" in answer.upper():
                answer = "IN EITHER ORDER " + " ".join(extras)
            elif extras:
                answer = " ".join(extras)

        answer = clean_answer(answer)
        if looks_like_answer(answer):
            for question_no in range(q1, q2 + 1):
                answers[question_no] = answer
        index += consumed
    return answers


def extract_answers_from_page(page: fitz.Page, book_no: int, test_no: int, module: str) -> dict[tuple[int, int, str, int], str]:
    pix = page.get_pixmap(matrix=fitz.Matrix(2.2, 2.2), alpha=False)
    image = Image.open(io.BytesIO(pix.tobytes("png")))
    if module == "reading":
        answers: dict[tuple[int, int, str, int], str] = {}
        for box, q_start, q_end in reading_boxes(image.width, image.height, book_no):
            text = ocr_image(image.crop(box), psm=6)
            for question_no, answer in parse_block(text, q_start, q_end).items():
                answers[(book_no, test_no, module, question_no)] = answer
        return answers

    boxes = block_boxes(image.width, image.height, book_no)
    ranges = {
        1: (1, 10),
        2: (11, 20),
        3: (21, 30),
        4: (31, 40),
    }

    answers: dict[tuple[int, int, str, int], str] = {}
    for block_no, box in boxes.items():
        text = ocr_image(image.crop(box), psm=6)
        q_start, q_end = ranges[block_no]
        for question_no, answer in parse_block(text, q_start, q_end).items():
            answers[(book_no, test_no, module, question_no)] = answer
    return answers


def extract_answers_from_pdf(pdf_bytes: bytes, book_no: int) -> tuple[dict[tuple[int, int, str, int], str], dict]:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    first_page = find_answer_key_start(doc)
    if first_page is None:
        return {}, {"book_no": book_no, "error": "answer_key_start_not_found"}

    answers: dict[tuple[int, int, str, int], str] = {}
    pages: list[dict] = []
    for offset in range(8):
        page_index = first_page + offset
        if page_index >= doc.page_count:
            break
        test_no = offset // 2 + 1
        module = "listening" if offset % 2 == 0 else "reading"
        page_answers = extract_answers_from_page(doc[page_index], book_no, test_no, module)
        answers.update(page_answers)
        pages.append(
            {
                "pdf_page": page_index + 1,
                "test_no": test_no,
                "module": module,
                "answer_count": len(page_answers),
            }
        )
    return answers, {"book_no": book_no, "first_answer_key_page": first_page + 1, "pages": pages}


def extract_all_answers(args: argparse.Namespace) -> tuple[dict[tuple[int, int, str, int], str], list[dict]]:
    all_answers: dict[tuple[int, int, str, int], str] = {}
    reports: list[dict] = []
    selected_books = [
        int(item.strip())
        for item in args.books.split(",")
        if item.strip()
    ]
    for book_no in selected_books:
        pdf_path = direct_pdf_path(args.pdf_source, book_no)
        if pdf_path is not None:
            pdf_bytes = pdf_path.read_bytes()
            source = str(pdf_path)
        elif book_no == 13 and args.cambridge13_pdf.exists():
            pdf_bytes = args.cambridge13_pdf.read_bytes()
            source = str(args.cambridge13_pdf)
        else:
            zip_path = args.book_source / f"Cambridge {book_no}.zip"
            pdf_bytes = main_pdf_bytes_from_zip(zip_path)
            source = str(zip_path)

        print(f"Extracting OCR block answer keys from Cambridge {book_no} ...", flush=True)
        answers, report = extract_answers_from_pdf(pdf_bytes, book_no)
        report["source"] = source
        reports.append(report)
        all_answers.update(answers)
    return all_answers, reports


def apply_answers(
    database_url: str,
    answers: dict[tuple[int, int, str, int], str],
    *,
    dry_run: bool,
    overwrite: bool,
) -> dict:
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

    stats = {"filled_missing": 0, "overwritten": 0, "same_existing": 0, "conflicts": 0, "unmatched": 0}
    conflicts: list[dict] = []
    unmatched: list[dict] = []
    with SessionLocal() as session:
        for key, answer in sorted(answers.items()):
            book_no, test_no, module, question_no = key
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
                unmatched.append(
                    {
                        "book_no": book_no,
                        "test_no": test_no,
                        "module": module,
                        "question_no": question_no,
                        "answer": answer,
                    }
                )
                continue

            current = compact(row.answer or "")
            incoming = compact(answer)
            if not current:
                stats["filled_missing"] += 1
                if not dry_run:
                    row.answer = incoming
                    row.has_answer = True
            elif current.lower() == incoming.lower():
                stats["same_existing"] += 1
            elif overwrite:
                stats["overwritten"] += 1
                if not dry_run:
                    row.answer = incoming
                    row.has_answer = True
            else:
                stats["conflicts"] += 1
                conflicts.append(
                    {
                        "book_no": book_no,
                        "test_no": test_no,
                        "module": module,
                        "question_no": question_no,
                        "existing": current,
                        "incoming": incoming,
                    }
                )
        if not dry_run:
            session.commit()

    stats["conflict_items"] = conflicts[:500]
    stats["unmatched_items"] = unmatched[:100]
    return stats


def write_outputs(
    output: Path,
    answers: dict[tuple[int, int, str, int], str],
    extraction_reports: list[dict],
    import_report: dict,
) -> None:
    output.mkdir(parents=True, exist_ok=True)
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
    (output / "cambridge12_19_answer_keys_ocr_blocks.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output / "ocr_blocks_report.json").write_text(
        json.dumps(
            {
                "extracted": len(answers),
                "extraction": extraction_reports,
                "import": import_report,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def main() -> None:
    args = parse_args()
    answers, extraction_reports = extract_all_answers(args)
    import_report = apply_answers(
        args.database_url,
        answers,
        dry_run=args.dry_run,
        overwrite=args.overwrite,
    )
    write_outputs(args.output, answers, extraction_reports, import_report)
    print(
        json.dumps(
            {
                "extracted": len(answers),
                "import": {
                    key: value
                    for key, value in import_report.items()
                    if key not in {"conflict_items", "unmatched_items"}
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
