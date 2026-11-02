"""Raw extraction from the documents in data/current/.

PDFs are read page by page with PyMuPDF. Transcriptions (.txt) are read as they
are and returned as a single page, so every document comes out in the same shape:
a list with the raw text of each page.
"""

from pathlib import Path
from typing import cast

import pymupdf


def extract_pages(path: Path) -> list[str]:
    """Return the raw text of each page of a document."""
    if path.suffix == ".pdf":
        # Opens the current PDF and returns a Document type object
        with pymupdf.open(path) as document:
            # Iterates through pages and extracts text
            return [cast(str, page.get_text("text")) for page in document]
    if path.suffix == ".txt":
        # Reads the entire file as a single string
        return [path.read_text(encoding="utf-8")]
    raise ValueError(f"Unsupported file type: {path.name}")
