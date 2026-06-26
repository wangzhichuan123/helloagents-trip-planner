"""POI相关API路由"""

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...models.schemas import RecommendationRequest, RecommendationResponse
from ...services.amap_service import get_amap_service
from ...services.recommendation_store import get_recommendation_store
from ...services.unsplash_service import get_unsplash_service
from ...services.xiaohongshu_service import get_xiaohongshu_search_service

router = APIRouter(prefix="/poi", tags=["POI"])


class POIDetailResponse(BaseModel):
    """POI详情响应"""
    success: bool
    message: str
    data: Optional[dict] = None


@router.post(
    "/recommendations",
    response_model=RecommendationResponse,
    summary="获取模拟推荐地点",
    description="基于 SQLite 中的模拟数据,按地点、偏好和预算返回推荐地点"
)
async def get_recommendations(request: RecommendationRequest):
    """获取推荐地点"""
    try:
        store = get_recommendation_store()
        normalized_source = (request.source or "local").strip().lower()
        if normalized_source not in {"local", "xiaohongshu", "hybrid"}:
            raise HTTPException(status_code=400, detail="source 仅支持 local、xiaohongshu 或 hybrid")

        recommendations = []
        notices: list[str] = []

        if normalized_source in {"local", "hybrid"}:
            recommendations.extend(
                store.get_recommendations(
                    city=request.city,
                    preferences=request.preferences,
                    budget_level=request.budget_level,
                    travel_companions=request.travel_companions,
                    limit=request.limit,
                )
            )

        if normalized_source in {"xiaohongshu", "hybrid"}:
            xiaohongshu_service = get_xiaohongshu_search_service()
            xiaohongshu_recommendations, xiaohongshu_notices = xiaohongshu_service.search_notes(
                city=request.city,
                preferences=request.preferences,
                budget_level=request.budget_level,
                travel_companions=request.travel_companions,
                limit=request.limit,
            )
            recommendations.extend(xiaohongshu_recommendations)
            notices.extend(xiaohongshu_notices)

        recommendations = _dedupe_and_rank_recommendations(recommendations, request.limit)

        if not recommendations:
            if normalized_source == "local":
                empty_message = "当前演示数据库暂未收录该城市的模拟地点，可以尝试北京、上海、丹佛或东京。"
            elif notices:
                empty_message = "；".join(notices[:2])
            else:
                empty_message = "暂未检索到可用的小红书旅行笔记，可以换个城市或偏好再试一次。"
            return RecommendationResponse(
                success=True,
                message=empty_message,
                data=[],
            )

        message = _build_recommendation_message(normalized_source, notices)
        return RecommendationResponse(
            success=True,
            message=message,
            data=recommendations,
        )
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        print(f"❌ 获取推荐地点失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取推荐地点失败: {str(e)}"
        )


@router.get(
    "/detail/{poi_id}",
    response_model=POIDetailResponse,
    summary="获取POI详情",
    description="根据POI ID获取详细信息,包括图片"
)
async def get_poi_detail(poi_id: str):
    """
    获取POI详情
    
    Args:
        poi_id: POI ID
        
    Returns:
        POI详情响应
    """
    try:
        amap_service = get_amap_service()
        
        # 调用高德地图POI详情API
        result = amap_service.get_poi_detail(poi_id)
        
        return POIDetailResponse(
            success=True,
            message="获取POI详情成功",
            data=result
        )
        
    except Exception as e:
        print(f"❌ 获取POI详情失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取POI详情失败: {str(e)}"
        )


@router.get(
    "/search",
    summary="搜索POI",
    description="根据关键词搜索POI"
)
async def search_poi(keywords: str, city: str = "北京"):
    """
    搜索POI

    Args:
        keywords: 搜索关键词
        city: 城市名称

    Returns:
        搜索结果
    """
    try:
        amap_service = get_amap_service()
        result = amap_service.search_poi(keywords, city)

        return {
            "success": True,
            "message": "搜索成功",
            "data": result
        }

    except Exception as e:
        print(f"❌ 搜索POI失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"搜索POI失败: {str(e)}"
        )


@router.get(
    "/photo",
    summary="获取景点图片",
    description="根据景点名称从Unsplash获取图片"
)
async def get_attraction_photo(name: str):
    """
    获取景点图片

    Args:
        name: 景点名称

    Returns:
        图片URL
    """
    try:
        unsplash_service = get_unsplash_service()
        xiaohongshu_service = get_xiaohongshu_search_service()
        photo_source = "unsplash"

        # 搜索景点图片
        photo_url = unsplash_service.get_photo_url(f"{name} China landmark")

        if not photo_url:
            # 如果没找到,尝试只用景点名称搜索
            photo_url = unsplash_service.get_photo_url(name)

        if not photo_url:
            photo_source = "xiaohongshu"
            photo_url, notices = xiaohongshu_service.search_cover_image(keyword=name)
            if notices:
                print(f"ℹ️ 小红书图片兜底提示: {'；'.join(notices[:2])}")

        return {
            "success": True,
            "message": "获取图片成功" if photo_url else "未检索到可用图片",
            "data": {
                "name": name,
                "photo_url": photo_url,
                "source": photo_source if photo_url else None,
            }
        }

    except Exception as e:
        print(f"❌ 获取景点图片失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取景点图片失败: {str(e)}"
        )


def _dedupe_and_rank_recommendations(items: list[dict], limit: int) -> list[dict]:
    deduped: list[dict] = []
    seen_keys: set[str] = set()

    for item in items:
        key = (
            str(item.get("source_url") or "").strip().lower()
            or str(item.get("name") or "").strip().lower()
        )
        if not key or key in seen_keys:
            continue
        seen_keys.add(key)
        deduped.append(item)

    deduped.sort(key=lambda item: (float(item.get("score", 0)), float(item.get("rating", 0))), reverse=True)
    return deduped[:limit]


def _build_recommendation_message(source: str, notices: list[str]) -> str:
    base_messages = {
        "local": "已从本地推荐库筛选出匹配地点",
        "xiaohongshu": "已从小红书旅行笔记中整理出推荐结果",
        "hybrid": "已混合本地推荐库和小红书笔记结果",
    }
    message = base_messages.get(source, "推荐地点已更新")
    if notices:
        message = f"{message}（附带提示：{notices[0]}）"
    return message
