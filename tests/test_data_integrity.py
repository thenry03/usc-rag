"""Integrity checks for the hand-curated data under data/."""

import csv
import re
from pathlib import Path

from usc_rag.config import CURRENT_DIR, EXCLUDED_DIR, QUESTIONS_CSV, SCANNED_DIR, SOURCES_CSV


def read_csv(path: Path) -> list[dict[str, str]]:
    """Read a CSV file as a list of rows, each one a dict keyed by column name."""
    # Opens either data/sources.csv or data/questions.csv
    with open(path, encoding="utf-8", newline="") as csv_file:
        # 1. fieldnames: ["id", "question", "language", ...]
        # 2. Reads next line and pairs each field's value with the corresponding fieldname
        # 3. Repeats until done
        # Result: [{"id": "q01", "question": "Que cantidade...", "language": "gl", ...}, ...]
        return list(csv.DictReader(csv_file))


def files_in(folder: Path) -> set[str]:
    """Return the names of the files in a folder."""
    # Iterates folder and extracts file names
    return {path.name for path in folder.iterdir() if path.is_file()}


def test_csv_files_use_unix_line_endings():
    for path in (SOURCES_CSV, QUESTIONS_CSV):
        # read_bytes() skips decoding, so \r is visible as a raw byte
        assert b"\r" not in path.read_bytes(), path.name


# topic_YYYY-MM-DD_type.ext, e.g. avaliacion_2025-04-30_mod.pdf
# r:   regular expression indicator
# +:   one or more of the described elements
# \d:  any digit from 0 to 9
# {X}: exactly X of the described elements
FILENAME_PATTERN = re.compile(  # prepares expression once to reuse it
    r"[a-z0-9-]+"  # topic: lowercase letters, digits, hyphens
    r"_\d{4}-\d{2}-\d{2}"  # approval date
    r"_(base|mod|correccion|transitorio|consolidado)"  # document type
    r"\.(pdf|txt)"  # extension
)


def test_document_names_follow_convention():
    # Iterates dataset folders
    for folder in (CURRENT_DIR, EXCLUDED_DIR, SCANNED_DIR):
        for name in files_in(folder):
            # Checks if files respect the defined filename pattern
            # If not, the assert fails with the file's path in the message
            assert FILENAME_PATTERN.fullmatch(name), f"{folder.name}/{name}"


def test_sources_csv_matches_files_on_disk():
    rows = read_csv(SOURCES_CSV)
    for folder in (CURRENT_DIR, EXCLUDED_DIR):
        # Keeps the "file" value of each row belonging to this folder
        listed = {row["file"] for row in rows if row["folder"] == folder.name}
        # Compares with actual disk names
        assert listed == files_in(folder), folder.name


def test_every_scan_has_a_transcription():
    # Extracts every .txt filename
    transcriptions = {Path(name).stem for name in files_in(CURRENT_DIR) if name.endswith(".txt")}
    # Extracts stems of the original scanned PDFs
    scans = {Path(name).stem for name in files_in(SCANNED_DIR)}
    # Fails if two sets differ
    assert scans == transcriptions


def test_questions_ids_are_unique():
    ids = [row["id"] for row in read_csv(QUESTIONS_CSV)]
    # A set does not allow for duplicates
    assert len(ids) == len(set(ids))


# Allowed values for the categorical columns of questions.csv
QUESTION_CATEGORIES = {
    # column:   allowed values
    "language": {"gl", "es"},
    "source": {"self", "survey"},
    "origin": {"original", "translation"},
    "type": {"direct", "amended", "multi_document", "out_of_corpus"},
    "expected_behavior": {"answer", "partial", "abstain"},
}


def test_questions_categories_are_valid():
    for row in read_csv(QUESTIONS_CSV):
        # Iterates through dictionary
        for column, allowed in QUESTION_CATEGORIES.items():
            # Example: "AssertionError: q07: language='en' not allowed"
            assert row[column] in allowed, f"{row['id']}: {column}={row[column]!r} not allowed"


def test_translations_point_to_an_existing_original():
    rows = read_csv(QUESTIONS_CSV)
    ids = {row["id"] for row in rows}
    for row in rows:
        if row["origin"] == "translation":
            assert row["translation_of"] in ids, row["id"]
        else:
            # Originals must leave the column empty
            assert row["translation_of"] == "", row["id"]


def test_questions_reference_documents_in_the_corpus():
    corpus = files_in(CURRENT_DIR)
    for row in read_csv(QUESTIONS_CSV):
        # The cell packs several documents: "doc_a.pdf; doc_b.pdf"
        # split(";") gives ["doc_a.pdf", " doc_b.pdf"], hence the strip()
        for raw in row["document"].split(";"):
            document = raw.strip()
            if document:
                assert document in corpus, f"{row['id']}: {document} not in corpus"
            else:
                # Only out_of_corpus rows may leave the column empty
                assert row["type"] == "out_of_corpus", f"{row['id']}: no document"
