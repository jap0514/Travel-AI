"""Run v0 query sets against the Python HTTP API and write reproducible CSV rows."""

from __future__ import annotations

import argparse
import csv
import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib import error, request

from metrics import print_summary, summarize_rows
from run_logger import write_manifest


EVALUATION_ROOT = Path(__file__).resolve().parent
DEFAULT_DATASET = EVALUATION_ROOT / "datasets" / "queries_v1.jsonl"
DEFAULT_OUTPUT = EVALUATION_ROOT / "results" / "baseline_v1.csv"

FIELDS = [
    "run_id",
    "query_id",
    "group",
    "repeat_index",
    "started_at",
    "latency_ms",
    "status",
    "http_status",
    "response_type",
    "content_chars",
    "prompt_tokens",
    "completion_tokens",
    "total_tokens",
    "token_usage_by_node_json",
    "node_total_ms",
    "node_timings_json",
    "trace_id",
    "error_type",
    "error_message",
]


def load_queries(path: Path) -> list[dict[str, Any]]:
    queries = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                query = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at line {line_number}: {exc}") from exc
            queries.append(query)
    return queries


def validate_queries(queries: list[dict[str, Any]]) -> None:
    required = {"id", "group", "query", "start_date", "days", "expected", "scoring"}
    ids: set[str] = set()
    group_counts: dict[str, int] = {}

    for query in queries:
        missing = required - set(query)
        if missing:
            raise ValueError(f"{query.get('id', '<unknown>')} missing fields: {sorted(missing)}")
        query_id = str(query["id"])
        if query_id in ids:
            raise ValueError(f"Duplicate query id: {query_id}")
        ids.add(query_id)
        group_counts[query["group"]] = group_counts.get(query["group"], 0) + 1
        if int(query["days"]) < 1:
            raise ValueError(f"{query_id} has invalid days")

    expected_groups = {"plan": 10, "qa": 10, "edge": 10}
    if len(queries) != 30 or group_counts != expected_groups:
        raise ValueError(
            f"Expected 30 queries with {expected_groups}, got {len(queries)} and {group_counts}"
        )


def post_json(url: str, payload: dict[str, Any], timeout: float) -> tuple[int, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with request.urlopen(req, timeout=timeout) as response:
        raw = response.read().decode("utf-8")
        return response.status, json.loads(raw) if raw else {}


def run_one(
    base_url: str,
    query: dict[str, Any],
    run_id: str,
    repeat_index: int,
    timeout: float,
) -> dict[str, Any]:
    started_at = datetime.now().astimezone().isoformat(timespec="seconds")
    session_id = int(uuid.uuid4().int % 1_000_000_000)
    payload = {
        "content": query["query"],
        "user_id": 1,
        "session_id": session_id,
        "start_date": query["start_date"],
        "days": int(query["days"]),
        "skip_hotel_interaction": True,
    }
    started = time.perf_counter()

    try:
        http_status, response = post_json(
            f"{base_url.rstrip('/')}/api/chat",
            payload,
            timeout,
        )
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        data = response.get("data") or {}
        metrics = data.get("agent_metrics") or {}
        api_success = bool(response.get("success", False))
        expected_type = "plan" if query["group"] == "plan" else None
        response_type = data.get("type", "")
        contract_ok = expected_type is None or response_type == expected_type
        success = api_success and contract_ok
        error_message = response.get("error") or ""
        dependency_error = any(
            marker in error_message.lower()
            for marker in (
                "redis",
                "connection refused",
                "actively refused",
                "winerror 10061",
                "10061",
                "connection error",
            )
        )
        return {
            "run_id": run_id,
            "query_id": query["id"],
            "group": query["group"],
            "repeat_index": repeat_index,
            "started_at": started_at,
            "latency_ms": latency_ms,
            "status": "success" if success else ("blocked" if dependency_error else "failed"),
            "http_status": http_status,
            "response_type": response_type,
            "content_chars": len(data.get("content", "") or ""),
            "prompt_tokens": metrics.get("prompt_tokens", ""),
            "completion_tokens": metrics.get("completion_tokens", ""),
            "total_tokens": metrics.get("total_tokens", ""),
            "token_usage_by_node_json": json.dumps(
                metrics.get("token_usage_by_node", {}),
                ensure_ascii=False,
            ),
            "node_total_ms": metrics.get("node_total_ms", ""),
            "node_timings_json": json.dumps(metrics.get("nodes", []), ensure_ascii=False),
            "trace_id": data.get("trace_id", ""),
            "error_type": (
                ""
                if success
                else (
                    "dependency_error"
                    if dependency_error
                    else ("response_contract_error" if api_success else "api_error")
                )
            ),
            "error_message": (
                f"Expected response_type={expected_type}, got {response_type}"
                if api_success and not contract_ok
                else error_message[:500]
            ),
        }
    except error.HTTPError as exc:
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        return _error_row(
            run_id, query, repeat_index, started_at, latency_ms,
            "http_error", f"HTTP {exc.code}: {exc.reason}", exc.code,
        )
    except (error.URLError, TimeoutError, ConnectionError, OSError) as exc:
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        return _error_row(
            run_id, query, repeat_index, started_at, latency_ms,
            "connection_error", str(exc), "",
        )
    except Exception as exc:
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        return _error_row(
            run_id, query, repeat_index, started_at, latency_ms,
            type(exc).__name__, str(exc), "",
        )


def _error_row(
    run_id: str,
    query: dict[str, Any],
    repeat_index: int,
    started_at: str,
    latency_ms: float,
    error_type: str,
    error_message: str,
    http_status: int | str,
) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "query_id": query["id"],
        "group": query["group"],
        "repeat_index": repeat_index,
        "started_at": started_at,
        "latency_ms": latency_ms,
        "status": "blocked" if error_type == "connection_error" else "failed",
        "http_status": http_status,
        "response_type": "",
        "content_chars": 0,
        "prompt_tokens": "",
        "completion_tokens": "",
        "total_tokens": "",
        "token_usage_by_node_json": "{}",
        "node_total_ms": "",
        "node_timings_json": "[]",
        "trace_id": "",
        "error_type": error_type,
        "error_message": error_message[:500],
    }


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run v0 evaluation queries.")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--group", choices=["plan", "qa", "edge"], default=None)
    parser.add_argument("--query-id", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()

    queries = load_queries(args.dataset)
    validate_queries(queries)
    if args.group:
        queries = [query for query in queries if query["group"] == args.group]
    if args.query_id:
        queries = [query for query in queries if query["id"] == args.query_id]
    if args.limit is not None:
        queries = queries[: max(0, args.limit)]

    if args.validate_only:
        print(f"Validated {len(queries)} selected queries from {args.dataset}")
        return 0

    run_id = datetime.now().strftime("baseline-%Y%m%d-%H%M%S")
    tasks = [
        (repeat_index, query)
        for repeat_index in range(1, max(1, args.repeat) + 1)
        for query in queries
    ]

    def execute(task: tuple[int, dict[str, Any]]) -> dict[str, Any]:
        repeat_index, query = task
        row = None
        for attempt in range(max(0, args.retries) + 1):
            row = run_one(
                args.base_url,
                query,
                run_id,
                repeat_index,
                args.timeout,
            )
            if row["status"] != "blocked":
                break
            if attempt < args.retries:
                wait_seconds = 2 ** (attempt + 1)
                print(
                    f"[retry {attempt + 1}/{args.retries}] {query['id']} "
                    f"in {wait_seconds}s after {row['error_type']}",
                    flush=True,
                )
                time.sleep(wait_seconds)
        return row

    if args.concurrency > 1:
        with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as executor:
            rows = list(executor.map(execute, tasks))
    else:
        rows = [execute(task) for task in tasks]

    for row in rows:
        print(
            f"[{row['status']:7}] {row['query_id']} "
            f"repeat={row['repeat_index']} latency_ms={row['latency_ms']}",
            flush=True,
        )

    write_rows(args.output, rows)
    manifest_path = write_manifest(
        args.output,
        run_id=run_id,
        dataset=args.dataset,
        query_count=len(queries),
        group=args.group,
        query_id=args.query_id,
        repeat=args.repeat,
        concurrency=args.concurrency,
        timeout=args.timeout,
        base_url=args.base_url,
        retries=args.retries,
    )
    print(f"\nWrote {len(rows)} rows to {args.output}")
    print(f"Wrote run manifest to {manifest_path}")
    print_summary(summarize_rows(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
