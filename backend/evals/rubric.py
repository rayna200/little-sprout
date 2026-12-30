from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

DEFAULT_RUBRIC_PATH = (
    Path(__file__).resolve().parent
    / "rubrics"
    / "teacher_content_rubric_v1.yaml"
)
REQUIRED_V1_DIMENSIONS = (
    "age_fit",
    "material_accessibility",
    "step_executability",
    "safety_notes_completeness",
    "teacher_willingness",
)


class RubricConfigError(RuntimeError):
    pass


class RubricValidationError(ValueError):
    pass


class RubricDimension(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(min_length=1)
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)


class RubricThresholds(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min_dimension_score: int
    min_average_score: float


class Rubric(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    rubric_version: str = Field(min_length=1)
    title: str = Field(min_length=1)
    scale_min: int = 1
    scale_max: int = 5
    thresholds: RubricThresholds
    dimensions: list[RubricDimension] = Field(min_length=1)

    @model_validator(mode="after")
    def _validate_rules(self) -> "Rubric":
        if self.scale_min >= self.scale_max:
            raise ValueError("scale_min 必须小于 scale_max")
        keys = [dimension.key.strip() for dimension in self.dimensions]
        if any(not key for key in keys):
            raise ValueError("dimension key 不能为空")
        if len(keys) != len(set(keys)):
            raise ValueError("dimension key 不能重复")
        minimum = self.thresholds.min_dimension_score
        average = self.thresholds.min_average_score
        if not (self.scale_min <= minimum <= self.scale_max):
            raise ValueError("min_dimension_score 必须位于量表范围内")
        if not (self.scale_min <= average <= self.scale_max):
            raise ValueError("min_average_score 必须位于量表范围内")
        return self


def load_rubric(path: str | Path | None = None) -> Rubric:
    target = Path(path) if path is not None else DEFAULT_RUBRIC_PATH
    try:
        raw = yaml.safe_load(target.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise RubricConfigError(f"缺少 rubric 文件: {target}") from exc
    except (OSError, yaml.YAMLError) as exc:
        raise RubricConfigError(f"无法读取 rubric: {target}: {exc}") from exc
    if not isinstance(raw, dict):
        raise RubricConfigError("rubric 文件必须为 YAML 对象")
    try:
        rubric = Rubric.model_validate(raw)
    except ValidationError as exc:
        raise RubricConfigError(f"rubric 校验失败: {exc}") from exc
    if rubric.rubric_version == "teacher-content-rubric-v1":
        keys = [dimension.key for dimension in rubric.dimensions]
        if len(keys) != len(REQUIRED_V1_DIMENSIONS) or set(keys) != set(
            REQUIRED_V1_DIMENSIONS
        ):
            raise RubricConfigError(
                "teacher-content-rubric-v1 必须包含且仅包含五个规定维度: "
                + ", ".join(REQUIRED_V1_DIMENSIONS)
            )
    return rubric


def validate_case_scores(raw: Any, rubric: Rubric) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise RubricValidationError("单个用例评分必须为对象")
    dimension_keys = [dimension.key for dimension in rubric.dimensions]
    allowed = set(dimension_keys) | {"notes"}
    extra = set(raw) - allowed
    if extra:
        raise RubricValidationError(
            "评分包含未知字段: " + ", ".join(sorted(str(key) for key in extra))
        )
    missing = [key for key in dimension_keys if key not in raw]
    if missing:
        raise RubricValidationError(
            "评分缺少维度: " + ", ".join(missing)
        )
    cleaned: dict[str, Any] = {}
    for key in dimension_keys:
        value = raw[key]
        if isinstance(value, bool) or not isinstance(value, int):
            raise RubricValidationError(f"{key} 必须为整数分数")
        if not (rubric.scale_min <= value <= rubric.scale_max):
            raise RubricValidationError(
                f"{key} 必须在 {rubric.scale_min}-{rubric.scale_max} 之间"
            )
        cleaned[key] = value
    notes = raw.get("notes")
    if notes is not None:
        if not isinstance(notes, str):
            raise RubricValidationError("notes 必须为字符串")
        notes = notes.strip()
        if len(notes) > 500:
            raise RubricValidationError("notes 不能超过 500 字")
        if notes:
            cleaned["notes"] = notes
    return cleaned


def summarize_human_scores(
    cases: list[dict[str, Any]], rubric: Rubric
) -> dict[str, Any]:
    if not isinstance(cases, list):
        raise RubricValidationError("cases 必须为列表")
    dimension_values: dict[str, list[int]] = {
        dimension.key: [] for dimension in rubric.dimensions
    }
    scored_cases = 0
    passed_cases = 0
    failed_cases = 0
    overall_scores: list[int] = []
    for case in cases:
        if not isinstance(case, dict):
            raise RubricValidationError("用例必须为对象")
        human_scores = case.get("human_scores")
        if human_scores is None:
            continue
        cleaned = validate_case_scores(human_scores, rubric)
        scored_cases += 1
        scores = [cleaned[dimension.key] for dimension in rubric.dimensions]
        overall_scores.extend(scores)
        for dimension in rubric.dimensions:
            dimension_values[dimension.key].append(cleaned[dimension.key])
        case_average = sum(scores) / len(scores)
        if (
            all(
                value >= rubric.thresholds.min_dimension_score
                for value in scores
            )
            and case_average >= rubric.thresholds.min_average_score
        ):
            passed_cases += 1
        else:
            failed_cases += 1
    return {
        "rubric_version": rubric.rubric_version,
        "total_cases": len(cases),
        "scored_cases": scored_cases,
        "unscored_cases": len(cases) - scored_cases,
        "passed_cases": passed_cases,
        "failed_cases": failed_cases,
        "overall_average": (
            round(sum(overall_scores) / len(overall_scores), 2)
            if overall_scores
            else None
        ),
        "dimensions": {
            dimension.key: {
                "name": dimension.name,
                "average": (
                    round(
                        sum(dimension_values[dimension.key])
                        / len(dimension_values[dimension.key]),
                        2,
                    )
                    if dimension_values[dimension.key]
                    else None
                ),
            }
            for dimension in rubric.dimensions
        },
        "thresholds": rubric.thresholds.model_dump(),
    }


def build_score_template(
    report: dict[str, Any],
    rubric: Rubric,
    *,
    report_name: str = "",
) -> dict[str, Any]:
    if not isinstance(report, dict) or not isinstance(report.get("cases"), list):
        raise RubricValidationError("慢跑报告缺少 cases 列表")
    if report.get("layer") != "slow":
        raise RubricValidationError("只有慢跑报告可以生成内容评分表")
    template_cases: dict[str, dict[str, Any]] = {}
    for case in report["cases"]:
        if not isinstance(case, dict) or not case.get("id"):
            raise RubricValidationError("报告用例缺少 id")
        case_id = str(case["id"])
        if case_id in template_cases:
            raise RubricValidationError(f"报告用例 id 重复: {case_id}")
        template_cases[case_id] = {
            **{dimension.key: None for dimension in rubric.dimensions},
            "notes": "",
        }
    return {
        "report": report_name,
        "rubric_version": rubric.rubric_version,
        "rater": "",
        "cases": template_cases,
    }


def validate_scores_document(
    doc: Any,
    report: dict[str, Any],
    rubric: Rubric,
    *,
    report_name: str | None = None,
) -> dict[str, dict[str, Any]]:
    if not isinstance(doc, dict):
        raise RubricValidationError("评分文件必须为对象")
    allowed_top = {"report", "rubric_version", "rater", "cases"}
    extra_top = set(doc) - allowed_top
    if extra_top:
        raise RubricValidationError(
            "评分文件包含未知字段: "
            + ", ".join(sorted(str(key) for key in extra_top))
        )
    if doc.get("rubric_version") != rubric.rubric_version:
        raise RubricValidationError(
            f"rubric_version 不匹配，应为 {rubric.rubric_version}"
        )
    rater = doc.get("rater")
    if not isinstance(rater, str) or not rater.strip():
        raise RubricValidationError("rater 不能为空")
    report_field = doc.get("report")
    if not isinstance(report_field, str) or not report_field.strip():
        raise RubricValidationError("report 不能为空")
    if report_name is not None and report_field.strip() != report_name:
        raise RubricValidationError(
            f"评分文件 report={report_field} 与目标报告 {report_name} 不一致"
        )
    if not isinstance(report, dict) or not isinstance(report.get("cases"), list):
        raise RubricValidationError("报告缺少 cases 列表")
    report_ids = [
        str(case.get("id"))
        for case in report["cases"]
        if isinstance(case, dict) and case.get("id")
    ]
    if len(report_ids) != len(report["cases"]):
        raise RubricValidationError("报告存在缺少 id 的用例")
    if len(report_ids) != len(set(report_ids)):
        raise RubricValidationError("报告存在重复用例 id")
    raw_cases = doc.get("cases")
    if not isinstance(raw_cases, dict):
        raise RubricValidationError("评分文件 cases 必须为对象")
    scored_ids = set(str(key) for key in raw_cases)
    expected_ids = set(report_ids)
    missing = sorted(expected_ids - scored_ids)
    extra = sorted(scored_ids - expected_ids)
    if missing:
        raise RubricValidationError("评分缺少用例: " + ", ".join(missing))
    if extra:
        raise RubricValidationError("评分包含未知用例: " + ", ".join(extra))
    return {
        str(case_id): validate_case_scores(raw_cases[case_id], rubric)
        for case_id in report_ids
    }


def apply_scores(
    report: dict[str, Any],
    doc: Any,
    rubric: Rubric,
    *,
    report_name: str | None = None,
) -> dict[str, Any]:
    if report.get("layer") != "slow":
        raise RubricValidationError("只有慢跑报告支持合并内容评分")
    validated = validate_scores_document(
        doc, report, rubric, report_name=report_name
    )
    updated = copy.deepcopy(report)
    for case in updated["cases"]:
        case["human_scores"] = validated[str(case["id"])]
    updated["rubric_version"] = rubric.rubric_version
    updated["human_score_summary"] = summarize_human_scores(
        updated["cases"], rubric
    )
    return updated


def _load_json(path: str | Path) -> dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RubricValidationError(f"无法读取报告 JSON: {path}") from exc
    if not isinstance(data, dict):
        raise RubricValidationError("报告必须为 JSON 对象")
    return data


def _load_scores_yaml(path: str | Path) -> dict[str, Any]:
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise RubricValidationError(f"无法读取评分 YAML: {path}") from exc
    if not isinstance(data, dict):
        raise RubricValidationError("评分文件必须为 YAML 对象")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LittleSprout 内容质量 rubric CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    template_parser = subparsers.add_parser("template")
    template_parser.add_argument("--report", required=True)
    template_parser.add_argument("--output", required=True)

    merge_parser = subparsers.add_parser("merge")
    merge_parser.add_argument("--report", required=True)
    merge_parser.add_argument("--scores", required=True)
    merge_parser.add_argument("--output", required=True)

    args = parser.parse_args(argv)
    try:
        rubric = load_rubric()
        report_path = Path(args.report)
        report = _load_json(report_path)
        if args.command == "template":
            template = build_score_template(
                report, rubric, report_name=report_path.name
            )
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                yaml.safe_dump(
                    template, allow_unicode=True, sort_keys=False
                ),
                encoding="utf-8",
            )
            print(
                json.dumps(
                    {
                        "status": "ok",
                        "cases": len(template["cases"]),
                        "output": str(output_path),
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        scores_doc = _load_scores_yaml(args.scores)
        updated = apply_scores(
            report, scores_doc, rubric, report_name=report_path.name
        )
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(updated, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(
            json.dumps(
                {
                    "status": "ok",
                    "summary": updated["human_score_summary"],
                    "output": str(output_path),
                },
                ensure_ascii=False,
            )
        )
        return 0
    except (RubricConfigError, RubricValidationError) as exc:
        print(
            json.dumps(
                {"status": "error", "error": str(exc)}, ensure_ascii=False
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
