from __future__ import annotations

import time
from typing import Any, Callable

from app.services.content import ContentPack
from app.services.safety_engine import (
    ContentValidationError,
    review_safety,
    validate_content,
    validate_sources,
)


class ToolError(RuntimeError):
    """Raised when an unknown or invalid tool invocation is attempted."""


class ToolRegistry:
    """Whitelisted server-side tools invoked by the fixed generation graph.

    The model never selects or calls tools directly; deterministic graph nodes
    invoke only registered tools for retrieval, validation, and safety review.
    """

    def __init__(self, content_pack: ContentPack) -> None:
        self._content_pack = content_pack
        self._tools: dict[str, Callable[..., dict[str, Any]]] = {
            "search_activity_templates": self._search_activity_templates,
            "search_guideline_excerpts": self._search_guideline_excerpts,
            "get_age_gate_rules": self._get_age_gate_rules,
            "validate_activity_candidate": self._validate_activity_candidate,
            "check_safety_rules": self._check_safety_rules,
        }

    @property
    def tool_names(self) -> list[str]:
        return sorted(self._tools)

    def invoke(
        self,
        name: str,
        trace: list[dict[str, Any]],
        /,
        **kwargs: Any,
    ) -> dict[str, Any]:
        tool = self._tools.get(name)
        if tool is None:
            raise ToolError(f"未注册的工具: {name}")
        started = time.perf_counter()
        status = "ok"
        try:
            result = tool(**kwargs)
            if isinstance(result, dict) and result.get("ok") is False:
                status = "invalid"
            return result
        except Exception:
            status = "error"
            raise
        finally:
            trace.append(
                {
                    "name": name,
                    "status": status,
                    "latency_ms": max(
                        0, int((time.perf_counter() - started) * 1000)
                    ),
                }
            )

    def _search_activity_templates(
        self, *, age_band: str, theme: str, materials: list[str]
    ) -> dict[str, Any]:
        retrieval = self._content_pack.retrieve(age_band, theme, materials)
        if retrieval is None:
            return {"template": None}
        return {"template": retrieval.template.model_dump(mode="json")}

    def _search_guideline_excerpts(
        self, *, age_band: str, theme: str
    ) -> dict[str, Any]:
        retrieval = self._content_pack.retrieve(age_band, theme, [])
        guidelines = retrieval.guidelines if retrieval is not None else []
        return {
            "guidelines": [
                guideline.model_dump(mode="json") for guideline in guidelines
            ],
            "source_ids": sorted(guideline.source_id for guideline in guidelines),
        }

    def _get_age_gate_rules(self, *, age_band: str) -> dict[str, Any]:
        rules = self._content_pack.safety_rules.age_gate.bands.get(age_band)
        if rules is None:
            raise ToolError(f"未知年龄段: {age_band}")
        return {"rules": rules.model_dump(mode="json")}

    def _validate_activity_candidate(
        self,
        *,
        raw_candidate: Any,
        age_band: str,
        allowed_source_ids: list[str],
    ) -> dict[str, Any]:
        try:
            content = validate_content(
                raw_candidate, expected_age_band=age_band
            )
            validate_sources(content.sources, allowed_source_ids)
        except ContentValidationError as exc:
            return {"ok": False, "content": None, "errors": exc.errors}
        return {
            "ok": True,
            "content": content.model_dump(mode="json"),
            "errors": [],
        }

    def _check_safety_rules(
        self, *, candidate: dict[str, Any], age_band: str
    ) -> dict[str, Any]:
        review = review_safety(
            candidate, age_band, self._content_pack.safety_rules
        )
        return {"review": review.to_schema().model_dump(mode="json")}
