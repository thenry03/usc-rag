import pytest

from usc_rag.clean import (
    normalize_whitespace,
    remove_annotation_lines,
    remove_dog_frame,
    remove_tfg_grei_frame,
)
from usc_rag.config import CURRENT_DIR
from usc_rag.extract import extract_pages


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


def test_remove_annotation_lines_in_a_signature_block():
    # Literal lines 23-26 of permanencia_2013-05-30_correccion.txt
    raw = "O Reitor\n[Sinatura]\nJuan J. Casares Long\n[Selo da Universidade]\n"
    assert remove_annotation_lines(raw) == "O Reitor\nJuan J. Casares Long\n"


def test_remove_annotation_lines_leaves_blank_lines_to_normalization():
    # Literal lines 1-2 of permanencia_2013-05-30_correccion.txt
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


def test_remove_dog_frame_publication_date_in_june():
    # Synthetic: none of the five DOG headers in the corpus is dated in June ("xuño")
    assert remove_dog_frame("Luns, 3 de xuño de 2013\nTexto\n") == "Texto\n"


DOG_DOCUMENTS = [
    "avaliacion_2011-06-15_base.pdf",
    "avaliacion_2017-04-05_mod.pdf",
    "permanencia_2012-06-05_base.pdf",
    "permanencia_2014-11-03_mod.pdf",
    "permanencia_2024-07-24_mod.pdf",
]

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
        lines = [line for line in page.splitlines() if line]
        assert TFG_GREI_HEADER not in page, f"Page {number}: header left"
        # .isdigit() returns True if all characters within a line are digits
        assert not lines or not lines[0].isdigit(), f"Page {number}: page number left"
    # The title of the regulation looks like the header but must survive
    assert "REGULAMENTO DO TRABALLO FIN DE GRAO" in cleaned[0]
