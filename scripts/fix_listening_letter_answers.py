import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "app" / "data" / "exams" / "rebuilt_final"
QUESTIONS_JSON = DATA_DIR / "cambridge12_20_questions.json"
QUESTIONS_CSV = DATA_DIR / "cambridge12_20_questions.csv"
QUESTIONS_NDJSON = DATA_DIR / "cambridge12_20_questions.ndjson"
REPORT_JSON = DATA_DIR / "cambridge12_20_report.json"
ANSWER_KEY_FILES = [
    ROOT / "app" / "data" / "exams" / "answer_keys_ocr_blocks" / "cambridge12_19_answer_keys_ocr_blocks.json",
    ROOT / "app" / "data" / "exams" / "answer_keys" / "cambridge12_20_answer_keys.json",
]
PDF_VERIFIED_ANSWERS = {
    (12, 1, "listening", 22): "C",
    (12, 3, "listening", 22): "E",
    (12, 4, "listening", 27): "E",
    (13, 4, "listening", 24): "C",
    (15, 1, "listening", 27): "C",
    (15, 2, "listening", 29): "H",
    (16, 1, "listening", 20): "A",
    (16, 1, "listening", 30): "G",
}

ALPHABET = "ABCDEFGHIJ"
LETTER_TYPES = {"matching", "map_labelling", "multiple_choice", "multi_select"}


def expected_letter_labels(text: str) -> tuple[set[str], str]:
    patterns = [
        r"\bA\s*[-–—]\s*([A-J])\b",
        r"\bA\s*,\s*B\s*(?:,\s*)?(?:or|and)?\s*([C-J])\b",
        r"letters?\s*,?\s*A\s*[-–—]\s*([A-J])\b",
        r"correct letter\s*,?\s*A\s*[-–—]\s*([A-J])\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, text or "", re.I)
        if match:
            end = match.group(1).upper()
            return set(ALPHABET[: ALPHABET.index(end) + 1]), f"A-{end}"
    return set(), ""


def standalone_letters(value: str) -> list[str]:
    return re.findall(r"\b[A-J]\b", (value or "").upper())


def embedded_letters(value: str, expected: set[str]) -> list[str]:
    compact = re.sub(r"[^A-J]", "", (value or "").upper())
    return [letter for letter in compact if letter in expected]


def valid_answer(row: dict, answer: str) -> bool:
    expected, _ = expected_letter_labels(f"{row.get('instruction') or ''}\n{row.get('question_text') or ''}")
    if not expected:
        return True

    qtype = (row.get("question_type") or "").lower()
    answer = (answer or "").strip().upper()
    letters = standalone_letters(answer)
    if qtype == "multi_select":
        return bool(letters) and all(letter in expected for letter in letters)
    return bool(re.fullmatch(r"[A-J]", answer)) and answer in expected


def normalize_noisy_answer(row: dict, answer: str) -> str:
    expected, _ = expected_letter_labels(f"{row.get('instruction') or ''}\n{row.get('question_text') or ''}")
    if not expected:
        return ""

    qtype = (row.get("question_type") or "").lower()
    if qtype == "multi_select":
        letters = standalone_letters(answer)
        if letters and all(letter in expected for letter in letters):
            return "IN EITHER ORDER " + " ".join(sorted(set(letters)))
        return ""

    answer = (answer or "").strip()
    if valid_answer(row, answer):
        return answer.upper()

    if re.fullmatch(r"[A-Za-z]{2,}", answer):
        return ""

    letters = embedded_letters(answer, expected)
    if letters and len(set(letters)) == 1 and len(answer) <= 8:
        return letters[0]
    return ""


def load_answer_key_sources() -> list[dict[tuple[int, int, str, int], str]]:
    sources = []
    for path in ANSWER_KEY_FILES:
        if not path.exists():
            continue
        rows = json.loads(path.read_text(encoding="utf-8"))
        index = {}
        for row in rows:
            module = str(row.get("module") or "").lower()
            if module != "listening":
                continue
            try:
                key = (int(row["book_no"]), int(row["test_no"]), module, int(row["question_no"]))
            except (KeyError, TypeError, ValueError):
                continue
            index[key] = str(row.get("answer") or "").strip()
        sources.append(index)
    return sources


def candidate_answer(row: dict, sources: list[dict[tuple[int, int, str, int], str]]) -> tuple[str, str]:
    key = (int(row["book_no"]), int(row["test_no"]), "listening", int(row["question_no"]))
    verified_answer = PDF_VERIFIED_ANSWERS.get(key)
    if verified_answer and valid_answer(row, verified_answer):
        return verified_answer, "pdf_verified"

    for source in sources:
        answer = source.get(key, "")
        if answer and valid_answer(row, answer):
            return answer, "answer_key"

    normalized = normalize_noisy_answer(row, str(row.get("answer") or ""))
    if normalized and valid_answer(row, normalized):
        return normalized, "ocr_normalized"

    return "", ""


def write_outputs(rows: list[dict]) -> None:
    QUESTIONS_JSON.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with QUESTIONS_NDJSON.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    fieldnames = list(rows[0].keys())
    with QUESTIONS_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    report = json.loads(REPORT_JSON.read_text(encoding="utf-8")) if REPORT_JSON.exists() else {}
    report["question_count"] = len(rows)
    report["has_answer_count"] = sum(1 for row in rows if row.get("has_answer"))
    REPORT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    rows = json.loads(QUESTIONS_JSON.read_text(encoding="utf-8"))
    sources = load_answer_key_sources()
    changes = []
    unresolved = []
    fixed_multi_groups = {}

    for row in rows:
        if row.get("module") != "listening":
            continue
        if (row.get("question_type") or "").lower() not in LETTER_TYPES:
            continue

        expected, label_range = expected_letter_labels(f"{row.get('instruction') or ''}\n{row.get('question_text') or ''}")
        current_answer = str(row.get("answer") or "")
        if expected and valid_answer(row, current_answer):
            if (row.get("question_type") or "").lower() == "multi_select" and "in either order" in current_answer.lower():
                fixed_multi_groups[
                    (
                        row["book_no"],
                        row["test_no"],
                        row.get("part_or_passage"),
                        row.get("instruction"),
                        row.get("question_text"),
                    )
                ] = current_answer
        if not expected or valid_answer(row, current_answer):
            continue

        replacement, reason = candidate_answer(row, sources)
        if replacement:
            old_answer = row.get("answer")
            row["answer"] = replacement
            row["has_answer"] = True
            if (row.get("question_type") or "").lower() == "multi_select" and "in either order" in replacement.lower():
                fixed_multi_groups[
                    (
                        row["book_no"],
                        row["test_no"],
                        row.get("part_or_passage"),
                        row.get("instruction"),
                        row.get("question_text"),
                    )
                ] = replacement
            changes.append(
                {
                    "book": row["book_no"],
                    "test": row["test_no"],
                    "question": row["question_no"],
                    "range": label_range,
                    "old": old_answer,
                    "new": replacement,
                    "reason": reason,
                }
            )
        else:
            unresolved.append(
                {
                    "book": row["book_no"],
                    "test": row["test_no"],
                    "question": row["question_no"],
                    "range": label_range,
                    "answer": row.get("answer"),
                }
            )

    still_unresolved = []
    for item in unresolved:
        row = next(
            row
            for row in rows
            if row.get("module") == "listening"
            and row.get("book_no") == item["book"]
            and row.get("test_no") == item["test"]
            and row.get("question_no") == item["question"]
        )
        group_answer = fixed_multi_groups.get(
            (
                row["book_no"],
                row["test_no"],
                row.get("part_or_passage"),
                row.get("instruction"),
                row.get("question_text"),
            )
        )
        if group_answer and not valid_answer(row, str(row.get("answer") or "")):
            old_answer = row.get("answer")
            row["answer"] = group_answer
            row["has_answer"] = True
            changes.append(
                {
                    "book": row["book_no"],
                    "test": row["test_no"],
                    "question": row["question_no"],
                    "range": item["range"],
                    "old": old_answer,
                    "new": group_answer,
                    "reason": "multi_select_group",
                }
            )
            continue
        still_unresolved.append(item)
    unresolved = still_unresolved

    write_outputs(rows)
    print(json.dumps({"changed": changes, "unresolved": unresolved}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
