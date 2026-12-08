import uuid

from langchain_core.outputs import LLMResult

from app.utils.agent_callback import AgentProgressCallback


def test_node_timing_metrics() -> None:
    trace_id = "timing-test"
    callback = AgentProgressCallback(trace_id)
    run_id = uuid.uuid4()

    callback.on_chain_start(
        serialized={},
        inputs={},
        run_id=run_id,
        name="planner",
    )
    callback.on_chain_end(
        outputs={},
        run_id=run_id,
    )

    metrics = callback.build_metrics(total_wall_ms=125.5)

    assert metrics["trace_id"] == trace_id
    assert metrics["total_wall_ms"] == 125.5
    assert metrics["nodes"][0]["node"] == "planner"
    assert metrics["nodes"][0]["status"] == "success"
    assert metrics["nodes"][0]["duration_ms"] >= 0


def test_token_usage_accumulation() -> None:
    callback = AgentProgressCallback("token-test")
    node_run_id = uuid.uuid4()
    callback.on_chain_start(
        serialized={},
        inputs={},
        run_id=node_run_id,
        name="planner",
    )
    response = LLMResult(
        generations=[],
        llm_output={
            "token_usage": {
                "prompt_tokens": 11,
                "completion_tokens": 7,
                "total_tokens": 18,
            }
        },
    )

    callback.on_llm_end(response, parent_run_id=node_run_id)
    metrics = callback.build_metrics(total_wall_ms=10)

    assert metrics["prompt_tokens"] == 11
    assert metrics["completion_tokens"] == 7
    assert metrics["total_tokens"] == 18
    assert metrics["token_usage_by_node"]["planner"]["total_tokens"] == 18
