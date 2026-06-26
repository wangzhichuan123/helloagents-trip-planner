"""SQLite 推荐地点存储与查询服务"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List

from ..config import get_settings
from ..data.recommendation_seed import RECOMMENDATION_SEED_DATA


BUDGET_RANK = {
    "经济型": 1,
    "适中": 2,
    "品质型": 3,
}


class RecommendationStore:
    """推荐地点 SQLite 存储"""

    def __init__(self) -> None:
        settings = get_settings()
        self.db_path = Path(settings.sqlite_db_path)
        if not self.db_path.is_absolute():
            self.db_path = Path(__file__).resolve().parents[2] / self.db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def get_connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def init_db(self) -> None:
        """初始化数据库并灌入模拟数据"""
        with self.get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS recommendation_places (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    city TEXT NOT NULL,
                    country TEXT NOT NULL,
                    aliases TEXT NOT NULL,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    tags TEXT NOT NULL,
                    description TEXT NOT NULL,
                    budget_level TEXT NOT NULL,
                    estimated_cost REAL NOT NULL,
                    currency_code TEXT NOT NULL,
                    rating REAL NOT NULL,
                    companions TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    source_url TEXT NOT NULL
                )
                """
            )

            count = conn.execute("SELECT COUNT(*) FROM recommendation_places").fetchone()[0]
            if count == 0:
                conn.executemany(
                    """
                    INSERT INTO recommendation_places (
                        city, country, aliases, name, category, tags, description,
                        budget_level, estimated_cost, currency_code, rating,
                        companions, source_name, source_url
                    ) VALUES (
                        :city, :country, :aliases, :name, :category, :tags, :description,
                        :budget_level, :estimated_cost, :currency_code, :rating,
                        :companions, :source_name, :source_url
                    )
                    """,
                    [
                        {
                            **item,
                            "aliases": ",".join(item["aliases"]),
                            "tags": ",".join(item["tags"]),
                            "companions": ",".join(item["companions"]),
                        }
                        for item in RECOMMENDATION_SEED_DATA
                    ],
                )
                conn.commit()

    def get_recommendations(
        self,
        city: str,
        preferences: List[str],
        budget_level: str,
        travel_companions: str,
        limit: int = 6,
    ) -> List[Dict[str, Any]]:
        """根据城市、偏好和预算推荐地点"""
        normalized_city = city.strip().lower()
        preferred_budget_rank = BUDGET_RANK.get(budget_level, 2)

        with self.get_connection() as conn:
            rows = conn.execute("SELECT * FROM recommendation_places").fetchall()

        candidates: List[Dict[str, Any]] = []
        for row in rows:
            record = dict(row)
            aliases = [alias.strip().lower() for alias in record["aliases"].split(",") if alias.strip()]
            if normalized_city not in aliases and normalized_city not in record["city"].lower():
                continue

            tags = [tag.strip() for tag in record["tags"].split(",") if tag.strip()]
            companions = [item.strip() for item in record["companions"].split(",") if item.strip()]

            score = 5.0
            matched_preferences = [pref for pref in preferences if pref in tags]
            if matched_preferences:
                score += len(matched_preferences) * 2.2
            elif preferences:
                score -= 0.8

            place_budget_rank = BUDGET_RANK.get(record["budget_level"], 2)
            if place_budget_rank <= preferred_budget_rank:
                score += 1.6
            else:
                score -= (place_budget_rank - preferred_budget_rank) * 1.4

            if travel_companions in companions:
                score += 1.4

            score += float(record["rating"]) * 0.35

            reason_parts = []
            if matched_preferences:
                reason_parts.append(f"匹配你的偏好：{'、'.join(matched_preferences[:2])}")
            if travel_companions in companions:
                reason_parts.append(f"更适合{travel_companions}")
            if place_budget_rank <= preferred_budget_rank:
                reason_parts.append("预算匹配度较高")

            record["tags"] = tags
            record["companions"] = companions
            record["score"] = round(score, 2)
            record["reason"] = "，".join(reason_parts) if reason_parts else "适合作为当前条件下的备选地点"
            candidates.append(record)

        candidates.sort(key=lambda item: (item["score"], item["rating"]), reverse=True)
        return candidates[:limit]

    def get_seed_count(self) -> int:
        """返回当前库中的模拟地点数量"""
        with self.get_connection() as conn:
            return conn.execute("SELECT COUNT(*) FROM recommendation_places").fetchone()[0]


_recommendation_store: RecommendationStore | None = None


def get_recommendation_store() -> RecommendationStore:
    """获取推荐存储实例"""
    global _recommendation_store
    if _recommendation_store is None:
        _recommendation_store = RecommendationStore()
    return _recommendation_store
