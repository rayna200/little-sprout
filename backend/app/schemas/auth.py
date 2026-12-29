from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class UserOut(BaseModel):
    id: str
    username: str
    display_name: str
    role: Literal["teacher", "admin"]
    org_id: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ClassOut(BaseModel):
    id: str
    org_id: str
    name: str
    age_band: Literal["3-4", "4-5", "5-6"]
    teacher_id: str
    created_at: str


class ClassesResponse(BaseModel):
    classes: list[ClassOut]
