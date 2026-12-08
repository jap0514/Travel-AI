"""Build a deterministic 100-query RAG dataset from enriched Qdrant payloads."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from qdrant_client import QdrantClient

from rag_metadata import COLLECTION_TYPES


EVALUATION_ROOT = Path(__file__).resolve().parent
DATASET_DIR = EVALUATION_ROOT / "datasets"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="192.168.71.140")
    parser.add_argument("--port", type=int, default=6333)
    return parser.parse_args()


def load_documents(client: QdrantClient) -> dict[str, list[dict[str, Any]]]:
    documents = {}
    for collection in COLLECTION_TYPES:
        points, _ = client.scroll(
            collection_name=collection,
            limit=10_000,
            with_payload=True,
            with_vectors=False,
        )
        documents[collection] = [
            {
                "collection": collection,
                "point_id": point.id,
                "payload": point.payload or {},
            }
            for point in points
        ]
        documents[collection].sort(
            key=lambda item: str(item["payload"].get("document_id") or item["point_id"])
        )
    return documents


def pick(items: list[dict[str, Any]], count: int, offset: int = 0) -> list[dict[str, Any]]:
    if not items:
        return []
    return [items[(offset + index) % len(items)] for index in range(count)]


def label(document: dict[str, Any], grade: int = 2) -> dict[str, Any]:
    payload = document["payload"]
    return {
        "document_id": payload.get("document_id")
        or f"{document['collection']}:{document['point_id']}",
        "collection": document["collection"],
        "point_id": document["point_id"],
        "grade": grade,
    }


def append_query(
    queries: list[dict[str, Any]],
    labels: list[dict[str, Any]],
    *,
    query_id: str,
    query_type: str,
    query: str,
    city: str,
    collections: list[str],
    relevant: list[dict[str, Any]],
    info_points: list[str],
) -> None:
    queries.append({
        "id": query_id,
        "query_type": query_type,
        "query": query,
        "city": city,
        "collections": collections,
        "expected_info_points": info_points,
    })
    labels.append({
        "id": query_id,
        "relevant_docs": [label(document) for document in relevant],
        "notes": f"{query_type} query with deterministic source labels",
    })


def build_dataset(documents: dict[str, list[dict[str, Any]]]) -> tuple[list[dict], list[dict]]:
    queries: list[dict[str, Any]] = []
    labels: list[dict[str, Any]] = []
    attractions = documents["attractions"]
    routes = documents["classic_routes"]
    plans = documents["user_plans"]

    # 20 entity queries.
    entity_docs = (
        pick(attractions, 12, 0)
        + pick(routes, 4, 0)
        + pick(plans, 4, 0)
    )
    for index, document in enumerate(entity_docs, 1):
        payload = document["payload"]
        city = payload.get("city") or payload.get("destination") or "未知"
        if document["collection"] == "attractions":
            name = payload.get("name") or payload.get("title") or "该景点"
            query = f"{city}{name}是什么地方？有什么核心特色？"
            info = [name, payload.get("category", "")]
        else:
            name = payload.get("title") or payload.get("name") or "该行程"
            query = f"{city}{name}包含哪些主要安排？"
            info = [name, f"{payload.get('days', '')}天"]
        append_query(
            queries, labels,
            query_id=f"entity-{index:03d}",
            query_type="entity",
            query=query,
            city=city,
            collections=[document["collection"]],
            relevant=[document],
            info_points=[item for item in info if item],
        )

    # 30 attribute queries.
    attribute_attractions = pick(attractions, 20, 5)
    attraction_fields = [
        ("opening_hours", "开放时间"),
        ("ticket_price", "门票价格"),
        ("duration", "建议游玩时长"),
        ("transportation", "交通方式"),
        ("suitable_for", "适合人群"),
    ]
    for index, document in enumerate(attribute_attractions, 1):
        payload = document["payload"]
        field, label_text = attraction_fields[(index - 1) % len(attraction_fields)]
        value = payload.get(field) or "未提供"
        name = payload.get("name") or "该景点"
        append_query(
            queries, labels,
            query_id=f"attribute-{index:03d}",
            query_type="attribute",
            query=f"{payload.get('city', '')}{name}的{label_text}是什么？",
            city=payload.get("city", "未知"),
            collections=["attractions"],
            relevant=[document],
            info_points=[str(value)],
        )
    for index, document in enumerate(pick(routes, 5, 2), 21):
        payload = document["payload"]
        append_query(
            queries, labels,
            query_id=f"attribute-{index:03d}",
            query_type="attribute",
            query=f"{payload.get('destination', '')}{payload.get('title', '')}是几天行程，风格是什么？",
            city=payload.get("destination", "未知"),
            collections=["classic_routes"],
            relevant=[document],
            info_points=[str(payload.get("days", "")), str(payload.get("style", ""))],
        )
    for index, document in enumerate(pick(plans, 5, 1), 26):
        payload = document["payload"]
        append_query(
            queries, labels,
            query_id=f"attribute-{index:03d}",
            query_type="attribute",
            query=f"{payload.get('destination', '')}这条用户行程的总花费和亮点是什么？",
            city=payload.get("destination", "未知"),
            collections=["user_plans"],
            relevant=[document],
            info_points=[
                str(payload.get("total_cost", "")),
                str(payload.get("highlights_summary", "")),
            ],
        )

    # 30 semantic queries.
    semantic_attractions = pick(attractions, 20, 11)
    for index, document in enumerate(semantic_attractions, 1):
        payload = document["payload"]
        append_query(
            queries, labels,
            query_id=f"semantic-{index:03d}",
            query_type="semantic",
            query=(
                f"去{payload.get('city', '')}想找{payload.get('category', '特色')}类景点，"
                f"类似{payload.get('name', '该景点')}这样适合{payload.get('suitable_for', '旅行者')}的地方"
            ),
            city=payload.get("city", "未知"),
            collections=["attractions"],
            relevant=[document],
            info_points=[
                str(payload.get("category", "")),
                str(payload.get("suitable_for", "")),
            ],
        )
    for index, document in enumerate(pick(routes, 5, 3), 21):
        payload = document["payload"]
        append_query(
            queries, labels,
            query_id=f"semantic-{index:03d}",
            query_type="semantic",
            query=(
                f"{payload.get('destination', '')}想要{payload.get('style', '经典')}风格，"
                f"安排{payload.get('days', '')}天怎么玩"
            ),
            city=payload.get("destination", "未知"),
            collections=["classic_routes"],
            relevant=[document],
            info_points=[str(payload.get("style", "")), str(payload.get("days", ""))],
        )
    for index, document in enumerate(pick(plans, 5, 2), 26):
        payload = document["payload"]
        append_query(
            queries, labels,
            query_id=f"semantic-{index:03d}",
            query_type="semantic",
            query=(
                f"参考一个{payload.get('destination', '')}{payload.get('style', '真实')}用户行程，"
                "重点看体验亮点和踩坑"
            ),
            city=payload.get("destination", "未知"),
            collections=["user_plans"],
            relevant=[document],
            info_points=[
                str(payload.get("highlights_summary", "")),
                str(payload.get("regrets", "")),
            ],
        )

    # 20 multi-hop queries built from same-city document pairs.
    all_documents = attractions + routes + plans
    by_city: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for document in all_documents:
        payload = document["payload"]
        city = payload.get("city") or payload.get("destination")
        if city:
            by_city[city].append(document)
    pairs = []
    for city, city_docs in sorted(by_city.items()):
        unique = []
        seen = set()
        for document in city_docs:
            key = document["payload"].get("document_id")
            if key not in seen:
                seen.add(key)
                unique.append(document)
        for left_index in range(0, len(unique) - 1, 2):
            pairs.append((city, unique[left_index], unique[left_index + 1]))
    while len(pairs) < 20:
        first = all_documents[len(pairs) % len(all_documents)]
        second = routes[len(pairs) % len(routes)]
        city = first["payload"].get("city") or first["payload"].get("destination") or "目标城市"
        pairs.append((city, first, second))
    for index, (city, first, second) in enumerate(pairs[:20], 1):
        first_payload = first["payload"]
        second_payload = second["payload"]
        first_name = first_payload.get("name") or first_payload.get("title") or "景点"
        second_name = second_payload.get("title") or second_payload.get("name") or "行程"
        append_query(
            queries, labels,
            query_id=f"multi-hop-{index:03d}",
            query_type="multi_hop",
            query=f"{city}行程中想结合{first_name}的体验，并参考{second_name}怎么安排？",
            city=city,
            collections=sorted({first["collection"], second["collection"]}),
            relevant=[first, second],
            info_points=[first_name, second_name],
        )

    return queries, labels


def main() -> int:
    args = parse_args()
    client = QdrantClient(host=args.host, port=args.port, check_compatibility=False)
    documents = load_documents(client)
    queries, labels = build_dataset(documents)
    if len(queries) != 100 or len(labels) != 100:
        raise RuntimeError(f"Expected 100 queries/labels, got {len(queries)}/{len(labels)}")
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    queries_path = DATASET_DIR / "rag_queries.jsonl"
    labels_path = DATASET_DIR / "rag_labels.jsonl"
    queries_path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in queries) + "\n",
        encoding="utf-8",
    )
    labels_path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in labels) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "queries": len(queries),
        "labels": len(labels),
        "by_type": dict(sorted(
            (query_type, sum(1 for item in queries if item["query_type"] == query_type))
            for query_type in {item["query_type"] for item in queries}
        )),
        "queries_path": str(queries_path),
        "labels_path": str(labels_path),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
