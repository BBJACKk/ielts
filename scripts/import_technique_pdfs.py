import argparse
import io
import json
import re
import sys
from pathlib import Path

import fitz
import pytesseract
from PIL import Image
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = Path.home() / "Desktop"
DEFAULT_TARGET = ROOT / "app" / "data" / "knowledge"

SOURCES = [
    {
        "filename": "雅思口语示例回答1000句.pdf",
        "collection": "speaking_examples_1000",
        "title": "雅思口语示例回答1000句",
        "category": "speaking",
        "module": "speaking",
    },
    {
        "filename": "7000雅思词汇用100个句子记完.pdf",
        "collection": "sentence_vocab_100",
        "title": "7000雅思词汇用100个句子记完",
        "category": "sentence_vocab",
        "module": "reading_writing",
    },
    {
        "filename": "雅思词汇真经.pdf",
        "collection": "vocabulary_bible",
        "title": "雅思词汇真经",
        "category": "vocabulary",
        "module": "reading_writing_speaking",
    },
    {
        "filename": "雅思基础语法配套课程讲义.pdf",
        "collection": "grammar_lessons_full",
        "title": "雅思基础语法配套课程讲义",
        "category": "grammar",
        "module": "general",
    },
]

OCR_LANG = "eng"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Import IELTS technique PDFs into app/data/knowledge JSON files."
    )
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET)
    parser.add_argument("--ocr-dpi-scale", type=float, default=2.0)
    parser.add_argument("--min-text-chars", type=int, default=80)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def extract_pdf_text(path: Path, min_text_chars: int, ocr_dpi_scale: float) -> tuple[list[dict], dict]:
    reader = PdfReader(str(path))
    fitz_doc = fitz.open(str(path))
    pages = []
    ocr_pages = 0
    pypdf_pages = 0

    for idx, page in enumerate(reader.pages):
        page_no = idx + 1
        method = "pypdf"
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""

        if len(text.strip()) < min_text_chars:
            method = "ocr"
            text = ocr_page(fitz_doc[idx], ocr_dpi_scale)

        text = clean_text(text)
        if method == "ocr":
            ocr_pages += 1
        else:
            pypdf_pages += 1

        pages.append({"page_no": page_no, "method": method, "text": text})

    return pages, {
        "page_count": len(reader.pages),
        "ocr_pages": ocr_pages,
        "pypdf_pages": pypdf_pages,
    }


def ocr_page(page, scale: float) -> str:
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
    image = Image.open(io.BytesIO(pix.tobytes("png")))
    return pytesseract.image_to_string(image, lang=OCR_LANG)


def clean_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_pages(source: dict, pages: list[dict], chunk_chars: int = 1800) -> list[dict]:
    chunks = []
    buffer = ""
    start_page = None
    chunk_no = 1

    for page in pages:
        text = page["text"]
        if not text:
            continue
        if start_page is None:
            start_page = page["page_no"]
        candidate = f"{buffer}\n\n{text}".strip()
        if len(candidate) > chunk_chars and buffer:
            chunks.append(make_chunk(source, chunk_no, start_page, page["page_no"] - 1, buffer))
            chunk_no += 1
            start_page = page["page_no"]
            buffer = text
        else:
            buffer = candidate

    if buffer:
        end_page = pages[-1]["page_no"] if pages else start_page
        chunks.append(make_chunk(source, chunk_no, start_page or 1, end_page, buffer))

    return chunks


def make_chunk(source: dict, chunk_no: int, start_page: int, end_page: int, text: str) -> dict:
    title = f"{source['title']} p.{start_page}" if start_page == end_page else (
        f"{source['title']} p.{start_page}-{end_page}"
    )
    return {
        "id": f"{source['collection']}_{chunk_no:04d}",
        "title": title,
        "category": source["category"],
        "module": source["module"],
        "level": "reference",
        "tags": [source["title"], source["category"], source["module"]],
        "source_pages": [start_page, end_page],
        "text": text,
    }


def write_source(target: Path, source: dict, pages: list[dict], stats: dict) -> dict:
    chunks = chunk_pages(source, pages)
    payload = {
        "collection": source["collection"],
        "source_title": source["title"],
        "source_file": source["filename"],
        "language": "zh-CN/en",
        "category": source["category"],
        "module": source["module"],
        "total_pages": stats["page_count"],
        "total_chunks": len(chunks),
        "items": chunks,
    }
    out_path = target / f"{source['collection']}.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "title": source["title"],
        "collection": source["collection"],
        "category": source["category"],
        "module": source["module"],
        "filename": out_path.name,
        "chunks": len(chunks),
        **stats,
    }


def main() -> None:
    global OCR_LANG
    args = parse_args()
    args.target.mkdir(parents=True, exist_ok=True)
    langs = set(pytesseract.get_languages(config=""))
    if "chi_sim" in langs:
        OCR_LANG = "chi_sim+eng"

    manifest = []
    for source in SOURCES:
        path = args.source / source["filename"]
        if not path.exists():
            raise FileNotFoundError(path)

        print(f"Importing {path.name} ...", flush=True)
        pages, stats = extract_pdf_text(path, args.min_text_chars, args.ocr_dpi_scale)
        print(
            f"  pages={stats['page_count']} pypdf={stats['pypdf_pages']} ocr={stats['ocr_pages']}",
            flush=True,
        )
        if not args.dry_run:
            manifest.append(write_source(args.target, source, pages, stats))
        else:
            manifest.append({"title": source["title"], **stats})

    if not args.dry_run:
        (args.target / "technique_sources.json").write_text(
            json.dumps({"sources": manifest}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    print(json.dumps({"sources": manifest}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
