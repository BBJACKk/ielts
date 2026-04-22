import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FINAL_DIR = ROOT / "app" / "data" / "exams" / "rebuilt_final"
FINAL_JSON = FINAL_DIR / "cambridge12_20_questions.json"
LOCAL_SCAN_JSON = ROOT / "app" / "data" / "exams" / "rebuilt" / "cambridge12_20_questions.json"
LATEST_SCAN_JSON = ROOT / "app" / "data" / "exams" / "rebuilt_latest_full" / "cambridge12_20_questions.json"
SCAN_JSONS = (LOCAL_SCAN_JSON, LATEST_SCAN_JSON)
NON_TASK_TYPES = {None, "", "unknown", "question_group", "reading_passage_context"}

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


def normalized_scan_key(row: dict) -> tuple[int, int, str, int]:
    book_no, test_no, module, question_no = row_key(row)
    if book_no == 12 and test_no in {5, 6, 7, 8}:
        test_no -= 4
    return (book_no, test_no, module, question_no)


def is_group_shell(text: str) -> bool:
    return bool(re.fullmatch(r"questions?\s+\d+\s*(?:-|–|—|一|to)\s*\d+", text.strip(), flags=re.I))


def has_task_signal(text: str) -> bool:
    low = text.lower()
    return bool(
        "choose the correct letter" in low
        or "choose the correct answer" in low
        or "choose four answers from the box" in low
        or "choose five answers from the box" in low
        or "each of the following" in low and "write the correct letter" in low
        or "complete the notes" in low
        or "complete the table" in low
        or "complete the summary" in low
        or "complete the sentences" in low
        or "which section contains" in low
        or "which paragraph contains" in low
        or "answer the questions below" in low
        or "true, false, not given" in low
        or "yes, no, not given" in low
        or re.search(r"\bA\s+[^\n]+\nB\s+[^\n]+", text)
    )


def candidate_quality(row: dict) -> int:
    text = polish_text(row.get("question_text"))
    qtype = row.get("question_type")
    score = min(len(text), 2200) // 4 - noise_score(text) * 4
    if qtype not in NON_TASK_TYPES:
        score += 500
    if has_task_signal(text):
        score += 350
    if re.search(r"\bA\s+[^\n]+\nB\s+[^\n]+(?:\nC\s+[^\n]+)?", text):
        score += 120
    if is_group_shell(text):
        score -= 1200
    if qtype == "reading_passage_context":
        score -= 200
    return score


def load_local_scan_rows() -> dict[tuple[int, int, str, int], dict]:
    best: dict[tuple[int, int, str, int], dict] = {}
    for path in SCAN_JSONS:
        if not path.exists():
            continue
        for row in json.loads(path.read_text(encoding="utf-8")):
            key = normalized_scan_key(row)
            if key not in best or candidate_quality(row) > candidate_quality(best[key]):
                best[key] = row
    return best


def choose_question_text(current: dict, candidate: dict | None) -> tuple[str, bool]:
    current_text = polish_text(current.get("question_text"))
    if candidate is None:
        return current_text, False

    candidate_text = polish_text(candidate.get("question_text"))
    if not candidate_text:
        return current_text, False

    current_is_weak = (
        current.get("question_type") in {"unknown", "question_group"}
        or is_group_shell(current_text)
        or (len(current_text) < 120 and not has_task_signal(current_text))
    )
    candidate_is_useful = (
        len(candidate_text) > len(current_text) + 40
        and not is_group_shell(candidate_text)
        and (has_task_signal(candidate_text) or candidate.get("question_type") not in NON_TASK_TYPES)
    )

    if candidate_is_useful and (current_is_weak or candidate_quality(candidate) > candidate_quality(current) + 80):
        return candidate_text, True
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


def refine_question_type(current_type: str | None, text: str) -> str | None:
    low = text.lower()
    if (
        re.search(r"\bchoose\s+(?:four|five|six|seven|eight|nine)\s+answers?\s+from\s+the\s+box\b", low)
        or ("each of the following" in low and "write the correct letter" in low and "next to" in low)
    ):
        return "matching"
    if "which section contains" in low or "which paragraph contains" in low:
        return "matching_information"
    if "answer the questions below" in low and "no more than" in low:
        return "short_answer"
    if "complete each sentence with the correct ending" in low:
        return "sentence_completion"
    if "choose the correct heading" in low or "list of headings" in low:
        return "matching_headings"
    if "label the map" in low or "label the plan" in low:
        return "map_labelling"
    if (
        "choose the correct letter" in low
        or re.search(r"\bchoose\s+(?:the\s+)?correct\s+(?:answer|option)\b", low)
        or re.search(r"\bwrite\s+the\s+correct\s+letter,\s*[a-d](?:,|\s+or|-)", low)
    ):
        return "multiple_choice"
    if re.search(r"\bchoose\s+(?:two|three|four|five|six)\s+letters?\b", low) or re.search(
        r"\bwhich\s+(?:two|three|four|five|six)\b", low
    ):
        return "multi_select"
    if "complete the flow-chart" in low or "complete the flow chart" in low:
        return "flow_chart_completion"
    if "complete the form" in low:
        return "form_completion"
    if "complete the table" in low or ("events in the history" in low and re.search(r"\b\d{4}\b", text)):
        return "table_completion"
    if "complete the notes" in low or "complete the note" in low:
        return "note_completion"
    if "complete the summary" in low:
        return "summary_completion"
    if "complete the sentences" in low:
        return "sentence_completion"
    if (
        "which are based on reading" in low
        or re.search(r"\bquestions?\s+\d+\s*[-–—]\s*\d+,\s*which are based", low)
        or re.search(r"\bbase\s*d\s+on\s+reading passage", low)
        or (current_type == "unknown" and len(text) > 1000 and re.search(r"\nA\b|\sA\s", text))
    ):
        return "reading_passage_context"
    if re.fullmatch(r"questions?\s+\d+\s*[-–—]\s*\d+", low, flags=re.I) or (
        current_type == "unknown" and low.startswith("questions ") and len(text) < 100
    ):
        return "question_group"
    if current_type == "unknown":
        return current_type
    return current_type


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
        row["question_type"] = refine_question_type(row.get("question_type"), text)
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
