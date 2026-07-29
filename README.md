# LangGraph Trip Planner

[English](./README.md) | [中文](./README_ZH.md)

An intelligent trip-planning application built with **LangGraph, FastAPI, and Vue 3**. Its backend models attraction, weather, accommodation, and Xiaohongshu research as parallel graph nodes, joins their state through fan-out/fan-in, and streams real node progress to the frontend.

The project evolved from an earlier Hello-Agents implementation. Version 2.0 has completed the runtime migration and no longer depends on `hello-agents`: LangGraph owns orchestration, LangChain `ChatOpenAI` provides the OpenAI-compatible model interface, and `langchain-mcp-adapters` connects AMap MCP tools.

## Highlights

- LangGraph `StateGraph` trip-planning workflow
- Concurrent attraction, weather, hotel, and Xiaohongshu nodes
- A fan-in planner node that consumes the merged context
- Pydantic validation, one automatic JSON repair branch, and a fallback plan
- `astream()` custom events compatible with the existing FastAPI SSE API
- AMap MCP, map display, and route APIs
- Recommendation discovery with `local`, `xiaohongshu`, and `hybrid` modes
- Result maps, budgets, source tracing, and daily itineraries
- Unsplash-to-Xiaohongshu image fallback

## LangGraph architecture

```mermaid
flowchart TD
  START["START"] --> INIT["initialize<br/>create TripState"]

  INIT --> A["attractions<br/>AMap place search"]
  INIT --> X["xiaohongshu<br/>inspiration search"]
  INIT --> W["weather<br/>AMap weather"]
  INIT --> H["hotels<br/>AMap accommodation search"]

  A --> PLAN["plan<br/>LLM itinerary generation"]
  X --> PLAN
  W --> PLAN
  H --> PLAN

  PLAN --> VALIDATE["validate<br/>Pydantic validation"]
  VALIDATE -->|"valid"| FINALIZE["finalize"]
  VALIDATE -->|"invalid"| REPAIR["repair<br/>LLM JSON repair"]
  REPAIR --> VALIDATE_REPAIR["validate_repair"]
  VALIDATE_REPAIR --> FINALIZE
  FINALIZE --> END["END"]
```

Core files:

- `backend/app/graph/state.py`: shared state and reducers
- `backend/app/graph/trip_planner_graph.py`: nodes, edges, branches, and streaming
- `backend/app/services/amap_service.py`: LangChain MCP Adapter
- `backend/app/services/llm_service.py`: async OpenAI-compatible ChatModel
- `backend/app/api/routes/trip.py`: regular and SSE endpoints

## How parallel execution works

### Fan-out

`initialize` connects to four independent context nodes:

```python
for node in ("attractions", "xiaohongshu", "weather", "hotels"):
    builder.add_edge("initialize", node)
```

LangGraph schedules these nodes in the same super-step. Each node is async; while one node waits for an LLM, MCP server, HTTP request, or subprocess, the event loop can advance the others.

### State snapshots

Every parallel node reads the same `TripState` snapshot from the beginning of the super-step. A branch cannot observe another branch's uncommitted intermediate writes.

The nodes update separate keys:

```text
attractions  -> state["attractions"]
weather      -> state["weather"]
hotels       -> state["hotels"]
xiaohongshu  -> state["xiaohongshu_context"]
```

### Reducers

Several nodes write `completed_steps`, `errors`, and `timings`, so the graph declares explicit reducers:

```python
class TripState(TypedDict, total=False):
    completed_steps: Annotated[list[str], operator.add]
    errors: Annotated[list[str], operator.add]
    timings: Annotated[dict[str, float], merge_dicts]
```

Without a reducer, concurrent writes to the same state key produce a concurrent state update error.

### Fan-in barrier

```python
builder.add_edge(
    ["attractions", "xiaohongshu", "weather", "hotels"],
    "plan",
)
```

The list edge is an AND dependency. The planner starts only after all four branches finish and LangGraph merges their updates.

For task durations `T1...T4`:

```text
sequential ≈ T1 + T2 + T3 + T4
parallel   ≈ max(T1, T2, T3, T4) + scheduler overhead
```

This is I/O concurrency, not necessarily multi-core CPU execution. It fits this application because most latency comes from model, map, and search I/O.

The runtime uses `config={"max_concurrency": 4}`. This covers the current four branches while preventing future graph changes from spawning unbounded MCP subprocesses or overwhelming external API limits.

### Failure behavior

- A failed context node records an error and returns empty context so fan-in can continue.
- `TripPlan` validates the model output.
- Invalid JSON follows one conditional repair branch.
- If repair also fails, the graph returns a valid fallback plan with an explicit terminal event.

### Node-level streaming

`astream(stream_mode=["updates", "custom"])` emits:

- `updates`: state deltas after node completion
- `custom`: progress, logs, and model text chunks

The UI therefore sees branches in their real completion order rather than receiving four synthetic completion messages after every task has already finished.

Official references:

- [LangGraph Parallelization](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Streaming](https://docs.langchain.com/oss/python/langgraph/streaming)

## Parallel benchmark

`scripts/benchmark_parallel_context.py` is a reproducible benchmark using deterministic async I/O delays. It does not call paid or external services, but its parallel case runs the real LangGraph scheduler and the same fan-out/fan-in topology as the application.

| Node | Simulated I/O |
| --- | ---: |
| Attractions | 1.2 s |
| Xiaohongshu | 1.0 s |
| Weather | 0.8 s |
| Hotels | 1.1 s |

Three-run averages on the local machine:

| Mode | Mean |
| --- | ---: |
| Sequential | 4.105 s |
| LangGraph fan-out/fan-in | 1.208 s |
| Saved | 2.897 s |
| Speedup | **3.40x** |

The theoretical sequential time is `4.1 s` and the parallel critical path is `1.2 s`. The measured result matches the model, with roughly `8 ms` of graph scheduling and state-merging overhead.

Run it with:

```bash
python scripts/benchmark_parallel_context.py
```

This isolates orchestration performance; production end-to-end latency also includes MCP startup, network variability, model generation, JSON validation, and provider rate limits.

## Stack

Backend:

- Python 3.10+
- FastAPI
- LangGraph 1.2+
- LangChain OpenAI
- LangChain MCP Adapters
- Pydantic 2
- SQLite

Frontend:

- Vue 3
- TypeScript
- Vite
- Ant Design Vue
- AMap JavaScript API

## Project structure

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
└── README.md
```

## Configuration

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Backend:

```env
AMAP_API_KEY=your_amap_web_service_key
LLM_API_KEY=your_model_api_key
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL_ID=gpt-4o-mini
LLM_TIMEOUT=120
UNSPLASH_ACCESS_KEY=your_unsplash_access_key
UNSPLASH_SECRET_KEY=your_unsplash_secret_key
XIAOHONGSHU_PROVIDER=xiaohongshu-cli
XIAOHONGSHU_RESULT_LIMIT=6
XIAOHONGSHU_TIMEOUT_SECONDS=25
HOST=0.0.0.0
PORT=8000
```

Frontend:

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_AMAP_WEB_JS_KEY=your_amap_web_js_key
```

Xiaohongshu is optional:

```bash
uv tool install xiaohongshu-cli
xhs login --qrcode
```

If it is unavailable, the graph records the degraded branch and continues.

## Run locally

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Open:

- Frontend: <http://localhost:5173>
- Backend: <http://localhost:8000>
- Swagger: <http://localhost:8000/docs>

## Tests and build

```bash
cd backend
python -m pytest -q
```

The tests verify real fan-out concurrency, the fan-in barrier, SSE compatibility, and the invalid-JSON repair branch.

```bash
cd frontend
npm run build
```

## API

- `POST /api/trip/plan`: wait for the complete graph result
- `POST /api/trip/plan/stream`: SSE progress, logs, model chunks, and result
- `GET /api/trip/health`: graph compilation status
- `GET /api/map/health`: AMap MCP Adapter/tool-discovery status
- `POST /api/poi/recommendations`: place recommendations

## Screenshots

### Home

![Home](./docs/screenshots/home.png)

### Recommendation explorer

![Recommendations](./docs/screenshots/recommendations.png)

### Result

![Result top](./docs/screenshots/result-top.png)

![Result bottom](./docs/screenshots/result-bottom.png)
