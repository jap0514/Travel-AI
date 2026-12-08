from datetime import date
from typing import List, Optional

from pydantic import BaseModel, Field

from app.model.plan_model import Activity, DailyActivity, TravelPlan


class PlannerActivity(BaseModel):
    name: str = Field(..., description="活动或景点名称")
    time: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    transportation: Optional[str] = None
    cost: Optional[float] = None


class PlannerDay(BaseModel):
    day: int = Field(..., ge=1)
    theme: str = "自由安排"
    activities: List[PlannerActivity]
    meals: Optional[List[str]] = None
    tips: Optional[str] = None
    estimated_cost: Optional[float] = None


class PlannerOutput(BaseModel):
    title: str
    destination: str
    daily_plans: List[PlannerDay]
    total_estimated_cost: Optional[float] = None
    notes: Optional[str | List[str]] = None


def _as_int(value: Optional[float]) -> Optional[int]:
    return None if value is None else int(round(value))


def build_travel_plan(
    output: PlannerOutput,
    *,
    user_id: int,
    days: int,
    budget: str,
    pace: str,
    start_date: Optional[str],
) -> TravelPlan:
    daily_plans = []
    for day in output.daily_plans:
        activities = [
            Activity(
                name=item.name,
                time=item.time,
                description=item.description,
                location=item.location,
                transportation=item.transportation,
                cost=_as_int(item.cost),
            )
            for item in day.activities
        ]
        day_cost = _as_int(day.estimated_cost)
        if day_cost is None:
            calculated = sum(item.cost or 0 for item in activities)
            day_cost = calculated or None
        daily_plans.append(
            DailyActivity(
                day=day.day,
                theme=day.theme,
                activities=activities,
                meals=day.meals,
                tips=day.tips,
                estimated_cost=day_cost,
            )
        )

    parsed_start_date = None
    if start_date:
        try:
            parsed_start_date = date.fromisoformat(start_date)
        except ValueError:
            parsed_start_date = None

    total_cost = _as_int(output.total_estimated_cost)
    if total_cost is None:
        total_cost = sum(day.estimated_cost or 0 for day in daily_plans) or None

    if isinstance(output.notes, list):
        notes = "；".join(str(item) for item in output.notes)
    else:
        notes = output.notes

    plan = TravelPlan(
        user_id=user_id,
        daily_plans=daily_plans,
        title=output.title,
        days=days,
        budget=budget,
        pace=pace,
        destination=output.destination,
        start_date=parsed_start_date,
        total_estimated_cost=total_cost,
        notes=notes,
    )
    plan.raw_markdown = render_plan_markdown(plan)
    return plan


def render_plan_markdown(plan: TravelPlan) -> str:
    lines = [
        f"# {plan.title}",
        "",
        f"- 目的地：{plan.destination}",
        f"- 天数：{plan.days} 天",
        f"- 预算：{plan.budget}",
        f"- 节奏：{plan.pace}",
    ]
    if plan.total_estimated_cost is not None:
        lines.append(f"- 预估总费用：{plan.total_estimated_cost} 元")

    for day in plan.daily_plans:
        lines.extend(["", f"## 第{day.day}天：{day.theme}", ""])
        for activity in day.activities:
            prefix = f"- {activity.time} " if activity.time else "- "
            detail = activity.name
            if activity.location:
                detail += f"（{activity.location}）"
            if activity.cost is not None:
                detail += f"，约 {activity.cost} 元"
            lines.append(prefix + detail)
            if activity.transportation:
                lines.append(f"  - 交通：{activity.transportation}")
            if activity.description:
                lines.append(f"  - 说明：{activity.description}")
        if day.meals:
            lines.append(f"- 餐饮：{'；'.join(day.meals)}")
        if day.tips:
            lines.append(f"- 提示：{day.tips}")
        if day.estimated_cost is not None:
            lines.append(f"- 当日预估：{day.estimated_cost} 元")

    if plan.notes:
        lines.extend(["", "## 补充说明", "", plan.notes])
    return "\n".join(lines).strip() + "\n"
