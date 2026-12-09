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


def standard_deviation(rows: list[dict[str, Any]], field: str) -> float:
    if len(rows) < 2:
        return 0.0
    return statistics.stdev(float(row[field]) for row in rows)


def percentile(values: list[float], proportion: float) -> float:
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, round(proportion * len(ordered)) - 1))
    return ordered[index]


def repeated_metric_stats(
    rows: list[dict[str, Any]],
    field: str,
) -> tuple[float, float]:
    repeat_means = []
    for repeat in sorted({row["repeat"] for row in rows}):
        repeat_rows = [row for row in rows if row["repeat"] == repeat]
        repeat_means.append(mean(repeat_rows, field))
    deviation = (
        statistics.stdev(repeat_means)
        if len(repeat_means) > 1
        else 0.0
    )
    return statistics.mean(repeat_means), deviation


def build_overall_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["mode"]].append(row)

    summary = []
    for mode in sorted(grouped, key=lambda item: grouped[item][0]["mode_key"]):
        mode_rows = grouped[mode]
        summary_row: dict[str, Any] = {
            "mode": mode,
            "mode_key": mode_rows[0]["mode_key"],
            "runs": len(mode_rows),
        }
        for field in (
            "recall_at_1",
            "recall_at_3",
            "recall_at_5",
            "recall_at_10",
            "mrr_at_10",
            "ndcg_at_10",
        ):
            metric_mean, metric_std = repeated_metric_stats(mode_rows, field)
            summary_row[field] = metric_mean
            summary_row[f"{field}_std"] = metric_std

        latencies = [float(row["latency_ms"]) for row in mode_rows]
        summary_row["latency_mean_ms"] = statistics.mean(latencies)
        summary_row["latency_std_ms"] = (
            statistics.stdev(latencies)
            if len(latencies) > 1
            else 0.0
        )
        summary_row["latency_p95_ms"] = percentile(latencies, 0.95)
        summary.append(summary_row)
    return summary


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
        recall_mean, recall_std = repeated_metric_stats(
            group_rows,
            "recall_at_5",
        )
        mrr_mean, mrr_std = repeated_metric_stats(group_rows, "mrr_at_10")
        ndcg_mean, ndcg_std = repeated_metric_stats(group_rows, "ndcg_at_10")
        type_summary.append({
            "mode_key": mode_key,
            "mode": mode,
            "query_type": query_type,
            "runs": len(group_rows),
            "recall_at_5": recall_mean,
            "recall_at_5_std": recall_std,
            "mrr_at_10": mrr_mean,
            "mrr_at_10_std": mrr_std,
            "ndcg_at_10": ndcg_mean,
            "ndcg_at_10_std": ndcg_std,
            "latency_mean_ms": mean(group_rows, "latency_ms"),
            "latency_std_ms": standard_deviation(group_rows, "latency_ms"),
        })

    failures = []
    first_repeat = [row for row in rows if row["repeat"] == "1"]
    modes = {
        row["mode"]: row["mode_key"]
        for row in first_repeat
    }
    for mode in sorted(modes, key=modes.get):
        mode_rows = [row for row in first_repeat if row["mode"] == mode]
        mode_rows.sort(key=lambda row: (
            float(row["ndcg_at_10"]),
            float(row["mrr_at_10"]),
            float(row["recall_at_5"]),
            row["query_id"],
        ))
        failures.extend(mode_rows[:5])

    summary_rows = build_overall_summary(rows)

    lines = [
        "# RAG R1-R4 实验结果",
        "",
        "- 数据集：100 条查询，实体 20、属性 30、语义 30、多跳 20",
        "- 每组运行：3 次",
        "- 指标：Recall@K、MRR@10、nDCG@10、检索延迟",
        "",
        "## 总结",
        "",
        "指标为三次重复均值的 `mean ± std`，延迟 P95 基于全部 query×repeat 样本。",
        "",
        "| 组 | 模式 | Recall@5 | MRR@10 | nDCG@10 | 平均延迟 | P95 延迟 |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in summary_rows:
        lines.append(
            f"| {row['mode_key']} | {row['mode']} | "
            f"{float(row['recall_at_5']):.3f} ± "
            f"{float(row['recall_at_5_std']):.3f} | "
            f"{float(row['mrr_at_10']):.3f} ± "
            f"{float(row['mrr_at_10_std']):.3f} | "
            f"{float(row['ndcg_at_10']):.3f} ± "
            f"{float(row['ndcg_at_10_std']):.3f} | "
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
            f"{row['recall_at_5']:.3f} ± {row['recall_at_5_std']:.3f} | "
            f"{row['mrr_at_10']:.3f} ± {row['mrr_at_10_std']:.3f} | "
            f"{row['ndcg_at_10']:.3f} ± {row['ndcg_at_10_std']:.3f} | "
            f"{row['latency_mean_ms']:.1f} ms |"
        )

    lines.extend([
        "",
        "## 失败案例",
        "",
        "每组筛选第一轮中 nDCG@10、MRR@10、Recall@5 最差的 5 条。",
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
        "- R2 的 8 个多跳全零案例全部是广州新增 UUID 文档；这些点由动态写入路径创建且缺少 `text` 稀疏向量。该问题是索引一致性缺陷，不等同于 BM25 算法上限。",
        "- R3 RRF 缩小了 BM25 与稠密检索的差距，但未超过纯稠密。",
        "- R4 CrossEncoder 在当前标签集和候选顺序上降低了排序指标，同时 P95 延迟约为 R1 的 2.6 倍。",
        "- 现有 R4 结果来自英文 `ms-marco` 模型，仅作为历史基线；新配置已切换为多语模型并默认关闭，需回填稀疏向量后统一重跑，不能把旧 R4 数字视为新模型结果。",
        "- 该结果不授权删除重排模块；更合理的下一步是扩大标注规模、加入噪声标签复核，并调整重排候选生成。",
        "",
    ])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines), encoding="utf-8")
    summary_path = EVALUATION_ROOT / "results" / "rag_r1_r4.csv"
    with summary_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary_rows[0]))
        writer.writeheader()
        writer.writerows(summary_rows)
    json_path = args.output.with_suffix(".json")
    json_path.write_text(
        json.dumps({
            "summary": summary_rows,
            "type_summary": type_summary,
            "failures": failures,
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {args.output} and {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
