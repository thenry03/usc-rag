# USC-RAG

Local assistant powered by Retrieval-Augmented Generation that answers questions about the regulations of the University of Santiago de Compostela (USC) with a small language model running on consumer hardware. It answers only from official documents, cites the article it relies on, and abstains when the answer is not in the corpus.

This repository is the codebase of my bachelor's thesis (Computer Engineering, ETSE-USC). The research question: how far can a local small model with RAG replace a large hosted model, and at what cost?

**Status**: prototype in progress. Phase 0 (repository and environment).

# Quickstart

Requires [uv](https://docs.astral.sh/uv/)

git clone git@github.com/thenry03/usc-rag.git
cd usc-rag
uv sync
uv run pytest

## Repository layout

| Path | Purpose |
| --- | --- |
| `data/current/` | Corpus that gets indexed (official documents, in Galician) |
| `data/scanned`, `data/excluded` | Original scans and excluded documents, kept for traceability |
| `data/sources.csv` | Evaluation questions with expected answers. |
| `src/usc_rag/` | Python package, one module per pipeline stage |
| `tests/` | pytest suite |

## Data

The regulations under `data/` are official documents published by the USC and the Diario Oficial de Galicia. They are included unmodified for reproducibility; `data/sources.csv` records where each one comes from.

## Frozen inference settings

`qwen3.5:4b` served by Ollama, temperature 0, seed 42, reasoning disabled, one clean context per question.