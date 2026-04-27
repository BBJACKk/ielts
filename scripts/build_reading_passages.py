import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.rebuild_cambridge_question_bank import (  # noqa: E402
    book_no_from_path,
    clean_text,
    extract_page_texts,
    find_book_sources,
    parse_books,
    update_test_no,
)

DEFAULT_SOURCE = Path.home() / "Desktop" / "IELTS"
DEFAULT_OUTPUT = ROOT / "app" / "data" / "exams" / "rebuilt_final" / "cambridge12_20_reading_passages.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract Cambridge IELTS reading passages from source PDFs.")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--books", default="12-20")
    parser.add_argument("--ocr-dpi-scale", type=float, default=2.5)
    parser.add_argument("--min-text-chars", type=int, default=999999)
    return parser.parse_args()


def find_sources(source: Path, books: set[int]) -> list[Path]:
    paths = []
    for book_no in sorted(books):
        if book_no == 12:
            preferred = Path.home() / "Desktop" / "Cambridge-Practice-Tests-for-IELTS-12.pdf"
            if preferred.exists():
                paths.append(preferred)
                continue
        paths.extend(find_book_sources(source, {book_no}))
    return paths


def normalize_test_no(book_no: int, test_no: int | None) -> int | None:
    if test_no is None:
        return None
    if book_no == 12 and test_no in {5, 6, 7, 8}:
        return test_no - 4
    return test_no


def normalize_passage_text(text: str) -> str:
    text = clean_text(text)
    text = re.sub(r"\bTest\s+\d+\b", "", text, flags=re.I)
    text = re.sub(r"\bREADING\b", "", text, flags=re.I)
    text = re.sub(r"\bREADING PASSAGE\s+[1-3]\b", "", text, flags=re.I)
    text = re.sub(
        r"You should spend about 20 minutes on Questions?[^.]+\.",
        "",
        text,
        flags=re.I | re.S,
    )
    text = re.sub(r"\n?\s*\d{1,3}\s*$", "", text.strip())
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def first_question_index(text: str) -> int | None:
    matches = [
        match.start()
        for match in re.finditer(r"\bQuestions?\s+\d{1,2}(?:\s*(?:-|–|—|and|&|to)\s*\d{1,2})?", text, flags=re.I)
    ]
    return min(matches) if matches else None


def passage_marker(text: str) -> tuple[int, int] | None:
    match = re.search(r"\bREADING PASSAGE\s+([1-3])\b", text, flags=re.I)
    if not match:
        return None
    return int(match.group(1)), match.end()


def extract_passages_from_source(source: Path, *, min_text_chars: int, ocr_dpi_scale: float) -> list[dict]:
    book_no = book_no_from_path(source)
    pages = extract_page_texts(source, min_text_chars=min_text_chars, ocr_dpi_scale=ocr_dpi_scale)

    passages: dict[tuple[int, int, int], dict] = {}
    current_test: int | None = None
    current_passage: int | None = None
    buffer: list[str] = []
    start_page: int | None = None

    def flush() -> None:
        nonlocal buffer, start_page, current_passage
        test_no = normalize_test_no(book_no, current_test)
        if test_no is None or test_no not in {1, 2, 3, 4} or current_passage is None or not buffer:
            buffer = []
            start_page = None
            return
        text = normalize_passage_text("\n\n".join(buffer))
        if len(text) < 300:
            buffer = []
            start_page = None
            return
        key = (book_no, test_no, current_passage)
        existing = passages.get(key)
        item = {
            "book_no": book_no,
            "test_no": test_no,
            "passage_no": current_passage,
            "title": first_title(text),
            "passage_text": text,
            "source_page": start_page,
            "source_file": source.name,
        }
        if existing is None or len(item["passage_text"]) > len(existing["passage_text"]):
            passages[key] = item
        buffer = []
        start_page = None

    for page in pages:
        current_test = update_test_no(page.text, current_test)
        marker = passage_marker(page.text)
        if marker:
            flush()
            current_passage, marker_end = marker
            start_page = page.page_no
            tail = page.text[marker_end:]
            intro = re.search(r"Passage\s+[1-3]\s+below\.", tail, flags=re.I)
            if intro:
                tail = tail[intro.end() :]
            elif re.search(r"Passage\s+[1-3]\s+on\s+pages?", tail, flags=re.I):
                continue
            question_index = first_question_index(tail)
            if question_index is not None:
                before_questions = tail[:question_index]
                if len(before_questions.strip()) > 500:
                    buffer.append(before_questions)
                continue
            buffer.append(tail)
            continue

        if current_passage is None:
            continue

        question_index = first_question_index(page.text)
        if question_index is not None:
            before_questions = page.text[:question_index]
            if len(before_questions.strip()) > 500:
                buffer.append(before_questions)
            flush()
            current_passage = None
            continue

        if "answer key" in page.text.lower() or "audioscript" in page.text.lower():
            flush()
            current_passage = None
            continue

        buffer.append(page.text)

    flush()
    return [passages[key] for key in sorted(passages)]


def first_title(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return "Reading Passage"
    for line in lines[:6]:
        if 4 <= len(line) <= 120 and not line.endswith("."):
            return line
    return lines[0][:120]


def main() -> None:
    args = parse_args()
    rows: list[dict] = []
    for source in find_sources(args.source, parse_books(args.books)):
        print(f"Extracting passages from {source} ...", flush=True)
        rows.extend(
            extract_passages_from_source(
                source,
                min_text_chars=args.min_text_chars,
                ocr_dpi_scale=args.ocr_dpi_scale,
            )
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"passages": len(rows), "output": str(args.output)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
