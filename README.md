# USC-RAG

Local assistant powered by Retrieval-Augmented Generation that answers questions about the regulations of the University of Santiago de Compostela (USC) with a small language model running on consumer hardware. It answers only from official documents, cites the article it relies on, and abstains when the answer is not in the corpus.

This repository is the codebase of my bachelor's thesis (Computer Engineering, ETSE-USC). The research question: how far can a local small model with RAG replace a large hosted model, and at what cost?

**Status**: prototype in progress. Phase 1 (text extraction and cleaning) closed.

## Quickstart

Requires [uv](https://docs.astral.sh/uv/).

Get the code and install the environment:

```bash
git clone git@github.com:thenry03/usc-rag.git
cd usc-rag
uv sync
```

Turn every document in `data/current/` into clean text in `data/processed/text/`:

```bash
uv run python -m usc_rag.preprocess
```

Run the tests and the linter and formatter checks:

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

## Repository layout

| Path | Purpose |
| --- | --- |
| `data/current/` | Corpus that gets indexed (official documents, in Galician) |
| `data/scanned/`, `data/excluded/` | Original scans and excluded documents, kept for traceability |
| `data/processed/` | Output of the pipeline, ignored by git |
| `data/sources.csv` | Where each document comes from: title, issuer, dates, URL and status |
| `data/questions.csv` | Evaluation questions with expected answers |
| `src/usc_rag/` | Python package, one module per pipeline stage |
| `tests/` | pytest suite |

## Data

The regulations under `data/` are official documents published by the USC and the Diario Oficial de Galicia. The PDFs are included unmodified for reproducibility; `data/sources.csv` records where each document comes from.

`permanencia_2013-05-30_correccion.txt` and `permanencia_2015-05-08_mod.txt` in `data/current/` are transcriptions of scanned documents; the original scans are in `data/scanned/`.

## Frozen inference settings

`qwen3.5:4b` served by Ollama, temperature 0, seed 42, reasoning disabled, one clean context per question.