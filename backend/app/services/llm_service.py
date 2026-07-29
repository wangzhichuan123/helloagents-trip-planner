"""LangChain ChatModel 封装，供 LangGraph 节点异步调用。"""

from collections.abc import AsyncIterator
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from ..config import get_settings


def _content_to_text(content: Any) -> str:
    """兼容字符串和新版 LangChain content blocks。"""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") in {"text", "output_text"}:
                parts.append(str(block.get("text") or ""))
        return "".join(parts)
    return str(content or "")


class LLMService:
    """兼容 OpenAI API 的异步流式模型服务。"""

    def __init__(self, model: ChatOpenAI | None = None) -> None:
        settings = get_settings()
        api_key = settings.llm_api_key or settings.openai_api_key
        base_url = settings.llm_base_url or settings.openai_base_url
        model_id = settings.llm_model_id or settings.openai_model

        self.model = model or ChatOpenAI(
            model=model_id,
            api_key=api_key,
            base_url=base_url,
            timeout=settings.llm_timeout,
            max_retries=2,
            temperature=0.2,
            streaming=True,
        )
        self.model_id = model_id

    async def astream_text(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> AsyncIterator[str]:
        """逐块返回模型文本，供 LangGraph 自定义流事件转发。"""
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        async for chunk in self.model.astream(messages):
            text = _content_to_text(chunk.content)
            if text:
                yield text


_llm_service: LLMService | None = None


def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
        print(f"✅ LangChain ChatModel 初始化成功，模型: {_llm_service.model_id}")
    return _llm_service


def reset_llm_service() -> None:
    """重置模型实例，供测试或配置热更新使用。"""
    global _llm_service
    _llm_service = None
