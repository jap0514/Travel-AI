"""Backfill missing BM25 sparse vectors without re-encoding dense vectors."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[3]
PYTHON_ROOT = Path(__file__).resolve().parents[1]
if str(PYTHON_ROOT) not in sys.path:
    sys.path.insert(0, str(PYTHON_ROOT))

from qdrant_client import QdrantClient  # noqa: E402
from qdrant_client.models import PointVectors, SparseVector  # noqa: E402

from app.config.settings import settings  # noqa: E402
from app.rag.sparse import build_document_sparse_vector  # noqa: E402


COLLECTIONS = ("attractions", "classic_routes", "user_plans")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "evaluation" / "results" / "rag_sparse_backfill.json",
    )
    return parser.parse_args()


def payload_text(payload: dict[str, Any]) -> str:
    return str(
        payload.get("embedding_text")
        or payload.get("content")
        or payload.get("history")
        or payload.get("highlights")
        or ""
    ).strip()


def has_text_sparse_vector(vector: Any) -> bool:
    return isinstance(vector, dict) and vector.get("text") is not None


def main() -> int:
    args = parse_args()
    client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
    report = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "applied": args.apply,
        "force": args.force,
        "collections": {},
        "errors": [],
    }

    for collection in COLLECTIONS:
        points, _ = client.scroll(
            collection_name=collection,
            limit=10_000,
            with_payload=True,
            with_vectors=True,
        )
        corpus_texts = [
            payload_text(point.payload or {})
            for point in points
            if payload_text(point.payload or {})
        ]
        targets: list[PointVectors] = []
        missing_before = 0
        empty_text = 0

        for point in points:
            payload = point.payload or {}
            text = payload_text(payload)
            sparse_missing = not has_text_sparse_vector(point.vector)
            if sparse_missing:
                missing_before += 1
            if not text:
                empty_text += 1
                continue
            if not sparse_missing and not args.force:
                continue

            sparse = build_document_sparse_vector(text, corpus_texts)
            if not sparse.indices:
                empty_text += 1
                continue
            targets.append(PointVectors(
                id=point.id,
                vector={
                    "text": SparseVector(
                        indices=sparse.indices,
                        values=sparse.values,
                    )
                },
            ))

        updated = 0
        if args.apply and targets:
            for start in range(0, len(targets), 64):
                batch = targets[start:start + 64]
                try:
                    client.update_vectors(
                        collection_name=collection,
                        points=batch,
                        wait=True,
                    )
                    updated += len(batch)
                except Exception as exc:
                    report["errors"].append({
                        "collection": collection,
                        "batch_start": start,
                        "error": str(exc),
                    })

        report["collections"][collection] = {
            "points": len(points),
            "missing_sparse_before": missing_before,
            "candidates": len(targets),
            "updated": updated,
            "skipped_empty_text": empty_text,
        }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
