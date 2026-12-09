"""Deterministic sparse-vector construction shared by indexing and retrieval."""

from __future__ import annotations

import math
import zlib
from dataclasses import dataclass


SPARSE_VECTOR_SIZE = 100_000
MAX_SPARSE_TERMS = 64


@dataclass(frozen=True)
class SparseVectorData:
    indices: list[int]
    values: list[float]

    def as_dict(self) -> dict[str, list[int] | list[float]]:
        return {"indices": self.indices, "values": self.values}


def tokenize(text: str) -> list[str]:
    """Use deterministic Chinese character and bigram tokens."""
    compact = "".join(str(text or "").split())
    tokens = list(compact)
    tokens.extend(compact[index:index + 2] for index in range(len(compact) - 1))
    return tokens


def _term_counts(tokens: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for token in tokens:
        counts[token] = counts.get(token, 0) + 1
    return counts


def _coalesce_index_collisions(
    scored_terms: list[tuple[str, float]],
) -> tuple[list[int], list[float]]:
    scores_by_index: dict[int, float] = {}
    for term, score in scored_terms:
        index = zlib.crc32(term.encode("utf-8")) % SPARSE_VECTOR_SIZE
        scores_by_index[index] = scores_by_index.get(index, 0.0) + float(score)
    ordered = sorted(scores_by_index.items(), key=lambda item: item[0])
    return [index for index, _ in ordered], [score for _, score in ordered]


def build_query_sparse_vector(
    text: str,
    *,
    max_terms: int = MAX_SPARSE_TERMS,
) -> SparseVectorData:
    """Build a query-side sparse vector using deterministic term frequencies."""
    counts = _term_counts(tokenize(text))
    ranked = sorted(
        counts.items(),
        key=lambda item: (-item[1], item[0]),
    )[:max_terms]
    indices, values = _coalesce_index_collisions(ranked)
    return SparseVectorData(indices=indices, values=values)


def build_document_sparse_vector(
    text: str,
    corpus_texts: list[str],
    *,
    max_terms: int = MAX_SPARSE_TERMS,
) -> SparseVectorData:
    """Build a BM25-weighted document vector from the current collection corpus."""
    corpus_tokens = [tokenize(item) for item in corpus_texts if str(item or "").strip()]
    if not corpus_tokens:
        return SparseVectorData(indices=[], values=[])

    doc_frequencies: dict[str, int] = {}
    for tokens in corpus_tokens:
        for term in set(tokens):
            doc_frequencies[term] = doc_frequencies.get(term, 0) + 1

    document_count = len(corpus_tokens)
    average_length = sum(len(tokens) for tokens in corpus_tokens) / document_count
    if average_length <= 0:
        return SparseVectorData(indices=[], values=[])

    doc_tokens = tokenize(text)
    if not doc_tokens:
        return SparseVectorData(indices=[], values=[])

    k1, b = 1.5, 0.75
    document_length = len(doc_tokens)
    scores: list[tuple[str, float]] = []
    for term, frequency in _term_counts(doc_tokens).items():
        doc_frequency = doc_frequencies.get(term, 0)
        if doc_frequency == 0:
            continue
        inverse_document_frequency = math.log(
            (document_count - doc_frequency + 0.5)
            / (doc_frequency + 0.5)
            + 1
        )
        normalized_frequency = (
            frequency * (k1 + 1)
            / (
                frequency
                + k1 * (1 - b + b * document_length / average_length)
            )
        )
        scores.append((term, inverse_document_frequency * normalized_frequency))

    ranked = sorted(scores, key=lambda item: (-item[1], item[0]))[:max_terms]
    indices, values = _coalesce_index_collisions(ranked)
    return SparseVectorData(indices=indices, values=values)
