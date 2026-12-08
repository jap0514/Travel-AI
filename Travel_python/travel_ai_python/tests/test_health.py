import pytest

from app.web.health_api import health


@pytest.mark.asyncio
async def test_health_contract() -> None:
    payload = await health()

    assert payload["status"] == "ok"
    assert payload["service"] == "travel-ai-python"
    assert payload["version"]
