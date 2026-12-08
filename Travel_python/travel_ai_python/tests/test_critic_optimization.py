from types import SimpleNamespace

import pytest

from app.agents import critic


class FakeStructuredLLM:
    async def ainvoke(self, messages):
        return critic.CriticReview(
            feasibility=critic.FeasibilityScore(score=90, feedback="可行"),
            budget=critic.BudgetScore(score=88, feedback="预算合理"),
            pace=critic.PaceScore(score=86, feedback="节奏合理"),
            diversity=critic.DiversityScore(score=84, feedback="可增加自然景观"),
        )


@pytest.mark.asyncio
async def test_critic_uses_single_review_and_routes_to_parse_plan(monkeypatch) -> None:
    monkeypatch.setattr(
        critic,
        "llm",
        SimpleNamespace(
            with_structured_output=lambda output_model, method: FakeStructuredLLM()
        ),
    )
    state = {
        "draft_plan": "# 行程草案",
        "task": SimpleNamespace(
            destination="北京",
            days=3,
            budget="3000",
            pace="适中",
            user_query="故宫和长城",
        ),
        "iteration": 1,
        "max_iterations": 2,
        "critiques": [],
        "scores": [],
    }

    result = await critic.critic_node(state)

    assert result["next"] == "parse_plan"
    assert result["final_plan"] == "# 行程草案"
    assert result["should_end"] is True
    assert len(result["scores"]) == 1


@pytest.mark.asyncio
async def test_critic_reuses_planner_structured_plan_when_accepted(monkeypatch) -> None:
    monkeypatch.setattr(
        critic,
        "llm",
        SimpleNamespace(
            with_structured_output=lambda output_model, method: FakeStructuredLLM()
        ),
    )
    state = {
        "draft_plan": "# 行程草案",
        "parsed_plan": object(),
        "task": SimpleNamespace(
            destination="北京",
            days=3,
            budget="3000",
            pace="适中",
            user_query="故宫和长城",
        ),
        "iteration": 0,
        "max_iterations": 2,
        "critiques": [],
        "scores": [],
    }

    result = await critic.critic_node(state)

    assert result["next"] == "supervisor"
    assert result["final_plan"] == "# 行程草案"
