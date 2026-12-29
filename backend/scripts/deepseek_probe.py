from __future__ import annotations

import argparse
import json
import time
from typing import Any

from app.agent.provider import (
    LLMProvider,
    ProviderTimeoutError,
    ProviderUnavailableError,
    create_provider,
)
from app.core.config import ConfigError, Settings, load_settings


def _sample_payload() -> dict[str, Any]:
    return {
        "persona": "teacher_assistant",
        "system_prompt": (
            "你是 LittleSprout 的教师助手。只输出 JSON 对象，包含 candidates 数组；"
            "不要输出 Markdown 或额外说明。"
        ),
        "prompt_version": "teacher_assistant_v1",
        "request": {
            "age_band": "4-5",
            "theme": "沉与浮",
            "materials": ["透明水盆", "清水", "大块塑料积木"],
            "duration_minutes": 12,
            "notes": "",
        },
        "grounding": {
            "template": {
                "title": "沉与浮小实验",
                "domain": "科学",
                "duration_minutes": 12,
                "materials": ["透明塑料盆", "清水", "大块塑料积木"],
                "steps": ["先猜一猜", "轻轻放入水中观察", "说一说自己的发现"],
                "safety_notes": ["成人全程陪同，水浅防滑"],
                "observation_indicators": ["是否先预测再操作"],
                "home_extension": "和家长一起观察安全物品的沉浮。",
            },
            "guidelines": [],
            "source_ids": ["template:sink_float_45"],
        },
        "age_rules": {
            "min_steps": 2,
            "max_steps": 3,
            "min_minutes": 10,
            "max_minutes": 15,
        },
        "repair_errors": [],
    }


def run_probe(
    settings: Settings,
    *,
    provider: LLMProvider | None = None,
) -> dict[str, Any]:
    if provider is None:
        if settings.llm_provider != "deepseek":
            raise ConfigError(
                "探针需要 LLM_PROVIDER=deepseek，并配置 LLM_BASE_URL/LLM_API_KEY/LLM_MODEL"
            )
        provider = create_provider(settings)
    started = time.perf_counter()
    try:
        result = provider.generate(
            _sample_payload(), timeout_seconds=settings.llm_timeout_seconds
        )
    except (ProviderTimeoutError, ProviderUnavailableError) as exc:
        return {
            "status": "error",
            "error_type": type(exc).__name__,
            "error": str(exc),
            "base_url": settings.llm_base_url,
            "configured_model": settings.llm_model,
            "latency_ms": max(0, int((time.perf_counter() - started) * 1000)),
        }
    json_ok = True
    try:
        json.loads(result.text)
    except (ValueError, TypeError):
        json_ok = False
    return {
        "status": "ok" if json_ok else "invalid_json",
        "base_url": settings.llm_base_url,
        "provider": result.provider,
        "model": result.model,
        "configured_model": settings.llm_model,
        "latency_ms": result.latency_ms,
        "json_ok": json_ok,
        "usage": result.usage,
        "response_chars": len(result.text),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="DeepSeek M0.5 probe")
    parser.parse_args(argv)
    try:
        settings = load_settings()
    except ConfigError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 2
    if settings.llm_provider != "deepseek":
        print(
            json.dumps(
                {
                    "status": "error",
                    "error": "请设置 LLM_PROVIDER=deepseek 并配置 LLM_API_KEY/LLM_MODEL 后再运行探针",
                },
                ensure_ascii=False,
            )
        )
        return 2
    summary = run_probe(settings)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary.get("status") == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
