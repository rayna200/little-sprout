from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator


class ContentLoadError(RuntimeError):
    """Raised when the read-only content package is missing or invalid."""


AgeBand = Literal["3-4", "4-5", "5-6"]
Domain = Literal["科学", "健康", "语言", "社会", "艺术"]


class RuleSpec(BaseModel):
    id: str
    name: str | None = None
    message: str
    keywords: list[str] = Field(default_factory=list)


class AgeBandRules(BaseModel):
    min_steps: int
    max_steps: int
    min_minutes: int
    max_minutes: int
    extra_blocked_keywords: list[str] = Field(default_factory=list)


class AgeGateConfig(BaseModel):
    global_blocked_keywords: list[str] = Field(default_factory=list)
    bands: dict[str, AgeBandRules]


class SafetyRulesConfig(BaseModel):
    engine_version: str
    hard_blocks: list[RuleSpec]
    warnings: list[RuleSpec]
    age_gate: AgeGateConfig
    content_redlines: list[RuleSpec]

    @model_validator(mode="after")
    def _validate_rule_sets(self) -> "SafetyRulesConfig":
        if not self.engine_version.strip():
            raise ValueError("engine_version 不能为空")
        expected_hard = {f"SR-{i:02d}" for i in range(1, 13)}
        hard_ids = [r.id for r in self.hard_blocks]
        if len(hard_ids) != 12 or set(hard_ids) != expected_hard:
            raise ValueError("hard_blocks 必须且仅包含 SR-01~SR-12")
        expected_warn = {f"SR-W{i:02d}" for i in range(1, 7)}
        warn_ids = [r.id for r in self.warnings]
        if len(warn_ids) != 6 or set(warn_ids) != expected_warn:
            raise ValueError("warnings 必须且仅包含 SR-W01~SR-W06")
        if set(self.age_gate.bands) != {"3-4", "4-5", "5-6"}:
            raise ValueError("age_gate.bands 必须包含 3-4、4-5、5-6")
        redline_ids = [r.id for r in self.content_redlines]
        if not redline_ids or len(redline_ids) != len(set(redline_ids)):
            raise ValueError("content_redlines 必须非空且 id 唯一")
        for rule in [*self.hard_blocks, *self.content_redlines]:
            if not rule.keywords:
                raise ValueError(f"{rule.id} 缺少 keywords")
        for rule in self.warnings:
            if rule.id != "SR-W03" and not rule.keywords:
                raise ValueError(f"{rule.id} 缺少 keywords")
        return self


class GuidelineExcerpt(BaseModel):
    id: str
    title: str
    issuer: str
    year: int
    document_no: str
    excerpt: str
    tags: list[str]
    url: str = ""
    license_note: str

    @property
    def source_id(self) -> str:
        return f"guide:{self.id}"

    @field_validator("id", "title", "issuer", "document_no", "excerpt", "license_note")
    @classmethod
    def _non_empty(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("不能为空")
        return text

    @field_validator("tags")
    @classmethod
    def _tags_valid(cls, value: list[str]) -> list[str]:
        if not value or any(not tag.strip() for tag in value):
            raise ValueError("tags 必须为非空字符串列表")
        return [tag.strip() for tag in value]


class ActivityTemplate(BaseModel):
    id: str
    title: str = Field(min_length=1, max_length=40)
    theme: str
    age_bands: list[AgeBand]
    domain: Domain
    duration_minutes: int = Field(ge=5, le=30)
    requires_adult: bool
    materials: list[str] = Field(min_length=1, max_length=8)
    steps: list[str] = Field(min_length=1, max_length=6)
    safety_notes: list[str] = Field(min_length=1)
    observation_indicators: list[str] = Field(min_length=1, max_length=4)
    home_extension: str = Field(max_length=200)
    safety_rule_refs: list[str]
    source_ids: list[str]
    version: int = Field(ge=1)
    status: Literal["draft", "reviewed"]

    @field_validator("requires_adult")
    @classmethod
    def _adult_required(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError("requires_adult 必须为 true")
        return value

    @field_validator("age_bands")
    @classmethod
    def _single_age_band(cls, value: list[str]) -> list[str]:
        if len(value) != 1:
            raise ValueError("P0 模板只能绑定一个 age_band")
        return value

    @field_validator("materials")
    @classmethod
    def _materials_length(cls, value: list[str]) -> list[str]:
        for item in value:
            if not item.strip() or len(item) > 40:
                raise ValueError("materials 每项须非空且不超过 40 字")
        return value

    @field_validator("steps")
    @classmethod
    def _steps_length(cls, value: list[str]) -> list[str]:
        for item in value:
            if not item.strip() or len(item) > 80:
                raise ValueError("steps 每步须非空且不超过 80 字")
        return value

    @field_validator("safety_notes", "observation_indicators")
    @classmethod
    def _non_empty_items(cls, value: list[str]) -> list[str]:
        if any(not item.strip() for item in value):
            raise ValueError("列表项不能为空")
        return value

    @field_validator("safety_rule_refs")
    @classmethod
    def _rule_ref_format(cls, value: list[str]) -> list[str]:
        pattern = re.compile(r"^SR-(W)?\d{2}$")
        for ref in value:
            if not pattern.match(ref):
                raise ValueError(f"无效的安全规则引用: {ref}")
        return value

    @field_validator("source_ids")
    @classmethod
    def _source_ids_valid(cls, value: list[str]) -> list[str]:
        if not value or len(value) != len(set(value)):
            raise ValueError("source_ids 必须非空且不重复")
        for source_id in value:
            if not (source_id.startswith("template:") or source_id.startswith("guide:")):
                raise ValueError(f"无效的来源 ID: {source_id}")
        return value

    @property
    def age_band(self) -> str:
        return self.age_bands[0]

    @property
    def source_id(self) -> str:
        return f"template:{self.id}"


class RetrievalResult(BaseModel):
    template: ActivityTemplate
    guidelines: list[GuidelineExcerpt]
    source_ids: list[str]
    age_band: str
    theme: str


class ContentPack(BaseModel):
    content_version: str
    templates: dict[str, ActivityTemplate]
    guidelines: dict[str, GuidelineExcerpt]
    safety_rules: SafetyRulesConfig

    def is_theme_age_supported(self, age_band: str, theme: str) -> bool:
        return any(
            t.theme == theme and age_band in t.age_bands
            for t in self.templates.values()
        )

    def retrieve(
        self, age_band: str, theme: str, materials: list[str] | None = None
    ) -> RetrievalResult | None:
        requested = [m.strip().lower() for m in (materials or []) if m and m.strip()]
        candidates = [
            t
            for t in self.templates.values()
            if t.theme == theme and age_band in t.age_bands
        ]
        if not candidates:
            return None

        def _overlap(template: ActivityTemplate) -> int:
            haystack = " ".join(template.materials).lower()
            return sum(1 for item in requested if item and (item in haystack or haystack in item))

        template = sorted(candidates, key=lambda t: (-_overlap(t), t.id))[0]

        guidelines = [
            g
            for g in self.guidelines.values()
            if age_band in g.tags and (theme in g.tags or "探究" in g.tags)
        ]
        guidelines.sort(key=lambda g: g.source_id)
        source_ids = sorted({template.source_id, *(g.source_id for g in guidelines)})
        return RetrievalResult(
            template=template,
            guidelines=guidelines,
            source_ids=source_ids,
            age_band=age_band,
            theme=theme,
        )


EXPECTED_P0_PAIRS: set[tuple[str, str]] = {
    ("3-4", "沉与浮"),
    ("3-4", "影子变变变"),
    ("3-4", "声音从哪里来"),
    ("3-4", "颜色变变变"),
    ("4-5", "沉与浮"),
    ("4-5", "影子变变变"),
    ("4-5", "磁铁吸什么"),
    ("4-5", "种子发芽"),
    ("5-6", "磁铁吸什么"),
    ("5-6", "种子发芽"),
    ("5-6", "纸张站起来"),
    ("5-6", "光与透明"),
}


def _load_yaml(path: Path) -> object:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ContentLoadError(f"缺少内容文件: {path}") from exc
    except yaml.YAMLError as exc:
        raise ContentLoadError(f"YAML 解析失败: {path}: {exc}") from exc
    except OSError as exc:
        raise ContentLoadError(f"无法读取内容文件: {path}: {exc}") from exc


def _load_safety_rules(path: Path) -> SafetyRulesConfig:
    raw = _load_yaml(path)
    if not isinstance(raw, dict):
        raise ContentLoadError(f"安全规则文件格式非法: {path}")
    try:
        return SafetyRulesConfig.model_validate(raw)
    except ValidationError as exc:
        raise ContentLoadError(f"安全规则校验失败: {path}: {exc}") from exc


def _parse_frontmatter(path: Path) -> tuple[dict[str, object], str]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ContentLoadError(f"无法读取指南摘录: {path}: {exc}") from exc
    if not text.startswith("---"):
        raise ContentLoadError(f"指南摘录缺少 YAML frontmatter: {path}")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ContentLoadError(f"指南摘录 frontmatter 格式非法: {path}")
    try:
        meta = yaml.safe_load(parts[1])
    except yaml.YAMLError as exc:
        raise ContentLoadError(f"指南摘录 frontmatter YAML 非法: {path}: {exc}") from exc
    if not isinstance(meta, dict):
        raise ContentLoadError(f"指南摘录 frontmatter 必须为对象: {path}")
    return meta, parts[2].strip()


def _load_guidelines(directory: Path) -> dict[str, GuidelineExcerpt]:
    if not directory.is_dir():
        raise ContentLoadError(f"缺少指南摘录目录: {directory}")
    files = sorted(
        path for path in directory.glob("*.md") if path.name.lower() != "readme.md"
    )
    if not files:
        raise ContentLoadError(f"指南摘录目录为空: {directory}")
    guidelines: dict[str, GuidelineExcerpt] = {}
    for path in files:
        meta, body = _parse_frontmatter(path)
        data = dict(meta)
        data["excerpt"] = body
        try:
            guideline = GuidelineExcerpt.model_validate(data)
        except ValidationError as exc:
            raise ContentLoadError(f"指南摘录校验失败: {path}: {exc}") from exc
        if guideline.id in guidelines:
            raise ContentLoadError(f"指南摘录 id 重复: {guideline.id}")
        if len(guideline.excerpt) > 1200:
            raise ContentLoadError(f"指南摘录过长（应仅短摘录）: {path}")
        guidelines[guideline.id] = guideline
    if not 3 <= len(guidelines) <= 5:
        raise ContentLoadError("P0 指南短摘录数量应为 3–5 条")
    return guidelines


def _load_templates(
    path: Path, safety_rules: SafetyRulesConfig
) -> tuple[str, dict[str, ActivityTemplate]]:
    raw = _load_yaml(path)
    if not isinstance(raw, dict) or not isinstance(raw.get("templates"), list):
        raise ContentLoadError(f"活动模板文件格式非法: {path}")
    version = raw.get("version", 1)
    content_version = f"content-v{version}"
    templates: dict[str, ActivityTemplate] = {}
    all_rule_ids = {
        r.id for r in safety_rules.hard_blocks
    } | {r.id for r in safety_rules.warnings}
    for item in raw["templates"]:
        if not isinstance(item, dict):
            raise ContentLoadError(f"活动模板条目格式非法: {path}")
        try:
            template = ActivityTemplate.model_validate(item)
        except ValidationError as exc:
            raise ContentLoadError(f"活动模板校验失败: {item.get('id')}: {exc}") from exc
        if template.id in templates:
            raise ContentLoadError(f"活动模板 id 重复: {template.id}")
        if template.status != "draft":
            raise ContentLoadError(f"P0 模板必须为 draft 状态: {template.id}")
        missing_rules = [ref for ref in template.safety_rule_refs if ref not in all_rule_ids]
        if missing_rules:
            raise ContentLoadError(
                f"活动模板 {template.id} 引用了不存在的安全规则: {missing_rules}"
            )
        band_rules = safety_rules.age_gate.bands[template.age_band]
        if not (band_rules.min_steps <= len(template.steps) <= band_rules.max_steps):
            raise ContentLoadError(
                f"活动模板 {template.id} 步骤数不符合年龄段 {template.age_band} 的年龄门"
            )
        if not (
            band_rules.min_minutes
            <= template.duration_minutes
            <= band_rules.max_minutes
        ):
            raise ContentLoadError(
                f"活动模板 {template.id} 时长不符合年龄段 {template.age_band} 的年龄门"
            )
        templates[template.id] = template

    if len(templates) != 12:
        raise ContentLoadError(f"P0 必须恰有 12 个模板，当前 {len(templates)} 个")
    pairs = {(t.age_band, t.theme) for t in templates.values()}
    missing_pairs = EXPECTED_P0_PAIRS - pairs
    if missing_pairs:
        raise ContentLoadError(f"P0 模板矩阵缺少: {sorted(missing_pairs)}")
    extra_pairs = pairs - EXPECTED_P0_PAIRS
    if extra_pairs:
        raise ContentLoadError(f"P0 模板矩阵包含未开放组合: {sorted(extra_pairs)}")
    if len(pairs) != len(templates):
        raise ContentLoadError("P0 模板矩阵存在重复的 theme × age_band 组合")
    return content_version, templates


def _validate_sources_and_retrieval(
    templates: dict[str, ActivityTemplate],
    guidelines: dict[str, GuidelineExcerpt],
) -> None:
    guideline_source_ids = {g.source_id for g in guidelines.values()}
    for template in templates.values():
        own_source_id = template.source_id
        if own_source_id not in template.source_ids:
            raise ContentLoadError(f"活动模板 {template.id} 的 source_ids 缺少自身来源 ID")
        for source_id in template.source_ids:
            if source_id == own_source_id:
                continue
            if source_id.startswith("guide:") and source_id not in guideline_source_ids:
                raise ContentLoadError(
                    f"活动模板 {template.id} 引用了不存在的指南来源: {source_id}"
                )
            if source_id.startswith("template:"):
                raise ContentLoadError(
                    f"活动模板 {template.id} 不应引用其他模板来源: {source_id}"
                )
        expected = {
            template.source_id,
            *(
                g.source_id
                for g in guidelines.values()
                if template.age_band in g.tags
                and (template.theme in g.tags or "探究" in g.tags)
            ),
        }
        if set(template.source_ids) != expected:
            raise ContentLoadError(
                f"活动模板 {template.id} 的 source_ids 与确定性检索结果不一致"
            )


def load_content(content_dir: str | Path) -> ContentPack:
    root = Path(content_dir)
    if not root.is_dir():
        raise ContentLoadError(f"内容目录不存在: {root}")

    safety_rules = _load_safety_rules(root / "safety_rules.yaml")
    guidelines = _load_guidelines(root / "guidelines")
    content_version, templates = _load_templates(
        root / "templates" / "activity_templates.yaml", safety_rules
    )
    _validate_sources_and_retrieval(templates, guidelines)
    return ContentPack(
        content_version=content_version,
        templates=templates,
        guidelines=guidelines,
        safety_rules=safety_rules,
    )
