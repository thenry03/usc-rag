"""Split the cleaned texts into chunks, one per precept (article or provision)."""

import re

# A precept starts a line, optionally inside «» when a modifying norm quotes the new one
# Articles need a number followed by "." or ":", or "único", so that a sentence starting
# with "Artigo 6 apartados..." is not taken as a heading. "ARTIGO" is not in the corpus,
# but is accepted for symmetry with "DISPOSICIÓN"
PRECEPT_PATTERN = re.compile(
    r"^«?(((Artigo|ARTIGO) (\d+[.:]|único))|(Disposición|DISPOSICIÓN) [A-Za-z]+)",
    re.MULTILINE,
)


def split_into_precepts(text: str) -> list[str]:
    """Split a text into chunks that each start at a precept.

    The text before the first precept (title and preamble) becomes its own chunk.
    """
    chunks = []
    starts = [match.start() for match in PRECEPT_PATTERN.finditer(text)]
    boundaries = [0, *starts, len(text)]
    # TODO: maybe change this to use pairwise? Seems less explicit but
    # need to study efficiency
    # Every iteration, chunk_end becomes chunk_start for the new chunk
    for i in range(len(boundaries) - 1):
        chunk_start = boundaries[i]
        chunk_end = boundaries[i + 1]

        chunk = text[chunk_start:chunk_end]
        # Skips chunks that are empty or only whitespace
        if not chunk.strip():
            continue
        chunks.append(chunk)
    return chunks
