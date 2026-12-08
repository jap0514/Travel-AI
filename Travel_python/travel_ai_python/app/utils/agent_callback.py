"""
LangGraph Agent 回调处理器
用于将 Agent 节点执行进度通过 SSE 实时推送给前端
"""

import threading
import time
import uuid
from typing import Any, Dict, List, Optional, Union

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

from app.config.logger import logger
from app.utils.sse_publisher import sse_emitter, get_node_display_name


KNOWN_NODES = {
    "Intent_Recognition",
    "supervisor",
    "task_analyzer",
    "researcher",
    "planner",
    "critic",
    "refiner",
    "final_optimizer",
    "parse_plan",
    "general_QA",
}

_METRICS_LOCK = threading.Lock()
_AGENT_METRICS: Dict[str, Dict[str, Any]] = {}


def record_agent_metrics(trace_id: str, metrics: Dict[str, Any]) -> None:
    """Store the latest metrics for an API response."""
    with _METRICS_LOCK:
        _AGENT_METRICS[trace_id] = metrics
        if len(_AGENT_METRICS) > 1000:
            oldest_key = next(iter(_AGENT_METRICS))
            _AGENT_METRICS.pop(oldest_key, None)


def get_agent_metrics(trace_id: str) -> Dict[str, Any] | None:
    """Return metrics for a trace without exposing process-global state."""
    with _METRICS_LOCK:
        metrics = _AGENT_METRICS.get(trace_id)
        return dict(metrics) if metrics else None


class AgentProgressCallback(BaseCallbackHandler):
    """
    LangChain 回调处理器，跟踪 Agent 节点执行进度

    通过 on_chain_start / on_chain_end 追踪 LangGraph 节点的进入和完成，
    并通过 SSE 推送给前端。
    """

    def __init__(self, trace_id: str):
        super().__init__()
        self.trace_id = trace_id
        self._started_at: Dict[uuid.UUID, tuple[str, float]] = {}
        self._parent_by_run: Dict[uuid.UUID, Optional[uuid.UUID]] = {}
        self._node_timings: List[Dict[str, Any]] = []
        self._node_token_usage: Dict[str, Dict[str, int]] = {}
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.total_tokens = 0

    def on_chain_start(
        self,
        serialized: Dict[str, Any],
        inputs: Dict[str, Any],
        *,
        run_id: uuid.UUID,
        parent_run_id: Optional[uuid.UUID] = None,
        **kwargs: Any,
    ) -> None:
        """当一个 chain（节点）开始执行时"""
        self._parent_by_run[run_id] = parent_run_id
        # 获取节点名称
        # 注意：LangGraph 的节点名称不在 serialized 中，而是在 kwargs["name"] 中
        # 这是 LangChain 回调机制的特点：serialized 在大多数情况下为 None，
        # 真正的节点名称通过 kwargs 传递（如 Intent_Recognition, supervisor, task_analyzer 等）
        chain_name = kwargs.get("name", "")

        if chain_name in KNOWN_NODES:
            self._started_at[run_id] = (chain_name, time.perf_counter())
            display_name = get_node_display_name(chain_name)
            sse_emitter.emit_node_started(self.trace_id, chain_name, display_name)

    def on_chain_end(
        self,
        outputs: Dict[str, Any],
        *,
        run_id: uuid.UUID,
        parent_run_id: Optional[uuid.UUID] = None,
        **kwargs: Any,
    ) -> None:
        """当一个 chain（节点）执行完成时"""
        started = self._started_at.pop(run_id, None)
        if started:
            node_name, started_at = started
            duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
            self._node_timings.append({
                "node": node_name,
                "status": "success",
                "duration_ms": duration_ms,
            })
            display_name = get_node_display_name(node_name)
            logger.bind(trace_id=self.trace_id).info(
                f"[Timing] node={node_name} duration_ms={duration_ms}"
            )
            sse_emitter.emit_node_finished(
                self.trace_id,
                node_name,
                display_name,
                duration_ms=duration_ms,
            )

    def on_chain_error(
        self,
        error: Union[Exception, KeyboardInterrupt],
        *,
        run_id: uuid.UUID,
        parent_run_id: Optional[uuid.UUID] = None,
        **kwargs: Any,
    ) -> None:
        """当 chain 执行出错时"""
        error_msg = str(error)
        started = self._started_at.pop(run_id, None)
        if started:
            node_name, started_at = started
            duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
            self._node_timings.append({
                "node": node_name,
                "status": "error",
                "duration_ms": duration_ms,
                "error": error_msg,
            })
            logger.bind(trace_id=self.trace_id).error(
                f"[Timing] node={node_name} duration_ms={duration_ms} error={error_msg}"
            )
        sse_emitter.emit_error(self.trace_id, error_msg)
        self._started_at.clear()

    def _resolve_node_name(
        self,
        current_run_id: Optional[uuid.UUID],
    ) -> Optional[str]:
        while current_run_id:
            if current_run_id in self._started_at:
                return self._started_at[current_run_id][0]
            current_run_id = self._parent_by_run.get(current_run_id)
        return None

    def on_llm_end(
        self,
        response: LLMResult,
        *,
        run_id: Optional[uuid.UUID] = None,
        parent_run_id: Optional[uuid.UUID] = None,
        **kwargs: Any,
    ) -> None:
        """Accumulate token usage when the model provider returns it."""
        usage = (response.llm_output or {}).get("token_usage", {})
        if not usage:
            for generation_list in response.generations:
                for generation in generation_list:
                    message = getattr(generation, "message", None)
                    metadata = getattr(message, "usage_metadata", None)
                    if metadata:
                        usage = metadata
                        break
                if usage:
                    break

        prompt_tokens = int(usage.get("prompt_tokens") or usage.get("input_tokens") or 0)
        completion_tokens = int(
            usage.get("completion_tokens") or usage.get("output_tokens") or 0
        )
        total_tokens = int(usage.get("total_tokens") or 0)
        self.prompt_tokens += prompt_tokens
        self.completion_tokens += completion_tokens
        self.total_tokens += total_tokens

        node_name = self._resolve_node_name(parent_run_id or run_id)
        if node_name:
            node_usage = self._node_token_usage.setdefault(
                node_name,
                {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            )
            node_usage["prompt_tokens"] += prompt_tokens
            node_usage["completion_tokens"] += completion_tokens
            node_usage["total_tokens"] += total_tokens

    def build_metrics(self, total_wall_ms: float) -> Dict[str, Any]:
        """Build a serializable metrics payload."""
        if not self.total_tokens:
            self.total_tokens = self.prompt_tokens + self.completion_tokens
        return {
            "trace_id": self.trace_id,
            "total_wall_ms": round(total_wall_ms, 2),
            "node_total_ms": round(
                sum(item["duration_ms"] for item in self._node_timings),
                2,
            ),
            "nodes": list(self._node_timings),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "token_usage_by_node": dict(self._node_token_usage),
        }

    def finalize(self, total_wall_ms: float) -> Dict[str, Any]:
        """Build and retain metrics for the matching API response."""
        metrics = self.build_metrics(total_wall_ms)
        record_agent_metrics(self.trace_id, metrics)
        return metrics
