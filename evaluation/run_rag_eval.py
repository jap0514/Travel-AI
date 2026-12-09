"""Run R1-R4 RAG retrieval comparisons over the 100-query dataset."""

from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import sys
import time
import zlib
from dataclasses import dataclass
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.models import (
    FieldCondition,
    Filter,
    FusionQuery,
    MatchValue,
    Prefetch,
    SparseVector,
)
from sentence_transformers import CrossEncoder, SentenceTransformer

from rag_metrics import ndcg_at_k, recall_at_k, reciprocal_rank_at_k


EVALUATION_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = EVALUATION_ROOT.parent
PYTHON_ENV = PROJECT_ROOT / "Travel_python" / "travel_ai_python" / ".env"

MODE_KEYS = {
    "dense": "R1",
    "bm25": "R2",
    "rrf": "R3",
    "rerank": "R4",
}


@dataclass
class RetrievalHit:
    id: Any
    score: float
    payload: dict[str, Any]
    collection_name: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--queries",
        type=Path,
        default=EVALUATION_ROOT / "datasets" / "rag_queries.jsonl",
    )
    parser.add_argument(
        "--labels",
        type=Path,
        default=EVALUATION_ROOT / "datasets" / "rag_labels.jsonl",
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--candidate-k", type=int, default=20)
    parser.add_argument("--metric-k", type=int, default=10)
    parser.add_argument(
        "--modes",
        nargs="+",
        choices=list(MODE_KEYS),
        default=list(MODE_KEYS),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=EVALUATION_ROOT / "results",
    )
    parser.add_argument("--allow-missing-sparse", action="store_true")
    parser.add_argument("--allow-client-version-mismatch", action="store_true")
    return parser.parse_args()


def load_env(path: Path) -> dict[str, str]:
    values = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def tokenize(text: str) -> list[str]:
    tokens = [text[index] for index in range(len(text))]
    tokens.extend(text[index:index + 2] for index in range(len(text) - 1))
    return tokens


def query_sparse_vector(query: str) -> SparseVector | None:
    term_frequency: dict[str, int] = {}
    for token in tokenize(query):
        term_frequency[token] = term_frequency.get(token, 0) + 1
    terms = sorted(term_frequency.items(), key=lambda item: item[1], reverse=True)[:64]
    if not terms:
        return None
    return SparseVector(
        indices=[zlib.crc32(term.encode()) % 100_000 for term, _ in terms],
        values=[float(score) for _, score in terms],
    )


def city_filter(city: str) -> Filter | None:
    if not city or city == "未知":
        return None
    return Filter(must=[FieldCondition(key="city", match=MatchValue(value=city))])


def validate_qdrant_client_version(
    expected: str,
    *,
    allow_mismatch: bool,
) -> str:
    installed = version("qdrant-client")
    if installed != expected and not allow_mismatch:
        raise RuntimeError(
            f"qdrant-client {installed} does not match expected {expected}. "
            "Rebuild dependencies from requirements.txt or explicitly pass "
            "--allow-client-version-mismatch."
        )
    return installed


def audit_sparse_coverage(
    *,
    client: QdrantClient,
    collections: list[str],
    allow_missing: bool,
) -> dict[str, dict[str, int]]:
    report = {}
    for collection in collections:
        points, _ = client.scroll(
            collection_name=collection,
            limit=10_000,
            with_payload=False,
            with_vectors=True,
        )
        missing = sum(
            1
            for point in points
            if not isinstance(point.vector, dict) or point.vector.get("text") is None
        )
        report[collection] = {"points": len(points), "missing_sparse": missing}
    missing_total = sum(item["missing_sparse"] for item in report.values())
    if missing_total and not allow_missing:
        raise RuntimeError(
            f"{missing_total} points are missing text sparse vectors. "
            "Run scripts/rebuild_sparse_vectors.py --apply before evaluating "
            "BM25/RRF/rerank, or explicitly pass --allow-missing-sparse."
        )
    return report


def payload_text(payload: dict[str, Any]) -> str:
    return (
        payload.get("content")
        or payload.get("embedding_text")
        or payload.get("history")
        or payload.get("highlights")
        or json.dumps(payload, ensure_ascii=False)
    )


def merge_ranked_collections(
    collection_hits: dict[str, list[Any]],
) -> list[Any]:
    scored: dict[str, tuple[Any, float]] = {}
    for hits in collection_hits.values():
        for rank, hit in enumerate(hits, start=1):
            document_id = (
                (hit.payload or {}).get("document_id")
                or f"{hit.collection_name}:{hit.id}"
            )
            contribution = 1.0 / (60 + rank)
            if document_id not in scored:
                scored[document_id] = (hit, contribution)
            else:
                existing_hit, score = scored[document_id]
                scored[document_id] = (existing_hit, score + contribution)
    return [
        hit for hit, _ in sorted(
            scored.values(),
            key=lambda item: item[1],
            reverse=True,
        )
    ]


def search_mode(
    *,
    mode: str,
    query: dict[str, Any],
    client: QdrantClient,
    embedding_model: SentenceTransformer,
    reranker: CrossEncoder | None,
    candidate_k: int,
    metric_k: int,
) -> list[Any]:
    dense_vector = embedding_model.encode(query["query"], normalize_embeddings=True).tolist()
    sparse_vector = query_sparse_vector(query["query"])
    query_filter = city_filter(query.get("city", ""))
    per_collection_hits = {}

    for collection in query["collections"]:
        if mode == "dense":
            hits = client.query_points(
                collection_name=collection,
                query=dense_vector,
                query_filter=query_filter,
                limit=candidate_k,
                with_payload=True,
            ).points
        elif mode == "bm25":
            if sparse_vector is None:
                hits = []
            else:
                hits = client.query_points(
                    collection_name=collection,
                    query=sparse_vector,
                    using="text",
                    query_filter=query_filter,
                    limit=candidate_k,
                    with_payload=True,
                ).points
        else:
            prefetch = [Prefetch(query=dense_vector, limit=candidate_k)]
            if sparse_vector is not None:
                prefetch.append(
                    Prefetch(query=sparse_vector, using="text", limit=candidate_k)
                )
            hits = client.query_points(
                collection_name=collection,
                query=FusionQuery(fusion="rrf"),
                prefetch=prefetch,
                query_filter=query_filter,
                limit=candidate_k,
                with_payload=True,
            ).points
        per_collection_hits[collection] = [
            RetrievalHit(
                id=hit.id,
                score=float(hit.score or 0.0),
                payload=hit.payload or {},
                collection_name=collection,
            )
            for hit in hits
        ]

    merged = merge_ranked_collections(per_collection_hits)
    if mode == "rerank":
        if reranker is None:
            raise RuntimeError("Rerank mode requires a CrossEncoder model.")
        candidates = merged[:candidate_k]
        pairs = [(query["query"], payload_text(hit.payload or {})) for hit in candidates]
        scores = reranker.predict(pairs) if pairs else []
        merged = [
            hit
            for hit, _ in sorted(
                zip(candidates, scores),
                key=lambda item: item[1],
                reverse=True,
            )
        ]
    return merged[:metric_k]


def summarize(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(row["mode"], []).append(row)

    summary = []
    for mode, mode_rows in grouped.items():
        latencies = [float(row["latency_ms"]) for row in mode_rows]
        latencies.sort()
        p95_index = max(0, min(len(latencies) - 1, round(0.95 * len(latencies)) - 1))
        statement: dict[str, Any] = {
            "mode": mode,
            "mode_key": MODE_KEYS[mode],
            "runs": len(mode_rows),
        }
        metric_fields = (
            "recall_at_1",
            "recall_at_3",
            "recall_at_5",
            "recall_at_10",
            "mrr_at_10",
            "ndcg_at_10",
        )
        for field in metric_fields:
            repeat_means = []
            for repeat in sorted({int(row["repeat"]) for row in mode_rows}):
                repeat_rows = [
                    row for row in mode_rows if int(row["repeat"]) == repeat
                ]
                repeat_means.append(statistics.mean(
                    float(row[field]) for row in repeat_rows
                ))
            statement[field] = statistics.mean(repeat_means)
            statement[f"{field}_std"] = (
                statistics.stdev(repeat_means)
                if len(repeat_means) > 1
                else 0.0
            )
        statement["latency_mean_ms"] = statistics.mean(latencies)
        statement["latency_std_ms"] = (
            statistics.stdev(latencies)
            if len(latencies) > 1
            else 0.0
        )
        statement["latency_p95_ms"] = latencies[p95_index]
        summary.append(statement)
    return summary


def main() -> int:
    args = parse_args()
    env = load_env(PYTHON_ENV)
    host = env.get("QDRANT_HOST", os.getenv("QDRANT_HOST", "localhost"))
    port = int(env.get("QDRANT_PORT", os.getenv("QDRANT_PORT", "6333")))
    embedding_name = env.get(
        "RAG_EMBEDDING_MODEL",
        os.getenv("RAG_EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2"),
    )
    reranker_name = env.get(
        "RAG_RERANK_MODEL",
        os.getenv(
            "RAG_RERANK_MODEL",
            "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
        ),
    )

    queries = load_jsonl(args.queries)
    labels = {item["id"]: item for item in load_jsonl(args.labels)}
    if args.limit is not None:
        queries = queries[: max(0, args.limit)]

    client = QdrantClient(host=host, port=port, check_compatibility=False)
    expected_client = env.get(
        "QDRANT_CLIENT_TARGET_VERSION",
        os.getenv("QDRANT_CLIENT_TARGET_VERSION", "1.13.2"),
    )
    installed_client = validate_qdrant_client_version(
        expected_client,
        allow_mismatch=args.allow_client_version_mismatch,
    )
    requested_collections = sorted({
        collection
        for query in queries
        for collection in query["collections"]
    })
    sparse_report = audit_sparse_coverage(
        client=client,
        collections=requested_collections,
        allow_missing=args.allow_missing_sparse,
    )
    print(json.dumps({
        "qdrant_client": installed_client,
        "expected_qdrant_client": expected_client,
        "sparse_coverage": sparse_report,
    }, ensure_ascii=False, indent=2))
    embedding_model = SentenceTransformer(embedding_name)
    reranker = (
        CrossEncoder(reranker_name, device="cpu")
        if "rerank" in args.modes
        else None
    )
    run_id = datetime.now().strftime("rag-%Y%m%d-%H%M%S")
    rows: list[dict[str, Any]] = []

    for mode in args.modes:
        for repeat in range(1, args.repeats + 1):
            for query in queries:
                started = time.perf_counter()
                hits = search_mode(
                    mode=mode,
                    query=query,
                    client=client,
                    embedding_model=embedding_model,
                    reranker=reranker,
                    candidate_k=args.candidate_k,
                    metric_k=args.metric_k,
                )
                latency_ms = round((time.perf_counter() - started) * 1000, 2)
                retrieved_ids = [
                    (hit.payload or {}).get("document_id")
                    or f"{hit.collection_name}:{hit.id}"
                    for hit in hits
                ]
                relevant_docs = labels[query["id"]]["relevant_docs"]
                relevance_by_id = {
                    item["document_id"]: int(item.get("grade", 1))
                    for item in relevant_docs
                }
                row = {
                    "run_id": run_id,
                    "mode": mode,
                    "mode_key": MODE_KEYS[mode],
                    "repeat": repeat,
                    "query_id": query["id"],
                    "query_type": query["query_type"],
                    "latency_ms": latency_ms,
                    "recall_at_1": recall_at_k(retrieved_ids, relevance_by_id, 1),
                    "recall_at_3": recall_at_k(retrieved_ids, relevance_by_id, 3),
                    "recall_at_5": recall_at_k(retrieved_ids, relevance_by_id, 5),
                    "recall_at_10": recall_at_k(retrieved_ids, relevance_by_id, 10),
                    "mrr_at_10": reciprocal_rank_at_k(retrieved_ids, relevance_by_id, 10),
                    "ndcg_at_10": ndcg_at_k(retrieved_ids, relevance_by_id, 10),
                    "relevant_docs": json.dumps(
                        list(relevance_by_id), ensure_ascii=False
                    ),
                    "retrieved_docs": json.dumps(retrieved_ids, ensure_ascii=False),
                }
                rows.append(row)
            print(
                f"[{MODE_KEYS[mode]} {mode}] repeat={repeat} "
                f"completed {len(queries)} queries",
                flush=True,
            )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for mode in args.modes:
        mode_rows = [row for row in rows if row["mode"] == mode]
        path = args.output_dir / f"rag_{MODE_KEYS[mode].lower()}.csv"
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(mode_rows[0]))
            writer.writeheader()
            writer.writerows(mode_rows)

    summary = summarize(rows)
    summary_path = args.output_dir / "rag_r1_r4.csv"
    with summary_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
