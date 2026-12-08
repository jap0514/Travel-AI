from app.skills.hotel_search import parse_hotel_search_response


def test_parse_hotel_search_response() -> None:
    payload = {
        "code": 200,
        "data": {
            "total": 1,
            "hotels": [
                {
                    "hotelId": 7,
                    "name": "测试酒店",
                    "city": "北京",
                    "star": 4,
                    "minPrice": 399,
                    "facilities": ["WiFi"],
                }
            ],
        },
    }

    result = parse_hotel_search_response(payload, "北京")

    assert result.total == 1
    assert result.hotels[0].hotel_id == 7
    assert result.hotels[0].min_price == 399


def test_parse_hotel_search_error_response() -> None:
    result = parse_hotel_search_response({"code": 500, "message": "error"}, "上海")

    assert result.total == 0
    assert result.hotels == []
