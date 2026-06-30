"""Benchmark sequential vs parallel context collection without external APIs.

This script uses fake agents with deterministic delays, so the comparison is
stable and does not depend on LLM, AMap, or Xiaohongshu availability.
"""

from __future__ import annotations

import json
import sys
import time
import types
from pathlib import Path
from types import MethodType

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

if "hello_agents" not in sys.modules:
    hello_agents = types.ModuleType("hello_agents")
    hello_agents_tools = types.ModuleType("hello_agents.tools")

    class SimpleAgent:  # pragma: no cover - only used to satisfy imports
        pass

    class HelloAgentsLLM:  # pragma: no cover - only used to satisfy imports
        pass

    class MCPTool:  # pragma: no cover - only used to satisfy imports
        pass

    hello_agents.SimpleAgent = SimpleAgent
    hello_agents.HelloAgentsLLM = HelloAgentsLLM
    hello_agents_tools.MCPTool = MCPTool
    sys.modules["hello_agents"] = hello_agents
    sys.modules["hello_agents.tools"] = hello_agents_tools

from app.agents.trip_planner_agent import MultiAgentTripPlanner  # noqa: E402
from app.models.schemas import TripRequest  # noqa: E402


class FakeAgent:
    def __init__(self, name: str, delay: float) -> None:
        self.name = name
        self.delay = delay

    def run(self, query: str) -> str:
        time.sleep(self.delay)
        return f"{self.name} result for {query[:18]}"


def fake_xiaohongshu_context(self: MultiAgentTripPlanner, request: TripRequest):
    time.sleep(1.0)
    return (
        f"{request.city} 小红书旅行灵感",
        [],
        [
            {
                "name": "模拟小红书笔记",
                "source_name": "小红书 · benchmark",
                "source_url": "https://www.xiaohongshu.com/",
                "description": "用于稳定压测的模拟笔记。",
                "source_type": "xiaohongshu",
            }
        ],
    )


def build_fake_planner() -> MultiAgentTripPlanner:
    planner = MultiAgentTripPlanner.__new__(MultiAgentTripPlanner)
    planner.attraction_agent = FakeAgent("attractions", 1.2)
    planner.weather_agent = FakeAgent("weather", 0.8)
    planner.hotel_agent = FakeAgent("hotels", 1.1)
    planner._get_xiaohongshu_context = MethodType(fake_xiaohongshu_context, planner)
    return planner


def benchmark() -> dict[str, float]:
    request = TripRequest(
        city="东京",
        start_date="2026-07-01",
        end_date="2026-07-05",
        travel_days=5,
        travel_companions="个人旅行",
        itinerary_pace="轻松一些",
        budget_level="适中",
        transportation="公共交通",
        accommodation="经济型酒店",
        preferences=["美食", "艺术"],
        free_text_input="",
    )

    sequential_planner = build_fake_planner()
    sequential_start = time.perf_counter()
    sequential_planner.attraction_agent.run(sequential_planner._build_attraction_query(request))
    sequential_planner._get_xiaohongshu_context(request)
    sequential_planner.weather_agent.run(f"请查询{request.city}的天气信息")
    sequential_planner.hotel_agent.run(f"请搜索{request.city}的{request.accommodation}酒店")
    sequential_seconds = time.perf_counter() - sequential_start

    parallel_planner = build_fake_planner()
    parallel_context = parallel_planner._collect_planning_context_parallel(request)
    parallel_seconds = parallel_context["timings"]["total"]

    return {
        "sequential_seconds": round(sequential_seconds, 3),
        "parallel_seconds": round(parallel_seconds, 3),
        "saved_seconds": round(sequential_seconds - parallel_seconds, 3),
        "speedup": round(sequential_seconds / parallel_seconds, 2),
    }


if __name__ == "__main__":
    print(json.dumps(benchmark(), ensure_ascii=False, indent=2))
