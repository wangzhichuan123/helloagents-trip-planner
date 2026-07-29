from __future__ import annotations

import asyncio
import json
import time
from typing import Any

import pytest

from app.graph.trip_planner_graph import LangGraphTripPlanner
from app.models.schemas import TripRequest


def make_request() -> TripRequest:
    return TripRequest(
        city="杭州",
        start_date="2026-08-01",
        end_date="2026-08-02",
        travel_days=2,
        travel_companions="朋友旅行",
        itinerary_pace="轻松一些",
        budget_level="适中",
        transportation="公共交通",
        accommodation="经济型",
        preferences=["人文", "美食"],
        free_text_input="",
    )


def valid_plan_json() -> str:
    return json.dumps(
        {
            "city": "杭州",
            "start_date": "2026-08-01",
            "end_date": "2026-08-02",
            "days": [
                {
                    "date": f"2026-08-0{index + 1}",
                    "day_index": index,
                    "description": f"第{index + 1}天",
                    "transportation": "公共交通",
                    "accommodation": "经济型",
                    "attractions": [
                        {
                            "name": "西湖",
                            "address": "杭州市西湖区",
                            "location": {
                                "longitude": 120.15,
                                "latitude": 30.25,
                            },
                            "visit_duration": 120,
                            "description": "湖滨游览",
                            "category": "自然",
                            "ticket_price": 0,
                        }
                    ],
                    "meals": [
                        {
                            "type": meal,
                            "name": label,
                            "description": label,
                            "estimated_cost": 30,
                        }
                        for meal, label in (
                            ("breakfast", "早餐"),
                            ("lunch", "午餐"),
                            ("dinner", "晚餐"),
                        )
                    ],
                }
                for index in range(2)
            ],
            "weather_info": [],
            "overall_suggestions": "提前预约。",
            "budget": {
                "total_attractions": 0,
                "total_hotels": 400,
                "total_meals": 180,
                "total_transportation": 100,
                "total": 680,
            },
        },
        ensure_ascii=False,
    )


class FakeAmap:
    def __init__(self, delay: float = 0.06) -> None:
        self.delay = delay
        self.active = 0
        self.max_active = 0

    async def _call(self, label: str) -> str:
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        await asyncio.sleep(self.delay)
        self.active -= 1
        return f"{label} result"

    async def search_text(self, keywords: str, city: str) -> str:
        return await self._call(f"{city} {keywords}")

    async def weather_text(self, city: str) -> str:
        return await self._call(f"{city} weather")


class FakeXiaohongshu:
    def search_notes(self, **_: Any):
        time.sleep(0.06)
        return (
            [
                {
                    "name": "杭州两日游",
                    "source_name": "小红书 · tester",
                    "source_url": "https://example.com/note",
                    "description": "避开中午高峰。",
                    "source_type": "xiaohongshu",
                }
            ],
            [],
        )


class FakeLLM:
    def __init__(self, responses: list[str] | None = None) -> None:
        self.responses = responses or [valid_plan_json()]
        self.calls = 0

    async def astream_text(self, system_prompt: str, user_prompt: str):
        response = self.responses[min(self.calls, len(self.responses) - 1)]
        self.calls += 1
        midpoint = len(response) // 2
        yield response[:midpoint]
        yield response[midpoint:]


@pytest.mark.asyncio
async def test_context_nodes_run_concurrently_and_join_once():
    amap = FakeAmap()
    planner = LangGraphTripPlanner(
        amap_service=amap,
        xiaohongshu_service=FakeXiaohongshu(),
        llm_service=FakeLLM(),
    )

    started = time.perf_counter()
    result = await planner.graph.ainvoke(planner._initial_state(make_request()))
    elapsed = time.perf_counter() - started

    assert set(result["completed_steps"]) == {
        "attractions",
        "xiaohongshu",
        "weather",
        "hotels",
    }
    assert amap.max_active == 3
    assert elapsed < 0.18
    assert result["trip_plan"]["city"] == "杭州"
    assert len(result["trip_plan"]["reference_sources"]) == 1


@pytest.mark.asyncio
async def test_stream_preserves_frontend_event_protocol():
    planner = LangGraphTripPlanner(
        amap_service=FakeAmap(delay=0.01),
        xiaohongshu_service=FakeXiaohongshu(),
        llm_service=FakeLLM(),
    )

    events = [event async for event in planner.stream_trip(make_request())]
    progress = [
        event["progress"] for event in events if event["type"] == "progress"
    ]

    assert progress == sorted(progress)
    assert any(event["type"] == "chunk" for event in events)
    assert events[-1]["type"] == "result"
    assert events[-1]["data"]["city"] == "杭州"


@pytest.mark.asyncio
async def test_invalid_json_enters_repair_branch():
    llm = FakeLLM(["not-json", valid_plan_json()])
    planner = LangGraphTripPlanner(
        amap_service=FakeAmap(delay=0.01),
        xiaohongshu_service=FakeXiaohongshu(),
        llm_service=llm,
    )

    result = await planner.graph.ainvoke(planner._initial_state(make_request()))

    assert llm.calls == 2
    assert result["trip_plan"]["city"] == "杭州"
    assert any("首次结构化校验失败" in error for error in result["errors"])
