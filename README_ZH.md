# LangGraph Trip Planner

[English](./README.md) | [中文](./README_ZH.md)

一个基于 **LangGraph + FastAPI + Vue 3** 的智能旅行规划应用。后端使用状态图编排景点、天气、住宿和小红书灵感检索，通过并行 fan-out/fan-in 降低上下文收集耗时，并以流式事件向前端展示每个节点的真实执行状态。

项目最初由 Hello-Agents 版本演进而来；当前 v2.0 已完成运行时迁移，不再依赖 `hello-agents`。模型使用 LangChain `ChatOpenAI` 兼容接口，高德 MCP 使用 `langchain-mcp-adapters` 接入，核心调度全部由 LangGraph 负责。

## 主要能力

- LangGraph `StateGraph` 旅行规划工作流
- 景点、天气、住宿、小红书四节点异步并发
- fan-in 汇合后统一生成每日行程
- Pydantic 结构校验、一次自动修复和最终降级方案
- `astream()` 自定义事件流，兼容现有 FastAPI SSE 接口
- 高德地图 MCP、地图展示和路线相关 API
- 推荐探索页支持 `local`、`xiaohongshu`、`hybrid`
- 结果页展示地图、预算、小红书参考来源和每日行程
- Unsplash 失败时回退到小红书封面图

## LangGraph 架构

```mermaid
flowchart TD
  START["START"] --> INIT["initialize<br/>创建 TripState"]

  INIT --> A["attractions<br/>高德景点检索"]
  INIT --> X["xiaohongshu<br/>旅行灵感检索"]
  INIT --> W["weather<br/>高德天气查询"]
  INIT --> H["hotels<br/>高德住宿检索"]

  A --> PLAN["plan<br/>LLM 生成行程"]
  X --> PLAN
  W --> PLAN
  H --> PLAN

  PLAN --> VALIDATE["validate<br/>Pydantic 校验"]
  VALIDATE -->|"通过"| FINALIZE["finalize"]
  VALIDATE -->|"失败"| REPAIR["repair<br/>LLM 修复 JSON"]
  REPAIR --> VALIDATE_REPAIR["validate_repair"]
  VALIDATE_REPAIR --> FINALIZE
  FINALIZE --> END["END"]
```

主要代码：

- `backend/app/graph/state.py`：共享状态和 reducer
- `backend/app/graph/trip_planner_graph.py`：节点、边、条件分支和流式执行
- `backend/app/services/amap_service.py`：LangChain MCP Adapter
- `backend/app/services/llm_service.py`：兼容 OpenAI 协议的异步 ChatModel
- `backend/app/api/routes/trip.py`：普通与 SSE 流式接口

## 并行执行原理

### 1. fan-out：声明独立任务

`initialize` 同时连接四个上下文节点：

```python
for node in ("attractions", "xiaohongshu", "weather", "hotels"):
    builder.add_edge("initialize", node)
```

这四个节点没有数据依赖，会在同一个 LangGraph super-step 中被调度。节点使用 `async def`；等待 LLM、MCP、HTTP 或子进程时，事件循环可以继续推进其他节点。

### 2. 状态快照：并行节点彼此隔离

每个并行节点读取该 super-step 开始时的同一份 `TripState` 快照。一个分支执行过程中不会读取到另一个分支尚未提交的中间结果，因此不会发生共享字典的无序读写。

四个节点分别更新独立字段：

```text
attractions  -> state["attractions"]
weather      -> state["weather"]
hotels       -> state["hotels"]
xiaohongshu  -> state["xiaohongshu_context"]
```

### 3. reducer：显式合并共享字段

多个并行节点都会写入 `completed_steps`、`errors` 和 `timings`。LangGraph 不会猜测合并规则，因此 State 显式定义 reducer：

```python
class TripState(TypedDict, total=False):
    completed_steps: Annotated[list[str], operator.add]
    errors: Annotated[list[str], operator.add]
    timings: Annotated[dict[str, float], merge_dicts]
```

如果多个并行节点写同一个字段却没有 reducer，LangGraph 会报告 concurrent state update 错误。

### 4. fan-in：同步屏障

```python
builder.add_edge(
    ["attractions", "xiaohongshu", "weather", "hotels"],
    "plan",
)
```

列表边表示 AND 依赖：只有四个节点全部完成、状态更新合并后，`plan` 才能运行。它相当于并行阶段末尾的同步屏障。

### 5. 时间收益

若四个独立任务耗时为 `T1...T4`：

```text
串行耗时 ≈ T1 + T2 + T3 + T4
并行耗时 ≈ max(T1, T2, T3, T4) + 调度开销
```

这属于 I/O 并发，不等于四个 CPU 核心同时计算。旅行规划的大部分时间用于等待模型、地图 API 和外部搜索，因此非常适合异步并发。

运行时通过 `config={"max_concurrency": 4}` 设置并发上限。它既覆盖当前四个分支，又避免未来增加节点时无上限地启动 MCP 子进程或触发外部 API 限流。

### 6. 失败与降级

- 景点、天气、住宿或小红书节点失败时，节点把错误写入 `errors` 并返回空上下文，使 fan-in 仍能完成。
- 模型结果先由 `TripPlan` 做 Pydantic 校验。
- 首次校验失败进入 `repair` 条件分支，让模型修复一次 JSON。
- 修复仍失败时返回基础降级行程，保证 SSE 流有明确终态。

### 7. 真正的节点级流式进度

图通过 `astream(stream_mode=["updates", "custom"])` 同时输出：

- `updates`：节点完成后的 State 增量
- `custom`：进度、日志和模型文本块

因此前端能按实际完成顺序看到天气、酒店、景点或小红书节点，而不是等待四个任务结束后再统一补发日志。

更多原理可参考：

- [LangGraph Parallelization](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Streaming](https://docs.langchain.com/oss/python/langgraph/streaming)

## 并行性能实验

仓库提供可复现脚本 `scripts/benchmark_parallel_context.py`。它使用确定性的异步 I/O 延迟，不访问 LLM、高德或小红书，因此不会受网络波动、限流或费用影响；并行组使用的是真实 LangGraph 图和调度器。

实验任务：

| 节点 | 模拟 I/O |
| --- | ---: |
| 景点 | 1.2 s |
| 小红书 | 1.0 s |
| 天气 | 0.8 s |
| 住宿 | 1.1 s |

本机 3 次运行平均结果：

| 模式 | 平均耗时 |
| --- | ---: |
| 串行 | 4.105 s |
| LangGraph fan-out/fan-in | 1.208 s |
| 节省 | 2.897 s |
| 加速比 | **3.40x** |

理论值为串行 `4.1 s`、并行关键路径 `1.2 s`，实测与理论一致，额外约 `8 ms` 来自图调度和状态合并。

运行实验：

```bash
python scripts/benchmark_parallel_context.py
```

该实验用于隔离验证并行机制，不等同于线上端到端延迟。真实请求还包含 MCP 子进程启动、网络、模型生成、JSON 校验和外部服务限流。

## 技术栈

### 后端

- Python 3.10+
- FastAPI
- LangGraph 1.2+
- LangChain OpenAI
- LangChain MCP Adapters
- Pydantic 2
- SQLite

### 前端

- Vue 3
- TypeScript
- Vite
- Ant Design Vue
- 高德地图 JS API

## 项目结构

```text
helloagents-trip-planner/
├── backend/
│   ├── app/
│   │   ├── graph/
│   │   │   ├── state.py
│   │   │   └── trip_planner_graph.py
│   │   ├── api/
│   │   ├── models/
│   │   └── services/
│   ├── tests/
│   ├── .env.example
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   ├── src/
│   ├── .env.example
│   └── package.json
├── scripts/
│   └── benchmark_parallel_context.py
└── README_ZH.md
```

## 配置

复制示例配置：

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

后端关键变量：

```env
AMAP_API_KEY=你的高德 Web Service Key
LLM_API_KEY=你的模型 API Key
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL_ID=gpt-4o-mini
LLM_TIMEOUT=120
UNSPLASH_ACCESS_KEY=你的 Unsplash Access Key
UNSPLASH_SECRET_KEY=你的 Unsplash Secret Key
XIAOHONGSHU_PROVIDER=xiaohongshu-cli
XIAOHONGSHU_RESULT_LIMIT=6
XIAOHONGSHU_TIMEOUT_SECONDS=25
HOST=0.0.0.0
PORT=8000
```

前端：

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_AMAP_WEB_JS_KEY=你的高德 Web JS Key
```

小红书为可选能力：

```bash
uv tool install xiaohongshu-cli
xhs login --qrcode
```

未安装或未登录时，图会记录降级信息并继续生成旅行计划。

## 本地运行

后端：

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

前端：

```bash
cd frontend
npm install
npm run dev
```

访问：

- 前端：<http://localhost:5173>
- 后端：<http://localhost:8000>
- Swagger：<http://localhost:8000/docs>

## 测试与构建

```bash
cd backend
python -m pytest -q
```

测试覆盖：

- 四个上下文节点确实并发
- fan-in 等待全部分支
- SSE 事件协议兼容
- JSON 校验失败进入修复分支

前端生产构建：

```bash
cd frontend
npm run build
```

## API

- `POST /api/trip/plan`：等待完整 LangGraph 结果
- `POST /api/trip/plan/stream`：SSE 流式进度、日志、文本块和结果
- `GET /api/trip/health`：图编译状态
- `GET /api/map/health`：高德 MCP Adapter 和工具发现状态
- `POST /api/poi/recommendations`：地点推荐

## 界面截图

### 首页

![首页](./docs/screenshots/home.png)

### 推荐探索

![推荐地点](./docs/screenshots/recommendations.png)

### 结果页

![结果页上半部分](./docs/screenshots/result-top.png)

![结果页下半部分](./docs/screenshots/result-bottom.png)
