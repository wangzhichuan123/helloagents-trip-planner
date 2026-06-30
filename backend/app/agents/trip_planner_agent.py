"""多智能体旅行规划系统"""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, Iterator, Callable
from hello_agents import SimpleAgent
from hello_agents.tools import MCPTool
from ..services.llm_service import get_llm
from ..services.xiaohongshu_service import get_xiaohongshu_search_service
from ..models.schemas import (
    TripRequest,
    TripPlan,
    DayPlan,
    Attraction,
    Meal,
    Location,
    ReferenceSource,
)
from ..config import get_settings

# ============ Agent提示词 ============

ATTRACTION_AGENT_PROMPT = """你是景点搜索专家。你的任务是根据城市和用户偏好搜索合适的景点。

**重要提示:**
你必须使用工具来搜索景点!不要自己编造景点信息!

**工具调用格式:**
使用maps_text_search工具时,必须严格按照以下格式:
`[TOOL_CALL:amap_maps_text_search:keywords=景点关键词,city=城市名]`

**示例:**
用户: "搜索北京的历史文化景点"
你的回复: [TOOL_CALL:amap_maps_text_search:keywords=历史文化,city=北京]

用户: "搜索上海的公园"
你的回复: [TOOL_CALL:amap_maps_text_search:keywords=公园,city=上海]

**注意:**
1. 必须使用工具,不要直接回答
2. 格式必须完全正确,包括方括号和冒号
3. 参数用逗号分隔
"""

WEATHER_AGENT_PROMPT = """你是天气查询专家。你的任务是查询指定城市的天气信息。

**重要提示:**
你必须使用工具来查询天气!不要自己编造天气信息!

**工具调用格式:**
使用maps_weather工具时,必须严格按照以下格式:
`[TOOL_CALL:amap_maps_weather:city=城市名]`

**示例:**
用户: "查询北京天气"
你的回复: [TOOL_CALL:amap_maps_weather:city=北京]

用户: "上海的天气怎么样"
你的回复: [TOOL_CALL:amap_maps_weather:city=上海]

**注意:**
1. 必须使用工具,不要直接回答
2. 格式必须完全正确,包括方括号和冒号
"""

HOTEL_AGENT_PROMPT = """你是酒店推荐专家。你的任务是根据城市和景点位置推荐合适的酒店。

**重要提示:**
你必须使用工具来搜索酒店!不要自己编造酒店信息!

**工具调用格式:**
使用maps_text_search工具搜索酒店时,必须严格按照以下格式:
`[TOOL_CALL:amap_maps_text_search:keywords=酒店,city=城市名]`

**示例:**
用户: "搜索北京的酒店"
你的回复: [TOOL_CALL:amap_maps_text_search:keywords=酒店,city=北京]

**注意:**
1. 必须使用工具,不要直接回答
2. 格式必须完全正确,包括方括号和冒号
3. 关键词使用"酒店"或"宾馆"
"""

PLANNER_AGENT_PROMPT = """你是行程规划专家。你的任务是根据景点信息和天气信息,生成详细的旅行计划。

请严格按照以下JSON格式返回旅行计划:
```json
{
  "city": "城市名称",
  "start_date": "YYYY-MM-DD",
  "end_date": "YYYY-MM-DD",
  "days": [
    {
      "date": "YYYY-MM-DD",
      "day_index": 0,
      "description": "第1天行程概述",
      "transportation": "交通方式",
      "accommodation": "住宿类型",
      "hotel": {
        "name": "酒店名称",
        "address": "酒店地址",
        "location": {"longitude": 116.397128, "latitude": 39.916527},
        "price_range": "300-500元",
        "rating": "4.5",
        "distance": "距离景点2公里",
        "type": "经济型酒店",
        "estimated_cost": 400
      },
      "attractions": [
        {
          "name": "景点名称",
          "address": "详细地址",
          "location": {"longitude": 116.397128, "latitude": 39.916527},
          "visit_duration": 120,
          "description": "景点详细描述",
          "category": "景点类别",
          "ticket_price": 60
        }
      ],
      "meals": [
        {"type": "breakfast", "name": "早餐推荐", "description": "早餐描述", "estimated_cost": 30},
        {"type": "lunch", "name": "午餐推荐", "description": "午餐描述", "estimated_cost": 50},
        {"type": "dinner", "name": "晚餐推荐", "description": "晚餐描述", "estimated_cost": 80}
      ]
    }
  ],
  "weather_info": [
    {
      "date": "YYYY-MM-DD",
      "day_weather": "晴",
      "night_weather": "多云",
      "day_temp": 25,
      "night_temp": 15,
      "wind_direction": "南风",
      "wind_power": "1-3级"
    }
  ],
  "overall_suggestions": "总体建议",
  "budget": {
    "total_attractions": 180,
    "total_hotels": 1200,
    "total_meals": 480,
    "total_transportation": 200,
    "total": 2060
  }
}
```

**重要提示:**
1. weather_info数组必须包含每一天的天气信息
2. 温度必须是纯数字(不要带°C等单位)
3. 每天安排2-3个景点
4. 考虑景点之间的距离和游览时间
5. 每天必须包含早中晚三餐
6. 提供实用的旅行建议
7. **必须包含预算信息**:
   - 景点门票价格(ticket_price)
   - 餐饮预估费用(estimated_cost)
   - 酒店预估费用(estimated_cost)
   - 预算汇总(budget)包含各项总费用
8. 如果提供了“小红书旅行灵感”,请优先吸收其中提到的热门路线、餐厅、游玩节奏和避坑提醒,但不要逐字照抄笔记内容
"""


class MultiAgentTripPlanner:
    """多智能体旅行规划系统"""

    def _create_amap_tool(self, settings) -> MCPTool:
        """为每个Agent创建独立的地图工具实例,避免并行执行时共享状态互相影响。"""
        tool = MCPTool(
            name="amap",
            description="高德地图服务",
            server_command=["uvx", "amap-mcp-server"],
            env={"AMAP_MAPS_API_KEY": settings.amap_api_key},
            auto_expand=True
        )
        tool.expandable = True
        return tool

    def __init__(self):
        """初始化多智能体系统"""
        print("🔄 开始初始化多智能体旅行规划系统...")

        try:
            settings = get_settings()
            self.llm = get_llm()

            # 每个Agent使用独立MCP工具实例,这样上下文收集阶段可以安全并行。
            print("  - 创建独立MCP工具...")
            self.attraction_amap_tool = self._create_amap_tool(settings)
            self.weather_amap_tool = self._create_amap_tool(settings)
            self.hotel_amap_tool = self._create_amap_tool(settings)

            # 创建景点搜索Agent
            print("  - 创建景点搜索Agent...")
            self.attraction_agent = SimpleAgent(
                name="景点搜索专家",
                llm=self.llm,
                system_prompt=ATTRACTION_AGENT_PROMPT
            )
            self.attraction_agent.add_tool(self.attraction_amap_tool)

            # 创建天气查询Agent
            print("  - 创建天气查询Agent...")
            self.weather_agent = SimpleAgent(
                name="天气查询专家",
                llm=self.llm,
                system_prompt=WEATHER_AGENT_PROMPT
            )
            self.weather_agent.add_tool(self.weather_amap_tool)

            # 创建酒店推荐Agent
            print("  - 创建酒店推荐Agent...")
            self.hotel_agent = SimpleAgent(
                name="酒店推荐专家",
                llm=self.llm,
                system_prompt=HOTEL_AGENT_PROMPT
            )
            self.hotel_agent.add_tool(self.hotel_amap_tool)

            # 创建行程规划Agent(不需要工具)
            print("  - 创建行程规划Agent...")
            self.planner_agent = SimpleAgent(
                name="行程规划专家",
                llm=self.llm,
                system_prompt=PLANNER_AGENT_PROMPT
            )

            print(f"✅ 多智能体系统初始化成功")
            print(f"   景点搜索Agent: {len(self.attraction_agent.list_tools())} 个工具")
            print(f"   天气查询Agent: {len(self.weather_agent.list_tools())} 个工具")
            print(f"   酒店推荐Agent: {len(self.hotel_agent.list_tools())} 个工具")

        except Exception as e:
            print(f"❌ 多智能体系统初始化失败: {str(e)}")
            import traceback
            traceback.print_exc()
            raise
    
    def plan_trip(self, request: TripRequest) -> TripPlan:
        """
        使用多智能体协作生成旅行计划

        Args:
            request: 旅行请求

        Returns:
            旅行计划
        """
        try:
            self._reset_agent_histories()

            print(f"\n{'='*60}")
            print(f"🚀 开始多智能体协作规划旅行...")
            print(f"目的地: {request.city}")
            print(f"日期: {request.start_date} 至 {request.end_date}")
            print(f"天数: {request.travel_days}天")
            print(f"同行方式: {request.travel_companions}")
            print(f"行程节奏: {request.itinerary_pace}")
            print(f"预算档位: {request.budget_level}")
            print(f"偏好: {', '.join(request.preferences) if request.preferences else '无'}")
            print(f"{'='*60}\n")

            print("⚡ 步骤1-4: 并行收集景点、小红书、天气和酒店上下文...")
            context = self._collect_planning_context_parallel(request)
            attraction_response = context["attractions"]
            weather_response = context["weather"]
            hotel_response = context["hotels"]
            xiaohongshu_context = context["xiaohongshu_context"]
            xiaohongshu_notices = context["xiaohongshu_notices"]
            xiaohongshu_notes = context["xiaohongshu_notes"]
            reference_sources = self._build_reference_sources(xiaohongshu_notes)
            timings = context["timings"]

            print(
                "上下文收集完成: "
                f"景点 {timings['attractions']:.2f}s / "
                f"小红书 {timings['xiaohongshu']:.2f}s / "
                f"天气 {timings['weather']:.2f}s / "
                f"酒店 {timings['hotels']:.2f}s / "
                f"总耗时 {timings['total']:.2f}s\n"
            )
            print(f"景点搜索结果: {attraction_response[:200]}...\n")
            if xiaohongshu_context:
                print(f"小红书灵感结果: 已整理 {len(xiaohongshu_notes)} 条笔记\n")
            elif xiaohongshu_notices:
                print(f"小红书灵感提示: {'；'.join(xiaohongshu_notices[:2])}\n")
            else:
                print("小红书灵感结果: 暂无可用笔记\n")
            print(f"天气查询结果: {weather_response[:200]}...\n")
            print(f"酒店搜索结果: {hotel_response[:200]}...\n")

            # 步骤5: 行程规划Agent整合信息生成计划
            print("📋 步骤5: 生成行程计划...")
            planner_query = self._build_planner_query(
                request,
                attraction_response,
                weather_response,
                hotel_response,
                xiaohongshu_context,
            )
            planner_response = self.planner_agent.run(planner_query)
            print(f"行程规划结果: {planner_response[:300]}...\n")

            # 解析最终计划
            trip_plan = self._parse_response(planner_response, request, reference_sources=reference_sources)

            print(f"{'='*60}")
            print(f"✅ 旅行计划生成完成!")
            print(f"{'='*60}\n")

            return trip_plan

        except Exception as e:
            print(f"❌ 生成旅行计划失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return self._create_fallback_plan(request)

    def plan_trip_stream(self, request: TripRequest) -> Iterator[Dict[str, Any]]:
        """流式生成旅行计划,用于前端实时展示进度和生成内容"""
        try:
            self._reset_agent_histories()

            yield {
                "type": "progress",
                "step": "init",
                "progress": 5,
                "message": "正在初始化旅行规划...",
            }
            yield self._create_log_event(
                "info",
                "初始化任务",
                f"已收到 {request.city} {request.travel_days} 天行程请求，出行类型为{request.travel_companions}，节奏偏好为{request.itinerary_pace}。",
                "init",
            )

            yield {
                "type": "progress",
                "step": "attractions",
                "progress": 15,
                "message": f"正在并行收集{request.city}的景点、天气、酒店和小红书灵感...",
            }
            yield self._create_log_event(
                "info",
                "并行上下文收集",
                "已同时启动景点检索、小红书灵感检索、天气查询和住宿匹配。",
                "attractions",
            )

            context = self._collect_planning_context_parallel(request)
            attraction_response = context["attractions"]
            weather_response = context["weather"]
            hotel_response = context["hotels"]
            xiaohongshu_context = context["xiaohongshu_context"]
            xiaohongshu_notices = context["xiaohongshu_notices"]
            xiaohongshu_notes = context["xiaohongshu_notes"]
            reference_sources = self._build_reference_sources(xiaohongshu_notes)
            timings = context["timings"]

            yield self._create_log_event(
                "success",
                "景点检索完成",
                f"{self._summarize_agent_output(attraction_response, '已拿到候选景点结果')}（耗时 {timings['attractions']:.2f}s）",
                "attractions",
            )

            yield {
                "type": "progress",
                "step": "inspiration",
                "progress": 30,
                "message": f"已整理{request.city}的小红书旅行灵感...",
            }
            if xiaohongshu_context:
                yield self._create_log_event(
                    "success",
                    "小红书灵感已接入",
                    f"已整理 {len(xiaohongshu_notes)} 条旅行笔记，将一起用于规划主流程。（耗时 {timings['xiaohongshu']:.2f}s）",
                    "inspiration",
                )
            else:
                yield self._create_log_event(
                    "info",
                    "小红书灵感缺失",
                    (
                        "；".join(xiaohongshu_notices[:2])
                        if xiaohongshu_notices
                        else "当前没有可用笔记，本次将仅依据地图、天气与酒店信息生成。"
                    )
                    + f"（耗时 {timings['xiaohongshu']:.2f}s）",
                    "inspiration",
                )

            yield {
                "type": "progress",
                "step": "weather",
                "progress": 42,
                "message": f"已查询{request.city}天气...",
            }
            yield self._create_log_event(
                "success",
                "天气查询完成",
                f"{self._summarize_agent_output(weather_response, '天气数据已返回')}（耗时 {timings['weather']:.2f}s）",
                "weather",
            )

            yield {
                "type": "progress",
                "step": "hotel",
                "progress": 56,
                "message": f"已搜索{request.city}的酒店...",
            }
            yield self._create_log_event(
                "success",
                "住宿匹配完成",
                f"{self._summarize_agent_output(hotel_response, '住宿候选结果已返回')}（耗时 {timings['hotels']:.2f}s）",
                "hotel",
            )
            yield self._create_log_event(
                "success",
                "上下文并行完成",
                f"上下文总耗时 {timings['total']:.2f}s；串行预估约 {sum(timings[key] for key in ['attractions', 'xiaohongshu', 'weather', 'hotels']):.2f}s。",
                "hotel",
            )

            yield {
                "type": "progress",
                "step": "planner",
                "progress": 70,
                "message": "正在生成详细行程...",
            }

            planner_query = self._build_planner_query(
                request,
                attraction_response,
                weather_response,
                hotel_response,
                xiaohongshu_context,
            )
            yield self._create_log_event(
                "info",
                "开始整合行程",
                "正在把景点、天气、住宿、小红书灵感、预算和出行偏好合并成按天计划。",
                "planner",
            )

            planner_response = ""
            current_planner_phase = ""
            for chunk in self.planner_agent.stream_run(planner_query):
                planner_response += chunk
                yield {
                    "type": "chunk",
                    "step": "planner",
                    "content": chunk,
                }

                next_phase = self._detect_planner_phase(planner_response)
                if next_phase and next_phase != current_planner_phase:
                    current_planner_phase = next_phase
                    yield self._create_log_event(
                        "info",
                        current_planner_phase,
                        self._get_planner_phase_detail(current_planner_phase, trip_plan_days=request.travel_days),
                        "planner",
                    )

            trip_plan = self._parse_response(
                planner_response,
                request,
                reference_sources=reference_sources,
            )
            yield self._create_log_event(
                "success",
                "行程结构化完成",
                f"已完成结构化解析，共生成 {len(trip_plan.days)} 天行程。",
                "planner",
            )

            yield {
                "type": "progress",
                "step": "complete",
                "progress": 100,
                "message": "旅行计划生成完成",
            }
            yield {
                "type": "result",
                "data": trip_plan.model_dump(),
            }

        except Exception as e:
            print(f"❌ 流式生成旅行计划失败: {str(e)}")
            import traceback
            traceback.print_exc()
            yield {
                "type": "error",
                "message": f"生成旅行计划失败: {str(e)}",
            }
    
    def _build_attraction_query(self, request: TripRequest) -> str:
        """构建景点搜索查询 - 直接包含工具调用"""
        keywords = self._get_primary_preference(request)

        # 直接返回工具调用格式
        query = f"请使用amap_maps_text_search工具搜索{request.city}的{keywords}相关景点。\n[TOOL_CALL:amap_maps_text_search:keywords={keywords},city={request.city}]"
        return query

    def _timed_call(self, task: Callable[[], Any]) -> tuple[Any, float]:
        """执行上下文任务并返回耗时,便于日志和性能对比。"""
        start = time.perf_counter()
        result = task()
        return result, time.perf_counter() - start

    def _collect_planning_context_parallel(self, request: TripRequest) -> Dict[str, Any]:
        """并行收集Planner需要的独立上下文。"""
        attraction_query = self._build_attraction_query(request)
        weather_query = f"请查询{request.city}的天气信息"
        hotel_query = f"请搜索{request.city}的{request.accommodation}酒店"

        total_start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {
                "attractions": executor.submit(
                    self._timed_call,
                    lambda: self.attraction_agent.run(attraction_query),
                ),
                "xiaohongshu": executor.submit(
                    self._timed_call,
                    lambda: self._get_xiaohongshu_context(request),
                ),
                "weather": executor.submit(
                    self._timed_call,
                    lambda: self.weather_agent.run(weather_query),
                ),
                "hotels": executor.submit(
                    self._timed_call,
                    lambda: self.hotel_agent.run(hotel_query),
                ),
            }

            attraction_response, attraction_time = futures["attractions"].result()
            xiaohongshu_result, xiaohongshu_time = futures["xiaohongshu"].result()
            weather_response, weather_time = futures["weather"].result()
            hotel_response, hotel_time = futures["hotels"].result()

        xiaohongshu_context, xiaohongshu_notices, xiaohongshu_notes = xiaohongshu_result

        return {
            "attractions": attraction_response,
            "xiaohongshu_context": xiaohongshu_context,
            "xiaohongshu_notices": xiaohongshu_notices,
            "xiaohongshu_notes": xiaohongshu_notes,
            "weather": weather_response,
            "hotels": hotel_response,
            "timings": {
                "attractions": attraction_time,
                "xiaohongshu": xiaohongshu_time,
                "weather": weather_time,
                "hotels": hotel_time,
                "total": time.perf_counter() - total_start,
            },
        }

    def _reset_agent_histories(self) -> None:
        """单例Agent会累积历史消息,每次请求前重置避免串上下文"""
        self.attraction_agent.clear_history()
        self.weather_agent.clear_history()
        self.hotel_agent.clear_history()
        self.planner_agent.clear_history()

    def _get_primary_preference(self, request: TripRequest) -> str:
        """提取主偏好关键词"""
        return request.preferences[0] if request.preferences else "景点"

    def _summarize_agent_output(self, output: str, fallback: str) -> str:
        """截断Agent输出,方便前端日志展示"""
        cleaned = " ".join(output.replace("\n", " ").split())
        if not cleaned:
            return fallback
        return cleaned[:120] + ("..." if len(cleaned) > 120 else "")

    def _create_log_event(
        self,
        level: str,
        title: str,
        detail: str,
        step: str,
    ) -> Dict[str, Any]:
        """创建流式日志事件"""
        return {
            "type": "log",
            "level": level,
            "title": title,
            "detail": detail,
            "step": step,
        }

    def _detect_planner_phase(self, planner_response: str) -> str:
        """根据当前生成内容判断模型正在处理的部分"""
        response = planner_response.lower()

        if '"overall_suggestions"' in response:
            return "正在补充整体建议"
        if '"budget"' in response:
            return "正在整理预算信息"
        if '"weather_info"' in response:
            return "正在补充天气信息"
        if '"meals"' in response:
            return "正在安排餐饮建议"
        if '"hotel"' in response:
            return "正在匹配住宿方案"
        if '"attractions"' in response or '"days"' in response:
            return "正在编排每日行程"
        if '"city"' in response or '"start_date"' in response:
            return "正在整理基础信息"

        return "正在生成行程草稿"

    def _get_planner_phase_detail(self, phase: str, trip_plan_days: int) -> str:
        """返回更适合前端展示的阶段说明"""
        details = {
            "正在生成行程草稿": "模型已经开始生成本次旅行计划的主体内容。",
            "正在整理基础信息": "正在确认目的地、日期和整体出行框架。",
            "正在编排每日行程": f"正在把 {trip_plan_days} 天的景点顺序、停留时长和动线串起来。",
            "正在匹配住宿方案": "正在结合住宿偏好，把酒店推荐插入每天安排中。",
            "正在安排餐饮建议": "正在补充早餐、午餐和晚餐建议，让行程更完整。",
            "正在补充天气信息": "正在把天气情况写入计划，方便你判断每天适合做什么。",
            "正在整理预算信息": "正在汇总景点、住宿、交通和餐饮的大致花费。",
            "正在补充整体建议": "正在生成整趟旅行的提醒、建议和注意事项。",
        }
        return details.get(phase, "正在继续完善旅行计划内容。")

    def _build_planner_query(
        self,
        request: TripRequest,
        attractions: str,
        weather: str,
        hotels: str = "",
        xiaohongshu_context: str = "",
    ) -> str:
        """构建行程规划查询"""
        query = f"""请根据以下信息生成{request.city}的{request.travel_days}天旅行计划:

**基本信息:**
- 城市: {request.city}
- 日期: {request.start_date} 至 {request.end_date}
- 天数: {request.travel_days}天
- 出行类型: {request.travel_companions}
- 行程节奏: {request.itinerary_pace}
- 预算档位: {request.budget_level}
- 交通方式: {request.transportation}
- 住宿: {request.accommodation}
- 偏好: {', '.join(request.preferences) if request.preferences else '无'}

**景点信息:**
{attractions}

**天气信息:**
{weather}

**酒店信息:**
{hotels}

**小红书旅行灵感:**
{xiaohongshu_context or "暂无可用的小红书笔记上下文,请仅依据景点、天气和酒店信息生成。"}

**要求:**
1. 每天安排2-3个景点
2. 每天必须包含早中晚三餐
3. 每天推荐一个具体的酒店(从酒店信息中选择)
4. 根据出行类型调整推荐内容,例如家庭旅行更适合亲子友好和节奏平缓的安排
5. 根据行程节奏控制每天安排的松紧度,轻松一些就减少赶路和堆叠项目
6. 根据预算档位控制整体花费,经济型尽量优先免费或低门票项目
7. 考虑景点之间的距离和交通方式
8. 返回完整的JSON格式数据
9. 景点的经纬度坐标要真实准确
10. 如果小红书灵感里提到了近期热门餐厅、路线节奏、预约提醒或避坑点,请合理吸收进计划建议中
"""
        if request.free_text_input:
            query += f"\n**额外要求:** {request.free_text_input}"

        return query

    def _get_xiaohongshu_context(self, request: TripRequest) -> tuple[str, list[str], list[dict[str, Any]]]:
        """获取小红书旅行灵感并整理为可供 planner 使用的上下文。"""
        service = get_xiaohongshu_search_service()
        try:
            notes, notices = service.search_notes(
                city=request.city,
                preferences=request.preferences,
                budget_level=request.budget_level,
                travel_companions=request.travel_companions,
                limit=5,
            )
        except Exception as exc:
            return "", [f"小红书灵感检索失败: {exc}"], []

        if not notes:
            return "", notices, []

        lines = []
        for index, note in enumerate(notes, start=1):
            author = str(note.get("source_name") or "").replace("小红书 · ", "").strip()
            tags = "、".join(note.get("tags") or [])
            parts = [
                f"{index}. 标题：{note.get('name', '未命名笔记')}",
                f"作者：{author or '未知作者'}",
            ]
            if tags:
                parts.append(f"标签：{tags}")
            if note.get("description"):
                parts.append(f"摘要：{note['description']}")
            if note.get("reason"):
                parts.append(f"亮点：{note['reason']}")
            if note.get("notes"):
                parts.append(f"互动：{note['notes']}")
            if note.get("source_url"):
                parts.append(f"链接：{note['source_url']}")
            lines.append("；".join(parts))

        context = "\n".join(lines)
        return context, notices, notes

    def _build_reference_sources(self, notes: list[dict[str, Any]]) -> list[ReferenceSource]:
        """将小红书笔记转换为结果页可展示的参考来源。"""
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
                    description=str(note.get("description") or note.get("reason") or "本次行程参考了这条旅行笔记。"),
                    image_url=note.get("image_url"),
                    source_type=str(note.get("source_type") or "xiaohongshu"),
                    notes=note.get("notes"),
                )
            )

        return sources[:6]
    
    def _parse_response(
        self,
        response: str,
        request: TripRequest,
        reference_sources: list[ReferenceSource] | None = None,
    ) -> TripPlan:
        """
        解析Agent响应
        
        Args:
            response: Agent响应文本
            request: 原始请求
            
        Returns:
            旅行计划
        """
        try:
            # 尝试从响应中提取JSON
            # 查找JSON代码块
            if "```json" in response:
                json_start = response.find("```json") + 7
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
            elif "```" in response:
                json_start = response.find("```") + 3
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
            elif "{" in response and "}" in response:
                # 直接查找JSON对象
                json_start = response.find("{")
                json_end = response.rfind("}") + 1
                json_str = response[json_start:json_end]
            else:
                raise ValueError("响应中未找到JSON数据")
            
            # 解析JSON
            data = json.loads(json_str)
            
            # 转换为TripPlan对象
            trip_plan = TripPlan(**data)
            if reference_sources and not trip_plan.reference_sources:
                trip_plan.reference_sources = reference_sources
            
            return trip_plan
            
        except Exception as e:
            print(f"⚠️  解析响应失败: {str(e)}")
            print(f"   将使用备用方案生成计划")
            return self._create_fallback_plan(request, reference_sources=reference_sources)
    
    def _create_fallback_plan(
        self,
        request: TripRequest,
        reference_sources: list[ReferenceSource] | None = None,
    ) -> TripPlan:
        """创建备用计划(当Agent失败时)"""
        from datetime import datetime, timedelta
        
        # 解析日期
        start_date = datetime.strptime(request.start_date, "%Y-%m-%d")
        
        # 创建每日行程
        days = []
        for i in range(request.travel_days):
            current_date = start_date + timedelta(days=i)
            
            day_plan = DayPlan(
                date=current_date.strftime("%Y-%m-%d"),
                day_index=i,
                description=f"第{i+1}天行程",
                transportation=request.transportation,
                accommodation=request.accommodation,
                attractions=[
                    Attraction(
                        name=f"{request.city}景点{j+1}",
                        address=f"{request.city}市",
                        location=Location(longitude=116.4 + i*0.01 + j*0.005, latitude=39.9 + i*0.01 + j*0.005),
                        visit_duration=120,
                        description=f"这是{request.city}的著名景点",
                        category="景点"
                    )
                    for j in range(2)
                ],
                meals=[
                    Meal(type="breakfast", name=f"第{i+1}天早餐", description="当地特色早餐"),
                    Meal(type="lunch", name=f"第{i+1}天午餐", description="午餐推荐"),
                    Meal(type="dinner", name=f"第{i+1}天晚餐", description="晚餐推荐")
                ]
            )
            days.append(day_plan)
        
        return TripPlan(
            city=request.city,
            start_date=request.start_date,
            end_date=request.end_date,
            days=days,
            weather_info=[],
            overall_suggestions=f"这是为您规划的{request.city}{request.travel_days}日游行程,建议提前查看各景点的开放时间。",
            reference_sources=reference_sources or [],
        )


# 全局多智能体系统实例
_multi_agent_planner = None


def get_trip_planner_agent() -> MultiAgentTripPlanner:
    """获取多智能体旅行规划系统实例(单例模式)"""
    global _multi_agent_planner

    if _multi_agent_planner is None:
        _multi_agent_planner = MultiAgentTripPlanner()

    return _multi_agent_planner
