"""Reusable RAG metadata normalization and validation helpers."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


EVALUATION_ROOT = Path(__file__).resolve().parent
SCHEMA_PATH = EVALUATION_ROOT / "schemas" / "document_schema.json"
COLLECTION_TYPES = {
    "attractions": "attraction",
    "classic_routes": "route",
    "user_plans": "user_plan",
}


def load_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def validate_payload(payload: dict[str, Any]) -> list[str]:
    validator = Draft202012Validator(load_schema())
    return [
        f"{'/'.join(str(part) for part in error.path)}: {error.message}"
        for error in sorted(validator.iter_errors(payload), key=lambda item: list(item.path))
    ]


def _string_tags(payload: dict[str, Any]) -> list[str]:
    tags = payload.get("tags") or []
    if isinstance(tags, str):
        tags = [tags]
    return [str(tag) for tag in tags if str(tag).strip()]


def normalize_payload(
    payload: dict[str, Any],
    *,
    collection: str,
    point_id: str | int,
    enriched_at: str | None = None,
) -> dict[str, Any]:
    normalized = dict(payload)
    document_type = COLLECTION_TYPES[collection]
    source_id = normalized.get("id") or point_id
    city = normalized.get("city") or normalized.get("destination") or "未知"
    updated_at = (
        normalized.get("updated_at")
        or normalized.get("update_time")
        or enriched_at
        or datetime.now().astimezone().isoformat(timespec="seconds")
    )

    normalized.update({
        "document_id": f"{collection}:{source_id}",
        "document_type": document_type,
        "city": city,
        "destination": normalized.get("destination") or city,
        "source": normalized.get("source") or "travel_knowledge2.json",
        "updated_at": str(updated_at),
        "language": normalized.get("language") or "zh-CN",
        "metadata_version": "1.0",
        "tags": _string_tags(normalized),
    })

    if document_type == "attraction":
        normalized["address_status"] = (
            "present" if normalized.get("address") else "missing"
        )
    elif document_type == "route":
        normalized["title"] = (
            normalized.get("title")
            or normalized.get("name")
            or f"{city}{normalized.get('days', '')}日游"
        )
        normalized["style"] = (
            normalized.get("style")
            or normalized.get("theme")
            or (normalized["tags"][0] if normalized["tags"] else "未分类")
        )
        normalized["theme"] = (
            normalized.get("theme")
            or normalized["style"]
            or (normalized["tags"][0] if normalized["tags"] else "未分类")
        )
    elif document_type == "user_plan":
        normalized["style"] = (
            normalized.get("style")
            or normalized.get("preferences")
            or (normalized["tags"][0] if normalized["tags"] else "未分类")
        )
        normalized["preferences"] = (
            normalized.get("preferences")
            or normalized["style"]
            or normalized["tags"]
        )
    return normalized
