"""Enrich Qdrant payloads with the shared RAG document schema."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
PYTHON_ROOT = Path(__file__).resolve().parents[1]
EVALUATION_ROOT = PROJECT_ROOT / "evaluation"
if str(PYTHON_ROOT) not in sys.path:
    sys.path.insert(0, str(PYTHON_ROOT))
if str(EVALUATION_ROOT) not in sys.path:
    sys.path.insert(0, str(EVALUATION_ROOT))

from qdrant_client import QdrantClient  # noqa: E402

from app.config.settings import settings  # noqa: E402
from rag_metadata import COLLECTION_TYPES, normalize_payload, validate_payload  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument(
        "--output",
        type=Path,
        default=EVALUATION_ROOT / "results" / "rag_metadata_enrichment.json",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
    enriched_at = datetime.now().astimezone().isoformat(timespec="seconds")
    report = {
        "generated_at": enriched_at,
        "applied": args.apply,
        "collections": {},
        "validation_errors": [],
    }

    for collection in COLLECTION_TYPES:
        points, _ = client.scroll(
            collection_name=collection,
            limit=10_000,
            with_payload=True,
            with_vectors=False,
        )
        normalized_points = []
        changed = 0
        for point in points:
            normalized = normalize_payload(
                point.payload or {},
                collection=collection,
                point_id=point.id,
                enriched_at=enriched_at,
            )
            errors = validate_payload(normalized)
            if errors:
                report["validation_errors"].append({
                    "collection": collection,
                    "point_id": point.id,
                    "errors": errors,
                })
            if normalized != (point.payload or {}):
                changed += 1
            normalized_points.append((point.id, normalized))

        if args.apply:
            for start in range(0, len(normalized_points), 64):
                batch = normalized_points[start:start + 64]
                for point_id, payload in batch:
                    client.set_payload(
                        collection_name=collection,
                        payload=payload,
                        points=[point_id],
                        wait=True,
                    )

        address_status = Counter(
            payload.get("address_status")
            for _, payload in normalized_points
            if payload.get("document_type") == "attraction"
        )
        report["collections"][collection] = {
            "points": len(normalized_points),
            "changed": changed,
            "document_types": dict(Counter(
                payload["document_type"] for _, payload in normalized_points
            )),
            "address_status": dict(address_status),
        }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["validation_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
