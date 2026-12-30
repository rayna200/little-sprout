from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from app.core.config import Settings


class ProviderTimeoutError(Exception):
    pass


class ProviderUnavailableError(Exception):
    pass


@dataclass
class ProviderResult:
    text: str
    provider: str
    model: str
    latency_ms: int
    usage: dict[str, Any] = field(default_factory=dict)


class LLMProvider(Protocol):
    name: str

    def generate(
        self,
        payload: dict[str, Any],
        *,
        repair_errors: list[str] | None = None,
        timeout_seconds: int = 120,
    ) -> ProviderResult: ...


def _truncate(value: str, limit: int) -> str:
    value = value.strip()
    return value if len(value) <= limit else value[:limit]


def _strip_json_fence(text: str) -> str:
    value = text.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", value, flags=re.S | re.I)
    return match.group(1).strip() if match else value


class MockProvider:
    name = "mock"
    model = "mock-v1"

    def generate(
        self,
        payload: dict[str, Any],
        *,
        repair_errors: list[str] | None = None,
        timeout_seconds: int = 120,
    ) -> ProviderResult:
        started = time.perf_counter()
        template = payload["grounding"]["template"]
        age_band = payload["request"]["age_band"]
        source_ids = list(payload["grounding"]["source_ids"])
        age_rules = payload.get("age_rules") or {}

        duration = int(template["duration_minutes"])
        requested_duration = payload["request"].get("duration_minutes")
        min_minutes = int(age_rules.get("min_minutes", duration))
        max_minutes = int(age_rules.get("max_minutes", duration))
        if requested_duration is not None:
            duration = int(requested_duration)
        duration = max(min_minutes, min(max_minutes, duration))

        base_title = _truncate(str(template["title"]), 40)
        base_steps = [str(s) for s in template["steps"]]
        base_materials = [str(m) for m in template["materials"]]
        safety_notes = [str(s) for s in template["safety_notes"]]
        observation_indicators = [str(o) for o in template["observation_indicators"]]
        home_extension = str(template["home_extension"])
        domain = str(template["domain"])

        def candidate(
            title: str, materials: list[str], steps: list[str]
        ) -> dict[str, Any]:
            return {
                "title": _truncate(title, 40),
                "age_band": age_band,
                "domain": domain,
                "duration_minutes": duration,
                "requires_adult": True,
                "materials": materials[:8],
                "steps": steps[:6],
                "safety_notes": safety_notes,
                "observation_indicators": observation_indicators[:4],
                "home_extension": home_extension[:200],
                "sources": source_ids,
            }

        variant_two_steps = [
            _truncate(step + "，边做边说一说发现", 80) for step in base_steps
        ]
        variant_three_steps = [
            _truncate(step + "，再试一试并分享", 80) for step in base_steps
        ]
        variant_three_materials = list(base_materials)
        for extra_material in ("透明塑料杯", "大块积木", "白色卡纸", "木块"):
            if (
                extra_material not in variant_three_materials
                and len(variant_three_materials) < 8
            ):
                variant_three_materials.append(extra_material)
                break

        candidates = [
            candidate(base_title, list(base_materials), list(base_steps)),
            candidate(f"{base_title}·玩法二", list(base_materials), variant_two_steps),
            candidate(
                f"{base_title}·玩法三",
                variant_three_materials,
                variant_three_steps,
            ),
        ]

        elapsed_ms = max(0, int((time.perf_counter() - started) * 1000))
        return ProviderResult(
            text=json.dumps({"candidates": candidates}, ensure_ascii=False),
            provider=self.name,
            model=self.model,
            latency_ms=elapsed_ms,
            usage={},
        )


class DeepSeekProvider:
    """DeepSeek V4 Pro via OpenAI-compatible /chat/completions (httpx)."""

    name = "deepseek"

    def __init__(
        self, settings: Settings, *, http_client: httpx.Client | None = None
    ) -> None:
        self.settings = settings
        self.model = settings.llm_model
        self._http_client = http_client

    def generate(
        self,
        payload: dict[str, Any],
        *,
        repair_errors: list[str] | None = None,
        timeout_seconds: int = 120,
    ) -> ProviderResult:
        started = time.perf_counter()
        system_prompt = str(payload.get("system_prompt") or "teacher_assistant")
        user_payload = {
            key: value
            for key, value in payload.items()
            if key != "system_prompt"
        }
        if repair_errors is not None:
            user_payload["repair_errors"] = list(repair_errors)
        body: dict[str, Any] = {
            "model": self.settings.llm_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": json.dumps(user_payload, ensure_ascii=False),
                },
            ],
            "temperature": 0.2,
            "max_tokens": self.settings.llm_max_output_tokens,
            "stream": False,
        }
        if self.settings.llm_json_mode:
            body["response_format"] = {"type": "json_object"}

        url = self.settings.llm_base_url.rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.llm_api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        try:
            if self._http_client is not None:
                response = self._http_client.post(
                    url, json=body, headers=headers, timeout=timeout_seconds
                )
            else:
                with httpx.Client(timeout=timeout_seconds) as client:
                    response = client.post(url, json=body, headers=headers)
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError("DeepSeek 请求超时") from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError("DeepSeek 请求失败") from exc

        if response.status_code < 200 or response.status_code >= 300:
            raise ProviderUnavailableError(
                f"DeepSeek API 返回 HTTP {response.status_code}"
            )
        try:
            data = response.json()
        except ValueError as exc:
            raise ProviderUnavailableError("DeepSeek 响应不是合法 JSON") from exc
        if not isinstance(data, dict):
            raise ProviderUnavailableError("DeepSeek 响应格式异常")

        content: str | None = None
        choices = data.get("choices")
        if isinstance(choices, list) and choices:
            first = choices[0]
            if isinstance(first, dict):
                message = first.get("message")
                if isinstance(message, dict) and isinstance(
                    message.get("content"), str
                ):
                    content = message["content"]
        if content is None:
            raise ProviderUnavailableError(
                "DeepSeek 响应缺少 choices[0].message.content"
            )
        model = data.get("model")
        if not isinstance(model, str) or not model.strip():
            model = self.settings.llm_model
        usage = data.get("usage")
        if not isinstance(usage, dict):
            usage = {}
        elapsed_ms = max(0, int((time.perf_counter() - started) * 1000))
        return ProviderResult(
            text=_strip_json_fence(content),
            provider=self.name,
            model=model,
            latency_ms=elapsed_ms,
            usage=usage,
        )


def create_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider == "mock":
        return MockProvider()
    return DeepSeekProvider(settings)
