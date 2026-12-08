# -*- coding: utf-8 -*-
"""
Critic 节点 - 4个专家并行评审行程草案

专家：可行性专家、预算专家、节奏专家、多样性专家
评分：每个专家 0-100 分
决策：加权总分 < 85 则进入 refiner 优化
"""
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field
from app.agents.base import llm
from app.agents.state import AgentState
from app.config.logger import logger
from app.config.settings import settings


# ============================
# 评审专家输出结构
# ============================
class FeasibilityScore(BaseModel):
    """可行性专家评分"""
    score: float = Field(..., description="可行性评分，0-100分")
    feedback: str = Field(..., description="具体改进建议，100字以内")


class BudgetScore(BaseModel):
    """预算专家评分"""
    score: float = Field(..., description="预算合理性评分，0-100分")
    feedback: str = Field(..., description="具体改进建议，100字以内")


class PaceScore(BaseModel):
    """节奏专家评分"""
    score: float = Field(..., description="节奏适宜性评分，0-100分")
    feedback: str = Field(..., description="具体改进建议，100字以内")


class DiversityScore(BaseModel):
    """多样性专家评分"""
    score: float = Field(..., description="景点多样性评分，0-100分")
    feedback: str = Field(..., description="具体改进建议，100字以内")


class CriticReview(BaseModel):
    """Single structured review containing all four expert scores."""
    feasibility: FeasibilityScore
    budget: BudgetScore
    pace: PaceScore
    diversity: DiversityScore


# ============================
# 各专家角色定义
# ============================
FEASIBILITY_EXPERT = """
## 角色：行程可行性评审专家

### 核心技能
- 评估每天活动时间是否现实
- 检查景点开放时间、游玩时长
- 验证交通衔接合理性
- 评估城市内移动时间成本

### 评分标准（0-100）
- 90-100：时间安排完美，无赶路、无等待
- 70-89：基本合理，有小问题
- 50-69：明显赶路或等待过长
- <50：行程不可行

### 示例反馈
- "第2天安排太紧，博物馆+寺庙+缆车需要8小时，建议拆分"
- "两个景点距离30公里，建议调换顺序或删除一个"

## 输出格式（必须严格遵守）
{"score": 85, "feedback": "具体改进建议，100字以内"}
只输出一个JSON对象，不要任何其他文字。
"""

BUDGET_EXPERT = """
## 角色：预算合理性评审专家

### 核心技能
- 评估整体预算是否合理
- 检查各项目费用分配
- 识别隐性消费风险
- 判断是否超出或过于节省

### 评分标准（0-100）
- 90-100：预算分配完美，既有品质又不浪费
- 70-89：基本合理，有小优化空间
- 50-69：明显超支或过于节俭
- <50：预算完全不合理

### 示例反馈
- "住宿档次偏高，预算中等建议选300-500元酒店"
- "景区门票重复，可考虑部分免费景点替代"

## 输出格式（必须严格遵守）
{"score": 85, "feedback": "具体改进建议，100字以内"}
只输出一个JSON对象，不要任何其他文字。
"""

PACE_EXPERT = """
## 角色：行程节奏评审专家

### 核心技能
- 评估每天活动密度
- 判断是否太赶或太空闲
- 检查室内外交替是否合理
- 评估休息时间是否充足

### 评分标准（0-100）
- 90-100：节奏完美，张弛有度
- 70-89：基本合适，略有不足
- 50-69：明显太赶或太空
- <50：节奏完全失衡

### 示例反馈
- "每天超过4个景点，节奏太赶，建议减少1个"
- "第3天完全空白，建议增加一个景点"
- "连续3天都是户外，体力消耗大，建议穿插室内"

## 输出格式（必须严格遵守）
{"score": 85, "feedback": "具体改进建议，100字以内"}
只输出一个JSON对象，不要任何其他文字。
"""

DIVERSITY_EXPERT = """
## 角色：景点多样性评审专家

### 核心技能
- 评估景点类型是否丰富
- 检查是否有同质化景点
- 验证是否覆盖核心特色
- 判断是否有文化/自然/美食/休闲平衡

### 评分标准（0-100）
- 90-100：类型丰富，均衡完美
- 70-89：基本丰富，略有重复
- 50-69：有明显同质化或缺失
- <50：景点单一，缺乏特色

### 示例反馈
- "连续3个人文景点，建议加一个自然风光"
- "缺少美食体验，建议增加当地特色餐厅"

## 输出格式（必须严格遵守）
{"score": 85, "feedback": "具体改进建议，100字以内"}
只输出一个JSON对象，不要任何其他文字。
"""


async def critic_node(state: AgentState):
    """
    Critic 节点 - 并行调用4个评审专家

    输入：draft_plan（行程草案）
    输出：4个评分 + 总分 + 决定下一步
    决策规则：
    - 总分 >= 85 → 进入 final_optimizer
    - 总分 < 85 → 进入 refiner 优化
    """
    draft = state.get("draft_plan", "")
    task = state["task"]
    iteration = state.get("iteration", 0)

    logger.info(f"[Critic] 第{iteration}次评审开始")

    # 基础信息（供所有专家参考）
    base_context = f"""
## 行程草案
{draft}

## 用户需求
- 目的地：{getattr(task, 'destination', '未知')}
- 天数：{getattr(task, 'days', 0)}天
- 预算：{getattr(task, 'budget', '中等')}
- 节奏：{getattr(task, 'pace', '适中')}
- 核心诉求：{getattr(task, 'user_query', '')}
"""

    review_prompt = (
        base_context
        + FEASIBILITY_EXPERT
        + BUDGET_EXPERT
        + PACE_EXPERT
        + DIVERSITY_EXPERT
        + """

## 合并输出要求
只输出一个 JSON 对象，字段必须是 feasibility、budget、pace、diversity。
每个字段都包含 score 和 feedback。不要输出其他文字。
"""
    )
    structured_llm = llm.with_structured_output(CriticReview, method="json_mode")
    try:
        review = await structured_llm.ainvoke([HumanMessage(content=review_prompt)])
    except Exception as exc:
        logger.warning(f"[Critic] 合并评审失败: {exc}")
        review = CriticReview(
            feasibility=FeasibilityScore(score=60, feedback="模型输出错误"),
            budget=BudgetScore(score=60, feedback="模型输出错误"),
            pace=PaceScore(score=60, feedback="模型输出错误"),
            diversity=DiversityScore(score=60, feedback="模型输出错误"),
        )

    feasibility = review.feasibility
    budget = review.budget
    pace = review.pace
    diversity = review.diversity

    # 加权总分：可行性40%、预算20%、节奏20%、多样性20%
    overall_score = round(
        feasibility.score * 0.4 +
        budget.score * 0.2 +
        pace.score * 0.2 +
        diversity.score * 0.2,
        1
    )

    # 决定下一步
    max_iter = state.get("max_iterations", 3)
    if overall_score >= settings.CRITIC_ACCEPT_SCORE or iteration >= max_iter - 1:
        next_node = "supervisor" if state.get("parsed_plan") else "parse_plan"
    else:
        next_node = "refiner"

    # 更新 critiques 和 scores
    new_critiques = state.get("critiques", []) + [
        f"【可行性 {feasibility.score}】{feasibility.feedback}",
        f"【预算 {budget.score}】{budget.feedback}",
        f"【节奏 {pace.score}】{pace.feedback}",
        f"【多样性 {diversity.score}】{diversity.feedback}"
    ]

    new_scores = state.get("scores", []) + [{
        "iteration": iteration,
        "overall_score": overall_score,
        "feasibility": feasibility.score,
        "budget": budget.score,
        "pace": pace.score,
        "diversity": diversity.score
    }]

    logger.info(f"[Critic] 第{iteration}次评审完成 | 总分: {overall_score} | 下一步: {next_node}")

    result = {
        "critiques": new_critiques,
        "scores": new_scores,
        "draft_plan": draft,
        "iteration": iteration + 1,
        "next": next_node,
    }
    if next_node in {"supervisor", "parse_plan"}:
        result["final_plan"] = draft
        result["should_end"] = True
    return result
