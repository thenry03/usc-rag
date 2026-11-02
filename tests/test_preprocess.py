from pathlib import Path

import pytest

from usc_rag.clean import SOFT_HYPHEN
from usc_rag.config import CURRENT_DIR
from usc_rag.preprocess import PROFILES, write_all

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


def contract_problems(text: str) -> list[str]:
    """List every way a cleaned text breaks the output format contract."""
    # 1. Fast global validations
    problems = [
        # Returns description of the problem if condition is met
        desc
        for cond, desc in [
            (not text.strip(), "empty"),
            (text.startswith("\n"), "starts with a blank line"),
            (
                not text.endswith("\n") or text.endswith("\n\n"),
                "does not end with a single newline",
            ),
            ("\n\n\n" in text, "two blank lines in a row"),
            (SOFT_HYPHEN in text, "soft hyphen left"),
            (any("\ufb00" <= char <= "\ufb06" for char in text), "ligature left"),
        ]
        if cond
    ]

    # 2. Individual line validations
    lines = text.splitlines()
    for num, line in enumerate(lines, start=1):
        if line != line.strip():
            problems.append(f"line {num}: whitespace left at the edges")
        if "  " in line:
            problems.append(f"line {num}: double space left")
        if line.isdigit():
            problems.append(f"line {num}: page number left")

    # 3. Consecutive line validations
    for l1, l2 in zip(lines, lines[1:], strict=False):
        if l1.endswith("-") and l2[:1].islower():
            problems.append(f"split word left: '{l1.split()[-1]}' / '{l2.split()[0]}'")

    # 4. Frame markers
    for marker in FRAME_MARKERS:
        if marker in text:
            problems.append(f"frame left: {marker!r}")

    return problems


def test_every_document_has_a_profile():
    on_disk = {path.name for path in CURRENT_DIR.iterdir() if path.suffix in {".pdf", ".txt"}}
    assert set(PROFILES) == on_disk


# scope="module": the 12 documents are cleaned once, and every test below reuses them
@pytest.fixture(scope="module")
def output_dir(tmp_path_factory) -> Path:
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
