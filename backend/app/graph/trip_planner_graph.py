"""基于 LangGraph 的旅行规划状态图。"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from typing import Any, Literal

from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph

from .state import TripState
from ..models.schemas import (
    Attraction,
    DayPlan,
    Location,
    Meal,
    ReferenceSource,
    TripPlan,
    TripRequest,
)
from ..services.amap_service import AmapService, get_amap_service
from ..services.llm_service import LLMService, get_llm_service
from ..services.xiaohongshu_service import (
    XiaohongshuSearchService,
    get_xiaohongshu_search_service,
)


PLANNER_SYSTEM_PROMPT = """你是严谨的旅行规划专家。
请根据用户需求和提供的真实检索上下文生成旅行计划。
只输出一个合法 JSON 对象，不要输出 Markdown 代码块或额外解释。
要求：
1. 每天安排 2-3 个景点，并考虑距离、开放时间和游览时长。
2. 每天包含早、中、晚三餐。
3. 每天提供酒店建议。
4. 根据同行方式、行程节奏、预算和交通方式调整安排。
5. 经纬度、地址和天气应优先采用检索上下文，不要虚构来源。
6. 必须包含 budget、weather_info 和 overall_suggestions。
7. 小红书内容只作为灵感与避坑参考，不得逐字复制。
"""

REPAIR_SYSTEM_PROMPT = """你是 JSON 结构修复器。
请根据校验错误修复旅行计划，只输出完整、合法的 JSON 对象。
不得输出 Markdown、解释文字或省略字段。
"""


class LangGraphTripPlanner:
    """固定四分支 fan-out/fan-in 的异步旅行规划图。"""

    CONTEXT_NODES = ("attractions", "xiaohongshu", "weather", "hotels")

    def __init__(
        self,
        amap_service: AmapService | None = None,
        xiaohongshu_service: XiaohongshuSearchService | None = None,
        llm_service: LLMService | None = None,
    ) -> None:
        self.amap = amap_service or get_amap_service()
        self.xiaohongshu = (
            xiaohongshu_service or get_xiaohongshu_search_service()
        )
        self.llm = llm_service or get_llm_service()
        self.graph = self._build_graph()

    def _build_graph(self):
        builder = StateGraph(TripState)

        builder.add_node("initialize", self._initialize)
        builder.add_node("attractions", self._collect_attractions)
        builder.add_node("xiaohongshu", self._collect_xiaohongshu)
        builder.add_node("weather", self._collect_weather)
        builder.add_node("hotels", self._collect_hotels)
        builder.add_node("plan", self._generate_plan)
        builder.add_node("validate", self._validate_plan)
        builder.add_node("repair", self._repair_plan)
        builder.add_node("validate_repair", self._validate_repaired_plan)
        builder.add_node("finalize", self._finalize)

        builder.add_edge(START, "initialize")

        # fan-out：四个互不依赖的 I/O 节点进入同一个 super-step。
        for node in self.CONTEXT_NODES:
            builder.add_edge("initialize", node)

        # fan-in：显式等待四个节点全部完成后再执行规划。
        builder.add_edge(list(self.CONTEXT_NODES), "plan")
        builder.add_edge("plan", "validate")
        builder.add_conditional_edges(
            "validate",
            self._route_after_validation,
            {"finalize": "finalize", "repair": "repair"},
        )
        builder.add_edge("repair", "validate_repair")
        builder.add_edge("validate_repair", "finalize")
        builder.add_edge("finalize", END)

        return builder.compile()

    async def _initialize(self, state: TripState) -> dict[str, Any]:
        request = TripRequest.model_validate(state["request"])
        get_stream_writer()(
            self._log_event(
                "info",
                "初始化 LangGraph",
                f"已创建 {request.city} {request.travel_days} 天旅行状态，准备并行收集上下文。",
                "init",
            )
        )
        return {
            "workflow_started_at": time.perf_counter(),
            "completed_steps": [],
            "errors": [],
            "timings": {},
        }

    async def _collect_attractions(self, state: TripState) -> dict[str, Any]:
        request = TripRequest.model_validate(state["request"])
        started = time.perf_counter()
        keywords = request.preferences[0] if request.preferences else "景点"
        try:
            result = await self.amap.search_text(keywords, request.city)
            elapsed = time.perf_counter() - started
            get_stream_writer()(
                self._log_event(
                    "success",
                    "景点检索完成",
                    f"{self._summarize(result, '已获得候选景点')}（耗时 {elapsed:.2f}s）",
                    "attractions",
                )
            )
            return {
                "attractions": result,
                "completed_steps": ["attractions"],
                "timings": {"attractions": elapsed},
            }
        except Exception as exc:
            return self._context_failure(
                "attractions", "景点检索", exc, started, "暂无景点检索结果"
            )

    async def _collect_weather(self, state: TripState) -> dict[str, Any]:
        request = TripRequest.model_validate(state["request"])
        started = time.perf_counter()
        try:
            result = await self.amap.weather_text(request.city)
            elapsed = time.perf_counter() - started
            get_stream_writer()(
                self._log_event(
                    "success",
                    "天气查询完成",
                    f"{self._summarize(result, '已获得天气数据')}（耗时 {elapsed:.2f}s）",
                    "weather",
                )
            )
            return {
                "weather": result,
                "completed_steps": ["weather"],
                "timings": {"weather": elapsed},
            }
        except Exception as exc:
            return self._context_failure(
                "weather", "天气查询", exc, started, "暂无天气数据"
            )

    async def _collect_hotels(self, state: TripState) -> dict[str, Any]:
        request = TripRequest.model_validate(state["request"])
        started = time.perf_counter()
        try:
            result = await self.amap.search_text(
                f"{request.accommodation}酒店",
                request.city,
            )
            elapsed = time.perf_counter() - started
            get_stream_writer()(
                self._log_event(
                    "success",
                    "住宿检索完成",
                    f"{self._summarize(result, '已获得住宿候选')}（耗时 {elapsed:.2f}s）",
                    "hotel",
                )
            )
            return {
                "hotels": result,
                "completed_steps": ["hotels"],
                "timings": {"hotels": elapsed},
            }
        except Exception as exc:
            return self._context_failure(
                "hotels", "住宿检索", exc, started, "暂无住宿检索结果"
            )

    async def _collect_xiaohongshu(self, state: TripState) -> dict[str, Any]:
        request = TripRequest.model_validate(state["request"])
        started = time.perf_counter()
        try:
            notes, notices = await asyncio.to_thread(
                self.xiaohongshu.search_notes,
                city=request.city,
                preferences=request.preferences,
                budget_level=request.budget_level,
                travel_companions=request.travel_companions,
                limit=5,
            )
            context = self._format_xiaohongshu_context(notes)
            references = self._build_reference_sources(notes)
            elapsed = time.perf_counter() - started
            get_stream_writer()(
                self._log_event(
                    "success" if notes else "info",
                    "小红书灵感检索完成",
                    (
                        f"已整理 {len(notes)} 条旅行笔记"
                        if notes
                        else "没有可用笔记，将使用其他上下文继续"
                    )
                    + f"（耗时 {elapsed:.2f}s）",
                    "inspiration",
                )
            )
            return {
                "xiaohongshu_context": context,
                "xiaohongshu_notices": notices,
                "xiaohongshu_notes": notes,
                "reference_sources": references,
                "completed_steps": ["xiaohongshu"],
                "timings": {"xiaohongshu": elapsed},
            }
        except Exception as exc:
            update = self._context_failure(
                "xiaohongshu",
                "小红书检索",
                exc,
                started,
                "",
            )
            update.update(
                {
                    "xiaohongshu_context": "",
                    "xiaohongshu_notices": [str(exc)],
                    "xiaohongshu_notes": [],
                    "reference_sources": [],
                }
            )
            return update

    async def _generate_plan(self, state: TripState) -> dict[str, Any]:
        get_stream_writer()(
            {
                "type": "progress",
                "step": "planner",
                "progress": 70,
                "message": "四个并行分支已汇合，正在生成详细行程...",
            }
        )
        get_stream_writer()(
            self._log_event(
                "info",
                "进入 fan-in 汇合节点",
                self._parallel_summary(state),
                "planner",
            )
        )

        response = ""
        async for chunk in self.llm.astream_text(
            PLANNER_SYSTEM_PROMPT,
            self._build_planner_prompt(state),
        ):
            response += chunk
            get_stream_writer()(
                {
                    "type": "chunk",
                    "step": "planner",
                    "content": chunk,
                }
            )
        return {"planner_response": response}

    async def _validate_plan(self, state: TripState) -> dict[str, Any]:
        try:
            trip_plan = self._parse_trip_plan(state["planner_response"], state)
            get_stream_writer()(
                self._log_event(
                    "success",
                    "结构化校验通过",
                    f"已生成 {len(trip_plan.days)} 天行程，Pydantic 数据结构校验成功。",
                    "planner",
                )
            )
            return {
                "trip_plan": trip_plan.model_dump(),
                "validation_error": "",
            }
        except Exception as exc:
            get_stream_writer()(
                self._log_event(
                    "warning",
                    "结构化校验失败",
                    "将进入一次自动修复分支。",
                    "planner",
                )
            )
            return {
                "validation_error": str(exc),
                "errors": [f"首次结构化校验失败: {exc}"],
            }

    @staticmethod
    def _route_after_validation(
        state: TripState,
    ) -> Literal["finalize", "repair"]:
        return "finalize" if state.get("trip_plan") else "repair"

    async def _repair_plan(self, state: TripState) -> dict[str, Any]:
        get_stream_writer()(
            {
                "type": "progress",
                "step": "planner",
                "progress": 92,
                "message": "正在修复行程 JSON 结构...",
            }
        )
        prompt = (
            f"校验错误：\n{state.get('validation_error', '')}\n\n"
            f"原始输出：\n{state.get('planner_response', '')}\n\n"
            f"目标 JSON Schema：\n"
            f"{json.dumps(TripPlan.model_json_schema(), ensure_ascii=False)}"
        )
        repaired = ""
        async for chunk in self.llm.astream_text(REPAIR_SYSTEM_PROMPT, prompt):
            repaired += chunk
            get_stream_writer()(
                {"type": "chunk", "step": "planner", "content": chunk}
            )
        return {"planner_response": repaired}

    async def _validate_repaired_plan(self, state: TripState) -> dict[str, Any]:
        try:
            trip_plan = self._parse_trip_plan(state["planner_response"], state)
            get_stream_writer()(
                self._log_event(
                    "success",
                    "自动修复成功",
                    "修复后的旅行计划已通过结构校验。",
                    "planner",
                )
            )
            return {
                "trip_plan": trip_plan.model_dump(),
                "validation_error": "",
            }
        except Exception as exc:
            request = TripRequest.model_validate(state["request"])
            fallback = self._create_fallback_plan(
                request,
                state.get("reference_sources", []),
            )
            get_stream_writer()(
                self._log_event(
                    "warning",
                    "启用降级计划",
                    "自动修复仍未通过校验，已返回可用的基础行程。",
                    "planner",
                )
            )
            return {
                "trip_plan": fallback.model_dump(),
                "validation_error": str(exc),
                "errors": [f"修复后结构化校验失败: {exc}"],
            }

    async def _finalize(self, state: TripState) -> dict[str, Any]:
        total = time.perf_counter() - state["workflow_started_at"]
        return {"timings": {"total": total}}

    async def plan_trip(self, request: TripRequest) -> TripPlan:
        result = await self.graph.ainvoke(
            self._initial_state(request),
            config={"max_concurrency": 4},
        )
        return TripPlan.model_validate(result["trip_plan"])

    async def stream_trip(
        self,
        request: TripRequest,
    ) -> AsyncIterator[dict[str, Any]]:
        """把 LangGraph custom/updates 流转换成现有前端 SSE 事件协议。"""
        yield {
            "type": "progress",
            "step": "init",
            "progress": 5,
            "message": "正在初始化 LangGraph 旅行规划...",
        }

        completed: set[str] = set()
        final_plan: dict[str, Any] | None = None
        try:
            async for part in self.graph.astream(
                self._initial_state(request),
                config={"max_concurrency": 4},
                stream_mode=["updates", "custom"],
                version="v2",
            ):
                if part["type"] == "custom":
                    yield part["data"]
                    continue

                updates = part["data"]
                for node, update in updates.items():
                    if node == "initialize":
                        yield {
                            "type": "progress",
                            "step": "attractions",
                            "progress": 15,
                            "message": "已同时启动景点、天气、酒店和小红书节点...",
                        }
                    elif node in self.CONTEXT_NODES:
                        completed.add(node)
                        step = (
                            "inspiration"
                            if node == "xiaohongshu"
                            else "hotel"
                            if node == "hotels"
                            else node
                        )
                        yield {
                            "type": "progress",
                            "step": step,
                            "progress": 15 + len(completed) * 11,
                            "message": f"并行上下文已完成 {len(completed)}/4...",
                        }

                    if isinstance(update, dict) and update.get("trip_plan"):
                        final_plan = update["trip_plan"]

            if final_plan is None:
                raise RuntimeError("LangGraph 已结束但没有生成 trip_plan")

            yield {
                "type": "progress",
                "step": "complete",
                "progress": 100,
                "message": "旅行计划生成完成",
            }
            yield {"type": "result", "data": final_plan}
        except Exception as exc:
            yield {"type": "error", "message": f"生成旅行计划失败: {exc}"}

    @staticmethod
    def _initial_state(request: TripRequest) -> TripState:
        return {
            "request": request.model_dump(),
            "completed_steps": [],
            "errors": [],
            "timings": {},
        }

    def _context_failure(
        self,
        node: str,
        title: str,
        exc: Exception,
        started: float,
        fallback: str,
    ) -> dict[str, Any]:
        elapsed = time.perf_counter() - started
        get_stream_writer()(
            self._log_event(
                "warning",
                f"{title}降级",
                f"{exc}；工作流将继续。（耗时 {elapsed:.2f}s）",
                "inspiration" if node == "xiaohongshu" else node,
            )
        )
        state_key = "hotels" if node == "hotels" else node
        return {
            state_key: fallback,
            "completed_steps": [node],
            "errors": [f"{title}失败: {exc}"],
            "timings": {node: elapsed},
        }

    @staticmethod
    def _log_event(
        level: str,
        title: str,
        detail: str,
        step: str,
    ) -> dict[str, Any]:
        return {
            "type": "log",
            "level": level,
            "title": title,
            "detail": detail,
            "step": step,
        }

    @staticmethod
    def _summarize(output: str, fallback: str) -> str:
        cleaned = " ".join(output.replace("\n", " ").split())
        return (cleaned[:120] + ("..." if len(cleaned) > 120 else "")) or fallback

    @staticmethod
    def _format_xiaohongshu_context(
        notes: list[dict[str, Any]],
    ) -> str:
        lines: list[str] = []
        for index, note in enumerate(notes, start=1):
            parts = [
                f"{index}. 标题：{note.get('name', '未命名笔记')}",
                f"作者：{note.get('source_name', '未知作者')}",
            ]
            if note.get("description"):
                parts.append(f"摘要：{note['description']}")
            if note.get("reason"):
                parts.append(f"亮点：{note['reason']}")
            if note.get("notes"):
                parts.append(f"互动：{note['notes']}")
            lines.append("；".join(parts))
        return "\n".join(lines)

    @staticmethod
    def _build_reference_sources(
        notes: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        sources: list[ReferenceSource] = []
        seen_urls: set[str] = set()
        for note in notes:
            source_url = str(note.get("source_url") or "").strip()
            if not source_url or source_url in seen_urls:
                continue
            seen_urls.add(source_url)
            sources.append(
                ReferenceSource(
                    title=str(note.get("name") or "小红书旅行笔记"),
                    source_name=str(note.get("source_name") or "小红书"),
                    source_url=source_url,
                    description=str(
                        note.get("description")
                        or note.get("reason")
                        or "本次行程参考了这条旅行笔记。"
                    ),
                    image_url=note.get("image_url"),
                    source_type=str(note.get("source_type") or "xiaohongshu"),
                    notes=note.get("notes"),
                )
            )
        return [source.model_dump() for source in sources[:6]]

    @staticmethod
    def _parallel_summary(state: TripState) -> str:
        timings = state.get("timings", {})
        sequential = sum(timings.get(node, 0.0) for node in LangGraphTripPlanner.CONTEXT_NODES)
        parallel = max(timings.values(), default=0.0)
        return (
            "景点、天气、住宿和小红书四个分支已全部完成；"
            f"各节点耗时之和约 {sequential:.2f}s，"
            f"关键路径约 {parallel:.2f}s。"
        )

    @staticmethod
    def _build_planner_prompt(state: TripState) -> str:
        request = TripRequest.model_validate(state["request"])
        schema = json.dumps(TripPlan.model_json_schema(), ensure_ascii=False)
        return f"""请生成旅行计划。

用户需求：
- 城市：{request.city}
- 日期：{request.start_date} 至 {request.end_date}
- 天数：{request.travel_days}
- 同行方式：{request.travel_companions}
- 行程节奏：{request.itinerary_pace}
- 预算档位：{request.budget_level}
- 交通方式：{request.transportation}
- 住宿偏好：{request.accommodation}
- 兴趣偏好：{request.preferences or ['无']}
- 额外要求：{request.free_text_input or '无'}

高德景点检索：
{state.get('attractions') or '暂无'}

高德天气：
{state.get('weather') or '暂无'}

高德酒店检索：
{state.get('hotels') or '暂无'}

小红书旅行灵感：
{state.get('xiaohongshu_context') or '暂无'}

必须符合以下 JSON Schema：
{schema}
"""

    @staticmethod
    def _extract_json(response: str) -> dict[str, Any]:
        text = response.strip()
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            text = text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            text = text[start:end].strip()
        elif "{" in text and "}" in text:
            text = text[text.find("{") : text.rfind("}") + 1]
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("模型输出的顶层 JSON 不是对象")
        return data

    def _parse_trip_plan(
        self,
        response: str,
        state: TripState,
    ) -> TripPlan:
        data = self._extract_json(response)
        trip_plan = TripPlan.model_validate(data)
        if not trip_plan.reference_sources:
            trip_plan.reference_sources = [
                ReferenceSource.model_validate(source)
                for source in state.get("reference_sources", [])
            ]
        return trip_plan

    @staticmethod
    def _create_fallback_plan(
        request: TripRequest,
        reference_sources: list[dict[str, Any]],
    ) -> TripPlan:
        start_date = datetime.strptime(request.start_date, "%Y-%m-%d")
        days: list[DayPlan] = []
        for day_index in range(request.travel_days):
            current_date = start_date + timedelta(days=day_index)
            days.append(
                DayPlan(
                    date=current_date.strftime("%Y-%m-%d"),
                    day_index=day_index,
                    description=f"第 {day_index + 1} 天基础行程",
                    transportation=request.transportation,
                    accommodation=request.accommodation,
                    attractions=[
                        Attraction(
                            name=f"{request.city}待确认景点 {index + 1}",
                            address=f"{request.city}（请出发前确认地址）",
                            location=Location(longitude=0, latitude=0),
                            visit_duration=120,
                            description="外部服务暂时不可用，请出发前核实开放信息。",
                            category="景点",
                        )
                        for index in range(2)
                    ],
                    meals=[
                        Meal(
                            type=meal_type,
                            name=f"当地{label}",
                            description="请结合当日位置选择附近餐厅。",
                        )
                        for meal_type, label in (
                            ("breakfast", "早餐"),
                            ("lunch", "午餐"),
                            ("dinner", "晚餐"),
                        )
                    ],
                )
            )
        return TripPlan(
            city=request.city,
            start_date=request.start_date,
            end_date=request.end_date,
            days=days,
            weather_info=[],
            overall_suggestions="当前返回的是降级行程，请在出发前核实景点、天气和住宿信息。",
            reference_sources=[
                ReferenceSource.model_validate(source)
                for source in reference_sources
            ],
        )


_trip_planner_graph: LangGraphTripPlanner | None = None


def get_trip_planner_graph() -> LangGraphTripPlanner:
    global _trip_planner_graph
    if _trip_planner_graph is None:
        _trip_planner_graph = LangGraphTripPlanner()
        print("✅ LangGraph 旅行规划图编译完成")
    return _trip_planner_graph
