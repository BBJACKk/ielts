import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FINAL_DIR = ROOT / "app" / "data" / "exams" / "rebuilt_final"
FINAL_JSON = FINAL_DIR / "cambridge12_20_questions.json"
LOCAL_SCAN_JSON = ROOT / "app" / "data" / "exams" / "rebuilt" / "cambridge12_20_questions.json"

BAD_MARKERS = (
    "©",
    "¢",
    "鈥",
    "涓",
    "闃",
    "绛",
    "鐨",
    "鎬",
    "issc",
    "sunun",
    "osc",
    "ecees",
    ">/@",
    "cass",
    "SOONM",
    "Qorx",
)


def row_key(row: dict) -> tuple[int, int, str, int]:
    return (
        int(row["book_no"]),
        int(row["test_no"]),
        str(row["module"]),
        int(row["question_no"]),
    )


def noise_score(text: str | None) -> int:
    if not text:
        return 1000
    score = 0
    for marker in BAD_MARKERS:
        score += text.count(marker) * 20
    score += len(re.findall(r"[^\x09\x0a\x0d\x20-\x7e\u00a0-\u024f\u2010-\u2027\u20ac\ufffd]", text)) * 8
    score += len(re.findall(r"\b[a-z]{7,}\b", text.lower())) * 2
    score += len(re.findall(r"(?:\.{3,}|_{3,}|o{3,}|c{3,})", text.lower())) * 2
    score += len(re.findall(r"\bp\.\s*\d+\b", text.lower())) * 6
    return score


def normalize_line(line: str) -> str:
    line = line.replace("\u00a0", " ")
    line = line.replace("–", "-").replace("—", "-")
    line = line.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    line = re.sub(r"^[©¢]\s*(?:[-=]\s*)?", "• ", line.strip())
    line = re.sub(r"^e\s+(?:[-=]\s*)?", "• ", line, flags=re.I)
    line = re.sub(r"^\s*[-−]\s+", "  - ", line)
    line = re.sub(r"\s+", " ", line)
    line = re.sub(r"\s+([,.;:])", r"\1", line)
    line = re.sub(r"\bQuestions?\s+(\d+)\s*[-–—]\s*(\d+)\b", r"Questions \1-\2", line, flags=re.I)
    line = re.sub(r"\bReading Passage\s+([1-3])\b", r"Reading Passage \1", line, flags=re.I)
    line = re.sub(r"\b(?:Listeningitest|Listening test)\s+audio\)?", "", line, flags=re.I)
    line = re.sub(r"\b\d+\s*[>/@|]+\s*p\.\s*\d+.*$", "", line, flags=re.I)
    line = re.sub(r"\bp\.\s*\d+\b", "", line, flags=re.I)
    line = re.sub(r"\s{2,}", " ", line).strip()
    return line


def is_footer_or_noise(line: str) -> bool:
    compact = line.strip()
    if not compact:
        return False
    low = compact.lower()
    if "listening test audio" in low or "listeningitest audio" in low:
        return True
    if re.fullmatch(r"[\d\s>/@|{}()[\].,;:p-]+", compact) and "p" in low:
        return True
    if sum(compact.count(marker) for marker in ("©", "¢", ">/@", "鈥")):
        return True
    if len(compact) <= 4 and re.search(r"[>/@|{}]", compact):
        return True
    return False


def polish_text(text: str | None) -> str:
    if not text:
        return ""

    lines: list[str] = []
    previous_blank = False
    for raw_line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        raw_line = raw_line.strip()
        if is_footer_or_noise(raw_line):
            continue
        line = normalize_line(raw_line)
        if not line:
            if not previous_blank and lines:
                lines.append("")
            previous_blank = True
            continue
        if is_footer_or_noise(line):
            continue
        lines.append(line)
        previous_blank = False

    cleaned = "\n".join(lines).strip()
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned


def load_local_scan_rows() -> dict[tuple[int, int, str, int], dict]:
    if not LOCAL_SCAN_JSON.exists():
        return {}
    rows = json.loads(LOCAL_SCAN_JSON.read_text(encoding="utf-8"))
    return {row_key(row): row for row in rows}


def choose_question_text(current: dict, candidate: dict | None) -> tuple[str, bool]:
    current_text = polish_text(current.get("question_text"))
    if candidate is None:
        return current_text, False

    candidate_text = polish_text(candidate.get("question_text"))
    if not candidate_text:
        return current_text, False

    if noise_score(candidate_text) + 5 < noise_score(current_text):
        return candidate_text, True
    return current_text, False


def first_instruction(text: str) -> str | None:
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return None
    instruction_lines = []
    for line in lines[1:5]:
        instruction_lines.append(line)
        if line.endswith("."):
            break
    return " ".join(instruction_lines).strip() or None


def write_outputs(rows: list[dict]) -> None:
    FINAL_JSON.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    (FINAL_DIR / "cambridge12_20_questions.ndjson").write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )

    fields = list(rows[0].keys()) if rows else []
    with (FINAL_DIR / "cambridge12_20_questions.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    by_book: dict[str, int] = {}
    by_book_module: dict[str, int] = {}
    for row in rows:
        by_book[str(row["book_no"])] = by_book.get(str(row["book_no"]), 0) + 1
        key = f'{row["book_no"]}:{row["module"]}'
        by_book_module[key] = by_book_module.get(key, 0) + 1

    report = {
        "total_questions": len(rows),
        "by_book": by_book,
        "by_book_module": by_book_module,
        "snapshot": "polished PDF export",
    }
    (FINAL_DIR / "cambridge12_20_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def main() -> None:
    rows = json.loads(FINAL_JSON.read_text(encoding="utf-8"))
    local_scan = load_local_scan_rows()
    stats = {
        "rows": len(rows),
        "replaced_from_cleaner_local_scan": 0,
        "polished_rows": 0,
        "remaining_noisy_rows": 0,
    }

    for row in rows:
        key = row_key(row)
        original_text = row.get("question_text") or ""
        text, replaced = choose_question_text(row, local_scan.get(key))
        if replaced:
            stats["replaced_from_cleaner_local_scan"] += 1
        if text != original_text:
            stats["polished_rows"] += 1
        row["question_text"] = text
        row["instruction"] = first_instruction(text) or polish_text(row.get("instruction"))
        row["has_answer"] = bool(row.get("answer"))
        if noise_score(text) >= 20:
            stats["remaining_noisy_rows"] += 1

    rows.sort(
        key=lambda row: (
            int(row["book_no"]),
            int(row["test_no"]),
            str(row["module"]),
            str(row.get("part_or_passage") or ""),
            int(row["question_no"]),
        )
    )
    write_outputs(rows)
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
