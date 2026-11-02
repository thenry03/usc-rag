"""Tests for the cleaning rules, on literal and synthetic text and on real documents."""

from itertools import pairwise

import pytest

from usc_rag.clean import (
    SOFT_HYPHEN,
    expand_ligatures,
    is_sede_extra_page,
    join_chapter_titles,
    join_list_dashes,
    join_split_words,
    normalize_symbol_bullets,
    normalize_whitespace,
    remove_annotation_lines,
    remove_dog_frame,
    remove_sede_frame,
    remove_tfg_grei_frame,
)
from usc_rag.config import CURRENT_DIR
from usc_rag.extract import extract_pages
from usc_rag.preprocess import PROFILES

DOG_DOCUMENTS = [
    name for name, profile in PROFILES.items() if remove_dog_frame in profile.page_rules
]

# Documents signed through the USC e-office (sede electrónica)
# By rule, not by profile: tfg-usc has a profile of its own but is signed the same way
SEDE_DOCUMENTS = [
    name for name, profile in PROFILES.items() if remove_sede_frame in profile.page_rules
]


def _starts_with_a_page_number(page: str) -> bool:
    """Tell whether the first non-blank line of a cleaned page is only digits."""
    lines = [line for line in page.splitlines() if line]
    # .isdigit() returns True if all characters within a line are digits
    return bool(lines) and lines[0].isdigit()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("DOG Núm. 136\t\nPáx. 28451 \n", "DOG Núm. 136\nPáx. 28451\n"),
        ("a\n \n \nb\n", "a\n\nb\n"),
        ("a\n\n\n\nb\n", "a\n\nb\n"),
        ("da USC  e non se atopen\n", "da USC e non se atopen\n"),
        ("\n \nArtigo 1. Obxecto\n\n\n", "Artigo 1. Obxecto\n"),
        ("sen salto final", "sen salto final\n"),
    ],
    ids=[
        "trailing_tabs_and_spaces",
        "whitespace_only_lines",
        "blank_line_runs",
        "internal_spaces",
        "leading_and_trailing_blank_lines",
        "missing_final_newline",
    ],
)
def test_normalize_whitespace(raw, expected):
    assert normalize_whitespace(raw) == expected


def test_normalize_whitespace_on_a_real_page_start():
    # Literal start of page 4 of asistencia_2024-11-25_base.pdf (USC e-office)
    raw = (
        " \n"
        "3 \n"
        " \n"
        "porcentaxe de presencialidade necesaria nas actividades docentes \n"
        "programadas e con anterioridade á realización das probas deberá \n"
        "publicarse un listado do estudantado que satisfaga este requisito para \n"
        "poder examinarse. \n"
        "d) Non ter ningunha valoración. \n"
        " \n"
        "3. As faltas de asistencia non poderán puntuar negativamente na nota da proba  \n"
    )
    expected = (
        "3\n"
        "\n"
        "porcentaxe de presencialidade necesaria nas actividades docentes\n"
        "programadas e con anterioridade á realización das probas deberá\n"
        "publicarse un listado do estudantado que satisfaga este requisito para\n"
        "poder examinarse.\n"
        "d) Non ter ningunha valoración.\n"
        "\n"
        "3. As faltas de asistencia non poderán puntuar negativamente na nota da proba\n"
    )
    assert normalize_whitespace(raw) == expected


def test_normalize_whitespace_is_idempotent():
    # Synthetic mix of patterns seen in the raw dumps
    text = " \n1 \n \nArtigo 1. Sistemas de avaliación  \n\n\n\n1. A asistencia\t a clase\n"
    once = normalize_whitespace(text)
    assert normalize_whitespace(once) == once


@pytest.mark.parametrize(
    "space",
    ["\u00a0", "\u2003"],
    ids=["non_breaking_space", "em_space"],
)
def test_normalize_whitespace_turns_unicode_spaces_into_plain_ones(space):
    # Synthetic text, with two spaces the corpus does contain (avaliacion 2011 and 2017)
    assert normalize_whitespace(f"a{space}b\n") == "a b\n"


def test_normalize_whitespace_on_empty_text():
    # Synthetic: the text still ends with one newline, and clean_document rejects it afterwards
    assert normalize_whitespace("") == "\n"


def test_remove_annotation_lines_in_a_signature_block():
    # Literal lines 23-26 of permanencia_2013-05-30_correccion.txt
    raw = "O Reitor\n[Sinatura]\nJuan J. Casares Long\n[Selo da Universidade]\n"
    assert remove_annotation_lines(raw) == "O Reitor\nJuan J. Casares Long\n"


def test_remove_annotation_lines_leaves_blank_lines_to_normalization():
    # Literal lines 1-2 and the start of line 3 (cut short) of
    # permanencia_2013-05-30_correccion.txt
    raw = (
        "[Selo de saída do Rexistro Xeral da Universidade de Santiago de Compostela, "
        "Campus Santiago: R00001 Nº 2013/5252, 03/06/2013 12:58:00]\n"
        "\n"
        "RESOLUCIÓN REITORAL DO 31 DE MAIO DE 2013\n"
    )
    cleaned = remove_annotation_lines(raw)
    assert cleaned == "\nRESOLUCIÓN REITORAL DO 31 DE MAIO DE 2013\n"
    assert normalize_whitespace(cleaned) == "RESOLUCIÓN REITORAL DO 31 DE MAIO DE 2013\n"


@pytest.mark.parametrize(
    "line",
    ["Texto con [sic] no medio\n", "[a] texto [b]\n"],
    ids=["brackets_inside_a_line", "two_bracket_groups"],
)
def test_remove_annotation_lines_keeps_brackets_within_text(line):
    # Synthetic (no such lines in the corpus yet): brackets within text must survive
    assert remove_annotation_lines(line) == line


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "DOG Núm. 136\n"
            "Martes, 17 de xullo de 2012\n"
            "Páx. 28451\n"
            "ISSN1130-9229\n"
            "Depósito legal C.494-1998 http://www.xunta.es/diario-oficial-galicia\n"
            "III. Outras disposicións\n",
            "III. Outras disposicións\n",
        ),
        (
            "DOG Núm. 87\n"
            "Luns, 8 de maio de 2017\n"
            "Páx. 22408\n"
            "ISSN1130-9229\n"
            "Depósito legal C.494-1998\n"
            "http://www.xunta.gal/diario-oficial-galicia\n"
            "III. OUTRAS DISPOSICIÓNS\n",
            "III. OUTRAS DISPOSICIÓNS\n",
        ),
        (
            "DOG Núm. 157\n"
            "Mércores, 14 de agosto de 2024\n"
            "Páx. 46813\n"
            "ISSN1130-9229\n"
            "Depósito legal C.494-1998\n"
            "https://www.xunta.gal/diario-oficial-galicia\n"
            "III. OUTRAS DISPOSICIÓNS\n",
            "III. OUTRAS DISPOSICIÓNS\n",
        ),
    ],
    ids=["2012_url_on_same_line", "2017_url_on_own_line_http", "2024_url_on_own_line_https"],
)
def test_remove_dog_frame_header_variants(raw, expected):
    # Literal start of page 1 of DOG documents, after normalize_whitespace
    assert remove_dog_frame(raw) == expected


def test_remove_dog_frame_footer():
    # Literal end of permanencia_2012-06-05_base.pdf, after normalize_whitespace
    raw = (
        "Reitor da Universidade de Santiago de Compostela\n"
        "CVE-DOG: za2n3ie6-com9-v8d0-2mv8-jnpvfc1ti4n0\n"
    )
    assert remove_dog_frame(raw) == "Reitor da Universidade de Santiago de Compostela\n"


def test_remove_dog_frame_keeps_the_signing_date():
    # Literal end of permanencia_2012-06-05_base.pdf: the signing date is part of the norm
    raw = (
        "Santiago de Compostela, 13 de xuño de 2012\n"
        "Juan José Casares Long\n"
        "Reitor da Universidade de Santiago de Compostela\n"
    )
    assert remove_dog_frame(raw) == raw


def test_remove_dog_frame_keeps_other_text_after_the_legal_deposit():
    # Synthetic: only the DOG URL may follow the legal deposit on its line, not any other word
    line = "Depósito legal C.494-1998 texto\n"
    assert remove_dog_frame(line) == line


def test_remove_dog_frame_publication_date_in_june():
    # Synthetic: none of the five DOG headers in the corpus is dated in June ("xuño")
    assert remove_dog_frame("Luns, 3 de xuño de 2013\nTexto\n") == "Texto\n"


# Text that only appears in the DOG frame, searched as plain substrings,
# independently of the patterns in DOG_FRAME_LINES
DOG_FRAME_MARKERS = (
    "ISSN1130-9229",
    "Depósito legal C.494-1998",
    "diario-oficial-galicia",
    "CVE-DOG",
)


@pytest.mark.parametrize("name", DOG_DOCUMENTS)
def test_remove_dog_frame_on_every_page_of_real_documents(name):
    for page in extract_pages(CURRENT_DIR / name):
        cleaned = remove_dog_frame(normalize_whitespace(page))
        for marker in DOG_FRAME_MARKERS:
            assert marker not in cleaned, f"{name}: {marker!r} left on a page"


@pytest.mark.parametrize("name", SEDE_DOCUMENTS)
def test_is_sede_extra_page_drops_only_the_first_and_last_pages(name):
    pages = extract_pages(CURRENT_DIR / name)
    extra = [
        number
        for number, page in enumerate(pages, start=1)
        if is_sede_extra_page(normalize_whitespace(page))
    ]
    # The certification is always the first page (1) and the signatures the last one (len(pages))
    assert extra == [1, len(pages)]


@pytest.mark.parametrize(
    "page",
    ["certifico que\n", "CERTIFICOU que\n"],
    ids=["lowercase", "longer_word"],
)
def test_is_sede_extra_page_needs_the_whole_uppercase_word(page):
    # Synthetic: only the word "CERTIFICO", in uppercase, marks a certification
    assert not is_sede_extra_page(page)


# The 5 frame lines at the bottom of page 3 of asistencia_2024-11-25_base.pdf
SEDE_FRAME = (
    "Documento asinado dixitalmente e accesible en:/Documento firmado digitalmente y "
    "accesible en:/Digitally signed document with accessibility at:\n"
    "https://sede.usc.es/csv/D281-9F1A-4232-AF99\n"
    "Ver detalle da sinatura na derradeira páxina/Ver detalle de la firma en la última "
    "página/See detail of the signature on the last page\n"
    "CSV: D281-9F1A-4232-AF99\n"
    "3 / 10\n"
)


def test_remove_sede_frame():
    # Literal start and end of page 3 of asistencia_2024-11-25_base.pdf, after
    # normalize_whitespace (the middle of the page is left out)
    raw = "2\n\nestudantado, sendo a programación docente de cada materia a que determina\n"
    expected = "\nestudantado, sendo a programación docente de cada materia a que determina\n"
    assert remove_sede_frame(raw + SEDE_FRAME) == expected


def test_remove_sede_frame_keeps_fractions_inside_a_line():
    # Synthetic: "\d+ / \d+" must only match a WHOLE line, not part of one
    text = "Texto\nasistencia a 3 / 4 sesións\n"
    assert remove_sede_frame(text) == text


def test_remove_sede_frame_keeps_numbers_below_the_top():
    # Synthetic: a line of digits that is not the first line must survive
    assert remove_sede_frame("Texto\n3\n") == "Texto\n3\n"


# Text that only appears in the e-office frame, searched as plain substrings,
# independently of the patterns in SEDE_FRAME_LINES
SEDE_FRAME_MARKERS = (
    "Documento asinado dixitalmente e accesible",
    "sede.usc.es/csv",
    "CSV: ",
)


@pytest.mark.parametrize("name", SEDE_DOCUMENTS)
def test_remove_sede_frame_on_every_page_of_real_documents(name):
    for number, page in enumerate(extract_pages(CURRENT_DIR / name), start=1):
        cleaned = remove_sede_frame(normalize_whitespace(page))
        for marker in SEDE_FRAME_MARKERS:
            assert marker not in cleaned, f"{name}, page {number}: {marker!r} left"
        assert not _starts_with_a_page_number(cleaned), f"{name}, page {number}: page number left"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "\x10\nPropoñer anualmente a guía docente na que se determinen as diferentes "
            "formas de\n",
            "-\nPropoñer anualmente a guía docente na que se determinen as diferentes formas de\n",
        ),
        ("x\nNon Presentado (NP)\n", "-\nNon Presentado (NP)\n"),
    ],
    ids=["dash_page_4", "dot_page_9"],
)
def test_normalize_symbol_bullets(raw, expected):
    # Literal lines of pages 4 and 9 of tfg-usc_2024-07-24_consolidado.pdf, after
    # normalize_whitespace
    assert normalize_symbol_bullets(raw) == expected


@pytest.mark.parametrize(
    "line",
    ["Texto con x no medio\n", "x seguida de máis texto\n"],
    ids=["x_inside_a_line", "x_at_the_start_of_a_line"],
)
def test_normalize_symbol_bullets_keeps_x_within_text(line):
    # Synthetic: only a line that is nothing but the bullet is a bullet
    assert normalize_symbol_bullets(line) == line


# Text that only appears on the GREI TFG regulation's header
TFG_GREI_HEADER = "REGULAMENTO TRABALLO FIN DE GRAO ENXEÑARÍA INFORMÁTICA"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            f"{TFG_GREI_HEADER}\n"
            "1\n"
            "REGULAMENTO DO TRABALLO FIN DE GRAO\n"
            "GRAO EN ENXEÑARÍA INFORMÁTICA\n"
            "UNIVERSIDADE DE SANTIAGO de COMPOSTELA\n",
            "REGULAMENTO DO TRABALLO FIN DE GRAO\n"
            "GRAO EN ENXEÑARÍA INFORMÁTICA\n"
            "UNIVERSIDADE DE SANTIAGO de COMPOSTELA\n",
        ),
        (
            f"{TFG_GREI_HEADER}\n"
            "\n"
            "2\n"
            "sesión constituínte. Esta será presidida polo membro de maior categoría e "
            "antigüidade na\n"
            "Universidade.\n",
            "\n"
            "sesión constituínte. Esta será presidida polo membro de maior categoría e "
            "antigüidade na\n"
            "Universidade.\n",
        ),
        (
            f"{TFG_GREI_HEADER}\n\n3\n",
            "\n",
        ),
    ],
    ids=["page_1_title_follows", "page_2_blank_line_before_number", "page_3_blank_page"],
)
def test_remove_tfg_grei_frame(raw, expected):
    # Literal starts of pages 1-3 of tfg-grei_2025-10-24_consolidado.pdf, after
    # normalize_whitespace
    assert remove_tfg_grei_frame(raw) == expected


def test_remove_tfg_grei_frame_keeps_numbers_below_the_top():
    # Synthetic: a line of digits that is not the first line must survive
    assert remove_tfg_grei_frame("Texto\n3\n") == "Texto\n3\n"


def test_remove_tfg_grei_frame_on_every_page_of_the_real_document():
    pages = extract_pages(CURRENT_DIR / "tfg-grei_2025-10-24_consolidado.pdf")
    cleaned = [remove_tfg_grei_frame(normalize_whitespace(page)) for page in pages]
    for number, page in enumerate(cleaned, start=1):
        assert TFG_GREI_HEADER not in page, f"Page {number}: header left"
        assert not _starts_with_a_page_number(page), f"Page {number}: page number left"
    # The title of the regulation looks like the header but must survive
    assert "REGULAMENTO DO TRABALLO FIN DE GRAO" in cleaned[0]


def test_expand_ligatures():
    # Literal line of avaliacion_2025-04-30_mod.pdf, written with "\ufb01" because the
    # ligature looks exactly like "fi" on screen
    raw = "as súas cuali\ufb01cacións nos prazos establecidos.\n"
    assert expand_ligatures(raw) == "as súas cualificacións nos prazos establecidos.\n"


@pytest.mark.parametrize(
    ("ligature", "letters"),
    [
        ("\ufb00", "ff"),
        ("\ufb02", "fl"),
        ("\ufb03", "ffi"),
        ("\ufb04", "ffl"),
        ("\ufb05", "st"),
        ("\ufb06", "st"),
    ],
    ids=["ff", "fl", "ffi", "ffl", "long_st", "st"],
)
def test_expand_ligatures_covers_the_whole_block(ligature, letters):
    # Synthetic: only "\ufb01" appears in the corpus, but the whole block is covered
    assert expand_ligatures(f"a{ligature}b\n") == f"a{letters}b\n"


def test_expand_ligatures_keeps_ordinal_indicators():
    # Literal lines of permanencia_2015-05-08_mod.txt and of page 1 of
    # asistencia_2024-11-25_base.pdf: "º" and "ª" must survive (NFKC normalization would
    # turn them into "o" and "a")
    text = "Vº e Prace\nDULCE Mª GARCÍA MELLA, SECRETARIA XERAL DA UNIVERSIDADE DE SANTIAGO DE\n"
    assert expand_ligatures(text) == text


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "ao Consello Social a aprobación desta normativa, "
            "tras o informe do Consello de Coordina-\n"
            "ción Universitaria.\n",
            "ao Consello Social a aprobación desta normativa, "
            "tras o informe do Consello de Coordinación Universitaria.\n",
        ),
        (
            "Mediante Acordo do 3 de novembro do 2014, "
            f"o Consello Social da Universidade apro{SOFT_HYPHEN}\n"
            "bou modificar a normativa de permanencia "
            "nas titulacións de grao e de máster engadindo\n",
            "Mediante Acordo do 3 de novembro do 2014, "
            "o Consello Social da Universidade aprobou modificar a normativa de permanencia "
            "nas titulacións de grao e de máster engadindo\n",
        ),
        (
            "centros e por materias do rendemento académico dos estudantes "
            "para, de ser o caso, po-\n"
            "ñer en marcha as medidas que poidan axudar "
            "a corrixir as disfuncións ou problemas que\n",
            "centros e por materias do rendemento académico dos estudantes "
            "para, de ser o caso, poñer en marcha as medidas que poidan axudar "
            "a corrixir as disfuncións ou problemas que\n",
        ),
    ],
    ids=["normal_hyphen", "soft_hyphen", "n_tilde_after_hyphen"],
)
def test_join_split_words(raw, expected):
    # Literal lines of permanencia 2012 (page 1), permanencia 2014 (page 1) and
    # avaliacion 2011 (lines 393-394 of the raw dump), after normalize_whitespace
    assert join_split_words(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("saï-\namos\n", "saïamos\n"),
        ("SAÏ-\namos\n", "SAÏamos\n"),
        ("sa-\nïamos\n", "saïamos\n"),
    ],
    ids=["before_hyphen", "capital_before_hyphen", "after_hyphen"],
)
def test_join_split_words_with_i_diaeresis(raw, expected):
    # Synthetic: no word with "ï" is split in the corpus, but Galician has such words
    assert join_split_words(raw) == expected


def test_join_split_words_keeps_list_dashes():
    # Literal lines 309-311 of the tfg-grei raw dump, after normalize_whitespace:
    # the dash has no letter before it and a capital after it
    raw = (
        "2. Modalidade titor. Nesta modalidade:\n"
        "-\n"
        "A defensa pública será realizada na correspondente convocatoria publicada polo Centro\n"
    )
    assert join_split_words(raw) == raw


@pytest.mark.parametrize(
    "raw",
    ["palabra-\nMaiúscula\n", "palabra-\n5\n"],
    ids=["hyphen_before_capital", "hyphen_before_digit"],
)
def test_join_split_words_keeps_other_hyphens(raw):
    # Synthetic: only a lowercase letter after the line break means a split word
    assert join_split_words(raw) == raw


def test_join_split_words_removes_stray_soft_hyphens():
    # Synthetic: no soft hyphen in the corpus sits mid-line, but none may survive
    assert join_split_words(f"pala{SOFT_HYPHEN}bra\n") == "palabra\n"


def _clean_dog_document(name: str) -> str:
    """Clean every page of a DOG document and join the pages, before the common rules."""
    pages = extract_pages(CURRENT_DIR / name)
    cleaned = [normalize_whitespace(remove_dog_frame(normalize_whitespace(page))) for page in pages]
    return "".join(cleaned)


@pytest.mark.parametrize("name", DOG_DOCUMENTS)
def test_join_split_words_on_real_documents(name):
    text = join_split_words(_clean_dog_document(name))
    assert SOFT_HYPHEN not in text, f"{name}: soft hyphen left"
    lines = text.splitlines()
    for line, next_line in pairwise(lines):
        if line.endswith("-") and next_line[:1].islower():
            pytest.fail(f"{name}: split word left: {line[-20:]!r} / {next_line[:20]!r}")


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("permanencia_2012-06-05_base.pdf", "Coordinación Universitaria"),
        ("permanencia_2012-06-05_base.pdf", "poderá establecerse"),
        ("avaliacion_2011-06-15_base.pdf", "poñer en marcha"),
        ("permanencia_2014-11-03_mod.pdf", "aprobou modificar"),
    ],
    ids=["normal_hyphen", "across_pages", "n_tilde", "soft_hyphen"],
)
def test_join_split_words_rejoins_known_words(name, word):
    assert word in join_split_words(_clean_dog_document(name))


def test_join_list_dashes():
    # Literal lines 309-314 of the tfg-grei raw dump, after normalize_whitespace
    raw = (
        "2. Modalidade titor. Nesta modalidade:\n"
        "-\n"
        "A defensa pública será realizada na correspondente convocatoria publicada polo Centro\n"
        "indicando data, hora e lugar.\n"
        "-\n"
        "A cualificación máxima que poderá obterse nesta modalidade é de 8 puntos sobre 10.\n"
    )
    expected = (
        "2. Modalidade titor. Nesta modalidade:\n"
        "- A defensa pública será realizada na correspondente convocatoria publicada polo Centro\n"
        "indicando data, hora e lugar.\n"
        "- A cualificación máxima que poderá obterse nesta modalidade é de 8 puntos sobre 10.\n"
    )
    assert join_list_dashes(raw) == expected


@pytest.mark.parametrize(
    "raw",
    ["-\n\nTexto\n", "palabra-\nseguinte\n", "- Xa na mesma liña\n"],
    ids=["dash_before_blank_line", "hyphen_at_end_of_word", "dash_already_joined"],
)
def test_join_list_dashes_leaves_other_dashes_alone(raw):
    # Synthetic: only a line that is nothing but "-" followed by text on the
    # next line is joined
    assert join_list_dashes(raw) == raw


# Dash-only lines of tfg-grei before join_list_dashes
TFG_GREI_DASH_LINES = 4


def test_join_list_dashes_on_the_real_document():
    pages = extract_pages(CURRENT_DIR / "tfg-grei_2025-10-24_consolidado.pdf")
    text = "".join(
        normalize_whitespace(remove_tfg_grei_frame(normalize_whitespace(page))) for page in pages
    )
    before = text.splitlines()
    after = join_list_dashes(text).splitlines()
    dash_lines = before.count("-")
    assert dash_lines == TFG_GREI_DASH_LINES
    assert "-" not in after
    # Every dash-only line becomes a "- " item; items already joined stay as they were
    items_before = sum(line.startswith("- ") for line in before)
    items_after = sum(line.startswith("- ") for line in after)
    assert items_after == items_before + dash_lines


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "CAPÍTULO\nIV.\nDA\nPROGRAMACIÓN\nDOCENTE\nE\nAVALIACIÓN\nDO\n"
            "ESTUDANTADO DE ENSINANZAS QUE CONDUCEN Á OBTENCIÓN DUN TÍTULO\n"
            "OFICIAL\n"
            "\n"
            "Artigo 10. Programación docente das ensinanzas universitarias que conducen á\n",
            "CAPÍTULO IV. DA PROGRAMACIÓN DOCENTE E AVALIACIÓN DO ESTUDANTADO "
            "DE ENSINANZAS QUE CONDUCEN Á OBTENCIÓN DUN TÍTULO OFICIAL\n"
            "\n"
            "Artigo 10. Programación docente das ensinanzas universitarias que conducen á\n",
        ),
        (
            "CAPÍTULO\nX:\nORGANIZACIÓN,\nPROMOCIÓN\nE\nPARTICIPACIÓN\nEN\n"
            "ACTIVIDADES CULTURAIS, ARTÍSTICAS, DEPORTIVAS, DE REPRESENTACIÓN\n"
            "ESTUDANTIL, SOLIDARIAS E DE COOPERACIÓN\n"
            "\n"
            "Artigo 34. Actividades formativas, culturais, artísticas e deportivas\n",
            "CAPÍTULO X: ORGANIZACIÓN, PROMOCIÓN E PARTICIPACIÓN EN ACTIVIDADES CULTURAIS, "
            "ARTÍSTICAS, DEPORTIVAS, DE REPRESENTACIÓN ESTUDANTIL, SOLIDARIAS E DE COOPERACIÓN\n"
            "\n"
            "Artigo 34. Actividades formativas, culturais, artísticas e deportivas\n",
        ),
    ],
    ids=["chapter_iv", "chapter_x"],
)
def test_join_chapter_titles(raw, expected):
    # Literal lines 345-356 and 856-866 of the Estatuto raw dump, after normalize_whitespace
    assert join_chapter_titles(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "CAPÍTULO I. ÁMBITO DE APLICACIÓN E PRINCIPIOS XERAIS.\n\nArtigo 1. Obxecto do Estatuto\n",
        "Capítulo 1. Disposicións xerais\nArtigo 1. Obxecto\n",
    ],
    ids=["title_already_on_one_line", "lowercase_capitulo"],
)
def test_join_chapter_titles_leaves_other_lines_alone(raw):
    # First: literal lines 45-47 of the Estatuto raw dump. Second: synthetic, in the
    # style of tfg-grei ("Capítulo"), which the Estatuto rule must not touch
    assert join_chapter_titles(raw) == raw


def test_join_chapter_titles_needs_the_whole_word():
    # Synthetic: "CAPÍTULOS" is another word, so its line and the next one stay apart
    text = "CAPÍTULOS\nseguintes\n"
    assert join_chapter_titles(text) == text


# Chapters of the Estatuto
ESTATUTO_CHAPTERS = 13
# Fewest words a joined title can have: "CAPÍTULO", its number and one word of its name
MIN_TITLE_WORDS = 3


def test_join_chapter_titles_on_the_real_document():
    pages = extract_pages(CURRENT_DIR / "estatuto-estudantado_2019-11-28_base.pdf")
    text = join_chapter_titles("".join(normalize_whitespace(page) for page in pages))
    titles = [line for line in text.splitlines() if line.startswith("CAPÍTULO")]
    assert len(titles) == ESTATUTO_CHAPTERS
    # No title may have swallowed the first article of its chapter
    assert not any("Artigo" in title for title in titles)
    # Every title has its number and its name on the same line
    # At least three words: "CAPÍTULO", the number and at least one word of the
    # chapter's name
    assert all(len(title.split()) >= MIN_TITLE_WORDS for title in titles)
