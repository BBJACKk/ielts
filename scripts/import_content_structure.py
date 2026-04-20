import argparse
import json
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = Path.home() / "Desktop" / "ielts_content_structure_json.zip"
DEFAULT_TARGET = ROOT / "app" / "data" / "knowledge"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Import IELTS content-structure JSON files into app/data/knowledge."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE,
        help=f"Source .zip file. Default: {DEFAULT_SOURCE}",
    )
    parser.add_argument(
        "--target",
        type=Path,
        default=DEFAULT_TARGET,
        help=f"Target knowledge folder. Default: {DEFAULT_TARGET}",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate the zip without writing files.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.source.exists():
        raise FileNotFoundError(f"Source zip does not exist: {args.source}")

    with zipfile.ZipFile(args.source) as archive:
        names = sorted(
            name
            for name in archive.namelist()
            if name.lower().endswith(".json") and Path(name).name != "manifest.json"
        )
        if not names:
            raise FileNotFoundError(f"No importable JSON files found in: {args.source}")

        validated: list[tuple[str, str]] = []
        for name in names:
            content = archive.read(name).decode("utf-8")
            json.loads(content)
            validated.append((Path(name).name, content))

    print(f"Validated {len(validated)} JSON knowledge files from {args.source}")

    if args.dry_run:
        print("Dry run only; no files written.")
        return

    args.target.mkdir(parents=True, exist_ok=True)
    for filename, content in validated:
        target_path = args.target / filename
        target_path.write_text(content, encoding="utf-8")
        print(f"Wrote {target_path}")


if __name__ == "__main__":
    main()
