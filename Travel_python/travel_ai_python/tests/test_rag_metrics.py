import sys
from pathlib import Path


EVALUATION_ROOT = Path(__file__).resolve().parents[3] / "evaluation"
sys.path.insert(0, str(EVALUATION_ROOT))

from rag_metrics import ndcg_at_k, recall_at_k, reciprocal_rank_at_k  # noqa: E402


def test_recall_and_mrr() -> None:
    ranked = ["a", "b", "c", "d"]
    relevant = {"c", "d"}

    assert recall_at_k(ranked, relevant, 1) == 0
    assert recall_at_k(ranked, relevant, 3) == 0.5
    assert recall_at_k(ranked, relevant, 4) == 1.0
    assert reciprocal_rank_at_k(ranked, relevant, 10) == 1 / 3


def test_ndcg_with_graded_relevance() -> None:
    assert ndcg_at_k(["a", "b"], {"a": 2, "b": 1}, 2) == 1.0
    assert ndcg_at_k(["b", "a"], {"a": 2, "b": 1}, 2) < 1.0
    assert ndcg_at_k(["x"], {}, 10) == 0.0
