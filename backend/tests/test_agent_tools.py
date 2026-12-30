from __future__ import annotations

import json

import pytest

from app.agent.tools import ToolError, ToolRegistry
from app.services.content import load_content
from tests.conftest import CONTENT_DIR
from tests.helpers import make_content

EXPECTED_TOOLS = [
    "check_safety_rules",
    "get_age_gate_rules",
    "search_activity_templates",
    "search_guideline_excerpts",
    "validate_activity_candidate",
]


def _registry() -> ToolRegistry:
    return ToolRegistry(load_content(CONTENT_DIR))


def test_tool_registry_whitelist_and_tool_contracts():
    registry = _registry()
    assert registry.tool_names == EXPECTED_TOOLS
    trace: list[dict] = []
    with pytest.raises(ToolError):
        registry.invoke("external_web_search", trace)
    assert trace == []

    template_result = registry.invoke(
        "search_activity_templates",
        trace,
        age_band="4-5",
        theme="沉与浮",
        materials=["透明水盆", "清水", "大块塑料积木"],
    )
    assert template_result["template"]["id"] == "sink_float_45"
    assert trace[-1]["name"] == "search_activity_templates"
    assert trace[-1]["status"] == "ok"
    assert isinstance(trace[-1]["latency_ms"], int)

    missing_template = registry.invoke(
        "search_activity_templates",
        trace,
        age_band="3-4",
        theme="光与透明",
        materials=[],
    )
    assert missing_template["template"] is None

    guideline_result = registry.invoke(
        "search_guideline_excerpts",
        trace,
        age_band="4-5",
        theme="沉与浮",
    )
    assert guideline_result["guidelines"]
    assert guideline_result["source_ids"] == sorted(
        guideline_result["source_ids"]
    )
    assert all(
        source_id.startswith("guide:")
        for source_id in guideline_result["source_ids"]
    )

    rules_result = registry.invoke(
        "get_age_gate_rules", trace, age_band="4-5"
    )
    assert rules_result["rules"]["min_steps"] >= 1
    with pytest.raises(ToolError):
        registry.invoke("get_age_gate_rules", trace, age_band="9-9")
    assert trace[-1]["name"] == "get_age_gate_rules"
    assert trace[-1]["status"] == "error"

    allowed_sources = sorted(
        {
            "template:sink_float_45",
            *guideline_result["source_ids"],
        }
    )
    valid = registry.invoke(
        "validate_activity_candidate",
        trace,
        raw_candidate=make_content(),
        age_band="4-5",
        allowed_source_ids=allowed_sources,
    )
    assert valid["ok"] is True
    assert valid["content"]["title"] == "沉与浮小实验"
    invalid = registry.invoke(
        "validate_activity_candidate",
        trace,
        raw_candidate=make_content(age_band="3-4"),
        age_band="4-5",
        allowed_source_ids=allowed_sources,
    )
    assert invalid["ok"] is False
    assert invalid["errors"]
    assert trace[-1]["status"] == "invalid"

    safety = registry.invoke(
        "check_safety_rules",
        trace,
        candidate=valid["content"],
        age_band="4-5",
    )
    assert safety["review"]["status"] in {"passed", "blocked"}
    assert safety["review"]["engine_version"] == "safety-rules-v0.1"


def test_generation_meta_records_tool_calls(client, teacher_headers):
    response = client.post(
        "/api/activities/generate",
        headers=teacher_headers,
        json={
            "class_id": "cls_demo",
            "theme": "沉与浮",
            "materials": ["透明水盆", "清水", "大块塑料积木"],
            "duration_minutes": 12,
            "notes": "工具调用痕迹测试",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["candidates"]) == 3
    tool_calls = body["meta"]["tool_calls"]
    assert [call["name"] for call in tool_calls] == [
        "search_activity_templates",
        "search_guideline_excerpts",
        "get_age_gate_rules",
        "validate_activity_candidate",
        "validate_activity_candidate",
        "validate_activity_candidate",
        "check_safety_rules",
        "check_safety_rules",
        "check_safety_rules",
    ]
    assert all(call["status"] == "ok" for call in tool_calls)
    assert all(
        set(call) == {"name", "status", "latency_ms"} for call in tool_calls
    )
    dumped = json.dumps(tool_calls, ensure_ascii=False)
    assert "工具调用痕迹测试" not in dumped
    assert "透明水盆" not in dumped
    assert "SYSTEM" not in dumped
    assert all(
        candidate["safety_review"]["status"] == "passed"
        for candidate in body["candidates"]
    )
