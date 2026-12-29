from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.services.content import (
    ContentLoadError,
    EXPECTED_P0_PAIRS,
    load_content,
)
from tests.conftest import CONTENT_DIR


def test_p0_content_pack_loads():
    pack = load_content(CONTENT_DIR)
    assert pack.content_version == "content-v1"
    assert len(pack.templates) == 12
    assert 3 <= len(pack.guidelines) <= 5
    assert pack.safety_rules.engine_version == "safety-rules-v0.1"
    pairs = {(t.age_band, t.theme) for t in pack.templates.values()}
    assert pairs == EXPECTED_P0_PAIRS
    for age_band in ("3-4", "4-5", "5-6"):
        assert sum(1 for t in pack.templates.values() if t.age_band == age_band) == 4


def test_templates_fields_status_and_references():
    pack = load_content(CONTENT_DIR)
    rule_ids = {r.id for r in pack.safety_rules.hard_blocks} | {
        r.id for r in pack.safety_rules.warnings
    }
    for template in pack.templates.values():
        assert template.status == "draft"
        assert template.requires_adult is True
        assert len(template.age_bands) == 1
        assert template.home_extension and len(template.home_extension) <= 200
        assert template.source_id in template.source_ids
        for source_id in template.source_ids:
            if source_id.startswith("template:"):
                assert source_id == template.source_id
            else:
                assert source_id.removeprefix("guide:") in pack.guidelines
        for ref in template.safety_rule_refs:
            assert ref in rule_ids
        for item in template.materials:
            assert len(item) <= 40
        for step in template.steps:
            assert len(step) <= 80


def test_guideline_metadata_and_short_excerpt():
    pack = load_content(CONTENT_DIR)
    for guideline in pack.guidelines.values():
        assert guideline.title and guideline.issuer and guideline.document_no
        assert guideline.year > 0
        assert guideline.excerpt
        assert len(guideline.excerpt) <= 1200
        assert guideline.tags
        assert guideline.license_note
        assert guideline.source_id.startswith("guide:")


def test_deterministic_retrieval():
    pack = load_content(CONTENT_DIR)
    first = pack.retrieve("4-5", "沉与浮", ["透明塑料盆", "清水", "大块塑料积木"])
    second = pack.retrieve("4-5", "沉与浮", ["透明塑料盆", "清水", "大块塑料积木"])
    assert first is not None and second is not None
    assert first.source_ids == second.source_ids
    assert first.source_ids == sorted(first.source_ids)
    assert "template:sink_float_45" in first.source_ids
    assert "guide:3-6-science-inquiry" in first.source_ids
    assert "guide:3-6-science-sink-float" in first.source_ids
    assert first.template.id == "sink_float_45"


def test_theme_age_matrix_unsupported():
    pack = load_content(CONTENT_DIR)
    assert not pack.is_theme_age_supported("3-4", "光与透明")
    assert pack.retrieve("3-4", "光与透明", ["手电筒"]) is None
    assert pack.is_theme_age_supported("5-6", "光与透明")


def test_content_missing_file_fails_fast(tmp_path: Path):
    target = tmp_path / "content"
    shutil.copytree(CONTENT_DIR, target)
    (target / "safety_rules.yaml").unlink()
    with pytest.raises(ContentLoadError):
        load_content(target)


def test_content_invalid_yaml_or_rules_fails_fast(tmp_path: Path):
    target = tmp_path / "content"
    shutil.copytree(CONTENT_DIR, target)
    rules_path = target / "safety_rules.yaml"
    text = rules_path.read_text(encoding="utf-8")
    rules_path.write_text(
        text.replace("engine_version: safety-rules-v0.1", "engine_version: "),
        encoding="utf-8",
    )
    with pytest.raises(ContentLoadError):
        load_content(target)


def test_content_broken_template_fails_fast(tmp_path: Path):
    target = tmp_path / "content"
    shutil.copytree(CONTENT_DIR, target)
    templates_path = target / "templates" / "activity_templates.yaml"
    text = templates_path.read_text(encoding="utf-8")
    templates_path.write_text(text.replace("status: draft", "status: reviewed", 1), encoding="utf-8")
    with pytest.raises(ContentLoadError):
        load_content(target)
