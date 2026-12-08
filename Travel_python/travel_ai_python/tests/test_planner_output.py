from datetime import date

from app.model.planner_output import (
    PlannerActivity,
    PlannerDay,
    PlannerOutput,
    build_travel_plan,
)


def test_build_travel_plan_and_render_markdown() -> None:
    output = PlannerOutput(
        title="北京3日游",
        destination="北京",
        daily_plans=[
            PlannerDay(
                day=1,
                theme="中轴线历史",
                activities=[
                    PlannerActivity(
                        name="故宫",
                        time="09:00-12:00",
                        location="东城区景山前街4号",
                        transportation="地铁1号线",
                        cost=60,
                    )
                ],
                meals=["北京烤鸭"],
                tips="提前预约",
            )
        ],
        total_estimated_cost=260,
    )

    plan = build_travel_plan(
        output,
        user_id=1,
        days=3,
        budget="3000",
        pace="适中",
        start_date="2027-01-10",
    )

    assert plan.start_date == date(2027, 1, 10)
    assert plan.daily_plans[0].activities[0].cost == 60
    assert "# 北京3日游" in plan.raw_markdown
    assert "故宫" in plan.raw_markdown
    assert "提前预约" in plan.raw_markdown


def test_planner_output_accepts_list_notes_and_default_theme() -> None:
    output = PlannerOutput(
        title="上海2日游",
        destination="上海",
        daily_plans=[
            PlannerDay(
                day=1,
                activities=[PlannerActivity(name="外滩")],
            )
        ],
        notes=["提前预约", "注意天气"],
    )

    plan = build_travel_plan(
        output,
        user_id=1,
        days=2,
        budget="2000",
        pace="适中",
        start_date=None,
    )

    assert plan.daily_plans[0].theme == "自由安排"
    assert plan.notes == "提前预约；注意天气"
