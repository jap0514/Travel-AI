"""Audit the configured Qdrant collections or the checked-in local knowledge sources."""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib import error, request


EVALUATION_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = EVALUATION_ROOT.parent
PYTHON_ROOT = PROJECT_ROOT / "Travel_python" / "travel_ai_python"
PYTHON_ENV = PYTHON_ROOT / ".env"
DATA_ROOT = PYTHON_ROOT / "scripts" / "data"
SAMPLE_QUERIES = EVALUATION_ROOT / "datasets" / "rag_sample_queries_v1.jsonl"

COLLECTIONS = ("attractions", "classic_routes", "user_plans")

FIELD_RULES = {
    "attraction": [
        "document_id",
        "document_type",
        "city",
        "name",
        "category",
        "opening_hours",
        "ticket_price",
        "address",
        "source",
        "updated_at",
    ],
    "attraction_chunk": ["city", "title", "content", "source_url", "opening_hours", "ticket_price", "updated_at"],
    "route": ["document_id", "document_type", "destination", "days", "theme", "source", "updated_at"],
    "classic_route": ["document_id", "document_type", "destination", "days", "theme", "source", "updated_at"],
    "user_plan": [
        "document_id",
        "document_type",
        "destination",
        "days",
        "preferences",
        "source",
        "updated_at",
    ],
}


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


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def http_json(url: str, timeout: float = 4.0, payload: dict[str, Any] | None = None) -> Any:
    body = None
    headers = {}
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = request.Request(url, data=body, headers=headers, method="POST" if body else "GET")
    with request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def get_nested(record: dict[str, Any], field: str) -> Any:
    if field in record:
        return record[field]
    metadata = record.get("metadata")
    if isinstance(metadata, dict):
        return metadata.get(field)
    return None


def has_value(value: Any) -> bool:
    return value is not None and value != "" and value != [] and value != {}


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def record_identity(record: dict[str, Any]) -> str:
    for field in ("content", "embedding_text", "title", "name", "id"):
        value = get_nested(record, field)
        if has_value(value):
            return normalize_text(str(value))
    return normalize_text(json.dumps(record, ensure_ascii=False, sort_keys=True))


def completeness(records: list[dict[str, Any]], record_type: str) -> dict[str, float]:
    fields = FIELD_RULES.get(record_type, [])
    if not records:
        return {field: 0.0 for field in fields}
    return {
        field: round(
            100 * sum(1 for record in records if has_value(get_nested(record, field))) / len(records),
            2,
        )
        for field in fields
    }


def local_sources() -> list[dict[str, Any]]:
    sources = []
    chunks_path = DATA_ROOT / "attractions_chunks.json"
    if chunks_path.exists():
        records = load_json(chunks_path)
        for record in records:
            record["_source_file"] = chunks_path.name
            record["_record_type"] = "attraction_chunk"
        sources.append({
            "name": "attractions_chunks.json",
            "records": records,
            "record_type": "attraction_chunk",
        })

    for filename in ("travel_knowledge.json", "travel_knowledge2.json"):
        path = DATA_ROOT / filename
        if not path.exists():
            continue
        records = load_json(path)
        for record in records:
            record["_source_file"] = filename
            record["_record_type"] = record.get("type", "unknown")
        sources.append({
            "name": filename,
            "records": records,
            "record_type": "mixed",
        })
    return sources


def qdrant_snapshot() -> tuple[bool, dict[str, Any], str]:
    env = load_env(PYTHON_ENV)
    host = env.get("QDRANT_HOST", os.getenv("QDRANT_HOST", "localhost"))
    port = env.get("QDRANT_PORT", os.getenv("QDRANT_PORT", "6333"))
    base_url = f"http://{host}:{port}"
    try:
        http_json(f"{base_url}/collections")
        snapshot: dict[str, Any] = {}
        for collection in COLLECTIONS:
            info = http_json(f"{base_url}/collections/{collection}")
            points = http_json(
                f"{base_url}/collections/{collection}/points/scroll",
                payload={"limit": 1000, "with_payload": True, "with_vector": False},
            )
            snapshot[collection] = {
                "info": info,
                "points": (points.get("result") or {}).get("points", []),
            }
        return True, snapshot, ""
    except Exception as exc:
        return False, {}, str(exc)


def source_metrics(source: dict[str, Any]) -> dict[str, Any]:
    records = source["records"]
    if source["record_type"] == "mixed":
        grouped = Counter(record.get("_record_type", "unknown") for record in records)
        field_metrics = {
            record_type: completeness(
                [record for record in records if record.get("_record_type") == record_type],
                record_type,
            )
            for record_type in grouped
        }
    else:
        grouped = Counter({source["record_type"]: len(records)})
        field_metrics = {
            source["record_type"]: completeness(records, source["record_type"]),
        }

    identities = [record_identity(record) for record in records]
    duplicate_count = len(identities) - len(set(identities))
    return {
        "count": len(records),
        "types": dict(grouped),
        "duplicate_count": duplicate_count,
        "duplicate_rate": round(100 * duplicate_count / len(records), 2) if records else 0,
        "field_completeness": field_metrics,
    }


def qdrant_metrics(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    record_types = {
        "attractions": "attraction",
        "classic_routes": "route",
        "user_plans": "user_plan",
    }
    results = []
    for collection, data in snapshot.items():
        payloads = [
            point.get("payload") or {}
            for point in data.get("points", [])
            if point.get("payload")
        ]
        info_result = (data.get("info") or {}).get("result") or {}
        identities = [record_identity(payload) for payload in payloads]
        duplicate_count = len(identities) - len(set(identities))
        record_type = record_types.get(collection, collection)
        results.append({
            "collection": collection,
            "record_type": record_type,
            "count": int(info_result.get("points_count", len(payloads))),
            "sampled": len(payloads),
            "duplicate_count": duplicate_count,
            "duplicate_rate": round(100 * duplicate_count / len(payloads), 2) if payloads else 0,
            "field_completeness": completeness(payloads, record_type),
        })
    return results


def sample_query_coverage(
    queries: list[dict[str, Any]],
    sources: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    combined = [record for source in sources for record in source["records"]]
    results = []
    for query in queries:
        city = query["city"]
        expected_terms = query.get("expected_terms", [])
        city_records = [
            record for record in combined
            if str(get_nested(record, "city") or get_nested(record, "destination") or "") == city
        ]
        matching = []
        for record in city_records:
            text = normalize_text(json.dumps(record, ensure_ascii=False))
            if all(normalize_text(term) in text for term in expected_terms):
                matching.append(record)
        results.append({
            "id": query["id"],
            "query": query["query"],
            "expected_collection": query["collection"],
            "city": city,
            "city_records": len(city_records),
            "keyword_matches": len(matching),
            "coverage": "covered" if matching else ("city_only" if city_records else "missing"),
        })
    return results


def write_report(
    qdrant_available: bool,
    qdrant_error: str,
    online_metrics: list[dict[str, Any]],
    local_metrics: list[dict[str, Any]],
    samples: list[dict[str, Any]],
    sample_source: str,
    output: Path,
) -> None:
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    covered = sum(1 for item in samples if item["coverage"] == "covered")
    lines = [
        "# v0 RAG 数据审计",
        "",
        f"- 生成时间：`{now}`",
        f"- 配置的 Qdrant 服务：`{'available' if qdrant_available else 'unavailable'}`",
        f"- 20 条样例关键词覆盖：`{covered}/20`",
        "",
        "## Qdrant 在线集合",
        "",
    ]
    if qdrant_available:
        lines.extend([
            "Qdrant 在线，在线集合快照已成功读取。",
            "",
            "| 集合 | 类型 | 文档数 | 抽样数 | 重复数 | 重复率 |",
            "|---|---|---:|---:|---:|---:|",
        ])
        for item in online_metrics:
            lines.append(
                f"| {item['collection']} | {item['record_type']} | {item['count']} | "
                f"{item['sampled']} | {item['duplicate_count']} | {item['duplicate_rate']}% |"
            )
    else:
        lines.extend([
            "Qdrant 当前不可达，因此无法统计线上三个集合的真实文档数、字段完整率和重复率。",
            "本报告改用仓库内本地知识源做首轮数据质量审计；服务恢复后必须重跑本脚本。",
            "",
            f"错误摘要：`{qdrant_error[:300]}`",
        ])

    lines.extend([
        "",
        "## 线上字段完整率",
        "",
        "| 集合 | 字段 | 完整率 |",
        "|---|---|---:|",
    ])
    if online_metrics:
        for item in online_metrics:
            for field, value in item["field_completeness"].items():
                lines.append(f"| {item['collection']} | {field} | {value}% |")
    else:
        lines.append("| - | - | 未获取 |")

    lines.extend([
        "",
        "## 本地知识源",
        "",
        "| 文件 | 记录数 | 类型分布 | 重复数 | 重复率 |",
        "|---|---:|---|---:|---:|",
    ])
    for item in local_metrics:
        details = item["metrics"]
        lines.append(
            f"| {item['name']} | {details['count']} | `{json.dumps(details['types'], ensure_ascii=False)}` | "
            f"{details['duplicate_count']} | {details['duplicate_rate']}% |"
        )

    lines.extend([
        "",
        "## 字段完整率",
        "",
        "| 文件 | 记录类型 | 字段 | 完整率 |",
        "|---|---|---|---:|",
    ])
    for item in local_metrics:
        for record_type, fields in item["metrics"]["field_completeness"].items():
            for field, value in fields.items():
                lines.append(f"| {item['name']} | {record_type} | {field} | {value}% |")

    lines.extend([
        "",
        "## 20 条样例查询覆盖",
        "",
        f"该检查只验证 `{sample_source}` 中的城市和关键词覆盖，不等同于向量检索 Recall。",
        "",
        "| 查询 ID | 城市 | 期望集合 | 城市记录 | 关键词命中 | 状态 |",
        "|---|---|---|---:|---:|---|",
    ])
    for item in samples:
        lines.append(
            f"| {item['id']} | {item['city']} | {item['expected_collection']} | "
            f"{item['city_records']} | {item['keyword_matches']} | {item['coverage']} |"
        )

    missing_fields = [
        (item["name"], record_type, field)
        for item in local_metrics
        for record_type, fields in item["metrics"]["field_completeness"].items()
        for field, value in fields.items()
        if value < 80
    ]
    lines.extend([
        "",
        "## 首轮结论",
        "",
        f"- 低于 80% 完整率的核心字段组合：`{len(missing_fields)}` 个。",
        "- `attractions_chunks.json` 主要保存百科文本和来源 URL，缺少开放时间、票价、地址和更新时间。",
        "- `travel_knowledge*.json` 字段更丰富，但样本规模小，不能代替实际 Qdrant 集合审计。",
        "- 静态关键词覆盖只用于发现明显缺口，正式判断需要标注文档 ID 后运行 Recall@K。",
        "",
        "## 第 2 周前置修复",
        "",
        "1. 恢复 Qdrant 后统计 `attractions`、`classic_routes`、`user_plans` 的线上真实数据。",
        "2. 为景点补齐 `opening_hours`、`ticket_price`、`address`、`source`、`updated_at`。",
        "3. 为路线和用户计划补齐城市、天数、主题/偏好、来源和更新时间。",
        "4. 统一文档 ID 和去重键，保证评测标签能稳定引用文档。",
        "",
    ])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    qdrant_available, snapshot, qdrant_error = qdrant_snapshot()
    online_metrics = qdrant_metrics(snapshot) if qdrant_available else []
    sources = local_sources()
    local_metrics = [
        {"name": source["name"], "metrics": source_metrics(source)}
        for source in sources
    ]
    if qdrant_available:
        online_records = []
        for collection, data in snapshot.items():
            for point in data.get("points", []):
                payload = dict(point.get("payload") or {})
                payload["_collection"] = collection
                online_records.append(payload)
        sample_sources = [{
            "name": "Qdrant",
            "records": online_records,
            "record_type": "mixed",
        }]
    else:
        sample_sources = sources
    samples = sample_query_coverage(load_jsonl(SAMPLE_QUERIES), sample_sources)
    output = EVALUATION_ROOT / "reports" / "rag_audit.md"
    write_report(
        qdrant_available,
        qdrant_error,
        online_metrics,
        local_metrics,
        samples,
        "Qdrant payload" if qdrant_available else "本地知识源",
        output,
    )
    print(json.dumps({
        "qdrant_available": qdrant_available,
        "online_collections": online_metrics,
        "local_sources": local_metrics,
        "sample_coverage": Counter(item["coverage"] for item in samples),
    }, ensure_ascii=False, indent=2, default=dict))
    print(f"\nWrote report to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
