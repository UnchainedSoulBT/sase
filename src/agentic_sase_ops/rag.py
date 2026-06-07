"""Lexical retrieval over the bundled SASE/ZTNA docs, with citations.

Why lexical and not embeddings? The demo must run fully offline with no API key
and no model download. A TF-IDF cosine retriever over a small, curated corpus is
deterministic, dependency-free, and a legitimate form of retrieval-augmented
generation — it just ranks by term overlap instead of semantic vectors.

Documents are split into chunks at markdown ``##`` headings so that each
retrieved unit carries a precise, human-readable citation like::

    ztna-access-policies.md > Revoking application access
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .config import DOCS_DIR

_TOKEN_RE = re.compile(r"[a-z0-9]+")
# Common words that carry no retrieval signal for this domain.
_STOPWORDS = frozenset(
    ["a", "an", "the", "and", "or", "of", "to", "for", "in", "on", "at", "is", "are", "be", "by", "with", "from", "this", "that", "these", "those", "how", "do", "does", "can", "could", "should", "i", "we", "you", "it", "as", "into", "our", "your", "their", "his", "her", "them", "please", "need", "want", "using", "use", "make", "made", "get", "got", "new"]
)


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOPWORDS and len(t) > 1]


@dataclass(frozen=True)
class Chunk:
    """A retrievable section of a document."""

    doc_id: str  # e.g. "ztna-access-policies.md"
    heading: str  # e.g. "Revoking application access"
    text: str

    @property
    def citation(self) -> str:
        return f"{self.doc_id} > {self.heading}"


@dataclass(frozen=True)
class RetrievedChunk:
    chunk: Chunk
    score: float

    @property
    def citation(self) -> str:
        return self.chunk.citation


def _split_into_chunks(doc_id: str, content: str) -> list[Chunk]:
    """Split a markdown doc into chunks keyed by ``##`` headings.

    Text before the first ``##`` (typically the ``#`` title + intro) becomes an
    "Overview" chunk so no content is lost.
    """
    chunks: list[Chunk] = []
    heading = "Overview"
    buf: list[str] = []

    def flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            chunks.append(Chunk(doc_id=doc_id, heading=heading, text=body))

    for line in content.splitlines():
        if line.startswith("## "):
            flush()
            heading = line[3:].strip()
            buf = []
        elif line.startswith("# "):
            # Document title — keep its text in the overview body.
            buf.append(line[2:].strip())
        else:
            buf.append(line)
    flush()
    return chunks


class RagIndex:
    """An in-memory TF-IDF index over markdown chunks."""

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self._tokens = [tokenize(f"{c.heading} {c.text}") for c in chunks]
        self._tfs = [Counter(toks) for toks in self._tokens]
        n = len(chunks)
        df: Counter[str] = Counter()
        for toks in self._tokens:
            df.update(set(toks))
        # Smoothed inverse document frequency.
        self._idf = {term: math.log((1 + n) / (1 + d)) + 1.0 for term, d in df.items()}
        self._norms = [self._vector_norm(tf) for tf in self._tfs]

    def _vector_norm(self, tf: Counter[str]) -> float:
        return math.sqrt(sum((cnt * self._idf.get(term, 0.0)) ** 2 for term, cnt in tf.items()))

    @classmethod
    def from_docs(cls, docs_dir: Path | None = None) -> RagIndex:
        docs_dir = docs_dir or DOCS_DIR
        files = sorted(docs_dir.glob("*.md"))
        if not files:
            raise FileNotFoundError(f"No docs found in {docs_dir}")
        chunks: list[Chunk] = []
        for path in files:
            chunks.extend(_split_into_chunks(path.name, path.read_text(encoding="utf-8")))
        return cls(chunks)

    def retrieve(self, query: str, k: int = 3) -> list[RetrievedChunk]:
        """Return the top-``k`` chunks by TF-IDF cosine similarity to the query."""
        q_tf = Counter(tokenize(query))
        if not q_tf:
            return []
        q_norm = self._vector_norm(q_tf)
        if q_norm == 0:
            return []

        scored: list[RetrievedChunk] = []
        for chunk, tf, norm in zip(self.chunks, self._tfs, self._norms, strict=True):
            if norm == 0:
                continue
            dot = sum(
                cnt * self._idf.get(term, 0.0) * tf.get(term, 0) * self._idf.get(term, 0.0)
                for term, cnt in q_tf.items()
            )
            if dot <= 0:
                continue
            scored.append(RetrievedChunk(chunk=chunk, score=dot / (q_norm * norm)))

        # Sort by score desc, then by citation for a stable, deterministic order.
        scored.sort(key=lambda r: (-r.score, r.citation))
        return scored[:k]
