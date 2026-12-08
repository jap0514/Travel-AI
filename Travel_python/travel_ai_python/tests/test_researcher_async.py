import pytest

from app.agents import researcher


class FakeResponse:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {
            "code": 200,
            "data": [
                {
                    "hotelId": 1,
                    "roomTypeId": 2,
                    "hotelName": "异步测试酒店",
                    "hasEmptyRoom": True,
                    "price": 399,
                }
            ],
        }


class FakeAsyncClient:
    def __init__(self, timeout: int) -> None:
        self.timeout = timeout
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return None

    async def get(self, url: str, params: dict):
        self.calls.append((url, params))
        return FakeResponse()


@pytest.mark.asyncio
async def test_query_empty_rooms_uses_async_client(monkeypatch) -> None:
    fake_client = FakeAsyncClient(timeout=10)
    monkeypatch.setattr(
        researcher.httpx,
        "AsyncClient",
        lambda timeout: fake_client,
    )

    hotels, has_rooms = await researcher._query_empty_rooms(
        "北京",
        "2027-01-10",
        3,
    )

    assert has_rooms is True
    assert hotels[0]["hotelName"] == "异步测试酒店"
    assert fake_client.calls[0][1]["startDate"] == "2027-01-10 00:00:00"
