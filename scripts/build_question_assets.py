import argparse
import json
import re
from pathlib import Path

import fitz
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = Path.home() / "Desktop" / "IELTS"
DEFAULT_QUESTIONS = ROOT / "app" / "data" / "exams" / "rebuilt_final" / "cambridge12_20_questions.json"
DEFAULT_OUTPUT_DIR = ROOT / "app" / "data" / "exams" / "assets"
DEFAULT_MANIFEST = DEFAULT_OUTPUT_DIR / "question_assets.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render image assets for visual IELTS questions.")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--scale", type=float, default=2.0)
    parser.add_argument("--quality", type=int, default=84)
    return parser.parse_args()


def source_for_book(source: Path, book_no: int, source_file: str | None) -> Path:
    candidates: list[Path] = []
    if source_file:
        source_file = Path(source_file).name
        candidates.extend(
            [
                source / source_file,
                Path.home() / "Desktop" / source_file,
                ROOT / source_file,
            ]
        )
    candidates.extend(
        [
            source / f"Cambridge-IELTS-{book_no}.pdf",
            source / f"Cambridge IELTS {book_no}.pdf",
            source / f"Cambridge {book_no}.pdf",
        ]
    )
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(f"Cannot find source PDF for Cambridge {book_no}: {candidates[0]}")


def safe_slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def render_page(pdf_path: Path, page_no: int, output_path: Path, *, scale: float, quality: int) -> None:
    doc = fitz.open(pdf_path)
    try:
        page = doc[page_no - 1]
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        image.save(output_path, format="JPEG", quality=quality, optimize=True)
    finally:
        doc.close()


VISUAL_QUESTION_TYPES = {"matching", "map_labelling", "multiple_choice", "multi_select"}


def group_visual_questions(rows: list[dict]) -> list[dict]:
    groups: dict[tuple[int, int, str, int, str], dict] = {}
    for row in rows:
        if row.get("question_type") not in VISUAL_QUESTION_TYPES:
            continue
        source_page = row.get("source_page")
        if not source_page:
            continue
        key = (
            int(row["book_no"]),
            int(row["test_no"]),
            str(row["module"]),
            int(source_page),
            str(row.get("source_file") or ""),
        )
        item = groups.setdefault(
            key,
            {
                "book_no": int(row["book_no"]),
                "test_no": int(row["test_no"]),
                "module": str(row["module"]),
                "question_type": "visual_question_page",
                "question_start": int(row["question_no"]),
                "question_end": int(row["question_no"]),
                "source_page": int(source_page),
                "source_file": Path(str(row.get("source_file"))).name if row.get("source_file") else None,
            },
        )
        item["question_start"] = min(item["question_start"], int(row["question_no"]))
        item["question_end"] = max(item["question_end"], int(row["question_no"]))
    return [groups[key] for key in sorted(groups)]


def main() -> None:
    args = parse_args()
    rows = json.loads(args.questions.read_text(encoding="utf-8"))
    args.output_dir.mkdir(parents=True, exist_ok=True)

    manifest = []
    for group in group_visual_questions(rows):
        book_no = group["book_no"]
        test_no = group["test_no"]
        start = group["question_start"]
        end = group["question_end"]
        source_page = group["source_page"]
        pdf_path = source_for_book(args.source, book_no, group.get("source_file"))
        file_name = (
            f"cambridge{book_no}_test{test_no}_{group['module']}"
            f"_page{source_page}_q{start}_{end}_{safe_slug(group['question_type'])}.jpg"
        )
        output_path = args.output_dir / file_name
        render_page(pdf_path, source_page, output_path, scale=args.scale, quality=args.quality)
        manifest.append(
            {
                **group,
                "file_name": file_name,
                "url": f"/exam/assets/{file_name}",
            }
        )
        print(f"Rendered {file_name} from {pdf_path.name} page {source_page}")

    args.manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"assets": len(manifest), "manifest": str(args.manifest)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
