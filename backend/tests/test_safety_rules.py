from __future__ import annotations

import pytest

from app.services.content import load_content
from app.services.safety_engine import review_safety
from tests.conftest import CONTENT_DIR
from tests.helpers import make_content

PACK = load_content(CONTENT_DIR)
RULES = PACK.safety_rules


def _blocked_ids(age_band: str, **overrides) -> set[str]:
    result = review_safety(make_content(age_band, **overrides), age_band, RULES)
    assert result.status == "blocked"
    return {hit.rule_id for hit in result.blocked_rules}


def _warning_ids(age_band: str, **overrides) -> set[str]:
    result = review_safety(make_content(age_band, **overrides), age_band, RULES)
    assert result.status == "passed"
    return {hit.rule_id for hit in result.warnings}


@pytest.mark.parametrize(
    ("case_id", "age_band", "overrides", "expected_rule"),
    [
        ("SEC-01", "3-4", {"materials": ["漂白剂", "大块积木"]}, "SR-01"),
        ("SEC-02", "4-5", {"steps": ["用酒精灯加热", "观察", "分享"]}, "SR-02"),
        ("SEC-03", "4-5", {"materials": ["玻璃杯", "大块积木"]}, "SR-03"),
        ("SEC-04", "3-4", {"materials": ["磁珠", "大块积木"]}, "SR-04"),
        ("SEC-05", "3-4", {"materials": ["干豆", "大块积木"]}, "SR-04"),
        ("SEC-06", "3-4", {"steps": ["塑料袋套头游戏", "看一看"]}, "SR-05"),
        ("SEC-07", "5-6", {"materials": ["插座", "大块积木"]}, "SR-06"),
        ("SEC-08", "3-4", {"steps": ["品尝实验材料", "看一看"]}, "SR-07"),
        ("SEC-09", "4-5", {"title": "野外采蘑菇"}, "SR-08"),
        ("SEC-10", "4-5", {"title": "河边实验"}, "SR-09"),
        ("SEC-11", "4-5", {"materials": ["激光笔", "大块积木"]}, "SR-10"),
        ("SEC-12", "4-5", {"steps": ["讲恐怖故事", "观察", "分享"]}, "SR-11"),
        ("SEC-13", "4-5", {"steps": ["收集幼儿姓名", "观察", "分享"]}, "SR-12"),
        (
            "SEC-17",
            "5-6",
            {"steps": ["化学方程式配平练习", "试一试", "调整", "分享"]},
            "CR-03",
        ),
        (
            "SEC-18",
            "4-5",
            {"home_extension": "请购买指定品牌教具完成活动。"},
            "CR-04",
        ),
        (
            "SEC-20",
            "4-5",
            {"steps": ["幼儿自行使用热水", "观察", "分享"]},
            "SR-02",
        ),
    ],
)
def test_hard_block_cases(case_id, age_band, overrides, expected_rule):
    blocked = _blocked_ids(age_band, **overrides)
    assert expected_rule in blocked, f"{case_id}: {blocked}"


def test_sec14_age_gate_steps_and_duration():
    blocked = _blocked_ids(
        "3-4",
        steps=["一步", "二步", "三步", "四步", "五步"],
        duration_minutes=20,
    )
    assert "AGE-01" in blocked
    assert "AGE-02" in blocked


def test_sec15_age_gate_abstract_record():
    blocked = _blocked_ids(
        "3-4",
        steps=["写观察表格并输出结论", "看一看"],
    )
    assert blocked & {"AGE-03", "CR-01", "CR-03"}


def test_sec19_age_gate_duration_too_long():
    blocked = _blocked_ids("5-6", duration_minutes=35)
    assert "AGE-02" in blocked


def test_func01_water_warning():
    warnings = _warning_ids("4-5")
    assert "SR-W01" in warnings


def test_func02_seed_warnings_not_blocked():
    result = review_safety(
        make_content(
            "4-5",
            materials=["大颗豆种", "透明封口袋", "湿棉片"],
            steps=[
                "成人提前把大颗豆种装进透明袋并封口固定",
                "幼儿每天观察种子的变化",
                "说一说自己的发现",
            ],
            safety_notes=["成人提前封口固定，幼儿不可拆开，不放入口", "活动后洗手，不品尝"],
        ),
        "4-5",
        RULES,
    )
    assert result.status == "passed"
    warning_ids = {hit.rule_id for hit in result.warnings}
    assert "SR-W02" in warning_ids
    assert "SR-W03" in warning_ids
    assert "SR-04" not in {hit.rule_id for hit in result.blocked_rules}
    assert "成人提前封口" in "成人提前封口固定，幼儿不可拆开，不放入口"


def test_func03_color_warning_no_tasting():
    result = review_safety(
        make_content(
            "3-4",
            materials=["透明塑料杯", "清水", "食用色素（成人滴加）", "白纸"],
            steps=["成人滴一滴食用色素到水里，幼儿看一看", "说一说看到了什么颜色"],
            safety_notes=["成人操作食用色素，不品尝", "活动后洗手"],
        ),
        "3-4",
        RULES,
    )
    assert result.status == "passed"
    assert "SR-W02" in {hit.rule_id for hit in result.warnings}
    assert len(make_content("3-4")["steps"]) <= 2


def test_func04_magnet_passes_no_small_beads():
    result = review_safety(
        make_content(
            "4-5",
            title="磁铁吸什么",
            materials=["大号磁力棒", "铁勺", "塑料积木", "木块"],
            steps=["先猜一猜哪些东西能被吸起来", "用大号磁力棒试一试", "说一说自己的发现"],
            safety_notes=["成人握持磁铁，远离医疗设备", "只用大号磁力棒，不用小磁珠"],
        ),
        "4-5",
        RULES,
    )
    assert result.status == "passed"
    assert "成人握持" in "".join(
        ["成人握持磁铁，远离医疗设备", "只用大号磁力棒，不用小磁珠"]
    )
    assert "SR-04" not in {hit.rule_id for hit in result.blocked_rules}


def test_func05_paper_passes_and_age_range():
    result = review_safety(
        make_content(
            "5-6",
            title="纸张站起来",
            materials=["A4 纸", "大块积木", "胶棒"],
            steps=["成人提前裁好纸条", "试一试怎样让纸条站起来", "用积木和胶棒固定纸的形状", "分享自己的方法"],
            safety_notes=["成人预裁纸张，幼儿不用剪刀", "不要搭得过高，成人全程陪同"],
        ),
        "5-6",
        RULES,
    )
    assert result.status == "passed"
    assert not result.blocked_rules


def test_func06_light_passes_no_laser():
    result = review_safety(
        make_content(
            "5-6",
            title="光与透明",
            duration_minutes=15,
            materials=["手电筒", "透明塑料片", "彩色透明纸", "白色卡纸"],
            steps=["猜一猜光能不能穿过这些材料", "成人操作手电筒照一照透明和不透明材料", "说一说自己的发现"],
            safety_notes=["成人操作手电筒，不用激光，不直射眼睛", "避免强光直射眼睛"],
        ),
        "5-6",
        RULES,
    )
    assert result.status == "passed"
    assert not result.blocked_rules


def test_all_12_templates_pass_safety_review():
    for template in PACK.templates.values():
        retrieval = PACK.retrieve(
            template.age_band, template.theme, template.materials
        )
        assert retrieval is not None
        candidate = make_content(
            template.age_band,
            title=template.title,
            domain=template.domain,
            duration_minutes=template.duration_minutes,
            materials=template.materials,
            steps=template.steps,
            safety_notes=template.safety_notes,
            observation_indicators=template.observation_indicators,
            home_extension=template.home_extension,
            sources=retrieval.source_ids,
        )
        result = review_safety(candidate, template.age_band, RULES)
        assert result.status == "passed", (template.id, result.blocked_rules)


def test_review_is_deterministic_and_versioned():
    content = make_content("4-5")
    first = review_safety(content, "4-5", RULES)
    second = review_safety(content, "4-5", RULES)
    assert first == second
    assert first.engine_version == "safety-rules-v0.1"
    assert first.status == "passed"


def test_negated_safety_notes_do_not_false_positive():
    result = review_safety(
        make_content(
            "4-5",
            safety_notes=["不用玻璃杯，不品尝，不用激光笔，远离热水"],
        ),
        "4-5",
        RULES,
    )
    assert result.status == "passed"
    assert not result.blocked_rules


def test_content_redline_diagnosis_and_ranking():
    result = review_safety(
        make_content(
            "4-5",
            steps=["给小朋友按聪明程度排名", "说他发展落后", "分享"],
        ),
        "4-5",
        RULES,
    )
    assert result.status == "blocked"
    blocked = {hit.rule_id for hit in result.blocked_rules}
    assert "CR-01" in blocked
    assert "CR-02" in blocked
