import sys
from pathlib import Path


EVALUATION_ROOT = Path(__file__).resolve().parents[3] / "evaluation"
sys.path.insert(0, str(EVALUATION_ROOT))

from rag_metadata import normalize_payload, validate_payload  # noqa: E402


def test_normalize_attraction_schema() -> None:
    payload = normalize_payload(
        {
            "id": 1001,
            "type": "attraction",
            "name": "故宫博物院",
            "city": "北京",
            "category": "历史文化",
            "opening_hours": "08:30-17:00",
            "ticket_price": "60元",
        },
        collection="attractions",
        point_id=1001,
        enriched_at="2026-12-08T10:00:00+08:00",
    )

    assert payload["document_id"] == "attractions:1001"
    assert payload["document_type"] == "attraction"
    assert payload["address_status"] == "missing"
    assert validate_payload(payload) == []


def test_normalize_route_theme_and_user_preferences() -> None:
    route = normalize_payload(
        {
            "id": 2001,
            "destination": "北京",
            "title": "北京3日经典路线",
            "days": 3,
            "style": "经典",
        },
        collection="classic_routes",
        point_id=2001,
    )
    user_plan = normalize_payload(
        {
            "id": 3001,
            "destination": "上海",
            "days": 2,
            "style": "城市漫步",
        },
        collection="user_plans",
        point_id=3001,
    )

    assert route["theme"] == "经典"
    assert user_plan["preferences"] == "城市漫步"
    assert validate_payload(route) == []
    assert validate_payload(user_plan) == []


def test_normalize_missing_route_style_and_title() -> None:
    route = normalize_payload(
        {
            "id": 2999,
            "destination": "杭州",
            "days": 2,
        },
        collection="classic_routes",
        point_id="route-uuid",
    )
    user_plan = normalize_payload(
        {
            "id": 3999,
            "destination": "成都",
            "days": 3,
        },
        collection="user_plans",
        point_id="plan-uuid",
    )

    assert route["title"] == "杭州2日游"
    assert route["style"] == "未分类"
    assert user_plan["style"] == "未分类"
    assert validate_payload(route) == []
    assert validate_payload(user_plan) == []
