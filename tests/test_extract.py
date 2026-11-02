"""Tests for the raw extraction of the documents in data/current/."""

import pymupdf
import pytest

from usc_rag.config import CURRENT_DIR
from usc_rag.extract import extract_pages

# Iterates through data/current and sorts its documents
DOCUMENTS = sorted(CURRENT_DIR.iterdir())


# @pytest.mark.parametrize: execution is repeated once for every element in DOCUMENTS
# Each execution counts as an independent test
# ids=lambda path: path.name sets file name as tag
@pytest.mark.parametrize("path", DOCUMENTS, ids=lambda path: path.name)
def test_every_document_yields_text(path):
    pages = extract_pages(path)
    # Some non-whitespace text must remain
    assert "".join(pages).strip(), "No text"


# Page counts of two documents of the corpus
PERMANENCIA_2012_PAGES = 5
ASISTENCIA_PAGES = 10


def test_pdf_page_counts():
    path = CURRENT_DIR / "permanencia_2012-06-05_base.pdf"
    assert len(extract_pages(path)) == PERMANENCIA_2012_PAGES
    assert len(extract_pages(CURRENT_DIR / "asistencia_2024-11-25_base.pdf")) == ASISTENCIA_PAGES


def test_transcription_is_a_single_page():
    assert len(extract_pages(CURRENT_DIR / "permanencia_2013-05-30_correccion.txt")) == 1


def test_pdf_without_text_yields_an_empty_page(tmp_path):
    # Synthetic: a blank page, like a scanned document without a text layer
    path = tmp_path / "blank.pdf"
    with pymupdf.open() as document:
        document.new_page()
        document.save(path)
    assert extract_pages(path) == [""]


def test_unsupported_file_type_is_rejected(tmp_path):
    # tmp_path: pytest fixture, a fresh temporary directory deleted after the test
    path = tmp_path / "notes.docx"
    # Content is irrelevant: the file is rejected by its extension alone
    path.write_text("x", encoding="utf-8")
    # extract_pages(path) is expected to raise a ValueError
    # If not, something went wrong
    with pytest.raises(ValueError, match="notes.docx"):
        extract_pages(path)
