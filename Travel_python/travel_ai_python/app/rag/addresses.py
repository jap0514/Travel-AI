"""Traceable attraction-address extraction and POI matching helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


EXPLICIT_ADDRESS_PATTERN = re.compile(
    r"(?:^|[。\n；;])\s*(?:【基本信息】\s*)?(?:地址|所在地)"
    r"\s*[:：]\s*(?P<address>[^。；;\r\n]{4,80})",
    re.MULTILINE,
)
NAME_SUFFIXES = (
    "国家级重点风景名胜区",
    "国家重点风景名胜区",
    "风景名胜区",
    "旅游景区",
    "博物院",
    "博物馆",
    "风景区",
    "景区",
)


@dataclass(frozen=True)
class AddressCandidate:
    address: str
    source: str
    source_url: str
    confidence: float
    external_id: str = ""
    longitude: float | None = None
    latitude: float | None = None


def normalize_name(value: Any) -> str:
    text = re.sub(r"[\s（）()·,，。._-]+", "", str(value or "")).lower()
    for suffix in NAME_SUFFIXES:
        if text.endswith(suffix) and len(text) > len(suffix) + 1:
            text = text[: -len(suffix)]
            break
    return text


def extract_explicit_address(
    payload: dict[str, Any],
) -> AddressCandidate | None:
    """Extract only an address explicitly labelled in the source payload."""
    structured = str(payload.get("address") or "").strip()
    if structured:
        return AddressCandidate(
            address=structured,
            source=str(payload.get("address_source") or "document"),
            source_url=str(
                payload.get("address_source_url")
                or payload.get("source_url")
                or payload.get("source")
                or ""
            ),
            confidence=1.0,
            external_id=str(payload.get("address_external_id") or ""),
        )

    searchable_fields = (
        "content",
        "embedding_text",
        "history",
        "highlights",
    )
    for field in searchable_fields:
        match = EXPLICIT_ADDRESS_PATTERN.search(str(payload.get(field) or ""))
        if not match:
            continue
        address = match.group("address").strip()
        return AddressCandidate(
            address=address,
            source=f"document_excerpt:{field}",
            source_url=str(payload.get("source_url") or payload.get("source") or ""),
            confidence=0.8,
        )
    return None


def score_poi_candidate(
    attraction_name: str,
    city: str,
    poi: dict[str, Any],
) -> float:
    target = normalize_name(attraction_name)
    candidate = normalize_name(poi.get("name"))
    if not target or not candidate:
        return 0.0

    if target == candidate:
        name_score = 0.8
    elif len(candidate) >= 2 and candidate in target:
        name_score = 0.65
    elif len(target) >= 2 and target in candidate:
        name_score = 0.6
    else:
        return 0.0

    location_text = normalize_name(
        "".join(
            str(poi.get(field) or "")
            for field in ("pname", "cityname", "adname")
        )
    )
    city_score = 0.2 if normalize_name(city) and normalize_name(city) in location_text else 0.0
    return round(min(1.0, name_score + city_score), 2)


def choose_best_poi(
    attraction_name: str,
    city: str,
    pois: list[dict[str, Any]],
    *,
    min_confidence: float = 0.85,
) -> tuple[dict[str, Any], float] | None:
    ranked = sorted(
        (
            (poi, score_poi_candidate(attraction_name, city, poi))
            for poi in pois
        ),
        key=lambda item: item[1],
        reverse=True,
    )
    if not ranked or ranked[0][1] < min_confidence:
        return None
    return ranked[0]


def candidate_from_poi(
    poi: dict[str, Any],
    confidence: float,
) -> AddressCandidate | None:
    address = str(poi.get("address") or "").strip()
    if not address or address == "[]":
        address = "".join(
            str(poi.get(field) or "")
            for field in ("pname", "cityname", "adname")
        ).strip()
    if not address:
        return None

    longitude = None
    latitude = None
    location = str(poi.get("location") or "")
    if "," in location:
        try:
            longitude_text, latitude_text = location.split(",", 1)
            longitude = float(longitude_text)
            latitude = float(latitude_text)
        except ValueError:
            longitude = None
            latitude = None

    external_id = str(poi.get("id") or "")
    source_url = (
        f"https://www.amap.com/place/{external_id}"
        if external_id
        else "https://www.amap.com/"
    )
    return AddressCandidate(
        address=address,
        source="amap_place_text",
        source_url=source_url,
        confidence=confidence,
        external_id=external_id,
        longitude=longitude,
        latitude=latitude,
    )
