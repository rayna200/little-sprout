from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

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
        timeout_seconds: int = 45,
    ) -> ProviderResult: ...


def _truncate(value: str, limit: int) -> str:
    value = value.strip()
    return value if len(value) <= limit else value[:limit]


class MockProvider:
    name = "mock"
    model = "mock-v1"

    def generate(
        self,
        payload: dict[str, Any],
        *,
        repair_errors: list[str] | None = None,
        timeout_seconds: int = 45,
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


class UnavailableProvider:
    """占位 provider：真实 DeepSeek 接入属于后续变更 add-deepseek-provider。"""

    name = "deepseek"
    model = "unconfigured"

    def generate(
        self,
        payload: dict[str, Any],
        *,
        repair_errors: list[str] | None = None,
        timeout_seconds: int = 45,
    ) -> ProviderResult:
        raise ProviderUnavailableError("DeepSeek provider 未在本变更中启用")


def create_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider == "mock":
        return MockProvider()
    return UnavailableProvider()
