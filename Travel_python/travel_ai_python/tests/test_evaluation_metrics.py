import sys
from pathlib import Path


EVALUATION_ROOT = Path(__file__).resolve().parents[3] / "evaluation"
sys.path.insert(0, str(EVALUATION_ROOT))

from metrics import percentile, summarize_rows  # noqa: E402


def test_percentile_uses_nearest_rank() -> None:
    assert percentile([100, 200, 300, 400], 50) == 200
    assert percentile([100, 200, 300, 400], 95) == 400
    assert percentile([], 50) is None


def test_summary_aggregates_nodes() -> None:
    rows = [
        {
            "status": "success",
            "latency_ms": "1000",
            "total_tokens": "100",
            "node_timings_json": '[{"node":"planner","status":"success","duration_ms":800}]',
        },
        {
            "status": "success",
            "latency_ms": "2000",
            "total_tokens": "200",
            "node_timings_json": '[{"node":"planner","status":"success","duration_ms":1200}]',
        },
    ]

    summary = summarize_rows(rows)

    assert summary["success_rate"] == 1.0
    assert summary["latency_p50_ms"] == 1000
    assert summary["latency_p95_ms"] == 2000
    assert summary["tokens_total"] == 300
    assert summary["slowest_nodes"][0]["node"] == "planner"
    assert summary["slowest_nodes"][0]["p50_ms"] == 800
