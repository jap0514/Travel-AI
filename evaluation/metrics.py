"""Small, dependency-free metrics utilities for evaluation CSV files."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable


def percentile(values: Iterable[float], p: float) -> float | None:
    ordered = sorted(float(value) for value in values)
    if not ordered:
        return None
    rank = max(1, math.ceil((p / 100) * len(ordered)))
    return ordered[min(rank - 1, len(ordered) - 1)]


def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def summarize_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    statuses = Counter(row.get("status", "unknown") for row in rows)
    successful = [row for row in rows if row.get("status") == "success"]
    latencies = [_as_float(row.get("latency_ms")) for row in successful]
    tokens = [_as_float(row.get("total_tokens")) for row in successful]

    node_durations: dict[str, list[float]] = defaultdict(list)
    for row in successful:
        raw_nodes = row.get("node_timings_json") or "[]"
        try:
            nodes = json.loads(raw_nodes)
        except json.JSONDecodeError:
            continue
        for node in nodes:
            if node.get("status") == "success":
                node_durations[node.get("node", "unknown")].append(
                    _as_float(node.get("duration_ms"))
                )

    slowest_nodes = []
    for node, durations in node_durations.items():
        slowest_nodes.append({
            "node": node,
            "p50_ms": percentile(durations, 50),
            "p95_ms": percentile(durations, 95),
            "samples": len(durations),
        })
    slowest_nodes.sort(key=lambda item: item["p50_ms"] or 0, reverse=True)

    return {
        "rows": len(rows),
        "status_counts": dict(statuses),
        "success_rate": round(len(successful) / len(rows), 4) if rows else 0,
        "latency_p50_ms": percentile(latencies, 50),
        "latency_p95_ms": percentile(latencies, 95),
        "tokens_avg": round(sum(tokens) / len(tokens), 2) if tokens else None,
        "tokens_total": int(sum(tokens)) if tokens else 0,
        "slowest_nodes": slowest_nodes[:5],
    }


def load_rows(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def print_summary(summary: dict[str, Any]) -> None:
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize an evaluation CSV.")
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    rows = load_rows(args.csv_path)
    summary = summarize_rows(rows)
    print_summary(summary)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
