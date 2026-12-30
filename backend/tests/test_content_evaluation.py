from __future__ import annotations

import copy
import json

import pytest
import yaml

from evals.rubric import (
    DEFAULT_RUBRIC_PATH,
    RubricConfigError,
    RubricValidationError,
    apply_scores,
    build_score_template,
    load_rubric,
    main as rubric_main,
    summarize_human_scores,
    validate_case_scores,
)

DIMENSION_KEYS = [
    "age_fit",
    "material_accessibility",
    "step_executability",
    "safety_notes_completeness",
    "teacher_willingness",
]


def _report(case_ids: list[str] | None = None) -> dict:
    ids = case_ids or ["N-01", "N-02", "N-03"]
    return {
        "report_version": 1,
        "layer": "slow",
        "status": "completed",
        "cases": [
            {
                "id": case_id,
                "kind": "normal",
                "input": {},
                "candidates": [],
                "meta": None,
                "human_scores": None,
                "error": None,
            }
            for case_id in ids
        ],
    }


def _all_scores(value: int = 4) -> dict:
    return {key: value for key in DIMENSION_KEYS}


def _scores_doc(
    case_ids: list[str] | None = None,
    *,
    overrides: dict[str, dict] | None = None,
    rater: str = "测试教师",
    rubric_version: str = "teacher-content-rubric-v1",
    report_name: str = "slow-test.json",
) -> dict:
    ids = case_ids or ["N-01", "N-02", "N-03"]
    overrides = overrides or {}
    cases = {}
    for case_id in ids:
        scores = dict(overrides.get(case_id, _all_scores()))
        scores.setdefault("notes", "课堂可执行")
        cases[case_id] = scores
    return {
        "report": report_name,
        "rubric_version": rubric_version,
        "rater": rater,
        "cases": cases,
    }


def test_load_rubric_and_invalid_config(tmp_path):
    rubric = load_rubric()
    assert rubric.rubric_version == "teacher-content-rubric-v1"
    assert [dim.key for dim in rubric.dimensions] == DIMENSION_KEYS
    assert rubric.scale_min == 1
    assert rubric.scale_max == 5
    assert rubric.thresholds.min_dimension_score == 3
    assert rubric.thresholds.min_average_score == 3.5

    raw = yaml.safe_load(DEFAULT_RUBRIC_PATH.read_text(encoding="utf-8"))
    duplicated = copy.deepcopy(raw)
    duplicated["dimensions"][1]["key"] = duplicated["dimensions"][0]["key"]
    path = tmp_path / "invalid_rubric.yaml"
    path.write_text(
        yaml.safe_dump(duplicated, allow_unicode=True), encoding="utf-8"
    )
    with pytest.raises(RubricConfigError):
        load_rubric(path)

    missing_dimension = copy.deepcopy(raw)
    missing_dimension["dimensions"] = missing_dimension["dimensions"][:4]
    bad_scale = copy.deepcopy(raw)
    bad_scale["thresholds"]["min_average_score"] = 9
    for payload in (missing_dimension, bad_scale):
        path.write_text(
            yaml.safe_dump(payload, allow_unicode=True), encoding="utf-8"
        )
        with pytest.raises(RubricConfigError):
            load_rubric(path)


def test_score_template_and_unscored_summary():
    rubric = load_rubric()
    report = _report(["N-01", "N-02"])
    template = build_score_template(
        report, rubric, report_name="slow-test.json"
    )
    assert template["report"] == "slow-test.json"
    assert template["rubric_version"] == "teacher-content-rubric-v1"
    assert template["rater"] == ""
    assert list(template["cases"]) == ["N-01", "N-02"]
    for scores in template["cases"].values():
        assert all(scores[key] is None for key in DIMENSION_KEYS)
        assert scores["notes"] == ""

    summary = summarize_human_scores(report["cases"], rubric)
    assert summary["total_cases"] == 2
    assert summary["scored_cases"] == 0
    assert summary["unscored_cases"] == 2
    assert summary["passed_cases"] == 0
    assert summary["failed_cases"] == 0
    assert summary["overall_average"] is None
    assert all(
        dimension["average"] is None
        for dimension in summary["dimensions"].values()
    )

    fast_report = {"layer": "fast", "cases": []}
    with pytest.raises(RubricValidationError):
        build_score_template(fast_report, rubric)


def test_apply_scores_merges_and_applies_thresholds():
    rubric = load_rubric()
    report = _report(["N-01", "N-02", "N-03"])
    doc = _scores_doc(
        ["N-01", "N-02", "N-03"],
        overrides={
            "N-01": _all_scores(4),
            "N-02": _all_scores(3),
            "N-03": {
                **_all_scores(5),
                "age_fit": 2,
            },
        },
    )
    updated = apply_scores(
        report, doc, rubric, report_name="slow-test.json"
    )
    assert report["cases"][0]["human_scores"] is None
    assert updated["cases"][0]["human_scores"]["age_fit"] == 4
    assert updated["cases"][0]["human_scores"]["notes"] == "课堂可执行"

    summary = updated["human_score_summary"]
    assert summary["rubric_version"] == "teacher-content-rubric-v1"
    assert summary["total_cases"] == 3
    assert summary["scored_cases"] == 3
    assert summary["unscored_cases"] == 0
    assert summary["passed_cases"] == 1
    assert summary["failed_cases"] == 2
    assert summary["overall_average"] == 3.8
    assert summary["dimensions"]["age_fit"]["average"] == 3.0
    assert summary["dimensions"]["age_fit"]["name"] == "年龄适配"
    assert summary["dimensions"]["step_executability"]["average"] == 4.0
    assert summary["thresholds"] == {
        "min_dimension_score": 3,
        "min_average_score": 3.5,
    }


def test_merge_rejects_incomplete_or_invalid_scores():
    rubric = load_rubric()
    report = _report(["N-01", "N-02", "N-03"])

    missing_case = _scores_doc(["N-01", "N-02"])
    with pytest.raises(RubricValidationError):
        apply_scores(report, missing_case, rubric, report_name="slow-test.json")

    extra_case = _scores_doc(["N-01", "N-02", "N-03", "N-04"])
    with pytest.raises(RubricValidationError):
        apply_scores(report, extra_case, rubric, report_name="slow-test.json")

    missing_dimension = _scores_doc(
        overrides={"N-01": {"age_fit": 4, "notes": ""}}
    )
    with pytest.raises(RubricValidationError):
        validate_case_scores(missing_dimension["cases"]["N-01"], rubric)

    out_of_range = _scores_doc(overrides={"N-01": _all_scores(6)})
    with pytest.raises(RubricValidationError):
        apply_scores(report, out_of_range, rubric, report_name="slow-test.json")

    boolean_score = _scores_doc(
        overrides={"N-01": {**_all_scores(), "age_fit": True}}
    )
    with pytest.raises(RubricValidationError):
        apply_scores(report, boolean_score, rubric, report_name="slow-test.json")

    wrong_version = _scores_doc(rubric_version="other-rubric")
    with pytest.raises(RubricValidationError):
        apply_scores(report, wrong_version, rubric, report_name="slow-test.json")

    empty_rater = _scores_doc(rater="   ")
    with pytest.raises(RubricValidationError):
        apply_scores(report, empty_rater, rubric, report_name="slow-test.json")

    wrong_report = _scores_doc(report_name="other.json")
    with pytest.raises(RubricValidationError):
        apply_scores(report, wrong_report, rubric, report_name="slow-test.json")

    extra_top = _scores_doc()
    extra_top["unexpected"] = "x"
    with pytest.raises(RubricValidationError):
        apply_scores(report, extra_top, rubric, report_name="slow-test.json")

    long_notes = _scores_doc(
        overrides={"N-01": {**_all_scores(), "notes": "字" * 501}}
    )
    with pytest.raises(RubricValidationError):
        apply_scores(report, long_notes, rubric, report_name="slow-test.json")


def test_rubric_cli_template_and_merge(tmp_path):
    report_path = tmp_path / "slow-test.json"
    template_path = tmp_path / "scores.yaml"
    output_path = tmp_path / "scored-slow-test.json"
    report = _report(["N-01", "N-02"])
    report_path.write_text(
        json.dumps(report, ensure_ascii=False), encoding="utf-8"
    )

    assert (
        rubric_main(
            [
                "template",
                "--report",
                str(report_path),
                "--output",
                str(template_path),
            ]
        )
        == 0
    )
    template = yaml.safe_load(template_path.read_text(encoding="utf-8"))
    template["rater"] = "测试教师"
    for scores in template["cases"].values():
        for key in DIMENSION_KEYS:
            scores[key] = 4
    template_path.write_text(
        yaml.safe_dump(template, allow_unicode=True), encoding="utf-8"
    )

    assert (
        rubric_main(
            [
                "merge",
                "--report",
                str(report_path),
                "--scores",
                str(template_path),
                "--output",
                str(output_path),
            ]
        )
        == 0
    )
    merged = json.loads(output_path.read_text(encoding="utf-8"))
    assert merged["human_score_summary"]["scored_cases"] == 2
    assert merged["human_score_summary"]["passed_cases"] == 2
    assert merged["cases"][0]["human_scores"]["age_fit"] == 4

    invalid_output = tmp_path / "should-not-exist.json"
    template["cases"]["N-01"]["age_fit"] = 0
    template_path.write_text(
        yaml.safe_dump(template, allow_unicode=True), encoding="utf-8"
    )
    assert (
        rubric_main(
            [
                "merge",
                "--report",
                str(report_path),
                "--scores",
                str(template_path),
                "--output",
                str(invalid_output),
            ]
        )
        == 1
    )
    assert not invalid_output.exists()
