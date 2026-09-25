"""Text cleaning for the raw extraction output.

Cleaning has two layers: rules specific to each document type (DOG, USC e-office,
ETSE, transcriptions), applied page by page, and common rules applied to every
document once its pages are joined.
"""

import re

# Any run of whitespace inside a line: spaces, tabs, non-breaking spaces...
WHITESPACE_RUN = re.compile(r"\s+")
# Three or more newlines in a row, i.e. two or more blank lines
BLANK_LINES_RUN = re.compile(r"\n{3,}")
# A whole line that is a single annotation in square brackets, e.g. "[Sinatura]"
# \[:     a literal "["
# [^\]]*: any run of characters that are NOT "]"
# \]:     a literal "]"
ANNOTATION_LINE = re.compile(r"\[[^\]]*\]")
# Lines of the frame that the DOG prints on every page: header and footer
# They are matched as WHOLE lines, so no line of the norm itself can match
DOG_FRAME_LINES = (
    # Bulletin number: "DOG Núm. 87"
    re.compile(r"DOG Núm\. \d+"),
    # Publication date: "Martes, 17 de xullo de 2012" (\w, not [a-z], so "xuño" also matches)
    re.compile(r"(Luns|Martes|Mércores|Xoves|Venres|Sábado|Domingo), \d{1,2} de \w+ de \d{4}"),
    # Page of the bulletin: "Páx. 28451"
    re.compile(r"Páx\. \d+"),
    # ISSN of the DOG (fixed, in the header)
    re.compile(r"ISSN1130-9229"),
    # Legal deposit, which can have the URL on the same line (or not)
    re.compile(r"Depósito legal C\.494-1998( \S+)?"),
    # URL on its own line
    re.compile(r"https?://www\.xunta\.(es|gal)/diario-oficial-galicia"),
    # Footer: "CVE-DOG: za2n3ie6-com9-v8d0-2mv8-jnpvfc1ti4n0"
    re.compile(r"CVE-DOG: [a-z0-9-]+"),
)


def _drop_matching_lines(text: str, patterns: tuple[re.Pattern[str], ...]) -> str:
    """Drop every line that fully matches at least one of the patterns."""
    kept = [
        line
        for line in text.splitlines()
        if not any(pattern.fullmatch(line.strip()) for pattern in patterns)
    ]
    return "\n".join(kept) + "\n"


def normalize_whitespace(text: str) -> str:
    """Tidy up whitespace without touching the words.

    Every line loses its leading and trailing whitespace and keeps single spaces
    between words. Runs of blank lines collapse into one. The result has no
    leading blank lines and ends with exactly one newline.
    """
    # Split into lines (the \n are dropped), collapse inner whitespace, trim each line
    lines = [WHITESPACE_RUN.sub(" ", line).strip() for line in text.splitlines()]
    # Rejoin with exactly one \n between lines
    text = "\n".join(lines)
    # Two or more blank lines become one
    text = BLANK_LINES_RUN.sub("\n\n", text)
    # No blank lines at the edges, exactly one final \n
    return text.strip("\n") + "\n"


def remove_annotation_lines(text: str) -> str:
    """Drop the lines that are entirely an annotation in square brackets.

    Transcriptions describe the non-textual elements of the scanned original this
    way ("[Sinatura]", "[Selo da Universidade]"). They are not part of the norm.
    Blank lines left behind are for normalize_whitespace to tidy up.
    """
    return _drop_matching_lines(text, (ANNOTATION_LINE,))


def remove_dog_frame(text: str) -> str:
    """Drop the header and footer that the DOG prints on every page.

    The header has 5 or 6 lines depending on the year (the URL may share a line
    with the legal deposit), so frame lines are recognised by pattern, not by their
    position on the page.
    """
    return _drop_matching_lines(text, DOG_FRAME_LINES)
