"""Provider-agnostic OpenAI-compatible LLM client (Google Gemini or xAI Grok)."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from openai import OpenAI

from app.core.config import Settings

logger = logging.getLogger(__name__)

_JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.I)


class GrokClient:
    """Thin OpenAI-compatible LLM wrapper supporting Google Gemini and xAI Grok."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.provider = settings.active_llm_provider
        self.model_name = settings.active_llm_model
        self._client: OpenAI | None = None
        if settings.llm_available:
            self._client = OpenAI(
                api_key=settings.active_llm_api_key,
                base_url=settings.active_llm_base_url,
                timeout=45.0,
                max_retries=1,
            )
            logger.info(
                "LLM client initialized: provider=%s model=%s",
                self.provider,
                self.model_name,
            )

    @property
    def available(self) -> bool:
        return self._client is not None

    def chat(
        self,
        system: str,
        user: str,
        *,
        temperature: float = 0.25,
        json_mode: bool = False,
    ) -> str:
        if not self._client:
            return ""

        kwargs: dict[str, Any] = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "timeout": 45.0,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = self._client.chat.completions.create(**kwargs)
            return response.choices[0].message.content or ""
        except Exception as exc:
            logger.warning("LLM API call failed (%s / %s): %s", self.provider, self.model_name, exc)
            return ""

    def chat_json(self, system: str, user: str) -> dict[str, Any]:
        text = self.chat(system, user, temperature=0.1, json_mode=True)
        if not text:
            return {}
        cleaned = _JSON_FENCE_RE.sub("", text.strip()).strip()
        try:
            parsed = json.loads(cleaned)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON from LLM response")
            return {}
