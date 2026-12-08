# -*- coding: utf-8 -*-
"""
Skill 注册中心
集中管理所有可被 LLM function calling 调用的 skill（工具）
"""
from typing import Callable, Any, Dict, List, Type
from app.config.logger import logger


class SkillRegistry:
    """
    Skill 注册中心
    <p>
    每个 Skill 包含：
    - name: 唯一标识（LLM 调用用）
    - description: 自然语言描述（LLM 决定何时调用）
    - schema: 参数 JSON Schema（LLM 知道怎么传参）
    - function: 实际执行的异步函数
    """

    def __init__(self):
        self._skills: Dict[str, Dict[str, Any]] = {}

    def register(
        self,
        name: str,
        description: str,
        schema: dict,
        function: Callable,
        args_schema: Type | None = None,
    ):
        """
        注册一个 skill
        :param name: skill 名称（英文，唯一）
        :param description: 给 LLM 看的功能描述（中文）
        :param schema: 参数 JSON Schema
        :param function: 实际执行函数（async def）
        :param args_schema: 可选的 Pydantic 参数模型，避免 StructuredTool 错误推断为 kwargs
        """
        if name in self._skills:
            logger.warning(f"[SkillRegistry] skill '{name}' 已存在，将被覆盖")
        self._skills[name] = {
            "description": description,
            "schema": schema,
            "function": function,
            "args_schema": args_schema,
        }
        logger.info(f"[SkillRegistry] 注册 skill: {name}")

    def get_schemas(self) -> List[dict]:
        """
        返回所有 skill 的 schema 列表（用于 LLM function calling）
        :return: 形如 [{name, description, parameters}, ...]
        """
        return [
            {
                "name": name,
                "description": info["description"],
                "parameters": info["schema"],
            }
            for name, info in self._skills.items()
        ]

    def get_schema(self, name: str) -> dict:
        """获取单个 skill 的 schema"""
        if name not in self._skills:
            raise ValueError(f"Skill '{name}' 未注册")
        info = self._skills[name]
        return {
            "name": name,
            "description": info["description"],
            "parameters": info["schema"],
        }

    async def call(self, name: str, **kwargs) -> Any:
        """
        调用指定 skill
        :param name: skill 名称
        :param kwargs: 传给 skill 的参数
        :return: skill 执行结果
        """
        if name not in self._skills:
            raise ValueError(f"Skill '{name}' 未注册")
        nested_kwargs = kwargs.pop("kwargs", None)
        if isinstance(nested_kwargs, dict):
            logger.warning(f"[SkillRegistry] 展平嵌套 kwargs 调用: {name}")
            nested_kwargs.update(kwargs)
            kwargs = nested_kwargs
        logger.info(f"[SkillRegistry] 调用 skill: {name}, params={kwargs}")
        return await self._skills[name]["function"](**kwargs)

    def list_skills(self) -> List[str]:
        """列出所有已注册的 skill 名称"""
        return list(self._skills.keys())

    def to_langchain_tools(self) -> list:
        """
        转为 LangChain StructuredTool 列表（供 LangGraph agent 使用）

        用法：
            from app.skills import registry
            tools = registry.to_langchain_tools()
            agent = create_agent(llm, tools, ...)
        """
        try:
            from langchain_core.tools import StructuredTool
        except ImportError:
            raise ImportError("需要安装 langchain_core: pip install langchain-core")

        tools = []
        for name, info in self._skills.items():
            # coroutine 参数接收异步函数，StructuredTool 自动用 asyncio 运行
            tool = StructuredTool.from_function(
                name=name,
                description=info["description"],
                func=lambda **kwargs: "请使用 coroutine 模式调用",
                coroutine=info["function"],
                args_schema=info.get("args_schema"),
            )
            tools.append(tool)
        return tools


# 全局单例
registry = SkillRegistry()
