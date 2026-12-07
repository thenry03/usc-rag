"""Tests for the precept chunker."""

import pytest

from usc_rag.chunk import PRECEPT_PATTERN, split_into_precepts

# Real headings from the cleaned texts, one per variant
PRECEPT_LINES = [
    "Artigo 1. Sistemas de avaliación",
    "Artigo 8.- Revisión de cualificacións.",
    "Artigo 36: Peticións, reclamacións e queixas",
    "Artigo único",
    "«Artigo 10. Actuación de oficio da Comisión",
    "ARTIGO 1. Obxecto",
    "Disposición derrogatoria",
    "Disposición adicional:",
    "«Disposición adicional cuarta",
    "DISPOSICIÓN FINAL. ENTRADA EN VIGOR",
]

# Lines that must not start a chunk
NON_PRECEPT_LINES = [
    "artigo 115 dos estatutos da Universidade de Santiago de Compostela (USC), establece",
    "Precisamente o artigo 9.2. desta norma inclúe entre os deberes do",
    "conforme ao establecido na Disposición adicional cuarta desta normativa",
    "Artigo 6 apartados 3 e 4 nova redacción",
    "CAPÍTULO II. DOS DEREITOS DO ESTUDANTADO",
    "Capítulo 1. Consideracións Xerais",
    "TÍTULO I",
]


@pytest.mark.parametrize("line", PRECEPT_LINES)
def test_pattern_matches_precept_headings(line):
    assert PRECEPT_PATTERN.search(line)


@pytest.mark.parametrize("line", NON_PRECEPT_LINES)
def test_pattern_ignores_other_lines(line):
    assert not PRECEPT_PATTERN.search(line)


def test_split_keeps_preamble_and_one_chunk_precept():
    text = "Título\nPreámbulo.\nArtigo 1. Obxecto\nTexto.\nDisposición derradeira\nFin.\n"
    assert split_into_precepts(text) == [
        "Título\nPreámbulo.\n",
        "Artigo 1. Obxecto\nTexto.\n",
        "Disposición derradeira\nFin.\n",
    ]


def test_split_without_preamble_has_no_empty_chunk():
    text = "Artigo 1. Obxecto\nTexto.\n"
    assert split_into_precepts(text) == [text]


def test_split_without_precepts_returns_whole_text():
    text = "Corrección de erros.\nOnde di: ...\n"
    assert split_into_precepts(text) == [text]
