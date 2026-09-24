import pytest

from usc_rag.clean import normalize_whitespace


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
