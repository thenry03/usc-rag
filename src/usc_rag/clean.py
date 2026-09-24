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
