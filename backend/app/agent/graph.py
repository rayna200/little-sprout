from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.agent.provider import LLMProvider, ProviderTimeoutError, ProviderUnavailableError
from app.core.config import Settings
from app.gateway.errors import AppError
from app.services.content import ContentPack
from app.services.safety_engine import (
    ContentValidationError,
    review_safety,
    validate_content,
    validate_sources,
)

PROMPT_VERSION = "teacher_assistant_v1"
_PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / f"{PROMPT_VERSION}.txt"


def _load_prompt() -> str:
    try:
        return _PROMPT_PATH.read_text(encoding="utf-8")
    except OSError:
        return "teacher_assistant"


class GenerationState(TypedDict, total=False):
    class_id: str
    age_band: str
    theme: str
    materials: list[str]
    duration_minutes: int | None
    notes: str | None
    template: dict[str, Any]
    guidelines: list[dict[str, Any]]
    source_ids: list[str]
    prompt_version: str
    raw_response: str
    provider_meta: dict[str, Any]
    candidates: list[dict[str, Any]]
    validation_errors: list[str]
    repair_count: int
    meta: dict[str, Any]


def build_generation_graph(
    *,
    content_pack: ContentPack,
    provider: LLMProvider,
    settings: Settings,
) -> Any:
    prompt_text = _load_prompt()

    def normalize_input(state: GenerationState) -> dict[str, Any]:
        materials = [m.strip() for m in state.get("materials", []) if m.strip()]
        notes = (state.get("notes") or "").strip()
        return {
            "materials": materials,
            "notes": notes,
            "theme": state.get("theme", "").strip(),
            "prompt_version": PROMPT_VERSION,
            "repair_count": state.get("repair_count", 0),
        }

    def retrieve_grounding(state: GenerationState) -> dict[str, Any]:
        retrieval = content_pack.retrieve(
            state["age_band"], state["theme"], state.get("materials", [])
        )
        if retrieval is None:
            raise AppError(
                "THEME_AGE_NOT_SUPPORTED",
                "该主题在当前班级年龄段不可用",
                status_code=400,
            )
        return {
            "template": retrieval.template.model_dump(mode="json"),
            "guidelines": [
                guideline.model_dump(mode="json")
                for guideline in retrieval.guidelines
            ],
            "source_ids": list(retrieval.source_ids),
        }

    def generate_candidates(state: GenerationState) -> dict[str, Any]:
        age_band = state["age_band"]
        band_rules = content_pack.safety_rules.age_gate.bands[age_band]
        payload: dict[str, Any] = {
            "persona": "teacher_assistant",
            "system_prompt": prompt_text,
            "prompt_version": PROMPT_VERSION,
            "request": {
                "age_band": age_band,
                "theme": state["theme"],
                "materials": state.get("materials", []),
                "duration_minutes": state.get("duration_minutes"),
                "notes": state.get("notes") or "",
            },
            "grounding": {
                "template": state["template"],
                "guidelines": state.get("guidelines", []),
                "source_ids": state.get("source_ids", []),
            },
            "age_rules": band_rules.model_dump(mode="json"),
            "repair_errors": state.get("validation_errors") or [],
        }
        try:
            result = provider.generate(
                payload,
                repair_errors=state.get("validation_errors"),
                timeout_seconds=settings.llm_timeout_seconds,
            )
        except ProviderTimeoutError as exc:
            raise AppError("LLM_TIMEOUT", "模型调用超时，请稍后重试", status_code=504) from exc
        except ProviderUnavailableError as exc:
            raise AppError("LLM_UNAVAILABLE", "模型服务暂不可用", status_code=503) from exc
        except AppError:
            raise
        except Exception as exc:
            raise AppError("LLM_UNAVAILABLE", "模型服务暂不可用", status_code=503) from exc
        return {
            "raw_response": result.text,
            "provider_meta": {
                "provider": result.provider,
                "model": result.model,
                "latency_ms": result.latency_ms,
            },
        }

    def validate_schema(state: GenerationState) -> dict[str, Any]:
        errors: list[str] = []
        validated: list[dict[str, Any]] = []
        try:
            data = json.loads(state.get("raw_response", ""))
        except (ValueError, TypeError):
            data = None
            errors.append("模型输出不是合法 JSON")

        raw_candidates: Any = None
        if isinstance(data, dict):
            raw_candidates = data.get("candidates")
        if not isinstance(raw_candidates, list) or len(raw_candidates) != 3:
            errors.append("候选列表必须恰好包含 3 个候选")

        if isinstance(raw_candidates, list):
            for idx, raw_candidate in enumerate(raw_candidates):
                if not isinstance(raw_candidate, dict):
                    errors.append(f"candidate[{idx}] 必须为对象")
                    continue
                try:
                    content = validate_content(
                        raw_candidate, expected_age_band=state["age_band"]
                    )
                    validate_sources(content.sources, state.get("source_ids", []))
                except ContentValidationError as exc:
                    for error in exc.errors:
                        errors.append(
                            f"candidate[{idx}].{error['field']}: {error['message']}"
                        )
                else:
                    validated.append(content.model_dump(mode="json"))

        if not errors and len(validated) == 3:
            signatures = [
                (
                    tuple(candidate.get("steps", [])),
                    tuple(candidate.get("materials", [])),
                )
                for candidate in validated
            ]
            if len(set(signatures)) != 3:
                errors.append("3 个候选必须在步骤或材料组合上存在差异")

        if errors:
            repair_count = int(state.get("repair_count", 0))
            if repair_count < 1:
                return {
                    "validation_errors": errors,
                    "repair_count": repair_count + 1,
                    "candidates": [],
                }
            raise AppError(
                "SCHEMA_VALIDATION_FAILED",
                "模型输出未通过结构校验",
                details={"errors": errors},
                status_code=422,
            )

        return {"validation_errors": [], "candidates": validated}

    def route_after_validate(state: GenerationState) -> str:
        if state.get("validation_errors"):
            return "retry"
        return "ok"

    def safety_review_node(state: GenerationState) -> dict[str, Any]:
        reviewed: list[dict[str, Any]] = []
        for candidate in state.get("candidates", []):
            review = review_safety(candidate, state["age_band"], content_pack.safety_rules)
            item = dict(candidate)
            item["safety_review"] = review.to_schema().model_dump(mode="json")
            reviewed.append(item)
        return {"candidates": reviewed}

    def build_response(state: GenerationState) -> dict[str, Any]:
        provider_meta = state.get("provider_meta") or {}
        meta = {
            "provider": provider_meta.get("provider", provider.name),
            "model": provider_meta.get("model", "unknown"),
            "prompt_version": state.get("prompt_version", PROMPT_VERSION),
            "latency_ms": int(provider_meta.get("latency_ms", 0)),
            "repair_count": int(state.get("repair_count", 0)),
            "mock": provider.name == "mock",
        }
        return {"meta": meta}

    graph = StateGraph(GenerationState)
    graph.add_node("normalize_input", normalize_input)
    graph.add_node("retrieve_grounding", retrieve_grounding)
    graph.add_node("generate_candidates", generate_candidates)
    graph.add_node("validate_schema", validate_schema)
    graph.add_node("safety_review", safety_review_node)
    graph.add_node("build_response", build_response)

    graph.add_edge(START, "normalize_input")
    graph.add_edge("normalize_input", "retrieve_grounding")
    graph.add_edge("retrieve_grounding", "generate_candidates")
    graph.add_edge("generate_candidates", "validate_schema")
    graph.add_conditional_edges(
        "validate_schema",
        route_after_validate,
        {"retry": "generate_candidates", "ok": "safety_review"},
    )
    graph.add_edge("safety_review", "build_response")
    graph.add_edge("build_response", END)
    return graph.compile()
