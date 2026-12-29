from __future__ import annotations

import argparse
import json
import os
from typing import Any

import httpx


def _split_materials(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def run_demo(
    base_url: str = "http://127.0.0.1:8000",
    *,
    teacher_username: str | None = None,
    teacher_password: str | None = None,
    admin_username: str | None = None,
    admin_password: str | None = None,
    class_id: str | None = None,
    theme: str = "沉与浮",
    materials: list[str] | None = None,
) -> dict[str, Any]:
    teacher_username = teacher_username or os.environ.get(
        "DEMO_TEACHER_USERNAME", "teacher_demo"
    )
    teacher_password = teacher_password or os.environ.get(
        "DEMO_TEACHER_PASSWORD", "demo-pass-123"
    )
    admin_username = admin_username or os.environ.get(
        "DEMO_ADMIN_USERNAME", "admin_demo"
    )
    admin_password = admin_password or os.environ.get(
        "DEMO_ADMIN_PASSWORD", "demo-admin-pass-123"
    )
    material_list = materials or ["透明水盆", "清水", "大块塑料积木"]
    steps: list[str] = []

    with httpx.Client(base_url=base_url.rstrip("/"), timeout=30.0) as client:

        def call(
            method: str,
            path: str,
            *,
            step: str,
            json_body: Any = None,
            headers: dict[str, str] | None = None,
        ) -> dict[str, Any]:
            try:
                response = client.request(
                    method, path, json=json_body, headers=headers
                )
            except httpx.HTTPError as exc:
                raise RuntimeError(
                    f"{step}: 无法连接服务 ({type(exc).__name__})"
                ) from exc
            if response.status_code >= 400:
                code = "HTTP_ERROR"
                message = "请求失败"
                try:
                    error = response.json().get("error", {})
                    if isinstance(error, dict):
                        code = str(error.get("code", code))
                        message = str(error.get("message", message))
                except ValueError:
                    pass
                raise RuntimeError(
                    f"{step}: HTTP {response.status_code} {code} {message}"
                )
            try:
                data = response.json()
            except ValueError as exc:
                raise RuntimeError(f"{step}: 响应不是合法 JSON") from exc
            return data if isinstance(data, dict) else {}

        health = call("GET", "/api/health", step="health")
        if health.get("status") != "ok":
            raise RuntimeError("health: 服务状态不是 ok")
        steps.append("health")

        login = call(
            "POST",
            "/api/auth/login",
            step="teacher_login",
            json_body={
                "username": teacher_username,
                "password": teacher_password,
            },
        )
        teacher_headers = {
            "Authorization": f"Bearer {login['access_token']}"
        }
        steps.append("teacher_login")

        classes = call(
            "GET", "/api/classes", step="classes", headers=teacher_headers
        )
        class_list = classes.get("classes", [])
        if not isinstance(class_list, list) or not class_list:
            raise RuntimeError("classes: 教师没有可用班级")
        if class_id:
            classroom = next(
                (c for c in class_list if c.get("id") == class_id), None
            )
            if classroom is None:
                raise RuntimeError("classes: 指定班级不在当前教师班级列表")
        else:
            classroom = class_list[0]
        resolved_class_id = str(classroom["id"])
        steps.append("classes")

        generated = call(
            "POST",
            "/api/activities/generate",
            step="generate",
            headers=teacher_headers,
            json_body={
                "class_id": resolved_class_id,
                "theme": theme,
                "materials": material_list,
            },
        )
        candidates = generated.get("candidates", [])
        passed = [
            candidate
            for candidate in candidates
            if (candidate.get("safety_review") or {}).get("status") == "passed"
        ]
        if not passed:
            raise RuntimeError("generate: 没有审核通过的候选活动")
        steps.append("generate")

        saved = call(
            "POST",
            "/api/activities",
            step="save",
            headers=teacher_headers,
            json_body={
                "class_id": resolved_class_id,
                "theme": theme,
                "candidate": passed[0],
            },
        )
        activity_id = str(saved["id"])
        steps.append("save")

        call(
            "POST",
            f"/api/activities/{activity_id}/approve",
            step="approve",
            headers=teacher_headers,
            json_body={"warnings_acknowledged": True},
        )
        steps.append("approve")

        task = call(
            "POST",
            f"/api/activities/{activity_id}/parent-tasks",
            step="create_parent_task",
            headers=teacher_headers,
        )
        task_id = str(task["task_id"])
        token = str(task["url"]).removeprefix("/p/")
        if not token:
            raise RuntimeError("create_parent_task: 未返回有效家长链接")
        steps.append("create_parent_task")

        public_task = call(
            "GET", f"/api/parent/tasks/{token}", step="parent_view"
        )
        if not public_task.get("title"):
            raise RuntimeError("parent_view: 家长响应缺少 title")
        steps.append("parent_view")

        call(
            "POST",
            f"/api/parent/tasks/{token}/feedback",
            step="parent_feedback",
            json_body={"status": "done", "feedback_text": "演示流程反馈：已完成"},
        )
        steps.append("parent_feedback")

        public_after = call(
            "GET",
            f"/api/parent/tasks/{token}",
            step="parent_view_after_feedback",
        )
        if public_after.get("feedback_status") != "done":
            raise RuntimeError("parent_view_after_feedback: 反馈状态未更新")
        steps.append("parent_view_after_feedback")

        overview = call(
            "GET",
            f"/api/classes/{resolved_class_id}/overview",
            step="class_overview",
            headers=teacher_headers,
        )
        steps.append("class_overview")

        admin_login = call(
            "POST",
            "/api/auth/login",
            step="admin_login",
            json_body={
                "username": admin_username,
                "password": admin_password,
            },
        )
        admin_headers = {
            "Authorization": f"Bearer {admin_login['access_token']}"
        }
        admin_overview = call(
            "GET",
            "/api/admin/overview",
            step="admin_overview",
            headers=admin_headers,
        )
        steps.append("admin_overview")

        eval_runs = call(
            "GET",
            "/api/admin/eval-runs",
            step="admin_eval_runs",
            headers=admin_headers,
        )
        steps.append("admin_eval_runs")

    return {
        "status": "ok",
        "steps": steps,
        "class_id": resolved_class_id,
        "activity_id": activity_id,
        "task_id": task_id,
        "candidate_count": len(candidates),
        "candidate_statuses": [
            (candidate.get("safety_review") or {}).get("status")
            for candidate in candidates
        ],
        "parent_feedback_status": public_after.get("feedback_status"),
        "overview": {
            "activity_count": overview.get("activity_count"),
            "parent_task_count": overview.get("parent_task_count"),
        },
        "admin_counts": admin_overview.get("counts"),
        "eval_report_count": len(eval_runs.get("reports", [])),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LittleSprout 端到端演示流程")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--class-id", default=None)
    parser.add_argument("--theme", default="沉与浮")
    parser.add_argument(
        "--materials", default="透明水盆,清水,大块塑料积木"
    )
    args = parser.parse_args(argv)
    try:
        summary = run_demo(
            args.base_url,
            class_id=args.class_id,
            theme=args.theme,
            materials=_split_materials(args.materials),
        )
    except RuntimeError as exc:
        print(
            json.dumps(
                {"status": "error", "error": str(exc)}, ensure_ascii=False
            )
        )
        return 1
    except Exception as exc:  # pragma: no cover - defensive
        print(
            json.dumps(
                {"status": "error", "error": type(exc).__name__},
                ensure_ascii=False,
            )
        )
        return 1
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
