import json
from functools import lru_cache
from typing import Any

from app.config import settings
from app.utils.logger import get_logger


logger = get_logger(__name__)


@lru_cache(maxsize=1)
def _load_groq_llm():
    if settings.llm_provider.lower() != "groq" or not settings.groq_api_key:
        return None
    try:
        from langchain_groq import ChatGroq
    except ImportError:
        logger.warning("langchain-groq is not installed; using heuristic fallbacks")
        return None
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=0,
    )


def invoke_text(prompt: str) -> str | None:
    llm = _load_groq_llm()
    if llm is None:
        return None
    try:
        response = llm.invoke(prompt)
        return getattr(response, "content", str(response))
    except Exception as exc:  # pragma: no cover - external API
        logger.warning("LLM call failed, using fallback: %s", exc)
        return None


def invoke_json(prompt: str) -> dict[str, Any] | None:
    content = invoke_text(prompt)
    if not content:
        return None
    try:
        start = content.find("{")
        end = content.rfind("}") + 1
        return json.loads(content[start:end])
    except Exception as exc:
        logger.warning("LLM JSON parse failed, using fallback: %s", exc)
        return None

