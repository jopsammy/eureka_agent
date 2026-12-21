"""U7 档位配置器——治理档位 preset 装载与 U3 策略编译。

契约来源（只读真相源）:
    - public/interface_stub/U7_mode_configurator.pyi (1.1.0)
    - public/config_template/governance_mode_preset.presets.json（档位唯一机器可读真值源；1.2.0 起四档）
    - public/config_template/governance_mode_preset.schema.json (1.1.0)

职责:
    1. load_preset(preset_name) -> RulesetPreset：按档位标识装载 preset；
       配置缺失 self_compaction_exposed 键时归一为 False（.pyi 归一义务）；
       缺失 decision_source / human_approval_required 键时分别归一为
       "human_approved" / True（f26-Q1 契约新增字段的向后兼容归一义务）。
    2. compile_to_u3_strategy(preset) -> U3Strategy：编译为 U3 控制面可消费策略，
       并把两字段 Q1 语义（决策来源 / 是否需人类批准）写入产物与 decision_rules。
    3. self_compaction_gate(mode_name) -> bool：自压缩暴露访问器，与
       RulesetPreset.self_compaction_exposed 同源（单点判定，不各写一套）。
    4. is_human_approval_required(mode_name) -> bool：是否需人类批准访问器，与
       RulesetPreset.human_approval_required 同源（单点判定）。
    5. DISPLAY_TO_PRESET / PRESET_TO_DISPLAY：UI 显示名 ↔ 契约档位键的唯一映射落点。

f26-Q1 语义（人类裁决冻结）:
    - 治理在岗（review_court_active）≠ 人类批准，二者正交。
    - 常规档 / 指挥档：decision_source="human_approved"、human_approval_required=True。
    - 狂奔档（疯狂）：decision_source="preauthorized"（人类预授权，语义上
      **不等于**人类批准）、human_approval_required=False，且 review_court_active
      仍为 True（治理在岗）。
    - 归一义务：配置未写这两字段时按 "human_approved" / True 归一（= 现行常规/指挥
      语义，保守方向）；狂奔档实例须显式写 preauthorized / False（由契约 patch 落盘）。

失败语义（不静默兜底）:
    - 真值源缺失 / JSON 非法 / 档位不存在 / 必填字段缺失 → PresetNotFoundError
    - preset 内容非法（permission_default 越界、布尔字段非布尔、
      decision_source 非法枚举等） → PresetCompileError
"""

from __future__ import annotations

import json
import os
import pathlib
from dataclasses import dataclass, fields as dataclass_fields
from typing import List, Literal

ENV_PRESETS_PATH = "EUREKA_MODE_PRESETS_PATH"

_MODULE_DIR = pathlib.Path(__file__).resolve().parent
_PROJECT_ROOT = _MODULE_DIR.parent.parent
DEFAULT_PRESETS_PATH = (
    _PROJECT_ROOT / "public" / "config_template" / "governance_mode_preset.presets.json"
)

DISPLAY_TO_PRESET = {
    "贤者": "常规档",
    "指挥": "指挥档",
    "指挥·议会": "指挥·议会档",
    "疯狂": "狂奔档",
}
PRESET_TO_DISPLAY = {preset: display for display, preset in DISPLAY_TO_PRESET.items()}

#: 渲染层 tier id → 契约键（f26 WP5 经桥应用时使用；映射仍只在本模块，渲染层不复制）
TIER_TO_PRESET = {
    "sage": "常规档",
    "command": "指挥档",
    "council": "指挥·议会档",
    "madness": "狂奔档",
}
PRESET_TO_TIER = {preset: tier for tier, preset in TIER_TO_PRESET.items()}

_PERMISSION_DEFAULT_VALUES = ("allow", "ask", "deny")

#: f26-Q1 决策来源枚举（human_approved=人类批准路径；preauthorized=人类预授权，非人类批准）
_DECISION_SOURCE_VALUES = ("human_approved", "preauthorized")

_REQUIRED_FIELDS = (
    "mode_name",
    "ec7_enabled",
    "permission_default",
    "auto_continue",
    "review_court_active",
    "description",
)

_BOOL_FIELDS = (
    "ec7_enabled",
    "auto_continue",
    "review_court_active",
    "self_compaction_exposed",
    "human_approval_required",
)


class PresetNotFoundError(Exception):
    """preset 不存在（未定义或未装载）。"""


class PresetCompileError(Exception):
    """preset 编译为 U3 策略失败（preset 内容自相矛盾/字段缺失）。"""


@dataclass(frozen=True)
class RulesetPreset:
    """治理档位 preset（9 字段；前 7 与 schema definitions.mode_preset 对齐，
    后 2 为 f26-Q1 语义分离字段，带默认值以保持向后兼容）。

    归一义务：配置缺失 decision_source / human_approval_required 时，
    load_preset 分别归一为 "human_approved" / True。
    """

    mode_name: str
    ec7_enabled: bool
    permission_default: Literal["allow", "ask", "deny"]
    auto_continue: bool
    review_court_active: bool
    description: str
    self_compaction_exposed: bool = False
    decision_source: Literal["human_approved", "preauthorized"] = "human_approved"
    human_approval_required: bool = True


@dataclass(frozen=True)
class U3Strategy:
    """编译产物：可注入 U3 控制面闸门的策略。"""

    decision_rules: List[str]
    default_reply: Literal["allow", "ask", "deny"]
    ec7_enabled: bool
    auto_continue: bool
    review_court_active: bool
    decision_source: Literal["human_approved", "preauthorized"] = "human_approved"
    human_approval_required: bool = True


def _resolve_presets_path() -> pathlib.Path:
    override = os.environ.get(ENV_PRESETS_PATH)
    if override:
        return pathlib.Path(override)
    return DEFAULT_PRESETS_PATH


def _read_document(path: pathlib.Path) -> dict:
    if not path.is_file():
        raise PresetNotFoundError(f"档位真值源不存在: {path}")
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PresetNotFoundError(f"档位真值源不可读取或 JSON 非法: {path}") from exc
    if not isinstance(document, dict):
        raise PresetNotFoundError(f"档位真值源顶层不是对象: {path}")
    return document


def _read_modes(path: pathlib.Path) -> dict:
    if not path.is_file():
        raise PresetNotFoundError(f"档位真值源不存在: {path}")
    try:
        raw = path.read_text(encoding="utf-8")
        document = json.loads(raw)
    except (OSError, ValueError) as exc:
        raise PresetNotFoundError(f"档位真值源不可读取或 JSON 非法: {path}") from exc
    if not isinstance(document, dict):
        raise PresetNotFoundError(f"档位真值源顶层不是对象: {path}")
    modes = document.get("modes")
    if not isinstance(modes, dict):
        raise PresetNotFoundError(f"档位真值源缺少 modes 对象: {path}")
    return modes


def load_preset(preset_name: str) -> RulesetPreset:
    """装载指定档位的 ruleset preset（preset_name 即档位标识，如 "常规档"）。

    缺失 decision_source / human_approval_required 时：已知档位按 Q1 契约语义回落
    （狂奔档 = preauthorized/False；常规/指挥档 = human_approved/True）；
    未知档位按保守值 human_approved / True 回落。s0601 补口后 presets 显式值优先。

    Raises:
        PresetNotFoundError: preset 不存在或真值源不可用。
        PresetCompileError: decision_source 非法枚举或 human_approval_required 非布尔。
    """
    modes = _read_modes(_resolve_presets_path())
    if preset_name not in modes:
        raise PresetNotFoundError(f"未定义档位: {preset_name}")
    entry = modes[preset_name]
    if not isinstance(entry, dict):
        raise PresetNotFoundError(f"档位定义不是对象: {preset_name}")

    missing = [name for name in _REQUIRED_FIELDS if name not in entry]
    if missing:
        raise PresetNotFoundError(
            f"档位 {preset_name} 缺少必填字段: {', '.join(missing)}"
        )

    # pre-s0601 过渡回落：真值源尚未写入 Q1 字段时，已知档位按契约语义回落
    # （狂奔档 = preauthorized/False；常规档/指挥档 = human_approved/True）。
    # s0601 补口后由 presets 显式值优先，本回落不再生效。
    if "decision_source" in entry:
        decision_source = entry["decision_source"]
    else:
        decision_source = "preauthorized" if entry["mode_name"] == "狂奔档" else "human_approved"
    if decision_source not in _DECISION_SOURCE_VALUES:
        raise PresetCompileError(
            f"档位 {preset_name} decision_source 非法: {decision_source!r}；"
            f"允许值 {list(_DECISION_SOURCE_VALUES)}"
        )
    if "human_approval_required" in entry:
        human_approval_required = entry["human_approval_required"]
    else:
        human_approval_required = entry["mode_name"] != "狂奔档"
    if not isinstance(human_approval_required, bool):
        raise PresetCompileError(
            f"档位 {preset_name} human_approval_required 必须是布尔值，"
            f"实际 {type(human_approval_required).__name__}"
        )

    return RulesetPreset(
        mode_name=entry["mode_name"],
        ec7_enabled=entry["ec7_enabled"],
        permission_default=entry["permission_default"],
        auto_continue=entry["auto_continue"],
        review_court_active=entry["review_court_active"],
        description=entry["description"],
        self_compaction_exposed=entry.get("self_compaction_exposed", False),
        decision_source=decision_source,
        human_approval_required=human_approval_required,
    )


def default_mode_name() -> str:
    """档位真值源声明的默认档（`defaults.active_mode`，f26 WP3 未应用时 fail-closed 默认）。

    Raises:
        PresetNotFoundError: 真值源不可用、缺少 defaults.active_mode 或默认档未定义。
    """
    path = _resolve_presets_path()
    document = _read_document(path)
    modes = document.get("modes")
    if not isinstance(modes, dict):
        raise PresetNotFoundError(f"档位真值源缺少 modes 对象: {path}")
    defaults = document.get("defaults")
    default_mode = defaults.get("active_mode") if isinstance(defaults, dict) else None
    if not isinstance(default_mode, str) or default_mode not in modes:
        raise PresetNotFoundError(f"档位真值源缺少合法 defaults.active_mode: {default_mode!r}")
    return default_mode


def self_compaction_gate(mode_name: str) -> bool:
    """该档是否暴露自压缩工具（与 RulesetPreset.self_compaction_exposed 同源）。

    Raises:
        PresetNotFoundError: mode_name 不是已定义档位或未装载。
    """
    return load_preset(mode_name).self_compaction_exposed


def is_human_approval_required(mode_name: str) -> bool:
    """该档受治理裁决点是否必须经人类批准（与 RulesetPreset 同源，单点判定）。

    f26-Q1：治理在岗 ≠ 人类批准。常规档 / 指挥档为 True；狂奔档（疯狂）为
    人类预授权（preauthorized），语义上不等于人类批准，故为 False。

    Raises:
        PresetNotFoundError: mode_name 不是已定义档位或未装载。
    """
    return load_preset(mode_name).human_approval_required


def _flag(value: bool) -> str:
    return "true" if value else "false"


def compile_to_u3_strategy(preset: RulesetPreset) -> U3Strategy:
    """将 preset 编译为 U3 控制面闸门可消费的策略（正交组合，非多套代码）。

    Raises:
        PresetCompileError: 编译失败（字段缺失或字段值非法）。
    """
    names = [field.name for field in dataclass_fields(RulesetPreset)]
    values = {}
    for name in names:
        if not hasattr(preset, name):
            raise PresetCompileError(f"preset 缺少字段: {name}")
        values[name] = getattr(preset, name)

    default_reply = values["permission_default"]
    if default_reply not in _PERMISSION_DEFAULT_VALUES:
        raise PresetCompileError(
            f"permission_default 非法: {default_reply!r}；"
            f"允许值 {list(_PERMISSION_DEFAULT_VALUES)}"
        )

    mode_name = values["mode_name"]
    if not isinstance(mode_name, str) or not mode_name:
        raise PresetCompileError(f"mode_name 非法: {mode_name!r}")
    if not isinstance(values["description"], str):
        raise PresetCompileError("description 必须是字符串")

    for name in _BOOL_FIELDS:
        if not isinstance(values[name], bool):
            raise PresetCompileError(f"{name} 必须是布尔值，实际 {type(values[name]).__name__}")

    decision_source = values["decision_source"]
    if decision_source not in _DECISION_SOURCE_VALUES:
        raise PresetCompileError(
            f"decision_source 非法: {decision_source!r}；"
            f"允许值 {list(_DECISION_SOURCE_VALUES)}"
        )

    decision_rules = [
        f"permission_default={default_reply}",
        f"ec7_enabled={_flag(values['ec7_enabled'])}",
        f"auto_continue={_flag(values['auto_continue'])}",
        f"review_court_active={_flag(values['review_court_active'])}",
        f"decision_source={decision_source}",
        f"human_approval_required={_flag(values['human_approval_required'])}",
    ]

    return U3Strategy(
        decision_rules=decision_rules,
        default_reply=default_reply,
        ec7_enabled=values["ec7_enabled"],
        auto_continue=values["auto_continue"],
        review_court_active=values["review_court_active"],
        decision_source=decision_source,
        human_approval_required=values["human_approval_required"],
    )
