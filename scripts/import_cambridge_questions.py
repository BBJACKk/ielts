import argparse
import json
import os
import sys
import zipfile
from fnmatch import fnmatch
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


DEFAULT_SOURCE = Path.home() / "Desktop" / "IELTS" / "out"
DEFAULT_DATABASE_URL = f"sqlite:///{(ROOT / 'ielts_ai_coach.db').as_posix()}"


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return database_url


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Import Cambridge IELTS question JSON files into exam_questions."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE,
        help=(
            "Folder or .zip containing cambridge*_questions.json files. "
            f"Default: {DEFAULT_SOURCE}"
        ),
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="Target SQLAlchemy database URL. Defaults to the project local SQLite database.",
    )
    parser.add_argument(
        "--use-env-database",
        action="store_true",
        help="Load .env and use DATABASE_URL as the target database.",
    )
    parser.add_argument(
        "--clear-existing",
        action="store_true",
        help="Delete existing exam_questions before importing.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Read and validate files without writing to the database.",
    )
    return parser.parse_args()


def get_database_url(args: argparse.Namespace) -> str:
    if args.database_url:
        return args.database_url

    if args.use_env_database:
        load_dotenv(ROOT / ".env")
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise RuntimeError("DATABASE_URL was not found in .env.")
        return database_url

    return DEFAULT_DATABASE_URL


def iter_question_payloads(source: Path) -> list[tuple[str, str]]:
    if not source.exists():
        raise FileNotFoundError(f"Source does not exist: {source}")

    if source.is_file() and source.suffix.lower() == ".zip":
        payloads: list[tuple[str, str]] = []
        with zipfile.ZipFile(source) as archive:
            names = sorted(
                name
                for name in archive.namelist()
                if fnmatch(Path(name).name, "cambridge*_questions.json")
            )
            for name in names:
                payloads.append((name, archive.read(name).decode("utf-8")))

        if not payloads:
            raise FileNotFoundError(
                f"No cambridge*_questions.json files found in zip: {source}"
            )
        return payloads

    if not source.is_dir():
        raise ValueError(f"Source must be a folder or .zip file: {source}")

    files = sorted(source.glob("cambridge*_questions.json"))
    if not files:
        raise FileNotFoundError(f"No cambridge*_questions.json files found in: {source}")
    return [(str(path), path.read_text(encoding="utf-8")) for path in files]


def as_text(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def load_rows(source: Path) -> list[dict]:
    rows: list[dict] = []
    seen_keys: set[tuple] = set()

    for name, text in iter_question_payloads(source):
        payload = json.loads(text)
        if not isinstance(payload, list):
            raise ValueError(f"{name} must contain a JSON array.")

        for row in payload:
            key = (
                row.get("book_no"),
                row.get("test_no"),
                row.get("module"),
                row.get("part_or_passage"),
                row.get("question_no"),
                row.get("question_type"),
            )
            if key in seen_keys:
                raise ValueError(f"Duplicate question key found: {key}")
            seen_keys.add(key)
            rows.append(row)

    return rows


def row_to_question(row: dict, question_model):
    answer = as_text(row.get("answer"))
    return question_model(
        book_no=int(row["book_no"]),
        test_no=int(row["test_no"]),
        module=str(row["module"]),
        part_or_passage=as_text(row.get("part_or_passage")),
        question_no=int(row["question_no"]),
        question_type=as_text(row.get("question_type")),
        instruction=as_text(row.get("instruction")),
        question_text=as_text(row.get("question_text")) or "",
        options=as_text(row.get("options")),
        answer=answer,
        has_answer=bool(answer),
        source_page=row.get("source_page"),
        source_file=as_text(row.get("source_file")),
    )


def upsert_question(session, incoming, question_model) -> str:
    existing = session.execute(
        select(question_model).where(
            question_model.book_no == incoming.book_no,
            question_model.test_no == incoming.test_no,
            question_model.module == incoming.module,
            question_model.part_or_passage == incoming.part_or_passage,
            question_model.question_no == incoming.question_no,
            question_model.question_type == incoming.question_type,
        )
    ).scalar_one_or_none()

    if existing is None:
        session.add(incoming)
        return "inserted"

    existing.instruction = incoming.instruction
    existing.question_text = incoming.question_text
    existing.options = incoming.options
    existing.answer = incoming.answer
    existing.has_answer = incoming.has_answer
    existing.source_page = incoming.source_page
    existing.source_file = incoming.source_file
    return "updated"


def summarize(rows: list[dict]) -> dict:
    modules: dict[str, int] = {}
    answered = 0
    for row in rows:
        module = str(row.get("module"))
        modules[module] = modules.get(module, 0) + 1
        if row.get("answer"):
            answered += 1
    return {"total": len(rows), "modules": modules, "answered": answered}


def main() -> None:
    args = parse_args()
    rows = load_rows(args.source)
    summary = summarize(rows)

    print(f"Loaded {summary['total']} questions from {args.source}")
    print(f"By module: {summary['modules']}")
    print(f"Rows with answer keys: {summary['answered']}")

    if args.dry_run:
        print("Dry run only; no database writes performed.")
        return

    database_url = normalize_database_url(get_database_url(args))
    os.environ["DATABASE_URL"] = database_url

    from app.database import Base  # noqa: WPS433
    from app.models.exam import ExamQuestion  # noqa: WPS433

    engine = create_engine(
        database_url,
        connect_args={
            "check_same_thread": False
        }
        if database_url.startswith("sqlite")
        else {},
    )
    Base.metadata.create_all(bind=engine, tables=[ExamQuestion.__table__])

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    with SessionLocal() as session:
        if args.clear_existing:
            session.execute(delete(ExamQuestion))

        stats = {"inserted": 0, "updated": 0}
        for row in rows:
            status = upsert_question(
                session,
                row_to_question(row, ExamQuestion),
                ExamQuestion,
            )
            stats[status] += 1

        session.commit()

    print(f"Import complete: {stats['inserted']} inserted, {stats['updated']} updated.")


if __name__ == "__main__":
    main()
