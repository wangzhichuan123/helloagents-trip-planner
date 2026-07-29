"""通过 LangChain MCP Adapter 调用高德地图 MCP 服务。"""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any

from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient

from ..config import get_settings
from ..models.schemas import Location, POIInfo, WeatherInfo


def _tool_result_to_text(result: Any) -> str:
    """把 MCP/LangChain 的不同结果形态统一成可供模型使用的文本。"""
    if isinstance(result, str):
        return result
    if isinstance(result, dict):
        return json.dumps(result, ensure_ascii=False)
    if isinstance(result, list):
        parts: list[str] = []
        for item in result:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text") or ""))
            else:
                parts.append(
                    json.dumps(item, ensure_ascii=False)
                    if isinstance(item, (dict, list))
                    else str(item)
                )
        return "\n".join(part for part in parts if part)
    content = getattr(result, "content", None)
    if content is not None:
        return _tool_result_to_text(content)
    return str(result or "")


class AmapService:
    """异步高德地图工具服务。

    MCP 工具描述会缓存；每次工具调用由 adapter 创建独立会话，因此同一
    LangGraph super-step 中的景点、天气和酒店节点可以安全并发。
    """

    def __init__(self, client: MultiServerMCPClient | None = None) -> None:
        settings = get_settings()
        if not settings.amap_api_key:
            raise ValueError("AMAP_API_KEY未配置，请在 backend/.env 中设置")

        self.client = client or MultiServerMCPClient(
            {
                "amap": {
                    "transport": "stdio",
                    # `python -m uv tool run` 等价于 uvx，且不依赖 uvx
                    # 是否被安装到当前 shell 的 PATH。
                    "command": sys.executable,
                    "args": ["-m", "uv", "tool", "run", "amap-mcp-server"],
                    "env": {"AMAP_MAPS_API_KEY": settings.amap_api_key},
                }
            }
        )
        self._tools: dict[str, BaseTool] | None = None
        self._tools_lock = asyncio.Lock()

    async def _get_tools(self) -> dict[str, BaseTool]:
        if self._tools is None:
            async with self._tools_lock:
                if self._tools is None:
                    tools = await self.client.get_tools(server_name="amap")
                    self._tools = {tool.name: tool for tool in tools}
                    print(f"✅ 高德地图 MCP Adapter 初始化成功，工具数: {len(tools)}")
        return self._tools

    async def get_tool_count(self) -> int:
        return len(await self._get_tools())

    async def _call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        tools = await self._get_tools()
        tool = tools.get(name) or tools.get(f"amap_{name}")
        if tool is None:
            available = ", ".join(sorted(tools))
            raise LookupError(f"高德 MCP 工具 {name!r} 不存在；可用工具: {available}")
        result = await tool.ainvoke(arguments)
        return _tool_result_to_text(result)

    async def search_text(
        self,
        keywords: str,
        city: str,
        citylimit: bool = True,
    ) -> str:
        return await self._call_tool(
            "maps_text_search",
            {
                "keywords": keywords,
                "city": city,
                "citylimit": str(citylimit).lower(),
            },
        )

    async def weather_text(self, city: str) -> str:
        return await self._call_tool("maps_weather", {"city": city})

    async def search_poi(
        self,
        keywords: str,
        city: str,
        citylimit: bool = True,
    ) -> list[POIInfo]:
        """兼容原地图 API；执行真实查询，当前仅返回可稳定解析的 POI。"""
        raw = await self.search_text(keywords, city, citylimit)
        return self._parse_pois(raw)

    async def get_weather(self, city: str) -> list[WeatherInfo]:
        """兼容原地图 API；执行真实查询，解析失败时返回空列表。"""
        raw = await self.weather_text(city)
        return self._parse_weather(raw)

    async def plan_route(
        self,
        origin_address: str,
        destination_address: str,
        origin_city: str | None = None,
        destination_city: str | None = None,
        route_type: str = "walking",
    ) -> dict[str, Any]:
        tool_map = {
            "walking": "maps_direction_walking_by_address",
            "driving": "maps_direction_driving_by_address",
            "transit": "maps_direction_transit_integrated_by_address",
        }
        arguments: dict[str, Any] = {
            "origin_address": origin_address,
            "destination_address": destination_address,
        }
        if origin_city:
            arguments["origin_city"] = origin_city
        if destination_city:
            arguments["destination_city"] = destination_city
        raw = await self._call_tool(
            tool_map.get(route_type, tool_map["walking"]),
            arguments,
        )
        try:
            data = self._extract_json(raw)
            paths = data.get("route", {}).get("paths", [])
            path = paths[0] if paths else {}
            instructions = [
                str(step.get("instruction") or "")
                for step in path.get("steps", [])
                if step.get("instruction")
            ]
            if path:
                return {
                    "distance": float(path.get("distance") or 0),
                    "duration": int(float(path.get("duration") or 0)),
                    "route_type": route_type,
                    "description": "；".join(instructions),
                }
        except (AttributeError, TypeError, ValueError):
            pass
        return {}

    async def geocode(
        self,
        address: str,
        city: str | None = None,
    ) -> Location | None:
        arguments: dict[str, Any] = {"address": address}
        if city:
            arguments["city"] = city
        raw = await self._call_tool("maps_geo", arguments)
        try:
            data = self._extract_json(raw)
            location = data.get("location") if isinstance(data, dict) else None
            if isinstance(location, str) and "," in location:
                longitude, latitude = location.split(",", maxsplit=1)
                return Location(longitude=float(longitude), latitude=float(latitude))
        except (TypeError, ValueError):
            pass
        return None

    async def get_poi_detail(self, poi_id: str) -> dict[str, Any]:
        raw = await self._call_tool("maps_search_detail", {"id": poi_id})
        parsed = self._extract_json(raw)
        return parsed if isinstance(parsed, dict) else {"raw": raw}

    @staticmethod
    def _extract_json(raw: str) -> Any:
        start_object = raw.find("{")
        end_object = raw.rfind("}")
        if start_object >= 0 and end_object > start_object:
            return json.loads(raw[start_object : end_object + 1])
        start_array = raw.find("[")
        end_array = raw.rfind("]")
        if start_array >= 0 and end_array > start_array:
            return json.loads(raw[start_array : end_array + 1])
        return {}

    @classmethod
    def _parse_pois(cls, raw: str) -> list[POIInfo]:
        try:
            data = cls._extract_json(raw)
        except (json.JSONDecodeError, ValueError):
            return []
        candidates = data.get("pois", []) if isinstance(data, dict) else []
        parsed: list[POIInfo] = []
        for item in candidates:
            location = str(item.get("location") or "")
            if "," not in location:
                continue
            longitude, latitude = location.split(",", maxsplit=1)
            try:
                parsed.append(
                    POIInfo(
                        id=str(item.get("id") or ""),
                        name=str(item.get("name") or ""),
                        type=str(item.get("type") or ""),
                        address=str(item.get("address") or ""),
                        location=Location(
                            longitude=float(longitude),
                            latitude=float(latitude),
                        ),
                        tel=str(item.get("tel") or "") or None,
                    )
                )
            except (TypeError, ValueError):
                continue
        return parsed

    @classmethod
    def _parse_weather(cls, raw: str) -> list[WeatherInfo]:
        try:
            data = cls._extract_json(raw)
        except (json.JSONDecodeError, ValueError):
            return []
        forecasts = data.get("forecasts", []) if isinstance(data, dict) else []
        # amap-mcp-server 当前直接返回逐日 forecasts；兼容旧版嵌套 casts。
        casts = (
            forecasts[0].get("casts", [])
            if forecasts and isinstance(forecasts[0], dict) and "casts" in forecasts[0]
            else forecasts
        )
        return [
            WeatherInfo(
                date=str(item.get("date") or ""),
                day_weather=str(item.get("dayweather") or ""),
                night_weather=str(item.get("nightweather") or ""),
                day_temp=item.get("daytemp", 0),
                night_temp=item.get("nighttemp", 0),
                wind_direction=str(item.get("daywind") or ""),
                wind_power=str(item.get("daypower") or ""),
            )
            for item in casts
        ]


_amap_service: AmapService | None = None


def get_amap_service() -> AmapService:
    global _amap_service
    if _amap_service is None:
        _amap_service = AmapService()
    return _amap_service
