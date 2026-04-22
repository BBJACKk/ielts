import argparse
import csv
import io
import json
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import fitz
import pytesseract
from PIL import Image
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = Path.home() / "Desktop" / "IELTS" / "Book"
DEFAULT_OUTPUT = ROOT / "app" / "data" / "exams" / "rebuilt"


@dataclass
class PageText:
    book_no: int
    source_zip: str
    source_pdf: str
    page_no: int
    text: str
    method: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Rebuild the Cambridge IELTS question bank from source PDF zips."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE,
        help="Folder containing Cambridge zips or Cambridge-IELTS-*.pdf files.",
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--books", default="12-20", help="Example: 12-20 or 13,14,20")
    parser.add_argument("--ocr-dpi-scale", type=float, default=2.0)
    parser.add_argument("--min-text-chars", type=int, default=80)
    return parser.parse_args()


def parse_books(value: str) -> set[int]:
    books: set[int] = set()
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start, end = part.split("-", 1)
            books.update(range(int(start), int(end) + 1))
        else:
            books.add(int(part))
    return books


def find_book_sources(source: Path, books: set[int]) -> list[Path]:
    if source.is_file():
        book_no = book_no_from_path(source)
        if book_no not in books:
            raise FileNotFoundError(f"{source} does not match selected books: {sorted(books)}")
        return [source]

    paths = []
    for book_no in sorted(books):
        candidates = [
            source / f"Cambridge {book_no}.zip",
            source / f"{book_no}.zip",
            source / f"Cambridge-IELTS-{book_no}.pdf",
            source / f"Cambridge IELTS {book_no}.pdf",
            source / f"Cambridge {book_no}.pdf",
        ]
        match = next((path for path in candidates if path.exists()), None)
        if match is None:
            raise FileNotFoundError(candidates[0])
        paths.append(match)
    return paths


def book_no_from_path(path: Path) -> int:
    match = re.search(r"Cambridge[-_\s]*(?:IELTS[-_\s]*)?(\d+)", str(path), re.IGNORECASE)
    if not match:
        match = re.search(r"\b(\d+)\.zip\b", path.name, re.IGNORECASE)
    if not match:
        match = re.search(r"\b(\d+)\.pdf\b", path.name, re.IGNORECASE)
    if not match:
        raise ValueError(f"Cannot find book number in {path}")
    return int(match.group(1))


def read_pdf_from_zip(path: Path) -> tuple[str, bytes]:
    with zipfile.ZipFile(path) as archive:
        names = [name for name in archive.namelist() if name.lower().endswith(".pdf")]
        if not names:
            raise FileNotFoundError(f"No PDF found in {path}")
        pdf_name = names[0]
        return pdf_name, archive.read(pdf_name)


def iter_pdf_entries(path: Path) -> list[tuple[str, bytes]]:
    if path.suffix.lower() == ".pdf":
        return [(path.name, path.read_bytes())]

    with zipfile.ZipFile(path) as archive:
        names = [name for name in archive.namelist() if name.lower().endswith(".pdf")]
        if not names:
            raise FileNotFoundError(f"No PDF found in {path}")

        question_names = [
            name
            for name in names
            if "question" in name.lower() or "题目" in name
        ]
        selected = question_names or names[:1]
        return [(name, archive.read(name)) for name in selected]


def extract_page_texts(
    zip_path: Path,
    *,
    min_text_chars: int,
    ocr_dpi_scale: float,
) -> list[PageText]:
    book_no = book_no_from_path(zip_path)

    pages: list[PageText] = []
    for pdf_name, pdf_bytes in iter_pdf_entries(zip_path):
        pypdf_reader = PdfReader(io.BytesIO(pdf_bytes))
        fitz_doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        for idx, page in enumerate(pypdf_reader.pages):
            page_no = idx + 1
            method = "pypdf"
            try:
                text = page.extract_text() or ""
            except Exception:
                text = ""

            if len(text.strip()) < min_text_chars:
                method = "ocr"
                text = ocr_page(fitz_doc[idx], ocr_dpi_scale)

            pages.append(
                PageText(
                    book_no=book_no,
                    source_zip=str(zip_path),
                    source_pdf=pdf_name,
                    page_no=page_no,
                    text=clean_text(text),
                    method=method,
                )
            )

    return pages


def ocr_page(page, scale: float) -> str:
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
    image = Image.open(io.BytesIO(pix.tobytes("png")))
    return pytesseract.image_to_string(image, lang="eng")


def clean_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def compact(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def page_kind(text: str) -> str:
    low = text.lower()
    if "answer key" in low or "answer keys" in low:
        return "answer_key"
    if "audioscript" in low or "audio script" in low:
        return "audioscript"
    if "writing task" in low:
        return "writing"
    if "reading passage" in low or "reading passage 1" in low:
        return "reading"
    if re.search(r"\b(section|part)\s+[1-4]\s+questions?\s+\d+", low):
        return "listening"
    if re.search(r"\bquestions?\s+\d{1,2}(?:\s*(?:-|–|—|and|&|to)\s*\d{1,2})?", text, flags=re.I):
        return "question"
    return "other"


def update_test_no(text: str, current: int | None) -> int | None:
    matches = re.findall(r"\bTest\s*([1-8])\b", text, flags=re.IGNORECASE)
    if matches:
        return int(matches[-1])
    return current


def test_no_from_source(source_pdf: str) -> int | None:
    match = re.search(r"\bT\s*([1-8])\b", source_pdf, flags=re.IGNORECASE)
    if match:
        return int(match.group(1))
    match = re.search(r"\bTest\s*([1-8])\b", source_pdf, flags=re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def module_from_source(source_pdf: str) -> str | None:
    low = source_pdf.lower()
    if "reading" in low or "阅读" in source_pdf:
        return "reading"
    if "listening" in low:
        return "listening"
    return None


def normalize_dash(text: str) -> str:
    return text.replace("—", "-").replace("–", "-").replace("一", "-")


def question_ranges(text: str) -> list[tuple[int, int, int, int]]:
    normalized = normalize_dash(text)
    ranges: list[tuple[int, int, int, int]] = []
    pattern = re.compile(
        r"\bQuestions?\s+(\d{1,2})(?:\s*(?:-|and|&|to)\s*(\d{1,2}))?",
        flags=re.IGNORECASE,
    )
    for match in pattern.finditer(normalized):
        start_no = int(match.group(1))
        end_no = int(match.group(2) or start_no)
        if not (1 <= start_no <= 40 and 1 <= end_no <= 40):
            continue
        if end_no < start_no:
            start_no, end_no = end_no, start_no
        ranges.append((match.start(), match.end(), start_no, end_no))
    return ranges


def infer_module(text: str, page_module: str, current_module: str | None) -> str | None:
    low = text.lower()
    if (
        "reading passage" in low
        or page_module == "reading"
        or "true if the statement" in low
        or "not given" in low
        or "yes if the statement" in low
    ):
        return "reading"
    if re.search(r"\b(section|part)\s+[1-4]\s+questions?", low) or page_module == "listening":
        return "listening"
    return current_module


def infer_part_or_passage(text: str, module: str | None) -> str | None:
    if module == "listening":
        match = re.search(r"\b(Section|Part)\s+([1-4])\b", text, flags=re.IGNORECASE)
        if match:
            return f"{match.group(1).title()} {match.group(2)}"
    if module == "reading":
        match = re.search(r"\bReading Passage\s+([1-3])\b", text, flags=re.IGNORECASE)
        if match:
            return f"Passage {match.group(1)}"
    return None


def infer_question_type(text: str) -> str:
    low = text.lower()
    if (
        "choose two" in low
        or "choose three" in low
        or "choose five" in low
        or re.search(r"\bchoose\s+(?:two|three|four|five|six)\s+letters?\b", low)
        or re.search(r"\bwhat\s+(?:two|three|four|five|six)\b", low)
        or re.search(r"\bwhich\s+(?:two|three|four|five|six)\b", low)
    ):
        return "multi_select"
    if (
        re.search(r"\bchoose\s+(?:four|five|six|seven|eight|nine)\s+answers?\s+from\s+the\s+box\b", low)
        or ("each of the following" in low and "write the correct letter" in low and "next to" in low)
    ):
        return "matching"
    if "label the map" in low or "label the plan" in low:
        return "map_labelling"
    if (
        "choose the correct letter" in low
        or re.search(r"\bchoose\s+(?:the\s+)?correct\s+(?:answer|option)\b", low)
        or re.search(r"\bchoose\s+(?:one\s+)?letter\b", low)
        or re.search(r"\bwrite\s+the\s+correct\s+letter,\s*[a-d](?:,|\s+or|-)", low)
        or re.search(r"\bwhich\s+(?:one\s+)?(?:is|was|does|of the following)\b", low)
    ):
        return "multiple_choice"
    if (
        "which are based on reading" in low
        or re.search(r"\bquestions?\s+\d+\s*[-–—]\s*\d+,\s*which are based", low)
        or re.search(r"\bbase\s*d\s+on\s+reading passage", low)
        or (len(text) > 1000 and re.search(r"\nA\b|\sA\s", text))
    ):
        return "reading_passage_context"
    if re.fullmatch(r"questions?\s+\d+\s*[-–—]\s*\d+", low, flags=re.I) or (
        low.startswith("questions ") and len(text) < 100
    ):
        return "question_group"
    if "choose the correct heading" in low or "list of headings" in low or "correct heading" in low:
        return "matching_headings"
    if "which paragraph contains" in low or "which section contains" in low:
        return "matching_information"
    if "answer the questions below" in low and "no more than" in low:
        return "short_answer"
    if "complete each sentence with the correct ending" in low:
        return "sentence_completion"
    if "do the following statements agree" in low or "true if" in low:
        return "true_false_not_given"
    if "yes if" in low and "no if" in low:
        return "yes_no_not_given"
    if "complete the flow-chart" in low or "complete the flow chart" in low:
        return "flow_chart_completion"
    if "label the map" in low or "plan below" in low:
        return "map_labelling"
    if "label the diagram" in low:
        return "diagram_labelling"
    if "complete the table" in low:
        return "table_completion"
    if re.search(r"\b\d{4}\s*\(?\d{1,2}\)?", text) and "events in the history" in low:
        return "table_completion"
    if "complete the form" in low:
        return "form_completion"
    if "complete the summary" in low:
        return "summary_completion"
    if "complete the sentences" in low:
        return "sentence_completion"
    if "complete the notes" in low or "complete the note" in low:
        return "note_completion"
    if "classify" in low:
        return "classification"
    if (
        "match each" in low
        or "match the" in low
        or "which option" in low
        or "choose the correct option" in low
        or re.search(r"\bmatch\s+questions?\b", low)
    ):
        return "matching"
    return "unknown"


def extract_questions(pages: list[PageText]) -> tuple[list[dict], list[dict]]:
    rows: list[dict] = []
    suspicious: list[dict] = []
    current_test: int | None = None
    current_module: str | None = None
    current_part: str | None = None

    for page in pages:
        text = page.text
        kind = page_kind(text)
        source_test = test_no_from_source(page.source_pdf)
        if source_test:
            current_test = source_test
        current_test = update_test_no(text, current_test)
        source_module = module_from_source(page.source_pdf)
        if source_module:
            if source_module != current_module:
                current_part = None
            current_module = source_module

        if kind in {"answer_key", "audioscript", "writing", "other"}:
            continue

        inferred_module = infer_module(text, kind, current_module)
        if inferred_module:
            current_module = inferred_module
        part = infer_part_or_passage(text, current_module) or current_part
        if part:
            current_part = part

        ranges = question_ranges(text)
        if not ranges:
            if kind in {"listening", "reading", "question"}:
                suspicious.append(
                    {
                        "book_no": page.book_no,
                        "page_no": page.page_no,
                        "reason": "question_page_without_ranges",
                        "sample": compact(text)[:300],
                    }
                )
            continue

        for idx, (start, _end, start_no, end_no) in enumerate(ranges):
            next_start = ranges[idx + 1][0] if idx + 1 < len(ranges) else len(text)
            group_text = text[start:next_start].strip()
            question_type = infer_question_type(group_text)
            instruction = first_instruction(group_text)
            question_nos = list(range(start_no, end_no + 1))

            for question_no in question_nos:
                row_part = current_part
                if current_module == "reading":
                    if 1 <= question_no <= 13:
                        row_part = "Passage 1"
                    elif 14 <= question_no <= 26:
                        row_part = "Passage 2"
                    elif 27 <= question_no <= 40:
                        row_part = "Passage 3"

                if not current_test or not current_module:
                    suspicious.append(
                        {
                            "book_no": page.book_no,
                            "page_no": page.page_no,
                            "question_no": question_no,
                            "reason": "missing_test_or_module",
                            "sample": compact(group_text)[:300],
                        }
                    )
                    continue

                rows.append(
                    {
                        "book_no": page.book_no,
                        "test_no": current_test,
                        "module": current_module,
                        "part_or_passage": row_part,
                        "question_no": question_no,
                        "question_type": question_type,
                        "instruction": instruction,
                        "question_text": group_text,
                        "options": None,
                        "answer": None,
                        "source_page": page.page_no,
                        "source_file": page.source_pdf,
                        "source_zip": page.source_zip,
                        "extraction_method": page.method,
                    }
                )

    return dedupe_rows(rows, suspicious), suspicious


def first_instruction(text: str) -> str | None:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return None
    return " ".join(lines[: min(4, len(lines))])


def row_quality(row: dict) -> int:
    text = compact(row.get("question_text") or "")
    low = text.lower()
    score = 0
    if row.get("question_type") and row.get("question_type") != "unknown":
        score += 300
    if not re.fullmatch(r"questions?\s+\d+\s*[-–—]\s*\d+", low, flags=re.I):
        score += 120
    if "which are based on reading passage" in low:
        score -= 220
    if re.search(r"\b(write|choose|complete|match|label|classify|look at|do the following)\b", low):
        score += 160
    if re.search(r"\b[A-H][\).]\s+\w+", text):
        score += 80
    score += min(len(text), 2200) // 12
    return score


def dedupe_rows(rows: list[dict], suspicious: list[dict]) -> list[dict]:
    best_by_key: dict[tuple, dict] = {}
    for row in rows:
        key = (
            row["book_no"],
            row["test_no"],
            row["module"],
            row["question_no"],
        )
        current = best_by_key.get(key)
        if current is not None:
            suspicious.append(
                {
                    "book_no": row["book_no"],
                    "test_no": row["test_no"],
                    "module": row["module"],
                    "question_no": row["question_no"],
                    "reason": "duplicate_question_number",
                    "source_page": row["source_page"],
                    "kept_source_page": current["source_page"],
                }
            )
            if row_quality(row) > row_quality(current):
                best_by_key[key] = row
        else:
            best_by_key[key] = row
    return sorted(best_by_key.values(), key=lambda row: (row["book_no"], row["test_no"], row["module"], row["question_no"]))


def write_outputs(output: Path, rows: list[dict], pages: list[PageText], suspicious: list[dict]) -> None:
    output.mkdir(parents=True, exist_ok=True)

    (output / "cambridge12_20_questions.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    with (output / "cambridge12_20_questions.ndjson").open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    csv_fields = [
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
        "extraction_method",
    ]
    with (output / "cambridge12_20_questions.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    page_dir = output / "page_texts"
    page_dir.mkdir(parents=True, exist_ok=True)
    for page in pages:
        source_stem = re.sub(r"[^A-Za-z0-9]+", "_", Path(page.source_pdf).stem).strip("_")
        path = page_dir / (
            f"cambridge{page.book_no:02d}_{source_stem}_page{page.page_no:03d}_{page.method}.txt"
        )
        path.write_text(page.text, encoding="utf-8")

    report = build_report(rows, pages, suspicious)
    (output / "cambridge12_20_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output / "cambridge12_20_suspicious.json").write_text(
        json.dumps(suspicious, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def build_report(rows: list[dict], pages: list[PageText], suspicious: list[dict]) -> dict:
    by_book: dict[str, dict] = {}
    for page in pages:
        item = by_book.setdefault(
            str(page.book_no),
            {"pages": 0, "ocr_pages": 0, "pypdf_pages": 0, "questions": 0, "modules": {}},
        )
        item["pages"] += 1
        item[f"{page.method}_pages"] += 1

    for row in rows:
        item = by_book[str(row["book_no"])]
        item["questions"] += 1
        module = row["module"]
        item["modules"][module] = item["modules"].get(module, 0) + 1

    return {
        "total_questions": len(rows),
        "total_pages": len(pages),
        "suspicious_count": len(suspicious),
        "by_book": by_book,
    }


def main() -> None:
    args = parse_args()
    books = parse_books(args.books)
    pages: list[PageText] = []
    rows: list[dict] = []
    suspicious: list[dict] = []

    for zip_path in find_book_sources(args.source, books):
        print(f"Extracting {zip_path.name} ...", flush=True)
        book_pages = extract_page_texts(
            zip_path,
            min_text_chars=args.min_text_chars,
            ocr_dpi_scale=args.ocr_dpi_scale,
        )
        book_rows, book_suspicious = extract_questions(book_pages)
        pages.extend(book_pages)
        rows.extend(book_rows)
        suspicious.extend(book_suspicious)
        print(
            f"  pages={len(book_pages)} questions={len(book_rows)} suspicious={len(book_suspicious)}",
            flush=True,
        )

    rows = dedupe_rows(rows, suspicious)
    write_outputs(args.output, rows, pages, suspicious)
    report = build_report(rows, pages, suspicious)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
