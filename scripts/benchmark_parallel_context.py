"""Benchmark sequential I/O against LangGraph fan-out/fan-in.

The delays are deterministic and do not call paid/external services. This makes
the result reproducible while still measuring the real LangGraph scheduler and
graph topology used by the application.
"""

from __future__ import annotations

import asyncio
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Annotated, TypedDict
import operator

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from langgraph.graph import END, START, StateGraph  # noqa: E402


DELAYS = {
    "attractions": 1.2,
    "xiaohongshu": 1.0,
    "weather": 0.8,
    "hotels": 1.1,
}


class BenchmarkState(TypedDict, total=False):
    completed: Annotated[list[str], operator.add]
    joined: bool


def build_parallel_graph():
    builder = StateGraph(BenchmarkState)

    async def initialize(_: BenchmarkState):
        return {"completed": []}

    def make_io_node(name: str, delay: float):
        async def io_node(_: BenchmarkState):
            await asyncio.sleep(delay)
            return {"completed": [name]}

        return io_node

    async def join(state: BenchmarkState):
        if set(state["completed"]) != set(DELAYS):
            raise AssertionError("fan-in ran before every branch completed")
        return {"joined": True}

    builder.add_node("initialize", initialize)
    for name, delay in DELAYS.items():
        builder.add_node(name, make_io_node(name, delay))
    builder.add_node("join", join)

    builder.add_edge(START, "initialize")
    for name in DELAYS:
        builder.add_edge("initialize", name)
    builder.add_edge(list(DELAYS), "join")
    builder.add_edge("join", END)
    return builder.compile()


async def run_sequential() -> float:
    started = time.perf_counter()
    for delay in DELAYS.values():
        await asyncio.sleep(delay)
    return time.perf_counter() - started


async def run_parallel(graph) -> float:
    started = time.perf_counter()
    result = await graph.ainvoke(
        {"completed": []},
        config={"max_concurrency": 4},
    )
    if not result.get("joined"):
        raise AssertionError("fan-in node did not run")
    return time.perf_counter() - started


async def benchmark(iterations: int = 3) -> dict[str, object]:
    graph = build_parallel_graph()
    sequential_runs: list[float] = []
    parallel_runs: list[float] = []

    for _ in range(iterations):
        sequential_runs.append(await run_sequential())
        parallel_runs.append(await run_parallel(graph))

    sequential_mean = statistics.mean(sequential_runs)
    parallel_mean = statistics.mean(parallel_runs)
    return {
        "benchmark": "deterministic async I/O",
        "iterations": iterations,
        "delays_seconds": DELAYS,
        "sequential_mean_seconds": round(sequential_mean, 3),
        "langgraph_parallel_mean_seconds": round(parallel_mean, 3),
        "saved_mean_seconds": round(sequential_mean - parallel_mean, 3),
        "speedup": round(sequential_mean / parallel_mean, 2),
        "theoretical_sequential_seconds": round(sum(DELAYS.values()), 3),
        "theoretical_critical_path_seconds": round(max(DELAYS.values()), 3),
    }


if __name__ == "__main__":
    print(json.dumps(asyncio.run(benchmark()), ensure_ascii=False, indent=2))
