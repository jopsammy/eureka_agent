# U7 档位配置器——接口存根
# @version 1.3.0
# 把常规/指挥/狂奔、行动/工作台沉淀为正交配置（ruleset preset 装载 → 编译为 U3 策略，S5 启用）。
# 契约来源：六稿 §4.2 U7 / S0引导文档 §步2.2 / S0 spec「接口契约冻结」Requirement「接口契约冻结」。
# 1.1.0（2026-11-01，f26 三档扩展，s0601 MINOR，人类批#2 直接授权）：
#   - RulesetPreset 增第 7 字段 self_compaction_exposed（与 schema mode_preset.properties 对齐）
#   - U3Strategy 增 auto_continue / review_court_active
#   - 新增 self_compaction_gate(mode_name: str) -> bool
# 1.2.0（2026-11-08，f26-Q1 决策来源语义分离，s0601 MINOR）：
#   - RulesetPreset 增 decision_source / human_approval_required（与 schema mode_preset.properties 对齐）
#   - U3Strategy 增 decision_source / human_approval_required
#   - 新增 is_human_approval_required(mode_name: str) -> bool
#   - load_preset 归一义务：缺失 decision_source → "human_approved"；缺失 human_approval_required → True
# 1.3.0（2026-12-08，第四档「指挥·议会档」扩展，s0601 MINOR）：
#   - 无新增字段/方法；RulesetPreset / U3Strategy 结构不变。
#   - 契约层新增第四档实例「指挥·议会档」（wire id=council，UI 名=指挥·议会），
#     字段值与「指挥档」等同；docstring 的档位枚举处补该档。

from typing import Literal


class RulesetPreset:
    """治理档位 preset（7 字段，与 public/config_template/governance_mode_preset.schema.json 的 mode_preset 定义对齐）。

    归一义务：配置缺失 self_compaction_exposed 键时，load_preset 返回值的该字段必须归一为 False
    （JSON Schema 的 default 仅为注解，validate 不填值）。
    配置缺失 decision_source 归一 "human_approved"；缺失 human_approval_required 归一 True。
    """

    mode_name: str
    ec7_enabled: bool
    permission_default: Literal["allow", "ask", "deny"]
    auto_continue: bool
    review_court_active: bool
    description: str
    self_compaction_exposed: bool
    decision_source: Literal["human_approved", "preauthorized"]
    human_approval_required: bool


class U3Strategy:
    """编译产物：可注入 U3 控制面闸门的策略。"""

    decision_rules: list[str]
    default_reply: Literal["allow", "ask", "deny"]
    ec7_enabled: bool
    auto_continue: bool
    review_court_active: bool
    decision_source: Literal["human_approved", "preauthorized"]
    human_approval_required: bool


class PresetNotFoundError(Exception):
    """preset 不存在（未定义或未装载）。"""


class PresetCompileError(Exception):
    """preset 编译为 U3 策略失败（preset 内容自相矛盾/字段缺失）。"""


def load_preset(preset_name: str) -> RulesetPreset:
    """装载指定档位的 ruleset preset（preset_name 即档位标识，对应 RulesetPreset.mode_name，如 "常规档" / "指挥档" / "指挥·议会档" / "狂奔档"）。

    配置缺失 self_compaction_exposed 键时，返回值该字段归一为 False。
    配置缺失 decision_source 键时归一并返回 "human_approved"；缺失 human_approval_required 键时归一并返回 True。

    Raises:
        PresetNotFoundError: preset 不存在。
    """
    ...


def self_compaction_gate(mode_name: str) -> bool:
    """该档是否暴露自压缩工具（四档真值：常规档 False / 指挥档 True / 指挥·议会档 True / 狂奔档 True）。

    与 RulesetPreset.self_compaction_exposed 同源：数据字段供契约断言，本函数为访问器供 WP3 门控消费，不得各写一套判定。

    Raises:
        PresetNotFoundError: mode_name 不是已定义档位（常规档 / 指挥档 / 指挥·议会档 / 狂奔档）或未装载。
    """
    ...


def is_human_approval_required(mode_name: str) -> bool:
    """该档位受治理裁决点是否必须经人类批准（与 RulesetPreset.human_approval_required 同源）。

    四档真值：常规档 True / 指挥档 True / 指挥·议会档 True / 狂奔档 False（人类预授权，语义上不等于人类批准）。
    与 review_court_active 正交——后者表示治理在岗（四档恒 True），本函数只表达是否需要人类批准。

    Raises:
        PresetNotFoundError: mode_name 不是已定义档位（常规档 / 指挥档 / 指挥·议会档 / 狂奔档）或未装载。
    """
    ...


def compile_to_u3_strategy(preset: RulesetPreset) -> U3Strategy:
    """将 preset 编译为 U3 控制面闸门可消费的策略（正交组合，非四套代码）。

    Raises:
        PresetCompileError: 编译失败。
    """
    ...
