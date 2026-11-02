import unicodedata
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
    for line, next_line in zip(lines, lines[1:], strict=False):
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
