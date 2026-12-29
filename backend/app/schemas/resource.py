from __future__ import annotations

from typing import Any, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.activity import AgeBand

ResourceCategory = Literal["guideline_excerpt", "activity_template", "reference"]
ResourceStatus = Literal["draft", "reviewed", "archived"]


def _clean_title(value: str) -> str:
    text = value.strip()
    if not text:
        raise ValueError("title 不能为空")
    if len(text) > 200:
        raise ValueError("title 不能超过 200 字")
    return text


def _clean_url(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    if len(text) > 500:
        raise ValueError("url 不能超过 500 字")
    parsed = urlsplit(text)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("url 必须是合法的 http/https 地址")
    return text


def _clean_tags(value: list[str]) -> list[str]:
    if len(value) > 20:
        raise ValueError("tags 最多 20 项")
    cleaned: list[str] = []
    for item in value:
        text = item.strip()
        if not text:
            raise ValueError("tags 不能包含空项")
        if len(text) > 30:
            raise ValueError("单个 tag 不能超过 30 字")
        cleaned.append(text)
    return cleaned


class ResourceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: ResourceCategory
    title: str
    summary: str | None = None
    body: str | None = None
    url: str | None = None
    age_band: AgeBand | None = None
    theme: str | None = None
    tags: list[str] = Field(default_factory=list)
    source_note: str | None = None

    @field_validator("title")
    @classmethod
    def _title(cls, value: str) -> str:
        return _clean_title(value)

    @field_validator("summary")
    @classmethod
    def _summary(cls, value: str | None) -> str | None:
        if value is not None and len(value) > 500:
            raise ValueError("summary 不能超过 500 字")
        return value

    @field_validator("body")
    @classmethod
    def _body(cls, value: str | None) -> str | None:
        if value is not None and len(value) > 5000:
            raise ValueError("body 不能超过 5000 字")
        return value

    @field_validator("url")
    @classmethod
    def _url(cls, value: str | None) -> str | None:
        return _clean_url(value)

    @field_validator("theme")
    @classmethod
    def _theme(cls, value: str | None) -> str | None:
        if value is not None and len(value) > 50:
            raise ValueError("theme 不能超过 50 字")
        return value

    @field_validator("tags")
    @classmethod
    def _tags(cls, value: list[str]) -> list[str]:
        return _clean_tags(value)

    @field_validator("source_note")
    @classmethod
    def _source_note(cls, value: str | None) -> str | None:
        if value is not None and len(value) > 500:
            raise ValueError("source_note 不能超过 500 字")
        return value

    @model_validator(mode="after")
    def _category_content_rule(self) -> "ResourceCreate":
        has_body = bool(self.body and self.body.strip())
        has_url = bool(self.url and self.url.strip())
        if self.category in {"guideline_excerpt", "activity_template"} and not has_body:
            raise ValueError("指南摘录/活动模板必须提供非空 body")
        if self.category == "reference" and not (has_body or has_url):
            raise ValueError("参考资料必须提供 body 或 url 之一")
        return self


class ResourceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: ResourceCategory | None = None
    title: str | None = None
    summary: str | None = None
    body: str | None = None
    url: str | None = None
    age_band: AgeBand | None = None
    theme: str | None = None
    tags: list[str] | None = None
    source_note: str | None = None

    @field_validator("title")
    @classmethod
    def _title(cls, value: str | None) -> str | None:
        return None if value is None else _clean_title(value)

    @field_validator("summary")
    @classmethod
    def _summary(cls, value: str | None) -> str | None:
        if value is not None and len(value) > 500:
            raise ValueError("summary 不能超过 500 字")
        return value

    @field_validator("body")
    @classmethod
    def _body(cls, value: str | None) -> str | None:
        if value is not None and len(value) > 5000:
            raise ValueError("body 不能超过 5000 字")
        return value

    @field_validator("url")
    @classmethod
    def _url(cls, value: str | None) -> str | None:
        return _clean_url(value)

    @field_validator("theme")
    @classmethod
    def _theme(cls, value: str | None) -> str | None:
        if value is not None and len(value) > 50:
            raise ValueError("theme 不能超过 50 字")
        return value

    @field_validator("tags")
    @classmethod
    def _tags(cls, value: list[str] | None) -> list[str] | None:
        return None if value is None else _clean_tags(value)

    @field_validator("source_note")
    @classmethod
    def _source_note(cls, value: str | None) -> str | None:
        if value is not None and len(value) > 500:
            raise ValueError("source_note 不能超过 500 字")
        return value


class ResourceOut(BaseModel):
    id: str
    org_id: str
    category: ResourceCategory
    title: str
    summary: str | None
    body: str | None
    url: str | None
    age_band: AgeBand | None
    theme: str | None
    tags: list[str]
    source_note: str | None
    status: ResourceStatus
    version: int
    created_by: str
    updated_by: str
    created_at: str
    updated_at: str
    archived_at: str | None


class ResourceListResponse(BaseModel):
    items: list[ResourceOut]
    page: int
    page_size: int
    total: int


class ResourceExportItem(BaseModel):
    category: ResourceCategory
    title: str
    summary: str | None
    body: str | None
    url: str | None
    age_band: AgeBand | None
    theme: str | None
    tags: list[str]
    source_note: str | None
    status: ResourceStatus
    version: int
    archived_at: str | None = None


class ResourceExportResponse(BaseModel):
    format_version: int = 1
    exported_at: str
    resources: list[dict[str, Any]]


class ResourceImportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format_version: int
    exported_at: str | None = None
    resources: list[Any]


class ResourceImportResponse(BaseModel):
    imported: int
    resource_ids: list[str]
