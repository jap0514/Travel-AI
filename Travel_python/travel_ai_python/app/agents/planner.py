# -*- coding: utf-8 -*-
"""
Planner 节点 - 生成旅行行程草案

角色：旅行行程规划专家
输入：用户任务 + 研究报告
输出：draft_plan（完整行程草案）
"""
from langchain_core.messages import HumanMessage
from app.agents.base import llm
from app.utils.redis_client import get_user_profile
from app.utils.mem0_client import get_user_memories
from app.config.logger import logger
from app.config.settings import settings
from app.model.planner_output import PlannerOutput, build_travel_plan
import json


ROLE_DEFINITION = """
## 角色：顶级旅行规划大师

### 核心技能
- 设计合理的每日行程
- 平衡活动密度和休息
- 优化交通路线
- 控制预算分配

### 能力
- 合理安排时间
- 选择最佳景点顺序
- 预留休息时间
- 处理突发情况
"""

PLANNING_PRINCIPLES = """
### 行程规划原则

#### 节奏控制
- 每天景点不超过4个（大型景点算2个）
- 穿插吃饭和休息时间
- 避免连续高强度活动
- 最后一晚留出收整行李时间

#### 交通安排
- 充分利用公共交通
- 早晚高峰错峰出行
- 相邻景点安排在一起
- 预留机场/车站往返时间

#### 预算分配参考
- 经济：景点门票+餐费为主，住宿选经济型
- 中等：可体验1-2个高端项目
- 宽裕：可选择特色体验，全程舒适优先

#### 体验优化
- 早晚安排不同类型活动
- 美食穿插在景点附近
- 留白时间应对意外
- 增加当地特色体验
"""

OUTPUT_FORMAT = """
### 结构化输出规范
- title：行程标题
- destination：目的地城市
- daily_plans：每日计划和活动数组
- 每个活动必须包含 name；可选 time、description、location、
  transportation、cost
- cost 必须是数字，无法确定时为 null
- daily_plans 的 day 从 1 开始连续编号
- 每天必须给出 theme
- total_estimated_cost 和 notes 可选
- 每天最多 4 个活动
- 每个 description 不超过 60 个中文字符
- 整个 JSON 控制在 3500 个中文字符以内，避免输出被截断
"""

MARKDOWN_FALLBACK_FORMAT = """
## Markdown 降级输出
- 每天一个 `## 第X天` 段落
- 每个活动使用时间、地点、活动和费用要点
- 保持紧凑，控制在 3000 个中文字符以内
- 只输出 Markdown，不要解释
"""


def _compact_research(research: str, max_chars: int) -> str:
    if len(research) <= max_chars:
        return research
    return (
        research[:max_chars]
        + "\n\n[研究内容已按配置截断，保留前部核心事实与约束]"
    )


async def planner_node(state):
    """
    Planner 节点 - 生成行程草案

    输入：
    - task（任务信息）
    - research_results（研究报告）
    - memories（用户记忆）

    输出：draft_plan（完整行程）
    """
    task = state["task"]
    user_id = state.get("user_id", 0)
    session_id = state.get("session_id", 0)
    research = _compact_research(
        state.get("research_results", ""),
        settings.PLANNER_RESEARCH_MAX_CHARS,
    )

    # 获取用户偏好和记忆
    profile = get_user_profile(user_id)
    profile_text = json.dumps(profile, ensure_ascii=False) if profile else "暂无"

    memories = get_user_memories(user_id)
    memories_text = "\n".join([m.get("memory", "") for m in memories]) if memories else "暂无"

    prompt = f"""{ROLE_DEFINITION}

## 用户任务
- 目的地：{getattr(task, 'destination', '')}
- 天数：{getattr(task, 'days', 3)}天
- 预算：{getattr(task, 'budget', '中等')}
- 节奏：{getattr(task, 'pace', '适中')}
- 核心诉求：{getattr(task, 'user_query', '')}

## 用户偏好
{profile_text}

## 用户历史记忆
{memories_text}

## 研究报告（来自 Researcher 节点）
{research}

{PLANNING_PRINCIPLES}

{OUTPUT_FORMAT}

## 输出
请生成完整的 {getattr(task, 'days', 3)} 天旅行行程草案。
控制在 2200-3200 个中文字符；信息密度优先，不重复研究原文。
只输出符合上述结构的 JSON 对象，不要 Markdown、代码块或解释文字。"""

    logger.info(f"[Planner] 开始规划 {getattr(task, 'destination', '')}{getattr(task, 'days', 0)}天行程")

    parsed_plan = None
    try:
        structured_llm = llm.with_structured_output(PlannerOutput, method="json_mode")
        planner_output = await structured_llm.ainvoke([HumanMessage(content=prompt)])
        parsed_plan = build_travel_plan(
            planner_output,
            user_id=user_id,
            days=getattr(task, "days", 3),
            budget=getattr(task, "budget", "中等"),
            pace=getattr(task, "pace", "适中"),
            start_date=state.get("start_date") or getattr(task, "start_date", None),
        )
        draft = parsed_plan.raw_markdown
    except Exception as exc:
        logger.warning(f"[Planner] 结构化输出失败，回退 Markdown: {exc}")
        fallback_prompt = (
            prompt
            + "\n"
            + MARKDOWN_FALLBACK_FORMAT
        )
        fallback_response = await llm.ainvoke([HumanMessage(content=fallback_prompt)])
        draft = fallback_response.content

    logger.info(f"[Planner] 草案完成，字数: {len(draft)}")

    return {
        "draft_plan": draft,
        "parsed_plan": parsed_plan,
        "user_id": user_id,
        "session_id": session_id
    }
