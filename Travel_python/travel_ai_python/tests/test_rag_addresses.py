from app.rag.addresses import (
    candidate_from_poi,
    choose_best_poi,
    extract_explicit_address,
    score_poi_candidate,
)


def test_extract_explicit_address_does_not_infer_from_general_text() -> None:
    inferred_only = extract_explicit_address({
        "content": "故宫位于北京中轴线，是世界文化遗产。",
    })
    narrative_only = extract_explicit_address({
        "content": "公司搬迁至教育路的新地址: 教育路88号。",
    })
    explicit = extract_explicit_address({
        "content": "景点说明。\n【基本信息】地址: 北京市东城区景山前街4号；分类: 古建筑",
        "source_url": "https://example.test/forbidden-city",
    })

    assert inferred_only is None
    assert narrative_only is None
    assert explicit is not None
    assert explicit.address == "北京市东城区景山前街4号"
    assert explicit.source_url == "https://example.test/forbidden-city"


def test_choose_best_poi_requires_name_and_city_match() -> None:
    pois = [
        {
            "id": "wrong",
            "name": "故宫博物院",
            "address": "沈阳市沈河区",
            "pname": "辽宁省",
            "cityname": "沈阳市",
            "adname": "沈河区",
        },
        {
            "id": "right",
            "name": "故宫博物院",
            "address": "景山前街4号",
            "pname": "北京市",
            "cityname": "北京市",
            "adname": "东城区",
            "location": "116.397,39.918",
        },
    ]

    assert score_poi_candidate("故宫博物院", "北京", pois[1]) == 1.0
    selected = choose_best_poi("故宫博物院", "北京", pois)
    assert selected is not None
    poi, confidence = selected
    assert poi["id"] == "right"
    assert confidence == 1.0

    candidate = candidate_from_poi(poi, confidence)
    assert candidate is not None
    assert candidate.address == "景山前街4号"
    assert candidate.longitude == 116.397
    assert candidate.latitude == 39.918
