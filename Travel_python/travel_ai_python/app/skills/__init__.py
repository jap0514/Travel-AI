# -*- coding: utf-8 -*-
"""
Skill 包入口

注册所有 skill 到全局 registry。
新增 skill 在这里 import + register 即可。

用法：
    from app.skills import registry
    schemas = registry.get_schemas()  # 给 LLM function calling 用
    await registry.call("hotel_search", city="北京", min_star=4)
"""
from app.skills.registry import registry
from app.skills.hotel_search import (
    HOTEL_SEARCH_SCHEMA,
    HotelSearchInput,
    SKILL_DESCRIPTION,
    search_hotels,
)

# 注册酒店搜索 skill
registry.register(
    name="hotel_search",
    description=SKILL_DESCRIPTION,
    schema=HOTEL_SEARCH_SCHEMA,
    function=search_hotels,
    args_schema=HotelSearchInput,
)

__all__ = ["registry"]
