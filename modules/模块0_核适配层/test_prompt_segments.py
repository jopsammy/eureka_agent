# -*- coding: utf-8 -*-
"""f26 WP3（压缩点纪律段）+ WP9（指挥模式行为纪律段）机械断言。

覆盖 T1~T8 + D1（Q1 决策来源语义分离）+ 红先证两跑（``F26_RED_FIRST=1`` 时启用**反事实**断言，
期望 ``AssertionError``——用于证明判据非恒真，见 §4.13 红先证全案强制纪律）。

运行：
    cd D:\\eureka_agent; python -m pytest modules/模块0_核适配层/test_prompt_segments.py -q
红先证：
    $env:F26_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_prompt_segments.py -q -k red_first
"""

import os
import sys
from pathlib import Path

import pytest

_PKG_DIR = Path(__file__).resolve().parent
if str(_PKG_DIR) not in sys.path:
    sys.path.insert(0, str(_PKG_DIR))

import prompt_segments as ps  # noqa: E402
from prompt_segments import (  # noqa: E402
    Segment,
    collect_segments,
    list_segments,
    register_segment,
)
from prompt_segments.command_discipline import (  # noqa: E402
    COMMAND_DISCIPLINE_KEY,
    COMMAND_DISCIPLINE_SEGMENT,
    COMMAND_DISCIPLINE_TEXT,
    MADNESS_DISCIPLINE_KEY,
    MADNESS_DISCIPLINE_SEGMENT,
    MADNESS_DISCIPLINE_TEXT,
)
from prompt_segments.compaction_discipline import (  # noqa: E402
    COMPACTION_DISCIPLINE_KEY,
    COMPACTION_DISCIPLINE_SEGMENT,
    COMPACTION_DISCIPLINE_TEXT,
)
from prompt_segments.council_discipline import (  # noqa: E402
    COUNCIL_DISCIPLINE_DEFAULT_TEXT,
    COUNCIL_DISCIPLINE_KEY,
    COUNCIL_DISCIPLINE_SEGMENT,
    ENV_COUNCIL_OVERRIDE_PATH,
    read_council_override,
    reset_council_override,
    resolve_council_text,
    write_council_override,
)

# ---------------------------------------------------------------- 锚点清单（判据常量）

COMMAND_ANCHORS = [
    "委派逐项攻坚",
    "关键节点拓扑复核",
    "中层语义层",
    "设计意图分叉请示",
    "关键节点总体汇报",
    "决策点集中化",
]

TOPOLOGY_TRIGGERS = ["波次结束", "人类新意图", "裁决", "遇到新局面", "变更"]

ANTI_COLLAPSE = ["集中 ≠ 沉默跳过", "未裁决项必须显式登记", "复用 rules-7-b §三"]

MADNESS_ANCHORS = [
    "指挥模式行为纪律的关闭人类干涉版本",
    "不得向人类提问或对齐",
    "必须独立推进至目标闭合",
    "未闭合前，不得终止、暂停",
    "或等待人类而中断",
    "决策点自主集中处理",
]

G0_SKILL_ANCHORS = [
    "G0-zero-mask-meta-discipline-ritual",
    "必须显式调用",
    "不得以「已知该 skill 内容」为由跳过显式调用",
]

# 2026-11-15 意图增强锚点（波次前勘察 / 子节点 lelouch 召回块 / 停点）
SURVEY_ANCHORS = [
    "波次动手前先勘察现状",
    "上批遗留项",
    "未闭合项与证据现状",
    "串并行前提是否仍成立",
]

LELOUCH_DISPATCH_ANCHORS = [
    "子节点强制显式调度 lelouch",
    "召回块",
    "每个节点显式召回",
    "继续向下传递召回块",
    "未含召回块的委派无效",
    "任一节点未召回即视为未执行",
]

COMMAND_STOP_ANCHORS = [
    "四类停点",
    "新意图分叉",
    "计划外额外裁决",
    "人类活测",
    "任务完全闭合",
    "不额外请示",
]

MADNESS_STOP_ANCHORS = [
    "终止条件",
    "目标完全闭合",
    "不构成停点",
    "不阻塞等待",
    "不因此向人类提问",
]

# 2026-11-15 首步加载锚点（本回合第一个动作必须显式加载 G0 skill）
FIRST_ACTION_ANCHORS = [
    "第一件事（刚性前置）",
    "本回合第一个动作必须显式加载 G0-zero-mask-meta-discipline-ritual",
    "未加载即开始业务动作视为违规",
]

COMPACTION_ANCHORS = [
    "关键节点",
    "批准冻结后",
    "批收口后",
    "自压缩",
    "不得在未收口时压缩",
]

SAGE, COMMAND, COUNCIL, FRENZY = "常规档", "指挥档", "指挥·议会档", "狂奔档"


# ---------------------------------------------------------------- T1 注册

def test_t1_all_segments_registered():
    keys = list_segments()
    assert COMPACTION_DISCIPLINE_KEY in keys, keys
    assert COMMAND_DISCIPLINE_KEY in keys, keys
    assert MADNESS_DISCIPLINE_KEY in keys, keys
    assert COUNCIL_DISCIPLINE_KEY in keys, keys
    assert COMPACTION_DISCIPLINE_SEGMENT.key == COMPACTION_DISCIPLINE_KEY
    assert COMMAND_DISCIPLINE_SEGMENT.key == COMMAND_DISCIPLINE_KEY
    assert MADNESS_DISCIPLINE_SEGMENT.key == MADNESS_DISCIPLINE_KEY
    assert COUNCIL_DISCIPLINE_SEGMENT.key == COUNCIL_DISCIPLINE_KEY


def test_t1b_segment_order_and_gates():
    assert COMPACTION_DISCIPLINE_SEGMENT.order == 20
    assert COMMAND_DISCIPLINE_SEGMENT.order == 30
    assert MADNESS_DISCIPLINE_SEGMENT.order == 31
    assert COUNCIL_DISCIPLINE_SEGMENT.order == 32
    assert COMPACTION_DISCIPLINE_SEGMENT.modes == frozenset({COMMAND, FRENZY})
    assert COMPACTION_DISCIPLINE_SEGMENT.features == frozenset({"compaction"})
    assert COMMAND_DISCIPLINE_SEGMENT.modes == frozenset({COMMAND})
    assert COMMAND_DISCIPLINE_SEGMENT.features == frozenset()
    assert MADNESS_DISCIPLINE_SEGMENT.modes == frozenset({FRENZY})
    assert MADNESS_DISCIPLINE_SEGMENT.features == frozenset()
    assert COUNCIL_DISCIPLINE_SEGMENT.modes == frozenset({COUNCIL})
    assert COUNCIL_DISCIPLINE_SEGMENT.features == frozenset()


# ---------------------------------------------------------------- T2 指挥档 + compaction

def test_t2_command_mode_with_compaction_injects_both_in_order():
    result = collect_segments(COMMAND, {"compaction"})
    assert COMPACTION_DISCIPLINE_TEXT in result
    assert COMMAND_DISCIPLINE_TEXT in result
    assert result.index(COMPACTION_DISCIPLINE_TEXT) < result.index(COMMAND_DISCIPLINE_TEXT), (
        "段序应为 compaction(order=20) 先于 command(order=30)"
    )
    assert result == f"{COMPACTION_DISCIPLINE_TEXT}\n\n{COMMAND_DISCIPLINE_TEXT}"


# ---------------------------------------------------------------- T3 指挥档无特性

def test_t3_command_mode_without_features_injects_command_only():
    result = collect_segments(COMMAND)
    assert result == COMMAND_DISCIPLINE_TEXT
    assert COMPACTION_DISCIPLINE_TEXT not in result


# ---------------------------------------------------------------- T4 常规档（贤者）恒不命中

def test_t4_sage_mode_never_matches():
    assert collect_segments(SAGE, {"compaction"}) == ""
    assert collect_segments(SAGE) == ""
    assert collect_segments(SAGE, {"compaction", "anything_else"}) == ""
    assert SAGE not in (COMPACTION_DISCIPLINE_SEGMENT.modes or frozenset())
    assert SAGE not in (COMMAND_DISCIPLINE_SEGMENT.modes or frozenset())


# ---------------------------------------------------------------- T5 狂奔档（疯狂 = 指挥档关闭人类干涉版）

def test_t5_frenzy_mode_with_compaction_injects_madness_and_compaction():
    result = collect_segments(FRENZY, {"compaction"})
    assert result == f"{COMPACTION_DISCIPLINE_TEXT}\n\n{MADNESS_DISCIPLINE_TEXT}"
    assert COMMAND_DISCIPLINE_TEXT not in result
    assert collect_segments(FRENZY) == MADNESS_DISCIPLINE_TEXT


def test_t5b_madness_is_command_without_human_interference():
    # 疯狂档必须同时承载指挥档的自主攻坚骨架，且明确关闭人类干涉
    for anchor in MADNESS_ANCHORS:
        assert anchor in MADNESS_DISCIPLINE_TEXT, f"缺疯狂档锚点: {anchor}"
    for common in ("委派逐项攻坚", "关键节点拓扑复核", "中层语义层", "复用 rules-7-b §三"):
        assert common in MADNESS_DISCIPLINE_TEXT, f"缺指挥档共用骨架: {common}"
    assert "指挥模式行为纪律" in MADNESS_DISCIPLINE_TEXT


def test_t5c_madness_forbids_human_question_and_pause():
    text = MADNESS_DISCIPLINE_TEXT
    assert "不得调用 question" in text
    assert "不得向人类提问或对齐" in text
    assert "不得终止、暂停" in text
    assert "等人类裁决」为由停留" in text
    # 反义约束：疯狂档不得出现「向人类请示」的正面要求
    assert "设计意图分叉请示" not in text


def test_t5d_command_mode_excludes_madness_semantics():
    assert "不得向人类提问或对齐" not in COMMAND_DISCIPLINE_TEXT
    assert "未闭合前，不得终止、暂停" not in COMMAND_DISCIPLINE_TEXT


def test_t5e_madness_governance_delegation_boundary():
    for anchor in (
        "治理权委托边界",
        "资源护栏",
        "契约变更",
        "public/ 保护",
        "一级事故",
        "GN-004 / Homura / Geass",
        "不向人类报告",
        "人类预授权",
    ):
        assert anchor in MADNESS_DISCIPLINE_TEXT, f"缺治理权边界锚点: {anchor}"


def test_g0_skill_role_discipline_sections():
    repo = Path(__file__).resolve().parents[2]
    base = repo / ".opencode" / "skills" / "G0-zero-mask-meta-discipline-ritual"
    base_eu = repo / ".eureka" / "skills" / "G0-zero-mask-meta-discipline-ritual"
    skill_texts = [
        (base / "SKILL.md").read_text(encoding="utf-8"),
        (base_eu / "SKILL.md").read_text(encoding="utf-8"),
    ]
    ref_texts = [
        (base / "references" / "main-thread.md").read_text(encoding="utf-8"),
        (base_eu / "references" / "main-thread.md").read_text(encoding="utf-8"),
    ]
    assert skill_texts[0] == skill_texts[1], "G0 SKILL.md 两副本必须逐字节一致"
    assert ref_texts[0] == ref_texts[1], "G0 main-thread.md 两副本必须逐字节一致"
    assert "## 点名锚定" in skill_texts[0]
    assert "references/main-thread.md" in skill_texts[0], "SKILL.md 应保留派遣义务指针"
    assert "## 主线程派遣义务" not in skill_texts[0], "派遣义务细则不应留在 SKILL.md 本体"
    for anchor in (
        "## 七、主线程派遣义务",
        "脚本作为脚手架",
        "最大化有效委派",
        "current-note",
        "rules-7-b",
    ):
        assert anchor in ref_texts[0], f"main-thread.md 缺锚点: {anchor}"


# ---------------------------------------------------------------- T6 指挥模式六锚点 + 触发词 + 反义约束

def test_t6_command_discipline_anchors():
    for anchor in COMMAND_ANCHORS:
        assert anchor in COMMAND_DISCIPLINE_TEXT, f"缺锚点: {anchor}"


def test_t6b_command_discipline_topology_triggers():
    for trigger in TOPOLOGY_TRIGGERS:
        assert trigger in COMMAND_DISCIPLINE_TEXT, f"缺拓扑复核触发词: {trigger}"


def test_t6c_command_discipline_anti_collapse():
    for phrase in ANTI_COLLAPSE:
        assert phrase in COMMAND_DISCIPLINE_TEXT, f"缺反义约束: {phrase}"


def test_t6d_command_and_madness_must_invoke_g0_skill():
    for anchor in G0_SKILL_ANCHORS:
        assert anchor in COMMAND_DISCIPLINE_TEXT, f"指挥档缺 G0 锚点: {anchor}"
        assert anchor in MADNESS_DISCIPLINE_TEXT, f"疯狂档缺 G0 锚点: {anchor}"


# ---------------------------------------------------------------- T9 意图增强（2026-11-15）

def test_t9_both_modes_survey_before_each_wave():
    for anchor in SURVEY_ANCHORS:
        assert anchor in COMMAND_DISCIPLINE_TEXT, f"指挥档缺波次勘察锚点: {anchor}"
        assert anchor in MADNESS_DISCIPLINE_TEXT, f"疯狂档缺波次勘察锚点: {anchor}"


def test_t9b_survey_divergence_adapts_to_mode_semantics():
    # 指挥档：疑问/遗留 → 立刻 question；疯狂档：自主裁决登记，不得 question
    assert "立刻 question" in COMMAND_DISCIPLINE_TEXT
    assert "立刻 question" not in MADNESS_DISCIPLINE_TEXT
    assert "自主裁决并显式登记" in MADNESS_DISCIPLINE_TEXT


def test_t9c_both_modes_force_child_lelouch_recall_block():
    for anchor in LELOUCH_DISPATCH_ANCHORS:
        assert anchor in COMMAND_DISCIPLINE_TEXT, f"指挥档缺 lelouch 召回锚点: {anchor}"
        assert anchor in MADNESS_DISCIPLINE_TEXT, f"疯狂档缺 lelouch 召回锚点: {anchor}"


def test_t9d_command_stops_only_at_four_termination_points():
    for anchor in COMMAND_STOP_ANCHORS:
        assert anchor in COMMAND_DISCIPLINE_TEXT, f"指挥档缺停点锚点: {anchor}"
    assert "汇报不构成停点" in COMMAND_DISCIPLINE_TEXT


def test_t9e_madness_stops_only_at_full_closure():
    for anchor in MADNESS_STOP_ANCHORS:
        assert anchor in MADNESS_DISCIPLINE_TEXT, f"疯狂档缺终止条件锚点: {anchor}"


# ---------------------------------------------------------------- T10 首步加载 G0 skill（2026-11-15）

def test_t10_both_modes_load_g0_skill_as_first_action():
    for anchor in FIRST_ACTION_ANCHORS:
        assert anchor in COMMAND_DISCIPLINE_TEXT, f"指挥档缺首步加载锚点: {anchor}"
        assert anchor in MADNESS_DISCIPLINE_TEXT, f"疯狂档缺首步加载锚点: {anchor}"
    # 首步加载必须位于段首（标题之后），先于「0. 波次动手前先勘察现状」
    assert COMMAND_DISCIPLINE_TEXT.index("第一件事（刚性前置）") < COMMAND_DISCIPLINE_TEXT.index(
        "0. 波次动手前先勘察现状"
    )
    assert MADNESS_DISCIPLINE_TEXT.index("第一件事（刚性前置）") < MADNESS_DISCIPLINE_TEXT.index(
        "0. 波次动手前先勘察现状"
    )


# ---------------------------------------------------------------- D1 Q1 决策来源语义分离

def test_d1_command_decision_source_is_human_approved():
    assert "决策来源 = 人类批准" in COMMAND_DISCIPLINE_TEXT


def test_d1_madness_decision_source_is_preauthorized():
    assert "决策来源 = 人类预授权（≠人类批准）" in MADNESS_DISCIPLINE_TEXT


def test_d1_madness_no_positive_preauthorized_equals_human_approved():
    # 反误导：疯狂段不得把「预授权」正向渲染为「人类批准」
    text = MADNESS_DISCIPLINE_TEXT
    assert "预授权就是人类批准" not in text
    assert "预授权等于人类批准" not in text


# ---------------------------------------------------------------- T7 压缩点纪律锚点

def test_t7_compaction_discipline_anchors():
    for anchor in COMPACTION_ANCHORS:
        assert anchor in COMPACTION_DISCIPLINE_TEXT, f"缺锚点: {anchor}"


# ---------------------------------------------------------------- T8 注册表异常语义

def test_t8_duplicate_registration_raises_and_registry_unchanged():
    before = list_segments()
    with pytest.raises(ValueError):
        register_segment(COMPACTION_DISCIPLINE_SEGMENT)
    assert list_segments() == before


def test_t8b_unknown_mode_returns_empty_without_raising():
    assert collect_segments("未知档位", {"compaction"}) == ""
    assert collect_segments("", ()) == ""


def test_t8c_non_segment_registration_raises_type_error():
    with pytest.raises(TypeError):
        register_segment({"key": "x", "text": "y"})  # type: ignore[arg-type]


def test_t8d_feature_subset_semantics():
    # 特性是全集的子集判定：多给未知特性不影响命中，少给则不命中
    assert collect_segments(COMMAND, {"compaction", "other"}) == (
        f"{COMPACTION_DISCIPLINE_TEXT}\n\n{COMMAND_DISCIPLINE_TEXT}"
    )
    assert collect_segments(COMMAND, {"other"}) == COMMAND_DISCIPLINE_TEXT


# ---------------------------------------------------------------- 红先证（反事实，期望失败）

_RED_FIRST = os.environ.get("F26_RED_FIRST") == "1"
_red = pytest.mark.skipif(
    not _RED_FIRST,
    reason="红先证反事实断言：仅在 F26_RED_FIRST=1 时运行，期望 AssertionError",
)


@_red
def test_red_first_t2_order_inverted():
    result = collect_segments(COMMAND, {"compaction"})
    assert result.index(COMMAND_DISCIPLINE_TEXT) < result.index(COMPACTION_DISCIPLINE_TEXT)


@_red
def test_red_first_t4_expects_non_empty():
    assert collect_segments(SAGE, {"compaction"}) != ""


@_red
def test_red_first_t6_anchor_absent():
    assert "委派逐项攻坚" not in COMMAND_DISCIPLINE_TEXT


@_red
def test_red_first_t5b_madness_anchor_absent():
    assert "不得向人类提问或对齐" not in MADNESS_DISCIPLINE_TEXT


@_red
def test_red_first_t6d_g0_anchor_absent():
    assert "G0-zero-mask-meta-discipline-ritual" not in COMMAND_DISCIPLINE_TEXT


@_red
def test_red_first_t5e_governance_anchor_absent():
    assert "治理权委托边界" not in MADNESS_DISCIPLINE_TEXT


@_red
def test_red_first_dispatch_section_still_in_body():
    repo = Path(__file__).resolve().parents[2]
    text = (repo / ".opencode" / "skills" / "G0-zero-mask-meta-discipline-ritual" / "SKILL.md").read_text(encoding="utf-8")
    assert "## 主线程派遣义务" in text


@_red
def test_red_first_d1_madness_claims_human_approved():
    # 反事实：断言疯狂段含「决策来源 = 人类批准」→ 期望 AssertionError（疯狂=预授权）
    assert "决策来源 = 人类批准" in MADNESS_DISCIPLINE_TEXT


@_red
def test_red_first_t9_survey_absent():
    assert "波次动手前先勘察现状" not in COMMAND_DISCIPLINE_TEXT


@_red
def test_red_first_t9_lelouch_dispatch_absent():
    assert "子节点强制显式调度 lelouch" not in MADNESS_DISCIPLINE_TEXT


@_red
def test_red_first_t9_command_stop_anchor_absent():
    assert "不额外请示" not in COMMAND_DISCIPLINE_TEXT


@_red
def test_red_first_t9b_madness_expects_question():
    # 反事实：疯狂档关闭人类干涉，断言其含「立刻 question」→ 期望 AssertionError
    assert "立刻 question" in MADNESS_DISCIPLINE_TEXT


@_red
def test_red_first_t10_first_action_absent():
    # 反事实：断言指挥/疯狂档不含首步加载 → 期望 AssertionError
    assert "第一件事（刚性前置）" not in COMMAND_DISCIPLINE_TEXT
    assert "第一件事（刚性前置）" not in MADNESS_DISCIPLINE_TEXT


# ---------------------------------------------------------------- T12 议会段（2026-12-08）

COUNCIL_ANCHORS = [
    "界定", "对齐任务", "备锚", "并行", "task", "逐条协商",
    "沉默 ≠ 同意", "共识判据", "死局", "2–4 个选项", "汇报可读性",
    "结论先行", "双方原初立场", "分歧与收敛", "共识清单", "未决项",
    "台账", "task_id", "续接同一代表会话",
]

# 2026-12-09 对齐 Entelechy：刚性三纪律召回 + 强制协商门（默认文本硬锚点）
COUNCIL_MANDATORY_ANCHORS = [
    "隐德来希",
    "Entelechy",
    "强制协商门",
    "M4-ringofamphoreus",
    "M4-tenstoneheartslaws",
    "G0-zero-mask-meta-discipline-ritual",
    "lelouch-a",
    "schneizel-b",
    "本档执行双代表协商主持",
    "主线程可以先用工具了解事项",
    "实质结论不得由主线程单方",
    "每个节点",
    "未含召回块 = 委派无效",
]

# 2026-12-09 v2（人类反馈）：默认文本去除元描述 + 修正协商门措辞
COUNCIL_META_POLLUTION_ABSENT = [
    "本质对应",
    "规则面与指挥档等同",
    "不得先用 websearch",
    "全局校准",
    "可编辑",
    "AC V6",
    "主持纪律：本段",
    "人类可在设置面板编辑本段",
]


def test_t12_council_default_anchors():
    for anchor in COUNCIL_ANCHORS:
        assert anchor in COUNCIL_DISCIPLINE_DEFAULT_TEXT, f"缺议会流程锚点: {anchor}"
    assert "lelouch-a" in COUNCIL_DISCIPLINE_DEFAULT_TEXT
    assert "schneizel-b" in COUNCIL_DISCIPLINE_DEFAULT_TEXT


def test_t12b_council_collect_equals_resolve_default(tmp_path, monkeypatch):
    monkeypatch.setenv(ENV_COUNCIL_OVERRIDE_PATH, str(tmp_path / "absent.md"))
    assert resolve_council_text() == COUNCIL_DISCIPLINE_DEFAULT_TEXT
    assert collect_segments(COUNCIL) == COUNCIL_DISCIPLINE_DEFAULT_TEXT
    assert collect_segments(COUNCIL) == resolve_council_text()


def test_t12c_council_override_then_reset(tmp_path, monkeypatch):
    target = tmp_path / "council_override.md"
    monkeypatch.setenv(ENV_COUNCIL_OVERRIDE_PATH, str(target))
    write_council_override("自定义议会覆盖：只调度 A/B")
    assert read_council_override().strip() == "自定义议会覆盖：只调度 A/B"
    assert resolve_council_text() == "自定义议会覆盖：只调度 A/B"
    assert collect_segments(COUNCIL) == "自定义议会覆盖：只调度 A/B"
    reset_council_override()
    assert read_council_override() == ""
    assert resolve_council_text() == COUNCIL_DISCIPLINE_DEFAULT_TEXT
    assert collect_segments(COUNCIL) == COUNCIL_DISCIPLINE_DEFAULT_TEXT


def test_t12d_council_blank_override_falls_back_to_default(tmp_path, monkeypatch):
    target = tmp_path / "council_override.md"
    monkeypatch.setenv(ENV_COUNCIL_OVERRIDE_PATH, str(target))
    write_council_override("   \n  ")
    assert resolve_council_text() == COUNCIL_DISCIPLINE_DEFAULT_TEXT
    assert collect_segments(COUNCIL) == COUNCIL_DISCIPLINE_DEFAULT_TEXT


def test_t12e_three_mode_segments_bytewise_regression(tmp_path, monkeypatch):
    monkeypatch.setenv(ENV_COUNCIL_OVERRIDE_PATH, str(tmp_path / "absent.md"))
    assert collect_segments(COMMAND) == COMMAND_DISCIPLINE_TEXT
    assert collect_segments(COMMAND, {"compaction"}) == (
        f"{COMPACTION_DISCIPLINE_TEXT}\n\n{COMMAND_DISCIPLINE_TEXT}"
    )
    assert collect_segments(FRENZY) == MADNESS_DISCIPLINE_TEXT
    assert collect_segments(SAGE) == ""
    assert COUNCIL_DISCIPLINE_DEFAULT_TEXT not in collect_segments(COMMAND)
    assert COUNCIL_DISCIPLINE_DEFAULT_TEXT not in collect_segments(FRENZY)


def test_t13_council_mandatory_recall_and_negotiation_gate():
    # 2026-12-09 对齐 Entelechy：默认文本必须刚性承载三纪律召回 + 强制协商门
    for anchor in COUNCIL_MANDATORY_ANCHORS:
        assert anchor in COUNCIL_DISCIPLINE_DEFAULT_TEXT, f"缺议会强制锚点: {anchor}"
    # 强制协商门必须在流程/前置中先于「备锚」
    assert COUNCIL_DISCIPLINE_DEFAULT_TEXT.index("强制协商门") < COUNCIL_DISCIPLINE_DEFAULT_TEXT.index(
        "三、接单流程"
    )


def test_t13b_council_default_text_free_of_meta_pollution():
    # 2026-12-09 v2：默认文本只写行为，不得残留元描述 / 禁止主线程调研的旧措辞
    for phrase in COUNCIL_META_POLLUTION_ABSENT:
        assert phrase not in COUNCIL_DISCIPLINE_DEFAULT_TEXT, f"元污染残留: {phrase}"


def test_t14_council_tool_unavailable_and_dispatch_failure_discipline():
    # 2026-12-10：接单流程需承载「工具不可用」与「代表拉起失败」两条纪律
    text = COUNCIL_DISCIPLINE_DEFAULT_TEXT
    assert "环境限制" in text, "缺「环境限制」：工具不可用应记为环境限制并继续"
    assert "降级，不是代表协商" in text, "缺「降级，不是代表协商」：general 降级必须显式标注"
    # 两条纪律必须位于「三、接单流程」内、第 3 条「备锚」之后、第 6 条「并行拉起代表」之前
    flow_start = text.index("三、接单流程")
    assert text.index("3. 备锚") > flow_start
    assert text.index("3. 备锚") < text.index("环境限制")
    assert text.index("环境限制") < text.index("降级，不是代表协商")
    assert text.index("降级，不是代表协商") < text.index("6. 并行拉起代表")
    # 两条纪律不得扩成新章节（不得出现在「四、」之后）
    section4 = text.index("四、委派 prompt 必含")
    assert text.index("环境限制") < section4
    assert text.index("降级，不是代表协商") < section4


@_red
def test_red_first_t12_council_anchor_absent():
    # 反事实：断言议会默认文本不含主持句 → 期望 AssertionError（GREEN 下该句存在）。
    assert "本档执行双代表协商主持" not in COUNCIL_DISCIPLINE_DEFAULT_TEXT


@_red
def test_red_first_t13_negotiation_gate_absent():
    # 反事实：断言默认文本不含强制协商门 → 期望 AssertionError。
    assert "强制协商门" not in COUNCIL_DISCIPLINE_DEFAULT_TEXT


@_red
def test_red_first_t13b_meta_phrase_expected_present():
    # 反事实：断言默认文本含「本质对应」→ 期望 AssertionError（v2 已去除）。
    assert "本质对应" in COUNCIL_DISCIPLINE_DEFAULT_TEXT
