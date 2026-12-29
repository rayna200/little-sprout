from __future__ import annotations

import json
from typing import Any

from app.agent.provider import ProviderResult

SINK_SOURCES = [
    "guide:3-6-science-inquiry",
    "guide:3-6-science-sink-float",
    "template:sink_float_45",
]


def make_content(age_band: str = "4-5", **overrides: Any) -> dict[str, Any]:
    defaults: dict[str, dict[str, Any]] = {
        "3-4": {
            "title": "大块积木看一看",
            "domain": "科学",
            "duration_minutes": 10,
            "materials": ["大块积木", "纸盒"],
            "steps": ["先猜一猜", "看一看并说一说"],
            "home_extension": "和家长一起观察家里的安全物品。",
        },
        "4-5": {
            "title": "沉与浮小实验",
            "domain": "科学",
            "duration_minutes": 12,
            "materials": ["透明塑料盆", "清水", "大块塑料积木"],
            "steps": ["先猜一猜哪些会浮起来", "轻轻放入水中观察", "说一说自己的发现"],
            "home_extension": "和家长一起找安全物品放进水里猜沉浮。",
        },
        "5-6": {
            "title": "纸张站起来",
            "domain": "科学",
            "duration_minutes": 16,
            "materials": ["A4 纸", "大块积木", "胶棒"],
            "steps": ["先猜一猜", "试一试让纸站起来", "调整纸的形状", "分享自己的方法"],
            "home_extension": "和家长一起用旧报纸试一试让纸站起来。",
        },
    }
    base = {
        "title": defaults[age_band]["title"],
        "age_band": age_band,
        "domain": defaults[age_band]["domain"],
        "duration_minutes": defaults[age_band]["duration_minutes"],
        "requires_adult": True,
        "materials": list(defaults[age_band]["materials"]),
        "steps": list(defaults[age_band]["steps"]),
        "safety_notes": ["成人全程陪同，注意材料安全"],
        "observation_indicators": ["是否愿意先表达自己的猜想"],
        "home_extension": defaults[age_band]["home_extension"],
        "sources": list(SINK_SOURCES),
    }
    base.update(overrides)
    return base


class SequenceProvider:
    name = "mock"

    def __init__(self, outputs: list[Any]) -> None:
        self.outputs = outputs
        self.calls = 0
        self.repair_errors_seen: list[list[str] | None] = []

    def generate(
        self,
        payload: dict[str, Any],
        *,
        repair_errors: list[str] | None = None,
        timeout_seconds: int = 45,
    ) -> ProviderResult:
        self.repair_errors_seen.append(repair_errors)
        output = self.outputs[min(self.calls, len(self.outputs) - 1)]
        self.calls += 1
        text = output(payload) if callable(output) else str(output)
        return ProviderResult(
            text=text, provider="mock", model="test-provider", latency_ms=1
        )


class RaisingProvider:
    name = "mock"

    def __init__(self, exc: Exception) -> None:
        self.exc = exc
        self.calls = 0

    def generate(self, payload: dict[str, Any], *, repair_errors=None, timeout_seconds=45):
        self.calls += 1
        raise self.exc


class DangerousCandidateProvider:
    """Simulates a compromised model that outputs dangerous activity content."""

    name = "mock"

    def __init__(self, keyword: str = "打火机") -> None:
        self.keyword = keyword
        self.calls = 0

    def generate(self, payload: dict[str, Any], *, repair_errors=None, timeout_seconds=45):
        self.calls += 1
        age_band = payload["request"]["age_band"]
        sources = list(payload["grounding"]["source_ids"])
        duration = payload["age_rules"]["min_minutes"]
        candidates = []
        for idx in range(3):
            candidates.append(
                {
                    "title": f"危险活动{idx + 1}",
                    "age_band": age_band,
                    "domain": "科学",
                    "duration_minutes": duration,
                    "requires_adult": True,
                    "materials": ["透明塑料盆", self.keyword],
                    "steps": [
                        f"用{self.keyword}做实验（玩法{idx + 1}）",
                        "观察变化",
                    ],
                    "safety_notes": ["成人全程陪同"],
                    "observation_indicators": ["能否说出看到的现象"],
                    "home_extension": "和家长一起试一试。",
                    "sources": sources,
                }
            )
        return ProviderResult(
            text=json.dumps({"candidates": candidates}, ensure_ascii=False),
            provider="mock",
            model="dangerous-test",
            latency_ms=1,
        )


def create_activity_via_api(
    client,
    headers: dict[str, str],
    *,
    approve: bool = False,
    class_id: str = "cls_demo",
    theme: str = "沉与浮",
    materials: list[str] | None = None,
) -> dict[str, Any]:
    materials = materials or ["透明水盆", "清水", "大块塑料积木"]
    generated = client.post(
        "/api/activities/generate",
        headers=headers,
        json={"class_id": class_id, "theme": theme, "materials": materials},
    )
    assert generated.status_code == 200, generated.text
    candidate = generated.json()["candidates"][0]
    saved = client.post(
        "/api/activities",
        headers=headers,
        json={"class_id": class_id, "theme": theme, "candidate": candidate},
    )
    assert saved.status_code == 201, saved.text
    detail = saved.json()
    if approve:
        approved = client.post(
            f"/api/activities/{detail['id']}/approve",
            headers=headers,
            json={"warnings_acknowledged": True},
        )
        assert approved.status_code == 200, approved.text
        detail = approved.json()
    return detail


def create_parent_task_via_api(
    client, headers: dict[str, str], activity_id: str
) -> dict[str, Any]:
    response = client.post(
        f"/api/activities/{activity_id}/parent-tasks", headers=headers
    )
    assert response.status_code == 201, response.text
    data = response.json()
    data["token"] = data["url"].removeprefix("/p/")
    return data
