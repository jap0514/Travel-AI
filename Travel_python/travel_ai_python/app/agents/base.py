from langchain_openai import ChatOpenAI
from app.config.settings import settings
from app.tools.mcp_tools import init_mcp_tools_async
from app.skills import registry as skill_registry
import asyncio

# 全局共享的 LLM 和 Tools
llm = ChatOpenAI(
    model=settings.AI_MODEL_NAME,
    base_url=settings.AI_API_URL,
    api_key=settings.AI_API_KEY,
    temperature=0.3,
    max_tokens=settings.AI_MAX_OUTPUT_TOKENS,
)

_tools = None
# 按会话限制 Researcher 并发，避免不同用户之间被全局单信号量串行化。
_session_semaphores: dict[int, asyncio.Semaphore] = {}


def _merge_tools(mcp_tools: list, skill_tools: list) -> list:
    """Skill tools override same-name MCP tools to keep the public contract unambiguous."""
    merged = {tool.name: tool for tool in skill_tools}
    for tool in mcp_tools:
        if tool.name in merged:
            continue
        merged[tool.name] = tool
    return list(merged.values())


async def get_tools():
    """异步获取工具：MCP 工具 + Skill 工具"""
    global _tools
    if _tools is None:
        mcp_tools = await init_mcp_tools_async()
        # 合并 Skill 工具（hotel_search 等）
        skill_tools = skill_registry.to_langchain_tools()
        _tools = _merge_tools(mcp_tools, skill_tools)
    return _tools


def get_skill_registry():
    """获取全局 Skill 注册中心（供 agent 直接调用）"""
    return skill_registry


def get_mcp_semaphore(session_id: int) -> asyncio.Semaphore:
    """获取会话级 MCP 并发限制信号量"""
    key = int(session_id or 0)
    if key not in _session_semaphores:
        _session_semaphores[key] = asyncio.Semaphore(settings.MCP_SESSION_CONCURRENCY)
    return _session_semaphores[key]
