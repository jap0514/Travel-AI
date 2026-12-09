from app.rag.sparse import (
    MAX_SPARSE_TERMS,
    build_document_sparse_vector,
    build_query_sparse_vector,
    tokenize,
)


def test_tokenize_emits_unigrams_and_bigrams() -> None:
    assert tokenize("广州塔") == ["广", "州", "塔", "广州", "州塔"]


def test_query_sparse_vector_is_deterministic_and_bounded() -> None:
    first = build_query_sparse_vector("广州 广州塔 旅游")
    second = build_query_sparse_vector("广州 广州塔 旅游")

    assert first == second
    assert first.indices
    assert len(first.indices) == len(set(first.indices))
    assert len(first.indices) <= MAX_SPARSE_TERMS
    assert set(first.indices).isdisjoint({0})


def test_document_sparse_vector_uses_collection_statistics() -> None:
    corpus = [
        "广州塔是广州地标",
        "陈家祠展示广东民间工艺",
        "北京故宫是历史文化景点",
    ]
    vector = build_document_sparse_vector(corpus[0], corpus)

    assert vector.indices
    assert len(vector.indices) == len(vector.values)
    assert all(score > 0 for score in vector.values)
