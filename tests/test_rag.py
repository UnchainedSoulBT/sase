"""Retrieval + citation tests."""

from __future__ import annotations

import pytest

from agentic_sase_ops.rag import RagIndex, tokenize


def test_index_loads_multiple_docs_and_chunks(rag: RagIndex):
    assert len(rag.chunks) > 5
    doc_ids = {c.doc_id for c in rag.chunks}
    assert "ztna-access-policies.md" in doc_ids
    assert "firewall-and-blocking.md" in doc_ids


def test_tokenize_drops_stopwords_and_short_tokens():
    toks = tokenize("How do I block the malicious domain?")
    assert "block" in toks
    assert "malicious" in toks
    assert "the" not in toks  # stopword
    assert "a" not in toks


@pytest.mark.parametrize(
    "query,expected_doc",
    [
        ("revoke a user's access to an application", "ztna-access-policies.md"),
        ("block a phishing domain at the gateway", "firewall-and-blocking.md"),
        ("application is slow, prioritize bandwidth with qos", "bandwidth-and-qos.md"),
        ("sensitive data exfiltration dlp quarantine", "dlp-and-data-protection.md"),
    ],
)
def test_retrieval_ranks_relevant_doc_first(rag: RagIndex, query: str, expected_doc: str):
    hits = rag.retrieve(query, k=3)
    assert hits, "expected at least one hit"
    assert hits[0].chunk.doc_id == expected_doc


def test_citation_format(rag: RagIndex):
    hits = rag.retrieve("revoke application access", k=1)
    citation = hits[0].citation
    assert " > " in citation
    assert citation.endswith(hits[0].chunk.heading)
    assert citation.startswith(hits[0].chunk.doc_id)


def test_scores_descending_and_deterministic(rag: RagIndex):
    hits = rag.retrieve("block malicious domain", k=4)
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)
    # Deterministic: identical query yields identical ordering and scores.
    again = rag.retrieve("block malicious domain", k=4)
    assert [h.citation for h in hits] == [h.citation for h in again]
    assert scores == [h.score for h in again]


def test_empty_or_stopword_query_returns_no_hits(rag: RagIndex):
    assert rag.retrieve("") == []
    assert rag.retrieve("the a an to of") == []
