import sys
from pathlib import Path


EVALUATION_ROOT = Path(__file__).resolve().parents[3] / "evaluation"
sys.path.insert(0, str(EVALUATION_ROOT))

import runner  # noqa: E402


def _query() -> dict:
    return {
        "id": "plan-contract",
        "group": "plan",
        "query": "规划北京3天",
        "start_date": "2027-01-10",
        "days": 3,
    }


def test_plan_query_rejects_qa_response(monkeypatch) -> None:
    monkeypatch.setattr(
        runner,
        "post_json",
        lambda url, payload, timeout: (
            200,
            {
                "success": True,
                "data": {"type": "qa", "content": "waiting for hotel", "trace_id": "t1"},
            },
        ),
    )

    row = runner.run_one("http://test", _query(), "run", 1, 10)

    assert row["status"] == "failed"
    assert row["error_type"] == "response_contract_error"
    assert "Expected response_type=plan" in row["error_message"]


def test_plan_query_accepts_plan_response(monkeypatch) -> None:
    monkeypatch.setattr(
        runner,
        "post_json",
        lambda url, payload, timeout: (
            200,
            {
                "success": True,
                "data": {
                    "type": "plan",
                    "content": "plan",
                    "trace_id": "t2",
                    "agent_metrics": {"total_tokens": 10, "nodes": []},
                },
            },
        ),
    )

    row = runner.run_one("http://test", _query(), "run", 1, 10)

    assert row["status"] == "success"
    assert row["response_type"] == "plan"


def test_plan_query_preserves_api_error_message(monkeypatch) -> None:
    monkeypatch.setattr(
        runner,
        "post_json",
        lambda url, payload, timeout: (
            200,
            {
                "success": False,
                "error": "upstream json mode rejected",
                "data": None,
            },
        ),
    )

    row = runner.run_one("http://test", _query(), "run", 1, 10)

    assert row["error_type"] == "api_error"
    assert row["error_message"] == "upstream json mode rejected"
