"""旅行规划图的共享状态定义。"""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


def merge_dicts(
    current: dict[str, float],
    update: dict[str, float],
) -> dict[str, float]:
    """合并并行节点写入的计时信息。"""
    return {**current, **update}


class TripState(TypedDict, total=False):
    """所有节点通过增量更新读写的共享状态。

    四个上下文节点分别写入独立字段；errors、completed_steps 和 timings
    可能被多个并行节点同时写入，因此显式声明 reducer。
    """

    request: dict[str, Any]
    workflow_started_at: float

    attractions: str
    weather: str
    hotels: str
    xiaohongshu_context: str
    xiaohongshu_notices: list[str]
    xiaohongshu_notes: list[dict[str, Any]]
    reference_sources: list[dict[str, Any]]

    planner_response: str
    validation_error: str
    trip_plan: dict[str, Any]

    completed_steps: Annotated[list[str], operator.add]
    errors: Annotated[list[str], operator.add]
    timings: Annotated[dict[str, float], merge_dicts]
