import pytest

from usc_rag.clean import normalize_whitespace, remove_annotation_lines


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
