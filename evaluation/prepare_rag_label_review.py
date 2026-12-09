"""Prepare an independent human-review packet for the 100-query RAG labels."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any


EVALUATION_ROOT = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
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
    parser.add_argument("--per-type", type=int, default=10)
    parser.add_argument(
        "--output",
        type=Path,
        default=EVALUATION_ROOT / "datasets" / "rag_label_review.csv",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=EVALUATION_ROOT / "reports" / "rag_label_audit.md",
    )
    return parser.parse_args()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def select_evenly(
    items: list[dict[str, Any]],
    count: int,
) -> list[dict[str, Any]]:
    ordered = sorted(items, key=lambda item: item["id"])
    if count <= 0 or not ordered:
        return []
    if count >= len(ordered):
        return ordered
    positions = [
        min(len(ordered) - 1, round(index * (len(ordered) - 1) / (count - 1)))
        for index in range(count)
    ]
    return [ordered[position] for position in positions]


def check_label(query: dict[str, Any], label: dict[str, Any]) -> list[str]:
    issues = []
    collection = str(label.get("collection") or "")
    document_id = str(label.get("document_id") or "")
    point_id = label.get("point_id")
    grade = label.get("grade")

    if collection not in query.get("collections", []):
        issues.append("collection_not_requested")
    if not document_id.startswith(f"{collection}:"):
        issues.append("document_id_collection_mismatch")
    if point_id is None or point_id == "":
        issues.append("missing_point_id")
    if not isinstance(grade, int) or grade < 1 or grade > 3:
        issues.append("invalid_grade")
    if not query.get("expected_info_points"):
        issues.append("missing_expected_info_points")
    return issues


def load_existing_review(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = csv.DictReader(handle)
        return {
            f"{row.get('query_id', '')}|{row.get('document_id', '')}": row
            for row in rows
        }


def main() -> int:
    args = parse_args()
    queries = load_jsonl(args.queries)
    labels = {item["id"]: item for item in load_jsonl(args.labels)}
    grouped: dict[str, list[dict[str, Any]]] = {}
    for query in queries:
        grouped.setdefault(query["query_type"], []).append(query)

    selected_queries = [
        query
        for query_type in sorted(grouped)
        for query in select_evenly(grouped[query_type], args.per_type)
    ]
    existing = load_existing_review(args.output)
    rows = []
    machine_issues: list[dict[str, Any]] = []
    for query in selected_queries:
        label_record = labels[query["id"]]
        for relevant in label_record.get("relevant_docs", []):
            issues = check_label(query, relevant)
            if issues:
                machine_issues.append({
                    "query_id": query["id"],
                    "document_id": relevant.get("document_id"),
                    "issues": issues,
                })
            key = f"{query['id']}|{relevant.get('document_id', '')}"
            prior = existing.get(key, {})
            rows.append({
                "query_id": query["id"],
                "query_type": query["query_type"],
                "query": query["query"],
                "city": query.get("city", ""),
                "expected_info_points": json.dumps(
                    query.get("expected_info_points", []),
                    ensure_ascii=False,
                ),
                "document_id": relevant.get("document_id", ""),
                "collection": relevant.get("collection", ""),
                "point_id": relevant.get("point_id", ""),
                "grade": relevant.get("grade", ""),
                "machine_check": "pass" if not issues else ";".join(issues),
                "reviewer": prior.get("reviewer", ""),
                "review_status": prior.get("review_status", ""),
                "review_notes": prior.get("review_notes", ""),
                "reviewed_at": prior.get("reviewed_at", ""),
            })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    selected_query_counts = Counter(
        query["query_type"] for query in selected_queries
    )
    selected_label_counts = Counter(row["query_type"] for row in rows)
    reviewed = sum(
        1
        for row in rows
        if str(row.get("review_status") or "").strip().lower()
        in {"pass", "accepted", "approved"}
    )
    lines = [
        "# RAG 标签独立复核",
        "",
        f"- 总标签数：{sum(len(item.get('relevant_docs', [])) for item in labels.values())}",
        f"- 本轮复核包查询数：{len(selected_queries)}",
        f"- 本轮复核包文档标签数：{len(rows)}",
        f"- 机器一致性检查失败：{len(machine_issues)}",
        f"- 已完成人工确认：{reviewed}",
        "",
        "## 抽样分布",
        "",
        "| 查询类型 | 查询数 | 标签行数 |",
        "|---|---:|---:|",
    ]
    for query_type, count in sorted(selected_query_counts.items()):
        lines.append(
            f"| {query_type} | {count} | "
            f"{selected_label_counts.get(query_type, 0)} |"
        )

    lines.extend([
        "",
        "## 判定规则",
        "",
        "- `machine_check=pass` 只表示字段结构、集合归属和文档 ID 前缀一致。",
        "- `review_status` 必须由独立复核人填写 `pass`、`reject` 或 `uncertain`。",
        "- 当前脚本不会自动填写复核人结论，也不会把机器检查冒充人工验收。",
        "",
        "复核文件：`evaluation/datasets/rag_label_review.csv`",
        "",
    ])
    if machine_issues:
        lines.extend(["## 机器检查失败", ""])
        for issue in machine_issues:
            lines.append(
                f"- `{issue['query_id']}` / `{issue['document_id']}`："
                f"`{', '.join(issue['issues'])}`"
            )
        lines.append("")

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "selected_queries": len(selected_queries),
        "review_rows": len(rows),
        "machine_issues": len(machine_issues),
        "human_reviewed": reviewed,
        "output": str(args.output),
        "report": str(args.report),
    }, ensure_ascii=False, indent=2))
    return 1 if machine_issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
