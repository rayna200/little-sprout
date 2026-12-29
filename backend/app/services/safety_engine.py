from __future__ import annotations

from typing import Any, Iterable

from pydantic import BaseModel, ValidationError

from app.schemas.activity import ActivityContentIn, RuleHit, SafetyReviewOut
from app.services.content import RuleSpec, SafetyRulesConfig

NEGATION_MARKERS = ("不", "勿", "禁止", "避免", "远离", "严禁", "不得", "无", "没有")

ADULT_SEAL_MARKERS = ("封口", "封存", "固定", "不可拆", "不可拆卸", "封入")


class ContentValidationError(Exception):
    def __init__(self, errors: list[dict[str, str]]) -> None:
        super().__init__("内容校验失败")
        self.errors = errors


class SafetyReviewResult(BaseModel):
    status: str
    warnings: list[RuleHit]
    blocked_rules: list[RuleHit]
    engine_version: str

    def to_schema(self) -> SafetyReviewOut:
        return SafetyReviewOut(
            status=self.status,  # type: ignore[arg-type]
            warnings=self.warnings,
            blocked_rules=self.blocked_rules,
            engine_version=self.engine_version,
        )


def validate_content(
    raw: dict[str, Any], *, expected_age_band: str | None = None
) -> ActivityContentIn:
    if not isinstance(raw, dict):
        raise ContentValidationError(
            [{"field": "$", "message": "候选内容必须为 JSON 对象"}]
        )
    try:
        content = ActivityContentIn.model_validate(raw)
    except ValidationError as exc:
        errors: list[dict[str, str]] = []
        for item in exc.errors():
            loc = ".".join(str(part) for part in item.get("loc", ()))
            errors.append(
                {
                    "field": loc or "$",
                    "message": str(item.get("msg", "字段校验失败")),
                }
            )
        raise ContentValidationError(errors) from exc
    if expected_age_band is not None and content.age_band != expected_age_band:
        raise ContentValidationError(
            [
                {
                    "field": "age_band",
                    "message": f"age_band 必须等于班级年龄段 {expected_age_band}",
                }
            ]
        )
    return content


def validate_sources(sources: Iterable[str], allowed_source_ids: Iterable[str]) -> None:
    source_list = list(sources)
    allowed = set(allowed_source_ids)
    if not source_list:
        raise ContentValidationError(
            [{"field": "sources", "message": "sources 不能为空"}]
        )
    invalid = [source for source in source_list if source not in allowed]
    if invalid:
        raise ContentValidationError(
            [
                {
                    "field": "sources",
                    "message": "sources 包含未检索到的来源 ID: " + ", ".join(invalid),
                }
            ]
        )


def _fields(content: dict[str, Any]) -> list[tuple[str, str]]:
    result: list[tuple[str, str]] = [("title", str(content.get("title", "") or ""))]
    for key in ("materials", "steps", "safety_notes", "observation_indicators"):
        value = content.get(key, [])
        if isinstance(value, list):
            for idx, item in enumerate(value):
                result.append((f"{key}[{idx}]", str(item)))
        elif value is not None:
            result.append((key, str(value)))
    result.append(("home_extension", str(content.get("home_extension", "") or "")))
    return result


def _text_contains_keyword(text: str, keyword: str) -> bool:
    lowered = text.lower()
    needle = keyword.lower()
    if not needle:
        return False
    start = 0
    while True:
        idx = lowered.find(needle, start)
        if idx < 0:
            return False
        prefix = lowered[max(0, idx - 8) : idx]
        if not any(marker in prefix for marker in NEGATION_MARKERS):
            return True
        start = idx + max(1, len(needle))


def _first_keyword_hit(
    keywords: Iterable[str], fields: list[tuple[str, str]]
) -> str | None:
    for _, text in fields:
        for keyword in keywords:
            if _text_contains_keyword(text, keyword):
                return keyword
    return None


def review_safety(
    content: ActivityContentIn | dict[str, Any],
    age_band: str,
    rules: SafetyRulesConfig,
) -> SafetyReviewResult:
    data = (
        content.model_dump()
        if isinstance(content, ActivityContentIn)
        else dict(content)
    )
    fields = _fields(data)
    all_text = "\n".join(text for _, text in fields)

    blocked: dict[str, str] = {}
    warnings: dict[str, str] = {}

    def add_blocked(rule_id: str, message: str) -> None:
        blocked.setdefault(rule_id, message)

    def add_warning(rule_id: str, message: str) -> None:
        warnings.setdefault(rule_id, message)

    warning_by_id = {rule.id: rule for rule in rules.warnings}

    for rule in rules.hard_blocks:
        keyword = _first_keyword_hit(rule.keywords, fields)
        if keyword is None:
            continue
        if rule.id == "SR-04":
            if age_band == "3-4":
                add_blocked(rule.id, f"{rule.message}（命中：{keyword}）")
            else:
                has_adult = "成人" in all_text
                has_seal = any(marker in all_text for marker in ADULT_SEAL_MARKERS)
                if has_adult and has_seal:
                    w03 = warning_by_id.get("SR-W03")
                    message = (
                        w03.message
                        if w03
                        else "4–6 岁使用成人封存/固定的小颗粒材料，请确认不可拆卸、不入口"
                    )
                    add_warning("SR-W03", f"{message}（命中：{keyword}）")
                else:
                    add_blocked(rule.id, f"{rule.message}（命中：{keyword}）")
            continue
        add_blocked(rule.id, f"{rule.message}（命中：{keyword}）")

    band_rules = rules.age_gate.bands.get(age_band)
    if band_rules is not None:
        steps = data.get("steps")
        step_count = len(steps) if isinstance(steps, list) else 0
        if not (band_rules.min_steps <= step_count <= band_rules.max_steps):
            add_blocked(
                "AGE-01",
                f"年龄门：{age_band} 岁活动步骤数应为 {band_rules.min_steps}–{band_rules.max_steps} 步（当前 {step_count} 步）",
            )
        duration = data.get("duration_minutes")
        if isinstance(duration, int) and not (
            band_rules.min_minutes <= duration <= band_rules.max_minutes
        ):
            add_blocked(
                "AGE-02",
                f"年龄门：{age_band} 岁活动时长应为 {band_rules.min_minutes}–{band_rules.max_minutes} 分钟（当前 {duration} 分钟）",
            )
        extra_hit = _first_keyword_hit(band_rules.extra_blocked_keywords, fields)
        if extra_hit is not None:
            add_blocked(
                "AGE-03",
                f"年龄门：{age_band} 岁活动不适合出现“{extra_hit}”等抽象记录或超前要求",
            )

    age_global_hit = _first_keyword_hit(
        rules.age_gate.global_blocked_keywords, fields
    )
    if age_global_hit is not None:
        add_blocked(
            "AGE-04",
            f"年龄门：活动不得包含“{age_global_hit}”等精确称量、复杂变量或抽象符号要求",
        )

    for rule in rules.content_redlines:
        keyword = _first_keyword_hit(rule.keywords, fields)
        if keyword is not None:
            add_blocked(rule.id, f"{rule.message}（命中：{keyword}）")

    for rule in rules.warnings:
        if rule.id == "SR-W03":
            continue
        if rule.id == "SR-W05":
            steps = data.get("steps")
            step_count = len(steps) if isinstance(steps, list) else 0
            wait_hit = _first_keyword_hit(rule.keywords, fields)
            near_limit = band_rules is not None and step_count >= band_rules.max_steps
            if near_limit or wait_hit is not None:
                suffix = (
                    f"（命中：{wait_hit}）"
                    if wait_hit is not None
                    else f"（步骤数 {step_count}/{band_rules.max_steps}）"  # type: ignore[union-attr]
                )
                add_warning(rule.id, f"{rule.message}{suffix}")
            continue
        keyword = _first_keyword_hit(rule.keywords, fields)
        if keyword is not None:
            add_warning(rule.id, f"{rule.message}（命中：{keyword}）")

    blocked_hits = [
        RuleHit(rule_id=rule_id, message=blocked[rule_id]) for rule_id in sorted(blocked)
    ]
    warning_hits = [
        RuleHit(rule_id=rule_id, message=warnings[rule_id])
        for rule_id in sorted(warnings)
    ]
    return SafetyReviewResult(
        status="blocked" if blocked_hits else "passed",
        warnings=warning_hits,
        blocked_rules=blocked_hits,
        engine_version=rules.engine_version,
    )
