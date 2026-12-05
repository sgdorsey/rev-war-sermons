#!/usr/bin/env python3
"""
Combine per-page OCR text files into one file per preacher.

Input files are named  preachername_pagenumber.txt  (e.g. carmichael_01.txt).
All pages for the same preacher are joined in page order and written to
<output_dir>/<preachername>.txt.

Usage:
    python3 combine_sermon_pages.py                  # uses ./Ocr-results
    python3 combine_sermon_pages.py path/to/Ocr-results
    python3 combine_sermon_pages.py path/to/Ocr-results -o path/to/out
"""

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

# "carmichael_01.txt" -> preacher "carmichael", page "01".
# The page number is the part after the LAST underscore, so preacher names
# that contain underscores (e.g. "van_dyke_03.txt") still work.
PAGE_PATTERN = re.compile(r"^(?P<preacher>.+)_(?P<page>\d+)\.txt$", re.IGNORECASE)


def read_text(path: Path) -> str:
    """Read a text file, tolerating stray bytes from OCR output."""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")


def collect_pages(input_dir: Path) -> dict[str, list[tuple[int, Path]]]:
    """Group page files by preacher name, each list holding (page_number, path)."""
    groups: dict[str, list[tuple[int, Path]]] = defaultdict(list)
    skipped = []

    for path in input_dir.iterdir():
        if not path.is_file():
            continue
        match = PAGE_PATTERN.match(path.name)
        if not match:
            if path.suffix.lower() == ".txt":
                skipped.append(path.name)
            continue
        groups[match.group("preacher")].append((int(match.group("page")), path))

    if skipped:
        print(f"Skipped {len(skipped)} .txt file(s) not matching name_pagenumber.txt:")
        for name in sorted(skipped):
            print(f"  - {name}")

    return groups


def combine(input_dir: Path, output_dir: Path) -> None:
    groups = collect_pages(input_dir)
    if not groups:
        print(f"No matching page files found in {input_dir}", file=sys.stderr)
        sys.exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)

    for preacher in sorted(groups):
        pages = sorted(groups[preacher], key=lambda item: item[0])

        # Warn about duplicate page numbers (e.g. carmichael_03.txt and carmichael_3.txt).
        page_numbers = [num for num, _ in pages]
        duplicates = sorted({n for n in page_numbers if page_numbers.count(n) > 1})
        if duplicates:
            print(f"Warning: {preacher} has duplicate page number(s): {duplicates}")

        out_path = output_dir / f"{preacher}.txt"
        with out_path.open("w", encoding="utf-8", newline="\n") as out:
            for index, (page_num, path) in enumerate(pages):
                if index:
                    out.write("\n\n")
                out.write(f"--- Page {page_num} ---\n")
                out.write(read_text(path).rstrip())
                out.write("\n")

        print(f"{preacher}: combined {len(pages)} page(s) -> {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Combine per-page sermon OCR files by preacher.")
    parser.add_argument("input_dir", nargs="?", default="Ocr-results",
                        help="folder containing the page .txt files (default: Ocr-results)")
    parser.add_argument("-o", "--output-dir", default=None,
                        help="where to write combined files (default: <input_dir>/combined)")
    args = parser.parse_args()

    input_dir = Path(args.input_dir).expanduser().resolve()
    if not input_dir.is_dir():
        print(f"Input folder not found: {input_dir}", file=sys.stderr)
        sys.exit(1)

    output_dir = Path(args.output_dir).expanduser().resolve() if args.output_dir \
        else input_dir / "combined"

    combine(input_dir, output_dir)


if __name__ == "__main__":
    main()
