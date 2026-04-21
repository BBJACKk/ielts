import io
from pathlib import Path

TECHNIQUE_PDFS = [
    {
        "id": "speaking_examples_1000",
        "title": "\u96c5\u601d\u53e3\u8bed\u793a\u4f8b\u56de\u7b541000\u53e5",
        "download_name": "speaking_examples_1000.pdf",
        "category": "Speaking",
        "description": "\u53e3\u8bed\u793a\u4f8b\u56de\u7b54\u7d20\u6750\uff0c\u53ef\u76f4\u63a5\u7ffb\u9605\u548c\u4eff\u5199\u3002",
        "path": Path.home() / "Desktop" / "IELTS" / "\u96c5\u601d\u53e3\u8bed\u793a\u4f8b\u56de\u7b541000\u53e5.pdf",
    },
    {
        "id": "sentence_vocab_100",
        "title": "7000\u96c5\u601d\u8bcd\u6c47\u7528100\u4e2a\u53e5\u5b50\u8bb0\u5b8c",
        "download_name": "sentence_vocab_100.pdf",
        "category": "Vocabulary",
        "description": "\u7528\u53e5\u5b50\u8bb0\u8bcd\u6c47\uff0c\u9002\u5408\u9605\u8bfb\u3001\u5199\u4f5c\u548c\u53e3\u8bed\u79ef\u7d2f\u3002",
        "path": Path.home() / "Desktop" / "IELTS" / "7000\u96c5\u601d\u8bcd\u6c47\u7528100\u4e2a\u53e5\u5b50\u8bb0\u5b8c.pdf",
    },
    {
        "id": "vocabulary_bible",
        "title": "\u96c5\u601d\u8bcd\u6c47\u771f\u7ecf",
        "download_name": "vocabulary_bible.pdf",
        "category": "Vocabulary",
        "description": "\u96c5\u601d\u6838\u5fc3\u8bcd\u6c47\u8d44\u6599\u3002",
        "path": Path.home() / "Desktop" / "IELTS" / "\u96c5\u601d\u8bcd\u6c47\u771f\u7ecf.pdf",
    },
    {
        "id": "grammar_lessons_full",
        "title": "\u96c5\u601d\u57fa\u7840\u8bed\u6cd5\u914d\u5957\u8bfe\u7a0b\u8bb2\u4e49",
        "download_name": "grammar_lessons_full.pdf",
        "category": "Grammar",
        "description": "\u8bed\u6cd5\u8bfe\u7a0b\u8bb2\u4e49\uff0c\u53ef\u4f5c\u4e3a\u57fa\u7840\u8bed\u6cd5\u590d\u4e60\u8d44\u6599\u3002",
        "path": Path.home() / "Desktop" / "IELTS" / "\u96c5\u601d\u57fa\u7840\u8bed\u6cd5\u914d\u5957\u8bfe\u7a0b\u8bb2\u4e49.pdf",
    },
]


def get_technique_item(source_id: str) -> dict | None:
    for item in TECHNIQUE_PDFS:
        if item["id"] == source_id:
            return item
    return None


def get_page_count(path: Path) -> int:
    if not path.exists():
        return 0
    import fitz

    with fitz.open(path) as doc:
        return len(doc)


def list_technique_pdfs() -> list[dict]:
    rows = []
    for item in TECHNIQUE_PDFS:
        path = item["path"]
        rows.append(
            {
                "id": item["id"],
                "title": item["title"],
                "category": item["category"],
                "description": item["description"],
                "file_name": path.name,
                "download_name": item["download_name"],
                "exists": path.exists(),
                "size": path.stat().st_size if path.exists() else 0,
                "page_count": get_page_count(path),
                "view_url": f"/techniques/pdfs/{item['id']}",
                "page_url": f"/techniques/pdfs/{item['id']}/pages/1",
            }
        )
    return rows


def get_technique_pdf(source_id: str) -> tuple[Path, str] | None:
    item = get_technique_item(source_id)
    if item is None:
        return None
    path = item["path"]
    return (path, item["download_name"]) if path.exists() else None


def render_technique_page(source_id: str, page_no: int, zoom: float = 1.7) -> bytes | None:
    item = get_technique_item(source_id)
    if item is None:
        return None
    path = item["path"]
    if not path.exists() or page_no < 1:
        return None
    import fitz

    with fitz.open(path) as doc:
        if page_no > len(doc):
            return None
        page = doc[page_no - 1]
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
        return pix.tobytes("png")
