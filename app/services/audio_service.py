import re
from pathlib import Path

AUDIO_ROOT = Path.home() / "Desktop" / "IELTS" / "Audio"


def public_test_no(book_no: int, raw_test_no: int) -> int:
    if book_no == 12 and 5 <= raw_test_no <= 8:
        return raw_test_no - 4
    return raw_test_no


def find_book_audio_dir(book_no: int) -> Path | None:
    if not AUDIO_ROOT.exists():
        return None
    matches = [
        path
        for path in AUDIO_ROOT.iterdir()
        if path.is_dir() and f"cambridge {book_no}" in path.name.lower()
    ]
    return matches[0] if matches else None


def infer_track_from_name(book_no: int, path: Path) -> tuple[int, int] | None:
    name = path.name
    low = name.lower()

    patterns = [
        rf"c{book_no}\s*t\s*(\d+)\s*s\s*(\d+)",
        rf"ielts{book_no}[_-]?test\s*(\d+)[_-]?audio\s*(\d+)",
        rf"elt_ielts{book_no}_t(\d+)_audio(\d+)",
        rf"\b{book_no}-(\d+)-(\d+)\b",
        r"\bt\s*(\d+)\s*p\s*(\d+)\b",
        r"\btest\s*(\d+),?\s*part\s*(\d+)\b",
        r"\btest\s*(\d+)[_\s-]+0?(\d+)\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, low, flags=re.I)
        if match:
            return public_test_no(book_no, int(match.group(1))), int(match.group(2))

    full_test = re.search(r"listening\s+test\s*(\d+)", low, flags=re.I)
    if full_test:
        return public_test_no(book_no, int(full_test.group(1))), 0

    return None


def track_label(part_no: int) -> str:
    return "Full test audio" if part_no == 0 else f"Part {part_no}"


def list_audio_tracks(book_no: int, test_no: int | None = None) -> list[dict]:
    book_dir = find_book_audio_dir(book_no)
    if book_dir is None:
        return []

    candidates: list[tuple[int, int, Path]] = []
    track_files = sorted(book_dir.rglob("*.mp3"), key=lambda path: str(path).lower())

    if book_no == 13:
        cd_tracks = [
            path
            for path in track_files
            if re.search(r"track[_\s-]?\d+", path.name, flags=re.I)
        ]
        if cd_tracks:
            for index, path in enumerate(cd_tracks):
                inferred_test = index // 4 + 1
                inferred_part = index % 4 + 1
                candidates.append((inferred_test, inferred_part, path))

    for path in track_files:
        inferred = infer_track_from_name(book_no, path)
        if inferred:
            candidates.append((inferred[0], inferred[1], path))

    seen: set[tuple[int, int, str]] = set()
    rows = []
    for inferred_test, part_no, path in candidates:
        if test_no is not None and inferred_test != test_no:
            continue
        key = (inferred_test, part_no, str(path).lower())
        if key in seen:
            continue
        seen.add(key)
        rows.append(
            {
                "book_no": book_no,
                "test_no": inferred_test,
                "part_no": part_no,
                "label": track_label(part_no),
                "url": f"/exam/audio/{book_no}/{inferred_test}/{part_no}",
                "file_name": path.name,
                "file_path": str(path),
            }
        )

    return sorted(rows, key=lambda item: (item["test_no"], item["part_no"], item["file_name"]))


def find_audio_file(book_no: int, test_no: int, part_no: int) -> Path | None:
    tracks = list_audio_tracks(book_no, test_no)
    for track in tracks:
        if track["part_no"] == part_no:
            return Path(track["file_path"])
    return None
