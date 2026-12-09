"""Backfill attraction addresses only from explicit sources or verified POIs."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx


PROJECT_ROOT = Path(__file__).resolve().parents[3]
PYTHON_ROOT = Path(__file__).resolve().parents[1]
if str(PYTHON_ROOT) not in sys.path:
    sys.path.insert(0, str(PYTHON_ROOT))

from qdrant_client import QdrantClient  # noqa: E402

from app.config.settings import settings  # noqa: E402
from app.rag.addresses import (  # noqa: E402
    AddressCandidate,
    candidate_from_poi,
    choose_best_poi,
    extract_explicit_address,
)


AMAP_PLACE_URL = "https://restapi.amap.com/v3/place/text"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument(
        "--provider",
        choices=("auto", "extract", "amap"),
        default="auto",
    )
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--min-confidence", type=float, default=0.85)
    parser.add_argument("--max-amap-requests", type=int, default=55)
    parser.add_argument(
        "--output",
        type=Path,
        default=(
            PROJECT_ROOT
            / "evaluation"
            / "results"
            / "attraction_address_backfill.json"
        ),
    )
    return parser.parse_args()


def search_amap_pois(name: str, city: str, api_key: str) -> list[dict[str, Any]]:
    response = httpx.get(
        AMAP_PLACE_URL,
        params={
            "key": api_key,
            "keywords": name,
            "city": city,
            "citylimit": "true",
            "offset": 10,
            "page": 1,
            "extensions": "base",
        },
        timeout=15,
    )
    response.raise_for_status()
    data = response.json()
    if str(data.get("status")) != "1":
        raise RuntimeError(
            f"AMap place search failed: {data.get('info') or 'unknown error'}"
        )
    return list(data.get("pois") or [])


def candidate_payload(
    candidate: AddressCandidate,
    *,
    checked_at: str,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "address": candidate.address,
        "address_status": "present",
        "address_source": candidate.source,
        "address_source_url": candidate.source_url,
        "address_confidence": candidate.confidence,
        "address_verified_at": checked_at,
    }
    if candidate.external_id:
        payload["address_external_id"] = candidate.external_id
    if candidate.longitude is not None:
        payload["longitude"] = candidate.longitude
    if candidate.latitude is not None:
        payload["latitude"] = candidate.latitude
    return payload


def main() -> int:
    args = parse_args()
    client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
    points, _ = client.scroll(
        collection_name="attractions",
        limit=10_000,
        with_payload=True,
        with_vectors=False,
    )
    checked_at = datetime.now().astimezone().isoformat(timespec="seconds")
    report = {
        "generated_at": checked_at,
        "applied": args.apply,
        "provider": args.provider,
        "points": len(points),
        "address_present_before": sum(
            1 for point in points if (point.payload or {}).get("address")
        ),
        "providers": {},
        "unresolved": [],
        "errors": [],
    }
    candidates: list[tuple[Any, AddressCandidate]] = []
    provider_counts: Counter[str] = Counter()
    amap_requests = 0

    for point in points:
        payload = point.payload or {}
        if payload.get("address") and not args.overwrite:
            continue

        name = str(payload.get("name") or payload.get("title") or "").strip()
        city = str(payload.get("city") or payload.get("destination") or "").strip()
        if not name:
            report["unresolved"].append({
                "point_id": point.id,
                "reason": "missing_name",
            })
            continue

        candidate = None
        if args.provider in {"auto", "extract"}:
            candidate = extract_explicit_address(payload)

        if (
            candidate is None
            and args.provider in {"auto", "amap"}
            and settings.GAODE_MAP_API_KEY
            and amap_requests < args.max_amap_requests
        ):
            amap_requests += 1
            try:
                pois = search_amap_pois(name, city, settings.GAODE_MAP_API_KEY)
                selected = choose_best_poi(
                    name,
                    city,
                    pois,
                    min_confidence=args.min_confidence,
                )
                if selected:
                    poi, confidence = selected
                    candidate = candidate_from_poi(poi, confidence)
            except Exception as exc:
                report["errors"].append({
                    "point_id": point.id,
                    "name": name,
                    "error": str(exc),
                })

        if candidate is None:
            report["unresolved"].append({
                "point_id": point.id,
                "name": name,
                "city": city,
                "reason": "no_verified_address",
            })
            continue

        candidates.append((point.id, candidate))
        provider_counts[candidate.source] += 1

    if args.apply:
        for point_id, candidate in candidates:
            client.set_payload(
                collection_name="attractions",
                payload=candidate_payload(candidate, checked_at=checked_at),
                points=[point_id],
                wait=True,
            )

    report["candidates"] = len(candidates)
    report["applied_count"] = len(candidates) if args.apply else 0
    report["address_present_after"] = (
        report["address_present_before"] + len(candidates)
        if args.apply
        else report["address_present_before"]
    )
    report["providers"] = dict(provider_counts)
    report["amap_requests"] = amap_requests
    report["unresolved_count"] = len(report["unresolved"])
    report["candidate_details"] = [
        {
            "point_id": point_id,
            **candidate_payload(candidate, checked_at=checked_at),
        }
        for point_id, candidate in candidates
    ]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
