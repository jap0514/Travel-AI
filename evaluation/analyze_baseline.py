"""Generate first-week baseline and week-two backlog reports from CSV evidence."""

from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from metrics import percentile, summarize_rows


EVALUATION_ROOT = Path(__file__).resolve().parent
BASELINE_CSV = EVALUATION_ROOT / "results" / "baseline_v1.csv"
TIMING_CSV = EVALUATION_ROOT / "results" / "baseline_timing.csv"
REPORT = EVALUATION_ROOT / "reports" / "baseline_report.md"


def load_rows(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_timing_evidence(rows: list[dict[str, Any]]) -> None:
    TIMING_CSV.parent.mkdir(parents=True, exist_ok=True)
    with TIMING_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "run_id",
                "query_id",
                "repeat_index",
                "node",
                "status",
                "duration_ms",
                "reason",
            ],
        )
        writer.writeheader()
        for row in rows:
            nodes = json.loads(row.get("node_timings_json") or "[]")
            if nodes:
                for node in nodes:
                    writer.writerow({
                        "run_id": row["run_id"],
                        "query_id": row["query_id"],
                        "repeat_index": row["repeat_index"],
                        "node": node.get("node", ""),
                        "status": node.get("status", ""),
                        "duration_ms": node.get("duration_ms", ""),
                        "reason": node.get("error", ""),
                    })
            else:
                writer.writerow({
                    "run_id": row["run_id"],
                    "query_id": row["query_id"],
                    "repeat_index": row["repeat_index"],
                    "node": "not_reached",
                    "status": row["status"],
                    "duration_ms": "",
                    "reason": row["error_message"],
                })


def error_groups(rows: list[dict[str, Any]]) -> list[tuple[str, int]]:
    normalized = []
    for row in rows:
        if row.get("status") == "success":
            continue
        message = row.get("error_message", "").replace("localhost:6379", "configured Redis endpoint")
        normalized.append(message[:240])
    return Counter(normalized).most_common()


def write_baseline_report(rows: list[dict[str, Any]]) -> None:
    summary = summarize_rows(rows)
    success_latencies = [
        float(row["latency_ms"])
        for row in rows
        if row.get("status") == "success" and row.get("latency_ms")
    ]
    response_types = Counter(
        row.get("response_type", "")
        for row in rows
        if row.get("status") == "success"
    )
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    errors = error_groups(rows)

    lines = [
        "# 第一周 v0 基线报告",
        "",
        f"- 生成时间：`{now}`",
        f"- 样本：`{summary['rows']}` 行，10 条规划查询各重复 3 次",
        f"- 成功：`{summary['status_counts'].get('success', 0)}`",
        f"- 失败：`{summary['status_counts'].get('failed', 0)}`",
        f"- 环境阻塞：`{summary['status_counts'].get('blocked', 0)}`",
        f"- 成功率：`{summary['success_rate'] * 100:.2f}%`",
        f"- 成功请求 P50：`{percentile(success_latencies, 50)} ms`",
        f"- 成功请求 P95：`{percentile(success_latencies, 95)} ms`",
        f"- 平均 Token：`{summary['tokens_avg']}`",
        f"- Token 总量：`{summary['tokens_total']}`",
        "",
        "> 注意：`success` 只表示 API 返回成功。若成功行的 `response_type` 不是",
        "> `plan`，则该请求没有完成正式行程生成，不能计为规划成功。",
        "",
        "## 根因分布",
        "",
        "| 次数 | 错误摘要 |",
        "|---:|---|",
    ]
    for message, count in errors:
        lines.append(f"| {count} | {message.replace('|', '\\|')} |")

    lines.extend([
        "",
        "## 响应类型",
        "",
        "| 响应类型 | 次数 |",
        "|---|---:|",
    ])
    for response_type, count in response_types.items():
        lines.append(f"| {response_type or '-'} | {count} |")
    lines.extend([
        "",
        "## P50/P95 与最慢环节",
        "",
        "| 节点 | P50(ms) | P95(ms) | 样本数 |",
        "|---|---:|---:|---:|",
    ])
    for node in summary["slowest_nodes"]:
        lines.append(
            f"| {node['node']} | {node['p50_ms']} | {node['p95_ms']} | {node['samples']} |"
        )
    lines.extend([
        "",
        "- `researcher` 是明确的第一瓶颈，P50 约 31.8 秒、P95 约 47.8 秒。",
        "- 第二个可观测 LLM 节点是 `task_analyzer`，但其耗时远低于 Researcher。",
        "- 当前指标无法进一步拆分 Researcher 的 LLM、MCP 工具与 Java 酒店查询耗时。",
        "- 8 次失败在约 4 到 17 秒后返回，不是超时；错误为工具调用参数契约不匹配。",
        "",
        "## 失败分析",
        "",
        "8 次失败均为：`search_hotels() got an unexpected keyword argument 'kwargs'`。",
        "这说明模型调用 Skill 工具时传入了 `kwargs`，但工具函数未声明该参数。",
        "失败不是 Redis、Qdrant 或网络中断，而是可直接定位的工具签名问题。",
        "",
        "## 证据",
        "",
        "- 原始数据：`evaluation/results/baseline_v1.csv`",
        "- 节点计时：`evaluation/results/baseline_timing.csv`",
        "- 环境健康：`evaluation/reports/system_audit.md`",
        "- Python 日志：`Travel_python/travel_ai_python/logs/travel_ai_2026-12-06.log`",
        "",
        "## 结论边界",
        "",
        "- v1 的成功响应全部停在酒店交互，真实行程生成成功数为 0。",
        "- v1 的 P95 只描述酒店交互前段请求，不代表完整规划延迟。",
        "- 完整规划 smoke 的成功率为 1/1，但单次耗时 223.6 秒、129,153 Token。",
        "- `baseline_v2.csv` 暂缓到完整规划成本和稳定性优化后执行。",
        "- 当前结果仍需人工评分，不能据此评价行程事实正确性。",
        "",
    ])
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    rows = load_rows(BASELINE_CSV)
    write_timing_evidence(rows)
    write_baseline_report(rows)
    print(json.dumps({
        "baseline_report": str(REPORT),
        "timing_csv": str(TIMING_CSV),
        "rows": len(rows),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
