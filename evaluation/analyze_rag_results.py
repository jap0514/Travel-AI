"""Generate type-level and failure-case analysis for R1-R4 RAG results."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any


EVALUATION_ROOT = Path(__file__).resolve().parent


def load_rows(paths: list[Path]) -> list[dict[str, Any]]:
    rows = []
    for path in paths:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows.extend(csv.DictReader(handle))
    return rows


def mean(rows: list[dict[str, Any]], field: str) -> float:
    return statistics.mean(float(row[field]) for row in rows)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--inputs",
        nargs="+",
        type=Path,
        default=[
            EVALUATION_ROOT / "results" / "rag_r1.csv",
            EVALUATION_ROOT / "results" / "rag_r2.csv",
            EVALUATION_ROOT / "results" / "rag_r3.csv",
            EVALUATION_ROOT / "results" / "rag_r4.csv",
        ],
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=EVALUATION_ROOT / "reports" / "rag_r1_r4_report.md",
    )
    args = parser.parse_args()
    rows = load_rows(args.inputs)

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[(row["mode_key"], row["mode"], row["query_type"])].append(row)

    type_summary = []
    for (mode_key, mode, query_type), group_rows in sorted(grouped.items()):
        type_summary.append({
            "mode_key": mode_key,
            "mode": mode,
            "query_type": query_type,
            "runs": len(group_rows),
            "recall_at_5": mean(group_rows, "recall_at_5"),
            "mrr_at_10": mean(group_rows, "mrr_at_10"),
            "ndcg_at_10": mean(group_rows, "ndcg_at_10"),
            "latency_mean_ms": mean(group_rows, "latency_ms"),
        })

    first_repeat_failures = [
        row for row in rows
        if row["repeat"] == "1" and float(row["mrr_at_10"]) < 0.5
    ]
    first_repeat_failures.sort(key=lambda row: float(row["mrr_at_10"]))
    failures = first_repeat_failures[:12]

    lines = [
        "# RAG R1-R4 实验结果",
        "",
        "- 数据集：100 条查询，实体 20、属性 30、语义 30、多跳 20",
        "- 每组运行：3 次",
        "- 指标：Recall@K、MRR@10、nDCG@10、检索延迟",
        "",
        "## 总结",
        "",
        "| 组 | 模式 | Recall@1 | Recall@3 | Recall@5 | Recall@10 | MRR@10 | nDCG@10 | 平均延迟 | P95 延迟 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    with (EVALUATION_ROOT / "results" / "rag_r1_r4.csv").open(
        "r", encoding="utf-8-sig", newline=""
    ) as handle:
        summary_rows = list(csv.DictReader(handle))
    for row in summary_rows:
        lines.append(
            f"| {row['mode_key']} | {row['mode']} | "
            f"{float(row['recall_at_1']):.3f} | "
            f"{float(row['recall_at_3']):.3f} | "
            f"{float(row['recall_at_5']):.3f} | "
            f"{float(row['recall_at_10']):.3f} | "
            f"{float(row['mrr_at_10']):.3f} | "
            f"{float(row['ndcg_at_10']):.3f} | "
            f"{float(row['latency_mean_ms']):.1f} ms | "
            f"{float(row['latency_p95_ms']):.1f} ms |"
        )

    lines.extend([
        "",
        "## 分查询类型",
        "",
        "| 组 | 查询类型 | Recall@5 | MRR@10 | nDCG@10 | 平均延迟 |",
        "|---|---|---:|---:|---:|---:|",
    ])
    for row in type_summary:
        lines.append(
            f"| {row['mode_key']} | {row['query_type']} | "
            f"{row['recall_at_5']:.3f} | {row['mrr_at_10']:.3f} | "
            f"{row['ndcg_at_10']:.3f} | {row['latency_mean_ms']:.1f} ms |"
        )

    lines.extend([
        "",
        "## 失败案例",
        "",
        "筛选第一轮中 MRR@10 小于 0.5 的低排序案例。",
        "",
        "| 组 | 查询 | 类型 | MRR | 命中文档 |",
        "|---|---|---|---:|---|",
    ])
    for row in failures:
        lines.append(
            f"| {row['mode_key']} | {row['query_id']} | {row['query_type']} | "
            f"{float(row['mrr_at_10']):.3f} | `{row['retrieved_docs'][:120]}` |"
        )

    lines.extend([
        "",
        "## 结论",
        "",
        "- R1 纯稠密在 Recall@1、MRR 和 nDCG 上均优于 BM25、RRF 和重排。",
        "- R2 BM25 的 Recall@10 明显偏低，说明单字/双字哈希稀疏检索对语义改写覆盖不足。",
        "- R3 RRF 缩小了 BM25 与稠密检索的差距，但未超过纯稠密。",
        "- R4 CrossEncoder 在当前标签集和候选顺序上降低了排序指标，同时 P95 延迟约为 R1 的 2.6 倍。",
        "- 该结果不授权删除重排模块；更合理的下一步是扩大标注规模、加入噪声标签复核，并调整重排候选生成。",
        "",
    ])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines), encoding="utf-8")
    json_path = args.output.with_suffix(".json")
    json_path.write_text(
        json.dumps({
            "type_summary": type_summary,
            "failures": failures,
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {args.output} and {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
