"""Text cleaning for the raw extraction output.

Cleaning has three layers, with normalize_whitespace tidying up between them: rules
specific to each document type (DOG, USC e-office, ETSE, transcriptions), applied page by
page; common rules, applied to every document once its pages are joined; and rules specific
to a document type that need the whole document (the chapter titles of the Estatuto).
"""

import re

# Any run of whitespace inside a line: spaces, tabs, non-breaking spaces and the like
WHITESPACE_RUN = re.compile(r"\s+")
# Three or more newlines in a row, i.e. two or more blank lines
BLANK_LINES_RUN = re.compile(r"\n{3,}")
# A printed page number: a line with nothing but digits
PAGE_NUMBER_LINE = re.compile(r"\d+")
# A whole line that is a single annotation in square brackets, e.g. "[Sinatura]"
# \[:     a literal "["
# [^\]]*: any run of characters that are NOT "]"
# \]:     a literal "]"
ANNOTATION_LINE = re.compile(r"\[[^\]]*\]")
# URL of the DOG, shared by the two frame lines where it can appear
# https?:      "http" with an optional "s"
# \.:          a literal "."
# (es|gal):    either of the two domains the DOG has used
DOG_URL = r"https?://www\.xunta\.(es|gal)/diario-oficial-galicia"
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
    re.compile(rf"Depósito legal C\.494-1998( {DOG_URL})?"),
    # URL on its own line
    re.compile(DOG_URL),
    # Footer: "CVE-DOG: za2n3ie6-com9-v8d0-2mv8-jnpvfc1ti4n0"
    re.compile(r"CVE-DOG: [a-z0-9-]+"),
)
# Pages that the e-office adds around the norm: the certification of the Secretaría
# Xeral ("CERTIFICO, ...") and the closing page with the digital signatures
# |: "or", so the page is dropped if either text appears anywhere in it
# \b: word boundaries, so "CERTIFICO" must be a whole word (and uppercase)
SEDE_EXTRA_PAGE = re.compile(r"\bCERTIFICO\b|Sinaturas dixitais / Firmas digitales")
# Lines of the frame that the USC e-office (sede electrónica) prints on every page
# of a signed document: the verification notice, its URL, the CSV code and the
# page counter. As with the DOG, they are matched as whole lines
SEDE_FRAME_LINES = (
    # "Documento asinado dixitalmente e accesible en:/Documento firmado ..." (3 languages)
    re.compile(r"Documento asinado dixitalmente e accesible en:.*"),
    # Verification URL: "https://sede.usc.es/csv/D281-9F1A-4232-AF99"
    re.compile(r"https://sede\.usc\.es/csv/[A-Z0-9-]+"),
    # "Ver detalle da sinatura na derradeira páxina/Ver detalle de la firma ..." (3 languages)
    re.compile(r"Ver detalle da sinatura na derradeira páxina.*"),
    # CSV code: "CSV: D281-9F1A-4232-AF99"
    re.compile(r"CSV: [A-Z0-9-]+"),
    # Page counter of the signed PDF: "3 / 10"
    re.compile(r"\d+ / \d+"),
)
# List bullets that tfg-usc draws with the SymbolMT font: PyMuPDF extracts the dash
# as the control character "\x10" and the dot as a plain "x", each on its own line
# ^ and $:  start and end of ANY line (MULTILINE), so the whole line must match
# (?:...):  groups the two options without capturing
# \x10:     the control character 16, invisible on screen
SYMBOL_BULLET_LINE = re.compile(r"^(?:\x10|x)$", re.MULTILINE)
# Running header of the ETSE TFG regulation, printed at the top of every page
TFG_GREI_HEADER_LINE = re.compile(r"REGULAMENTO TRABALLO FIN DE GRAO ENXEÑARÍA INFORMÁTICA")
# Typographic ligatures: letters drawn as one character ("ﬁ" is not the same as "fi")
# Each one is replaced by its separate letters
# Only "ﬁ" appears, but the whole block is covered
LIGATURES = str.maketrans(
    {
        "\ufb00": "ff",
        "\ufb01": "fi",
        "\ufb02": "fl",
        "\ufb03": "ffi",
        "\ufb04": "ffl",
        "\ufb05": "st",
        "\ufb06": "st",
    }
)
# Letters, spelled out so that "ñ", accented vowels, "ü" and "ï" are always included
# ("[a-z]" leaves them out, and "\w" would also accept digits and "_")
LETTER = "a-zA-ZñÑáéíóúüÁÉÍÓÚÜïÏ"
LOWERCASE = "a-zñáéíóúüï"
# Invisible hint that marks where a word might be hyphenated
SOFT_HYPHEN = "\u00ad"
# A word split across two lines: a letter, a hyphen (normal or soft), a line break
# and a lowercase letter. The two letters are captured so they can be kept
SPLIT_WORD = re.compile(rf"([{LETTER}])[-{SOFT_HYPHEN}]\n([{LOWERCASE}])")
# A line that is only a list dash, followed by the item's text on the next line
# The first character of that text is captured to put it back after "- "
LIST_DASH_LINE = re.compile(r"^-\n(\S)", re.MULTILINE)
# An Estatuto chapter title: a line starting with "CAPÍTULO" plus every non-blank
# line after it, up to the next blank line
# ^CAPÍTULO: a line starting with "CAPÍTULO" (with MULTILINE, "^" is the start of ANY line)
# \b:        word boundary, so that "CAPÍTULOS" does not match
# .*:        the rest of that line ("." is any character except "\n")
# (?:\n.+)*: zero or more times, a line break followed by a non-blank line ("." needs
#            at least one character, so it stops at a blank line); "(?:" groups
#            without capturing
CHAPTER_TITLE = re.compile(r"^CAPÍTULO\b.*(?:\n.+)*", re.MULTILINE)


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


def _drop_matching_lines(text: str, patterns: tuple[re.Pattern[str], ...]) -> str:
    """Drop every line that fully matches at least one of the patterns."""
    kept = [
        line
        for line in text.splitlines()
        if not any(pattern.fullmatch(line.strip()) for pattern in patterns)
    ]
    return "\n".join(kept) + "\n"


def _drop_leading_page_number(text: str) -> str:
    """Drop the first non-blank line of a page if it is only a page number.

    First in extraction order: PyMuPDF returns the number before the text, even though
    it is printed at the bottom of the page.
    """
    lines = text.splitlines()
    for line_index, line in enumerate(lines):
        if line.strip():
            if PAGE_NUMBER_LINE.fullmatch(line.strip()):
                # Remove this one line and then stop
                del lines[line_index]
            break
    return "\n".join(lines) + "\n"


def _join_match_lines(match: re.Match[str]) -> str:
    """Join the lines of a regex match into one line, separated by spaces."""
    return " ".join(match.group().splitlines())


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


def is_sede_extra_page(text: str) -> bool:
    """Tell whether a page was added by the e-office and is not part of the norm.

    The e-office wraps norms between a certification of the Secretaría Xeral and a
    page with the digital signatures.
    """
    # .search(): the text may be anywhere in the page (fullmatch would need the whole page)
    return SEDE_EXTRA_PAGE.search(text) is not None


def remove_sede_frame(text: str) -> str:
    """Drop the frame that the USC e-office prints on every page of a signed document.

    The frame lines are removed first and then the printed page number of the norm,
    so the number is still found if a frame line ever comes before it.
    """
    text = _drop_matching_lines(text, SEDE_FRAME_LINES)
    return _drop_leading_page_number(text)


def normalize_symbol_bullets(text: str) -> str:
    """Turn the SymbolMT bullets of tfg-usc into "-", so join_list_dashes joins them.

    Only for tfg-usc: a line that is just "x" could be legitimate in another document.
    """
    return SYMBOL_BULLET_LINE.sub("-", text)


def remove_tfg_grei_frame(text: str) -> str:
    """Drop the running header and the printed page number of the ETSE TFG regulation.

    The header is a fixed line at the top of every page; the page number follows it in
    extraction order, sometimes after a blank line, although it is printed at the bottom.
    The number is only removed when it comes first in extraction order, so a line of
    digits inside the text would survive.
    """
    text = _drop_matching_lines(text, (TFG_GREI_HEADER_LINE,))
    return _drop_leading_page_number(text)


def expand_ligatures(text: str) -> str:
    """Replace typographic ligatures with their separate letters.

    Some PDFs store "fi" as a single character (U+FB01) that looks the same but breaks
    word matching. Only the ligatures are replaced so as not to break other characters of
    the norms with Unicode normalization.
    """
    return text.translate(LIGATURES)


def join_split_words(text: str) -> str:
    """Rejoin words split across two lines by a hyphen, normal or soft.

    Only joins when a letter comes before the hyphen and a lowercase letter
    starts the next line, so list dashes and hyphens followed by a capital or
    a digit remain untouched. Expects the whole document, pages joined and
    already through normalize_whitespace.
    """
    text = SPLIT_WORD.sub(r"\1\2", text)
    # Any soft hyphen left is an invisible hint with no meaning in plain text
    return text.replace(SOFT_HYPHEN, "")


def join_list_dashes(text: str) -> str:
    """Put each list item on the same line as its dash.

    Some PDFs extract the dash of a list item on a line of its own, with the item's
    text on the next line; this joins them as "- Text". A dash followed by a blank
    line is left alone, since there is no item text to join it to. Expects text
    already through normalize_whitespace.
    """
    # Group \1 is the first character after the dash, the only
    # part of the regular expression contained by ()
    return LIST_DASH_LINE.sub(r"- \1", text)


def join_chapter_titles(text: str) -> str:
    """Put each chapter title of the Estatuto on a single line.

    Long titles are justified in the PDF and come out one word per line. Everything
    from a line starting with "CAPÍTULO" to the next blank line is joined with spaces.
    Only for the Estatuto, where a blank line always follows the title: in a document
    without blank lines between paragraphs, it would swallow the text that follows.
    Expects text already through normalize_whitespace.
    """
    return CHAPTER_TITLE.sub(_join_match_lines, text)
