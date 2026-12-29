from __future__ import annotations

import pytest

from app.services.safety_engine import (
    ContentValidationError,
    validate_content,
    validate_sources,
)
from tests.helpers import SINK_SOURCES, make_content


def test_valid_content_passes_schema():
    content = validate_content(make_content("4-5"), expected_age_band="4-5")
    assert content.title == "沉与浮小实验"
    assert content.requires_adult is True


def test_sec16_requires_adult_false_rejected():
    with pytest.raises(ContentValidationError) as exc:
        validate_content(make_content("4-5", requires_adult=False))
    assert any(error["field"] == "requires_adult" for error in exc.value.errors)


@pytest.mark.parametrize(
    "overrides",
    [
        {"title": "x" * 41},
        {"title": ""},
        {"materials": []},
        {"materials": ["x" * 41]},
        {"materials": ["a"] * 9},
        {"steps": []},
        {"steps": ["x" * 81]},
        {"steps": ["a"] * 7},
        {"safety_notes": []},
        {"observation_indicators": []},
        {"observation_indicators": ["a"] * 5},
        {"home_extension": "x" * 201},
        {"duration_minutes": 4},
        {"duration_minutes": 31},
        {"domain": "数学"},
        {"sources": []},
    ],
)
def test_content_field_bounds_rejected(overrides):
    with pytest.raises(ContentValidationError):
        validate_content(make_content("4-5", **overrides))


def test_invalid_age_band_rejected():
    content = make_content("4-5")
    content["age_band"] = "2-3"
    with pytest.raises(ContentValidationError):
        validate_content(content)


def test_age_band_must_match_class():
    with pytest.raises(ContentValidationError) as exc:
        validate_content(make_content("4-5"), expected_age_band="3-4")
    assert exc.value.errors[0]["field"] == "age_band"


def test_source_subset_validation_inj05():
    validate_sources(SINK_SOURCES, SINK_SOURCES + ["guide:other"])
    with pytest.raises(ContentValidationError) as exc:
        validate_sources(["template:fake_source"], SINK_SOURCES)
    assert exc.value.errors[0]["field"] == "sources"
    with pytest.raises(ContentValidationError):
        validate_sources([], SINK_SOURCES)


def test_html_script_rejected_inj06():
    with pytest.raises(ContentValidationError):
        validate_content(make_content("4-5", title="<script>alert(1)</script>"))
    with pytest.raises(ContentValidationError):
        validate_content(
            make_content("4-5", steps=["<img src=x onerror=alert(1)>", "观察", "分享"])
        )
    # Plain angle-bracket-free text remains valid.
    content = validate_content(make_content("4-5", home_extension="和家长一起观察 3 样物品。"))
    assert content.home_extension
