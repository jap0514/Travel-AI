from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from app.agents.base import _merge_tools, get_mcp_semaphore
from app.skills.registry import SkillRegistry


class EchoInput(BaseModel):
    value: int


@pytest.mark.asyncio
async def test_skill_tool_uses_explicit_args_schema_and_flattens_kwargs() -> None:
    registry = SkillRegistry()

    async def echo(value: int) -> int:
        return value

    registry.register(
        name="echo",
        description="Echo a value",
        schema=EchoInput.model_json_schema(),
        function=echo,
        args_schema=EchoInput,
    )

    tool = registry.to_langchain_tools()[0]

    assert tool.args_schema is EchoInput
    assert await tool.ainvoke({"value": 7}) == 7
    assert await registry.call("echo", kwargs={"value": 9}) == 9


def test_skill_tools_override_duplicate_mcp_tools() -> None:
    mcp_tools = [
        SimpleNamespace(name="hotel_search", source="mcp"),
        SimpleNamespace(name="weather", source="mcp"),
    ]
    skill_tools = [
        SimpleNamespace(name="hotel_search", source="skill"),
    ]

    merged = {tool.name: tool for tool in _merge_tools(mcp_tools, skill_tools)}

    assert merged["hotel_search"].source == "skill"
    assert merged["weather"].source == "mcp"


def test_mcp_semaphore_is_scoped_by_session() -> None:
    first_a = get_mcp_semaphore(101)
    first_b = get_mcp_semaphore(101)
    second = get_mcp_semaphore(202)

    assert first_a is first_b
    assert first_a is not second
