# -*- coding: utf-8 -*-
"""
酒店搜索 Skill

供 agent 调用的酒店搜索工具。
底层通过 HTTP 调用 Java 的 /hotel/hotelInfo/getHotelByCity 接口（底层是 ES）。
"""
from typing import Optional, List
import httpx
from pydantic import BaseModel, Field

from app.config.settings import settings
from app.config.logger import logger


# ============ 输入参数模型 ============

class HotelSearchInput(BaseModel):
    """酒店搜索参数（LLM 传参的 schema）"""
    city: str = Field(..., description="城市名，必填，如'上海'、'北京'")
    keyword: Optional[str] = Field(None, description="搜索关键字，匹配酒店名/地址/描述")
    min_star: Optional[int] = Field(None, description="最低星级，1-5", ge=1, le=5)
    min_price: Optional[float] = Field(None, description="最低价格（元/晚）", ge=0)
    max_price: Optional[float] = Field(None, description="最高价格（元/晚）", ge=0)
    facilities: Optional[List[str]] = Field(
        None,
        description="必须包含的设施列表（AND 关系），如 ['WiFi', '游泳池']",
    )


# ============ 输出数据模型 ============

class HotelItem(BaseModel):
    """单个酒店信息（精简版，agent 用）"""
    hotel_id: int
    name: str
    city: str
    address: Optional[str] = None
    star: Optional[int] = None
    min_price: Optional[float] = None  # 最低房型价格
    facilities: List[str] = []
    description: Optional[str] = None
    main_image: Optional[str] = None


class HotelSearchOutput(BaseModel):
    """酒店搜索结果"""
    total: int  # 总命中数
    hotels: List[HotelItem]  # 酒店列表（最多 20 条）


# ============ Skill Schema（给 LLM 看）============
HOTEL_SEARCH_SCHEMA = {
    "type": "object",
    "properties": {
        "city": {
            "type": "string",
            "description": "城市名，必填，如'上海'、'北京'",
        },
        "keyword": {
            "type": "string",
            "description": "搜索关键字，匹配酒店名/地址/描述，例如'故宫附近'、'商务'",
        },
        "min_star": {
            "type": "integer",
            "description": "最低星级，1-5",
            "minimum": 1,
            "maximum": 5,
        },
        "min_price": {
            "type": "number",
            "description": "最低价格（元/晚），如 300",
        },
        "max_price": {
            "type": "number",
            "description": "最高价格（元/晚），如 1500",
        },
        "facilities": {
            "type": "array",
            "items": {"type": "string"},
            "description": "必须包含的设施列表（AND 关系），如 ['WiFi', '游泳池']",
        },
    },
    "required": ["city"],
}


SKILL_DESCRIPTION = (
"搜索酒店信息。当用户询问酒店推荐、特定城市的酒店、"
    "按价格/星级/设施筛选酒店时调用此工具。"
"返回符合条件的酒店列表（最多 20 条），包含酒店名、星级、最低价格、设施等关键字段。"
"调用时机：用户问'北京有什么酒店'、'上海 4 星以下 1000 元的酒店'、'带泳池的酒店'等。"
)


# ============ Skill 执行函数 ============

async def search_hotels(
    city: str,
    keyword: Optional[str] = None,
    min_star: Optional[int] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    facilities: Optional[List[str]] = None,
) -> HotelSearchOutput:
    """
    执行酒店搜索（异步）

    通过 HTTP 调 Java 的 ES 搜索接口，返回精简的酒店列表。

    :param city: 城市名（必填）
    :param keyword: 搜索关键字
    :param min_star: 最低星级
    :param min_price: 最低价格
    :param max_price: 最高价格
    :param facilities: 必须包含的设施列表
    :return: 酒店搜索结果
    """
    # 构造请求参数（排除 None 值）
    params = {"city": city, "page": 1, "size": 20}
    if keyword:
        params["keyword"] = keyword
    if min_star is not None:
        params["minStar"] = min_star
    if min_price is not None:
        params["minPrice"] = min_price
    if max_price is not None:
        params["maxPrice"] = max_price
    if facilities:
        # Spring 接收重复参数：facilities=WiFi&facilities=Pool
        params["facilities"] = facilities

    url = f"{settings.JAVA_API_BASE_URL}/hotel/hotelInfo/getHotelByCity"

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            json_data = resp.json()
    except httpx.HTTPError as e:
        logger.error(f"[HotelSearch] HTTP 调用失败: {e}")
        return HotelSearchOutput(total=0, hotels=[])

    result = parse_hotel_search_response(json_data, city)
    logger.info(
        f"[HotelSearch] city={city} keyword={keyword} "
        f"→ 命中 {len(result.hotels)}/{result.total}"
    )
    return result


def parse_hotel_search_response(json_data: dict, fallback_city: str) -> HotelSearchOutput:
    """Convert Spring Result<T> payload into the compact model exposed to the LLM."""
    if json_data.get("code") != 200:
        logger.error(f"[HotelSearch] 接口返回错误: {json_data.get('message')}")
        return HotelSearchOutput(total=0, hotels=[])

    data = json_data.get("data") or {}
    hotels_raw = data.get("hotels") or []
    hotels = [
        HotelItem(
            hotel_id=h.get("hotelId"),
            name=h.get("name", ""),
            city=h.get("city", fallback_city),
            address=h.get("address"),
            star=h.get("star"),
            min_price=h.get("minPrice"),
            facilities=h.get("facilities", []),
            description=h.get("description"),
            main_image=h.get("mainImage"),
        )
        for h in hotels_raw
    ]
    return HotelSearchOutput(total=data.get("total", 0), hotels=hotels)
