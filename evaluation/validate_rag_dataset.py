"""Validate the generated 100-query RAG dataset and labels."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


EVALUATION_ROOT = Path(__file__).resolve().parent


def load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main() -> int:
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
    args = parser.parse_args()

    queries = load_jsonl(args.queries)
    labels = load_jsonl(args.labels)
    query_ids = {item["id"] for item in queries}
    label_ids = {item["id"] for item in labels}
    counts = Counter(item["query_type"] for item in queries)

    assert len(queries) == 100
    assert len(labels) == 100
    assert len(query_ids) == 100
    assert query_ids == label_ids
    assert counts == {
        "entity": 20,
        "attribute": 30,
        "semantic": 30,
        "multi_hop": 20,
    }
    assert all(item["relevant_docs"] for item in labels)
    print(json.dumps({
        "queries": len(queries),
        "labels": len(labels),
        "query_types": counts,
        "status": "valid",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
