"""小红书笔记搜索服务。"""

from __future__ import annotations

import hashlib
import json
import math
import re
import shlex
import subprocess
from typing import Any, List

from ..config import get_settings

DEFAULT_PROVIDER_COMMANDS: dict[str, list[str]] = {
    "xiaohongshu-cli": ["xhs", "search", "{query}", "--json"],
    "redbook": ["redbook", "search", "{query}", "--sort", "popular", "--json"],
}

BUDGET_COST_MAP = {
    "经济型": 80.0,
    "适中": 180.0,
    "品质型": 320.0,
}


class XiaohongshuSearchService:
    """通过外部 CLI 搜索小红书笔记并标准化为推荐结果。"""

    def __init__(self) -> None:
        self.settings = get_settings()

    def search_notes(
        self,
        *,
        city: str,
        preferences: List[str],
        budget_level: str,
        travel_companions: str,
        limit: int,
    ) -> tuple[list[dict[str, Any]], list[str]]:
        query = self._build_query(city=city, preferences=preferences)
        payload, notices = self._run_search(query=query, limit=limit)
        items = self._normalize_payload(
            payload=payload,
            city=city,
            preferences=preferences,
            budget_level=budget_level,
            travel_companions=travel_companions,
            limit=limit,
        )
        if not items and not notices:
            notices.append("小红书搜索已执行，但没有解析出可用笔记结果。")
        return items, notices

    def search_cover_image(self, *, keyword: str) -> tuple[str | None, list[str]]:
        """按关键词检索小红书首图，适合作为外部图片源失败时的兜底。"""
        query = " ".join(part for part in (keyword.strip(), "旅游攻略") if part)
        payload, notices = self._run_search(query=query, limit=1)

        if payload is None:
            return None, notices

        for candidate in self._iter_note_candidates(payload):
            item = self._unwrap_note_candidate(candidate)
            cover_image = self._extract_cover_image(item)
            if cover_image:
                return cover_image, notices

        if not notices:
            notices.append("小红书搜索已执行，但未找到可用封面图。")
        return None, notices

    def _build_query(self, *, city: str, preferences: List[str]) -> str:
        parts = [city.strip()]
        parts.extend(preferences[:2])
        parts.append("旅游攻略")
        return " ".join(part for part in parts if part)

    def _run_search(self, *, query: str, limit: int) -> tuple[Any, list[str]]:
        provider = (self.settings.xiaohongshu_provider or "xiaohongshu-cli").strip().lower()
        try:
            command = self._resolve_command(
                provider=provider,
                query=query,
                configured_command=self.settings.xiaohongshu_search_command,
            )
        except ValueError as exc:
            return None, [str(exc)]

        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
                timeout=max(int(self.settings.xiaohongshu_timeout_seconds), 1),
            )
        except FileNotFoundError:
            return None, [
                f"未找到小红书搜索命令 `{command[0]}`，请检查 XIAOHONGSHU_SEARCH_COMMAND 配置。"
            ]
        except subprocess.TimeoutExpired:
            return None, [
                f"小红书搜索超时（>{self.settings.xiaohongshu_timeout_seconds} 秒）。"
            ]
        except OSError as exc:
            return None, [f"小红书搜索执行失败：{exc}"]

        output = (completed.stdout or "").strip()
        error_output = (completed.stderr or "").strip()
        notices: list[str] = []

        if completed.returncode != 0:
            message = error_output or output or f"命令退出码 {completed.returncode}"
            return None, [f"小红书搜索失败：{message}"]

        if error_output:
            notices.append(error_output[:400])

        if not output:
            notices.append("小红书搜索命令未返回内容。")
            return None, notices

        try:
            payload = self._extract_json_payload(output)
        except ValueError as exc:
            notices.append(f"小红书返回内容无法解析为 JSON：{exc}")
            return None, notices

        return payload, notices

    def _normalize_payload(
        self,
        *,
        payload: Any,
        city: str,
        preferences: List[str],
        budget_level: str,
        travel_companions: str,
        limit: int,
    ) -> list[dict[str, Any]]:
        if payload is None:
            return []

        results: list[dict[str, Any]] = []
        seen_urls: set[str] = set()
        preferred_tags = set(preferences)

        for candidate in self._iter_note_candidates(payload):
            item = self._unwrap_note_candidate(candidate)
            url = self._first_string(item, "url", "note_url", "link", "share_url")
            note_id = self._first_string(item, "note_id", "id")
            if not url and note_id:
                url = f"https://www.xiaohongshu.com/explore/{note_id}"
            if not url or url in seen_urls:
                continue

            title = self._first_string(item, "title", "note_title", "display_title", "name")
            snippet = self._first_string(
                item,
                "desc",
                "description",
                "content",
                "snippet",
                "summary",
                "note_text",
            )
            author = self._extract_author(item)
            tags = self._extract_tags(item)
            stats = self._extract_stats(item)
            cover_image = self._extract_cover_image(item)
            score = self._estimate_score(item, preferred_tags, tags)
            rating = self._estimate_rating(item)

            matched_tags = [tag for tag in tags if tag in preferred_tags]
            reason_parts = []
            if matched_tags:
                reason_parts.append(f"匹配偏好：{'、'.join(matched_tags[:2])}")
            if author:
                reason_parts.append(f"来自博主 {author}")
            if stats:
                reason_parts.append("互动较高")

            seen_urls.add(url)
            results.append(
                {
                    "id": self._stable_numeric_id(url),
                    "city": city,
                    "country": "小红书",
                    "name": title or snippet or "小红书旅行笔记",
                    "category": "小红书攻略",
                    "tags": tags or preferences[:],
                    "description": snippet or title or "来自小红书的旅行攻略笔记",
                    "budget_level": budget_level,
                    "estimated_cost": BUDGET_COST_MAP.get(budget_level, 180.0),
                    "currency_code": "CNY",
                    "rating": rating,
                    "companions": [travel_companions],
                    "source_name": f"小红书{f' · {author}' if author else ''}",
                    "source_url": url,
                    "reason": "，".join(reason_parts) if reason_parts else "来自小红书热门旅行攻略",
                    "score": score,
                    "image_url": cover_image,
                    "source_type": "xiaohongshu",
                    "notes": "；".join(stats),
                }
            )

            if len(results) >= limit:
                break

        results.sort(key=lambda item: (item["score"], item["rating"]), reverse=True)
        return results[:limit]

    def _resolve_command(
        self,
        *,
        provider: str,
        query: str,
        configured_command: str | None,
    ) -> list[str]:
        if configured_command:
            template = self._parse_command_template(configured_command)
        else:
            template = DEFAULT_PROVIDER_COMMANDS.get(provider)

        if not template:
            supported = ", ".join(sorted(DEFAULT_PROVIDER_COMMANDS))
            raise ValueError(
                f"不支持的小红书 provider: {provider}。支持：{supported}，"
                "或通过 XIAOHONGSHU_SEARCH_COMMAND 自定义命令。"
            )

        return [part.format(query=query) for part in template]

    def _parse_command_template(self, command: str) -> list[str]:
        raw = command.strip()
        if not raw:
            raise ValueError("XIAOHONGSHU_SEARCH_COMMAND 不能为空。")
        if raw.startswith("["):
            parsed = json.loads(raw)
            if not isinstance(parsed, list) or not all(isinstance(item, str) for item in parsed):
                raise ValueError("XIAOHONGSHU_SEARCH_COMMAND 的 JSON 形式必须是字符串数组。")
            return parsed
        return shlex.split(raw)

    def _extract_json_payload(self, output: str) -> Any:
        try:
            return json.loads(output)
        except json.JSONDecodeError:
            pass

        matches = re.findall(r"(\{.*\}|\[.*\])", output, flags=re.DOTALL)
        for match in matches:
            try:
                return json.loads(match)
            except json.JSONDecodeError:
                continue

        raise ValueError("未找到合法的 JSON 对象或数组")

    def _iter_note_candidates(self, node: Any) -> list[dict[str, Any]]:
        candidates: list[dict[str, Any]] = []

        def walk(value: Any) -> None:
            if isinstance(value, list):
                for item in value:
                    walk(item)
                return

            if not isinstance(value, dict):
                return

            if self._looks_like_note(value):
                candidates.append(value)

            for nested in value.values():
                if isinstance(nested, (list, dict)):
                    walk(nested)

        walk(node)
        return candidates

    def _looks_like_note(self, item: dict[str, Any]) -> bool:
        note_id = self._first_string(item, "note_id", "id")
        title = self._first_string(item, "title", "note_title", "display_title", "name")
        desc = self._first_string(item, "desc", "description", "content", "snippet")
        has_embedded_note = isinstance(item.get("note_card"), dict) or isinstance(item.get("note"), dict)
        return bool(note_id or title or desc or has_embedded_note)

    def _unwrap_note_candidate(self, item: dict[str, Any]) -> dict[str, Any]:
        unwrapped = dict(item)
        for key in ("note_card", "note"):
            nested = item.get(key)
            if isinstance(nested, dict):
                unwrapped = {**nested, **unwrapped}
        return unwrapped

    def _extract_author(self, item: dict[str, Any]) -> str:
        author = item.get("author")
        if isinstance(author, dict):
            return self._first_string(author, "nickname", "name", "display_name", "user_name")
        if isinstance(author, str):
            return author.strip()

        for key in ("user", "author_info", "blogger"):
            nested = item.get(key)
            if isinstance(nested, dict):
                result = self._first_string(nested, "nickname", "name", "display_name", "user_name")
                if result:
                    return result

        return self._first_string(item, "nickname", "user_name", "author_name")

    def _extract_tags(self, item: dict[str, Any]) -> list[str]:
        tags: list[str] = []
        for key in ("tags", "topics", "topic_list", "hash_tags"):
            value = item.get(key)
            if isinstance(value, list):
                for entry in value:
                    if isinstance(entry, str) and entry.strip():
                        tags.append(entry.strip())
                    elif isinstance(entry, dict):
                        label = self._first_string(entry, "name", "tag_name", "title")
                        if label:
                            tags.append(label)
        return list(dict.fromkeys(tags))

    def _extract_stats(self, item: dict[str, Any]) -> list[str]:
        labels = {
            "liked_count": "点赞",
            "like_count": "点赞",
            "collected_count": "收藏",
            "collect_count": "收藏",
            "comment_count": "评论",
            "share_count": "分享",
        }
        parts: list[str] = []
        for key, label in labels.items():
            value = item.get(key)
            count = self._parse_count(value)
            if count > 0:
                parts.append(f"{label} {int(count)}")
        return parts

    def _extract_cover_image(self, item: dict[str, Any]) -> str | None:
        for key in ("image_url", "cover_url", "note_cover", "cover"):
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return self._normalize_image_url(value.strip())
            if isinstance(value, dict):
                candidate = self._first_string(
                    value,
                    "url",
                    "default",
                    "url_default",
                    "url_pre",
                    "image_url",
                )
                if candidate:
                    return self._normalize_image_url(candidate)

        image_list = item.get("image_list")
        if isinstance(image_list, list):
            for image in image_list:
                if isinstance(image, str) and image.strip():
                    return self._normalize_image_url(image.strip())
                if isinstance(image, dict):
                    candidate = self._first_string(
                        image,
                        "url",
                        "image_url",
                        "default",
                        "url_default",
                        "url_pre",
                    )
                    if candidate:
                        return self._normalize_image_url(candidate)
        return None

    def _normalize_image_url(self, url: str) -> str:
        normalized = url.strip()
        if normalized.startswith("//"):
            return f"https:{normalized}"
        if normalized.startswith("http://"):
            return "https://" + normalized[len("http://"):]
        return normalized

    def _estimate_score(
        self,
        item: dict[str, Any],
        preferred_tags: set[str],
        tags: list[str],
    ) -> float:
        score = 7.0
        matched_count = len([tag for tag in tags if tag in preferred_tags])
        if matched_count:
            score += matched_count * 1.8
        engagement = max(
            self._parse_count(item.get("liked_count")),
            self._parse_count(item.get("like_count")),
            0.0,
        )
        if engagement > 0:
            score += min(math.log10(engagement + 1) * 1.2, 3.0)
        return round(score, 2)

    def _estimate_rating(self, item: dict[str, Any]) -> float:
        engagement = max(
            self._parse_count(item.get("liked_count")),
            self._parse_count(item.get("like_count")),
            0.0,
        )
        rating = 4.0 + min(math.log10(engagement + 1) * 0.18, 0.9)
        return round(rating, 1)

    def _parse_count(self, value: Any) -> float:
        if isinstance(value, (int, float)):
            return float(value)
        if not isinstance(value, str):
            return 0.0

        text = value.strip().lower()
        if not text:
            return 0.0

        multiplier = 1.0
        if text.endswith("万"):
            multiplier = 10000.0
            text = text[:-1]
        elif text.endswith("k"):
            multiplier = 1000.0
            text = text[:-1]

        match = re.search(r"\d+(\.\d+)?", text)
        if not match:
            return 0.0
        return float(match.group()) * multiplier

    def _stable_numeric_id(self, value: str) -> int:
        digest = hashlib.sha1(value.encode("utf-8")).hexdigest()
        return int(digest[:12], 16) % 2_000_000_000

    def _first_string(self, item: dict[str, Any], *keys: str) -> str:
        for key in keys:
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return ""


_xiaohongshu_search_service: XiaohongshuSearchService | None = None


def get_xiaohongshu_search_service() -> XiaohongshuSearchService:
    """获取小红书搜索服务单例。"""
    global _xiaohongshu_search_service
    if _xiaohongshu_search_service is None:
        _xiaohongshu_search_service = XiaohongshuSearchService()
    return _xiaohongshu_search_service
