from __future__ import annotations
import json
import logging
from typing import Any
from openai import OpenAI, OpenAIError
from ..config import settings

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self):
        self.enabled = settings.has_llm
        self._client = None
        if self.enabled:
            self._client = OpenAI(
                api_key=settings.openai_api_key,
                base_url=settings.llm_base_url,
            )

    def json_call(self, system: str, user: str, *, max_tokens: int | None = None) -> dict[str, Any]:
        if not self.enabled or self._client is None:
            return {}
        try:
            resp = self._client.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                max_tokens=max_tokens or settings.llm_max_tokens,
                temperature=0.1,
                response_format={"type": "json_object"},
            )
            content = resp.choices[0].message.content or "{}"
            return json.loads(content)
        except (OpenAIError, json.JSONDecodeError) as exc:
            body = getattr(exc, "body", None)
            error = body.get("error", body) if isinstance(body, dict) else {}
            detail = error.get("message", str(exc)) if isinstance(error, dict) else str(exc)
            if settings.openai_api_key:
                detail = detail.replace(settings.openai_api_key, "[redacted]")
            logger.warning("LLM request failed; using local fallback: %s", detail)
            return {}

            ######## BRIGE BETWEEN LLM AND APPLICATION OF THAT 
            #the class handles API communication, configuration, 
            #JSON parsing and error handling internally. It is particularly useful in AI agents, RAG pipelines, information extraction and intent classification.