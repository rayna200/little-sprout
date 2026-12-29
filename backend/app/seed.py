from __future__ import annotations

import argparse
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import load_settings
from app.core.database import init_db, make_engine, make_session_factory, new_id, utc_now_iso
from app.core.security import hash_password
from app.models.db import (
    Activity,
    ActivityVersion,
    AuditLog,
    Classroom,
    Organization,
    ParentFeedback,
    ParentTask,
    Resource,
    SafetyReview,
    User,
)

DEMO_ORG_ID = "org_demo"
DEMO_TEACHER_ID = "usr_teacher_demo"
DEMO_ADMIN_ID = "usr_admin_demo"
DEMO_CLASS_ID = "cls_demo"
DEMO_TEACHER_USERNAME = "teacher_demo"
DEMO_ADMIN_USERNAME = "admin_demo"
DEMO_TEACHER_PASSWORD = "demo-pass-123"
DEMO_ADMIN_PASSWORD = "demo-admin-pass-123"
DEMO_CLASS_NAME = "中班A"
DEMO_CLASS_AGE_BAND = "4-5"


def _clear_all(session: Session) -> None:
    for model in (
        Resource,
        ParentFeedback,
        ParentTask,
        SafetyReview,
        ActivityVersion,
        Activity,
        AuditLog,
        Classroom,
        User,
        Organization,
    ):
        session.execute(delete(model))


def seed_database(
    session_factory: sessionmaker[Session],
    *,
    reset: bool = False,
    teacher_password: str = DEMO_TEACHER_PASSWORD,
    admin_password: str = DEMO_ADMIN_PASSWORD,
) -> dict[str, Any]:
    summary = {"reset": reset, "created": [], "existing": []}
    with session_factory() as db:
        if reset:
            _clear_all(db)
            db.commit()

        org = db.get(Organization, DEMO_ORG_ID)
        if org is None:
            org = Organization(
                id=DEMO_ORG_ID,
                name="示范幼儿园（演示）",
                created_at=utc_now_iso(),
            )
            db.add(org)
            summary["created"].append("organization")
        else:
            summary["existing"].append("organization")

        teacher = db.scalar(
            select(User).where(User.username == DEMO_TEACHER_USERNAME)
        )
        if teacher is None:
            teacher = User(
                id=DEMO_TEACHER_ID,
                org_id=DEMO_ORG_ID,
                username=DEMO_TEACHER_USERNAME,
                password_hash=hash_password(teacher_password),
                display_name="演示教师",
                role="teacher",
                created_at=utc_now_iso(),
            )
            db.add(teacher)
            db.flush()
            summary["created"].append("teacher")
        else:
            summary["existing"].append("teacher")

        admin = db.scalar(select(User).where(User.username == DEMO_ADMIN_USERNAME))
        if admin is None:
            admin = User(
                id=DEMO_ADMIN_ID,
                org_id=DEMO_ORG_ID,
                username=DEMO_ADMIN_USERNAME,
                password_hash=hash_password(admin_password),
                display_name="演示管理员",
                role="admin",
                created_at=utc_now_iso(),
            )
            db.add(admin)
            summary["created"].append("admin")
        else:
            summary["existing"].append("admin")

        classroom = db.get(Classroom, DEMO_CLASS_ID)
        if classroom is None:
            classroom = Classroom(
                id=DEMO_CLASS_ID,
                org_id=DEMO_ORG_ID,
                name=DEMO_CLASS_NAME,
                age_band=DEMO_CLASS_AGE_BAND,
                teacher_id=teacher.id,
                created_at=utc_now_iso(),
            )
            db.add(classroom)
            summary["created"].append("class")
        else:
            summary["existing"].append("class")

        db.commit()
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LittleSprout 演示数据 seed/reset")
    parser.add_argument("--reset", action="store_true", help="清空并重建演示数据")
    args = parser.parse_args(argv)

    settings = load_settings()
    engine = make_engine(settings.database_url)
    init_db(engine)
    session_factory = make_session_factory(engine)
    summary = seed_database(session_factory, reset=args.reset)
    print(
        "seed 完成: "
        f"created={summary['created']} existing={summary['existing']} reset={summary['reset']}"
    )
    print(
        f"演示账号: teacher={DEMO_TEACHER_USERNAME} / admin={DEMO_ADMIN_USERNAME}（凭据见 README，仅本地演示）"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
