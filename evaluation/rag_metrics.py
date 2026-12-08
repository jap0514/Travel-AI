"""Retrieval metrics for document IDs with graded relevance labels."""

from __future__ import annotations

import math
from typing import Iterable


def recall_at_k(ranked_ids: list[str], relevant_ids: Iterable[str], k: int) -> float:
    relevant = set(relevant_ids)
    if not relevant:
        return 0.0
    retrieved = set(ranked_ids[:k])
    return len(retrieved & relevant) / len(relevant)


def reciprocal_rank_at_k(
    ranked_ids: list[str],
    relevant_ids: Iterable[str],
    k: int = 10,
) -> float:
    relevant = set(relevant_ids)
    for index, document_id in enumerate(ranked_ids[:k], start=1):
        if document_id in relevant:
            return 1.0 / index
    return 0.0


def ndcg_at_k(
    ranked_ids: list[str],
    relevance_by_id: dict[str, int],
    k: int = 10,
) -> float:
    dcg = 0.0
    for index, document_id in enumerate(ranked_ids[:k], start=1):
        grade = relevance_by_id.get(document_id, 0)
        dcg += (2**grade - 1) / math.log2(index + 1)

    ideal_grades = sorted(relevance_by_id.values(), reverse=True)[:k]
    idcg = sum(
        (2**grade - 1) / math.log2(index + 1)
        for index, grade in enumerate(ideal_grades, start=1)
    )
    return dcg / idcg if idcg else 0.0
