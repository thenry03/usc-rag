"""Tests for the phase 1 pipeline: profiles, errors and the output format contract."""

import unicodedata
from itertools import pairwise
from pathlib import Path

import pymupdf
import pytest

from usc_rag.clean import SOFT_HYPHEN
from usc_rag.config import CURRENT_DIR, SUPPORTED_SUFFIXES
from usc_rag.preprocess import DOG, PROFILES, SEDE, TRANSCRIPTION, clean_document, write_all

# Text that only appears in the frames of the DOG, the e-office and the ETSE
# regulation, searched as plain substrings, independently of the cleaning patterns
FRAME_MARKERS = (
    "ISSN1130-9229",
    "Depósito legal C.494-1998",
    "diario-oficial-galicia",
    "CVE-DOG",
    "sede.usc.es/csv",
    "CSV: ",
    "Documento asinado dixitalmente e accesible",
    "Sinaturas dixitais",
    "REGULAMENTO TRABALLO FIN DE GRAO ENXEÑARÍA INFORMÁTICA",
)


# Text that only survives if a cleaning rule was not applied: a transcription annotation
# and the certification page of the e-office. They are not frames: frames are repeated on
# every page, and these appear once
UNAPPLIED_RULE_MARKERS = ("[Sinatura", "CERTIFICO")


def contract_problems(text: str) -> list[str]:
    """List the ways a cleaned text breaks the checks of the output format contract.

    It only finds the problems it looks for: a text with none is not proven clean.
    """
    # 1. Fast global validations
    problems = [
        # Returns description of the problem if condition is met
        description
        for condition, description in [
            (not text.strip(), "empty"),
            (text.startswith("\n"), "starts with a blank line"),
            (
                not text.endswith("\n") or text.endswith("\n\n"),
                "does not end with a single newline",
            ),
            ("\n\n\n" in text, "two blank lines in a row"),
            (SOFT_HYPHEN in text, "soft hyphen left"),
            (any("\ufb00" <= char <= "\ufb06" for char in text), "ligature left"),
            # Cc: control characters such as "\x10". Cf: invisible ones such as U+200B
            (
                any(char != "\n" and unicodedata.category(char) in {"Cc", "Cf"} for char in text),
                "control or format character left",
            ),
        ]
        if condition
    ]

    # 2. Individual line validations
    lines = text.splitlines()
    for line_number, line in enumerate(lines, start=1):
        if line != line.strip():
            problems.append(f"line {line_number}: whitespace left at the edges")
        if "  " in line:
            problems.append(f"line {line_number}: double space left")
        if line.isdigit():
            problems.append(f"line {line_number}: page number left")
        if line == "-":
            problems.append(f"line {line_number}: list dash left on its own")
        if line == "CAPÍTULO":
            problems.append(f"line {line_number}: chapter title left split")

    # 3. Consecutive line validations
    for line, next_line in pairwise(lines):
        if line.endswith("-") and next_line[:1].islower():
            problems.append(f"split word left: '{line.split()[-1]}' / '{next_line.split()[0]}'")

    # 4. Frame markers
    for marker in FRAME_MARKERS:
        if marker in text:
            problems.append(f"frame left: {marker!r}")

    # 5. Markers of rules that were not applied
    for marker in UNAPPLIED_RULE_MARKERS:
        if marker in text:
            problems.append(f"rule not applied: {marker!r}")

    return problems


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("\x10\nTexto\n", "control or format character left"),
        ("Tex\u200bto\n", "control or format character left"),
        ("-\nTexto\n", "line 1: list dash left on its own"),
        ("CAPÍTULO\nI.\n", "line 1: chapter title left split"),
        ("[Sinatura]\n", "rule not applied: '[Sinatura'"),
        ("CERTIFICO que\n", "rule not applied: 'CERTIFICO'"),
    ],
    ids=["control_char", "format_char", "lone_dash", "lone_chapter", "annotation", "certification"],
)
def test_contract_problems_finds(text, expected):
    # Synthetic: the contract is what catches a rule that is not applied, so it is tested too
    assert expected in contract_problems(text)


def test_every_document_has_a_profile():
    on_disk = {path.name for path in CURRENT_DIR.iterdir() if path.suffix in SUPPORTED_SUFFIXES}
    assert set(PROFILES) == on_disk


def test_clean_document_rejects_a_pdf_without_text(tmp_path, monkeypatch):
    # Synthetic: a PDF with a blank page, like a scanned document without a text layer
    path = tmp_path / "blank.pdf"
    with pymupdf.open() as document:
        document.new_page()
        document.save(path)
    # setitem undoes itself after the test, so the real PROFILES stays as it was
    monkeypatch.setitem(PROFILES, path.name, DOG)
    with pytest.raises(ValueError, match="blank.pdf"):
        clean_document(path)


def test_clean_document_rejects_a_document_with_every_page_dropped(tmp_path, monkeypatch):
    # Synthetic: the only page looks like an e-office certification
    path = tmp_path / "certification.txt"
    path.write_text("CERTIFICO que\n", encoding="utf-8")
    monkeypatch.setitem(PROFILES, path.name, SEDE)
    with pytest.raises(ValueError, match="certification.txt"):
        clean_document(path)


@pytest.fixture
def small_corpus(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the pipeline at a temporary corpus of one document, away from data/current/."""
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "a.txt").write_text("Texto\n", encoding="utf-8")
    monkeypatch.setattr("usc_rag.preprocess.CURRENT_DIR", corpus)
    monkeypatch.setattr("usc_rag.preprocess.PROFILES", {"a.txt": TRANSCRIPTION})
    return corpus


def test_write_all_rejects_a_document_without_profile(small_corpus, tmp_path):
    (small_corpus / "new.pdf").write_bytes(b"")
    target = tmp_path / "output"
    with pytest.raises(ValueError, match=r"without a profile: \['new\.pdf'\]"):
        write_all(target)
    # Nothing is written, not even the directory
    assert not target.exists()


def test_write_all_rejects_a_profile_without_document(small_corpus, tmp_path, monkeypatch):
    # "a.txt" comes first and exists: it must not be written before the error either
    profiles = {"a.txt": TRANSCRIPTION, "gone.pdf": DOG}
    monkeypatch.setattr("usc_rag.preprocess.PROFILES", profiles)
    target = tmp_path / "output"
    with pytest.raises(ValueError, match=r"Missing documents: \['gone\.pdf'\]"):
        write_all(target)
    assert not target.exists()


def test_write_all_ignores_other_files_in_the_corpus(small_corpus, tmp_path):
    # A LibreOffice lock file is not a document
    (small_corpus / ".~lock.a.txt#").write_bytes(b"")
    written = write_all(tmp_path / "output")
    assert [path.name for path in written] == ["a.txt"]


# scope="module": the 12 documents are cleaned once, and every test below reuses them
@pytest.fixture(scope="module")
def output_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Clean the real corpus into a temporary directory and return that directory."""
    # Creates temporary directory so no actual files in data/processed/text are affected
    directory = tmp_path_factory.mktemp("text")
    write_all(directory)
    return directory


def test_one_per_document(output_dir):
    # Tests if the temporary directory holds exactly one .txt file per document
    written = {path.name for path in output_dir.iterdir()}
    assert written == {f"{Path(name).stem}.txt" for name in PROFILES}


@pytest.mark.parametrize("name", sorted(PROFILES))
def test_output_meets_the_format_contract(output_dir, name):
    data = (output_dir / f"{Path(name).stem}.txt").read_bytes()
    # Unix line endings and valid UTF-8 are checked on the bytes actually written
    assert b"\r" not in data
    text = data.decode("utf-8")
    assert contract_problems(text) == []
