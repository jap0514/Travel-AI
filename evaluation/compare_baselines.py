"""Compare two evaluation CSV files and produce a regression report."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any

from metrics import summarize_rows


EVALUATION_ROOT = Path(__file__).resolve().parent


def load_rows(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _delta(before: Any, after: Any) -> Any:
    if before is None or after is None:
        return None
    return round(float(after) - float(before), 2)


def _error_counts(rows: list[dict[str, Any]]) -> list[tuple[str, int]]:
    errors = [
        row.get("error_message", "")
        for row in rows
        if row.get("status") != "success" and row.get("error_message")
    ]
    return Counter(errors).most_common()


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare two baseline CSVs.")
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument(
        "--output",
        type=Path,
        default=EVALUATION_ROOT / "reports" / "baseline_comparison.md",
    )
    args = parser.parse_args()

    before_rows = load_rows(args.before)
    after_rows = load_rows(args.after)
    before = summarize_rows(before_rows)
    after = summarize_rows(after_rows)

    comparison = {
        "before": before,
        "after": after,
        "delta": {
            "success_rate": _delta(before["success_rate"], after["success_rate"]),
            "latency_p50_ms": _delta(before["latency_p50_ms"], after["latency_p50_ms"]),
            "latency_p95_ms": _delta(before["latency_p95_ms"], after["latency_p95_ms"]),
            "tokens_avg": _delta(before["tokens_avg"], after["tokens_avg"]),
        },
    }

    lines = [
        "# 基线前后对比",
        "",
        f"- Before：`{args.before}`",
        f"- After：`{args.after}`",
        "",
        "## 汇总",
        "",
        "| 指标 | Before | After | Delta |",
        "|---|---:|---:|---:|",
        f"| 成功率 | {before['success_rate'] * 100:.2f}% | "
        f"{after['success_rate'] * 100:.2f}% | "
        f"{comparison['delta']['success_rate'] * 100:.2f} pp |",
        f"| P50(ms) | {before['latency_p50_ms']} | {after['latency_p50_ms']} | "
        f"{comparison['delta']['latency_p50_ms']} |",
        f"| P95(ms) | {before['latency_p95_ms']} | {after['latency_p95_ms']} | "
        f"{comparison['delta']['latency_p95_ms']} |",
        f"| 平均 Token | {before['tokens_avg']} | {after['tokens_avg']} | "
        f"{comparison['delta']['tokens_avg']} |",
        "",
        "## 失败分布",
        "",
        "### Before",
        "",
    ]
    for message, count in _error_counts(before_rows):
        lines.append(f"- `{count}` × {message}")
    lines.extend(["", "### After", ""])
    after_errors = _error_counts(after_rows)
    if after_errors:
        for message, count in after_errors:
            lines.append(f"- `{count}` × {message}")
    else:
        lines.append("- 无失败请求。")

    lines.extend([
        "",
        "## 节点 P50",
        "",
        "| 节点 | Before(ms) | After(ms) |",
        "|---|---:|---:|",
    ])
    before_nodes = {item["node"]: item for item in before["slowest_nodes"]}
    after_nodes = {item["node"]: item for item in after["slowest_nodes"]}
    for node in sorted(set(before_nodes) | set(after_nodes)):
        lines.append(
            f"| {node} | {before_nodes.get(node, {}).get('p50_ms', '-')} | "
            f"{after_nodes.get(node, {}).get('p50_ms', '-')} |"
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    json_path = args.output.with_suffix(".json")
    json_path.write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(comparison, ensure_ascii=False, indent=2))
    print(f"\nWrote {args.output} and {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
