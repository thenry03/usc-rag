"""Phase 1 pipeline: turn every document in data/current/ into clean text.

Run it with: uv run python -m usc_rag.preprocess

It writes one .txt per document to data/processed/text, with the same name as
the original. Each document type gets its own cleaning rules (its "profile");
the common rules are applied to all of them.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from usc_rag.clean import (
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
from usc_rag.config import CURRENT_DIR, PROCESSED_TEXT_DIR, PROJECT_ROOT, SUPPORTED_SUFFIXES
from usc_rag.extract import extract_pages

# A text rule that takes text and returns the cleaned text
# Every clean.py rule takes a string and returns a string; is_sede_extra_page is not a
# rule but the predicate of drops_page
Rule = Callable[[str], str]


# frozen=True: a profile cannot be changed after it is created
@dataclass(frozen=True)
class Profile:
    """The cleaning rules of one document type."""

    # Applied to each page on its own (frames, page numbers, annotations and bullets)
    # (remove_dog_frame,) is a tuple with one rule; () is a tuple with none
    page_rules: tuple[Rule, ...] = ()
    # Applied once to the whole document, after the common rules
    document_rules: tuple[Rule, ...] = ()
    # Tells whether a page is not part of the norm and must be dropped
    # A predicate on the page text, or None if no page is ever dropped
    drops_page: Callable[[str], bool] | None = None


# Profile definitions
DOG = Profile(page_rules=(remove_dog_frame,))
SEDE = Profile(page_rules=(remove_sede_frame,), drops_page=is_sede_extra_page)
TFG_USC = Profile(
    page_rules=(remove_sede_frame, normalize_symbol_bullets), drops_page=is_sede_extra_page
)
TFG_GREI = Profile(page_rules=(remove_tfg_grei_frame,))
ESTATUTO = Profile(document_rules=(join_chapter_titles,))
TRANSCRIPTION = Profile(page_rules=(remove_annotation_lines,))

# Every document in data/current/ and its type. A new document must be added here:
# both write_all and a test fail if one is missing
PROFILES: dict[str, Profile] = {
    "asistencia_2024-11-25_base.pdf": SEDE,
    "avaliacion_2011-06-15_base.pdf": DOG,
    "avaliacion_2017-04-05_mod.pdf": DOG,
    "avaliacion_2025-04-30_mod.pdf": SEDE,
    "estatuto-estudantado_2019-11-28_base.pdf": ESTATUTO,
    "permanencia_2012-06-05_base.pdf": DOG,
    "permanencia_2013-05-30_correccion.txt": TRANSCRIPTION,
    "permanencia_2014-11-03_mod.pdf": DOG,
    "permanencia_2015-05-08_mod.txt": TRANSCRIPTION,
    "permanencia_2024-07-24_mod.pdf": DOG,
    "tfg-grei_2025-10-24_consolidado.pdf": TFG_GREI,
    "tfg-usc_2024-07-24_consolidado.pdf": TFG_USC,
}

# Every document goes through them, in this order. expand_ligatures goes first because
# SPLIT_WORD needs a letter before the hyphen and a ligature does not count as one: in
# "o\ufb01-\ncina", the word would stay split. Known limit: join_split_words also merges a
# hyphenated compound split across two lines
COMMON_RULES: tuple[Rule, ...] = (expand_ligatures, join_split_words, join_list_dashes)


def clean_document(path: Path) -> str:
    """Extract a document and apply its cleaning rules, in order."""
    profile = PROFILES[path.name]
    # 1. Each page, with its whitespace tidied: the page rules expect it
    pages = [normalize_whitespace(page) for page in extract_pages(path)]
    # 2. Pages that are not part of the norm are dropped
    if profile.drops_page is not None:
        pages = [page for page in pages if not profile.drops_page(page)]
    # 3. Page rules, tidying again after each one
    for rule in profile.page_rules:
        pages = [normalize_whitespace(rule(page)) for page in pages]
    # 4. Pages joined: each one ends in exactly one "\n", so nothing else is needed
    text = "".join(pages)
    # 5. Rules on the whole document: first the common ones, then those of its type
    for rule in COMMON_RULES + profile.document_rules:
        text = rule(text)
    # 6. A last tidy-up, so the output always meets the format contract
    text = normalize_whitespace(text)
    # A scanned PDF, or a document with every page dropped, must not become an empty file
    if not text.strip():
        raise ValueError(f"No text left after cleaning: {path.name}")
    return text


def _check_corpus_matches_profiles() -> None:
    """Raise ValueError unless data/current/ and PROFILES list the same documents.

    Without this, write_all, which goes through PROFILES, would silently skip a new document.
    """
    on_disk = {path.name for path in CURRENT_DIR.iterdir() if path.suffix in SUPPORTED_SUFFIXES}
    missing_on_disk = sorted(set(PROFILES) - on_disk)
    without_profile = sorted(on_disk - set(PROFILES))
    if missing_on_disk or without_profile:
        raise ValueError(
            f"{CURRENT_DIR} does not match PROFILES. "
            f"Missing documents: {missing_on_disk}. Documents without a profile: {without_profile}."
        )


def write_all(output_dir: Path = PROCESSED_TEXT_DIR) -> list[Path]:
    """Clean every document and write it as UTF-8 text with Unix line endings."""
    # Before writing anything, so that a mismatch leaves the output as it was
    _check_corpus_matches_profiles()
    # Creates dir if it doesn't exist, including parent dirs
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name in sorted(PROFILES):
        source = CURRENT_DIR / name
        # .stem is the name without its extension
        target = output_dir / f"{source.stem}.txt"
        # Writes text with accents and "ñ" and Unix end of lines
        # newline="\n": always LF, even if this runs on Windows
        target.write_text(clean_document(source), encoding="utf-8", newline="\n")
        written.append(target)
    return written


def main() -> None:
    """Run the pipeline and print the path of every text written."""
    for path in write_all():
        print(path.relative_to(PROJECT_ROOT))


# Only when run as a command, not when imported (for example, by the tests)
if __name__ == "__main__":
    main()
