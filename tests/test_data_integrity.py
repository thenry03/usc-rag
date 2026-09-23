"""Integrity checks for the hand-curated data under data/."""

import csv
import re
from pathlib import Path

# This file's path is converted to absolute
# parents[0] is tests/ and parents[1] is the project's root folder
# This is done so the test works regardless of where it is executed from
DATA_DIR = Path(__file__).resolve().parents[1] / "data"

# topic_YYYY-MM-DD_type.ext, e.g. avaliacion_2025-04-30_mod.pdf
# r:   regular expression indicator
# ^:   start
# +:   one or more of the described elements
# \d:  any digit from 0 to 9
# {X}: exactly X of the described elements
FILENAME_PATTERN = re.compile(  # prepares expression once to reuse it
    r"^[a-z0-9-]+"  # topic: lowercase letters, digits, hyphens
    r"_\d{4}-\d{2}-\d{2}"  # approval date
    r"_(base|mod|correccion|transitorio|consolidado)"  # document type
    r"\.(pdf|txt)$"  # extension
)


def read_csv(name: str) -> list[dict[str, str]]:
    # Opens either data/sources.csv or data/questions.csv
    with open(DATA_DIR / name, encoding="utf-8", newline="") as f:
        # 1. fieldnames: ["id", "question", "language", ...]
        # 2. Reads next line and pairs each field's value with the corresponding fieldname
        # 3. Repeats until done
        # Result: [{"id": "q01", "question": "Que cantidade...", "language": "gl", ...}, ...]
        return list(csv.DictReader(f))


def files_in(folder: str) -> set[str]:
    # Iterates folder and extracts file names
    return {p.name for p in (DATA_DIR / folder).iterdir() if p.is_file()}


def test_csv_files_use_unix_line_endings():
    for name in ("sources.csv", "questions.csv"):
        # read_bytes() skips decoding, so \r is visible as a raw byte
        assert b"\r" not in (DATA_DIR / name).read_bytes(), name


def test_document_names_follow_convention():
    # Iterates dataset folders
    for folder in ("current", "excluded", "scanned"):
        for name in files_in(folder):
            # Checks if files respect the defined filename pattern
            # If not, the assert fails with the file's path in the message
            assert FILENAME_PATTERN.match(name), f"{folder}/{name}"


def test_sources_csv_matches_files_on_disk():
    rows = read_csv("sources.csv")
    for folder in ("current", "excluded"):
        # Keeps the "file" value of each row belonging to this folder
        listed = {row["file"] for row in rows if row["folder"] == folder}
        # Compares with actual disk names
        assert listed == files_in(folder), folder


def test_every_scan_has_a_transcription():
    # Extracts every .txt filename
    transcriptions = {Path(n).stem for n in files_in("current") if n.endswith(".txt")}
    # Extracts stems of the original scanned PDFs
    scans = {Path(n).stem for n in files_in("scanned")}
    # Fails if two sets differ
    assert scans == transcriptions
