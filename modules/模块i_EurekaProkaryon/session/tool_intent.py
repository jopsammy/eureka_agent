"""工具意图判定 + 工具提供策略（V5=A）。

`has_tool_intent`（确定性词表）**仅作观测/提示**，不再作为「是否给模型工具」的裁决门。
V5=A（人类 2026-11-24 裁决）：**默认向模型提供工具，除非明显不需要**。
「明显不需要」= 空的 / 纯空白用户文本（窄、确定性、可辩护：无事可做时工具无从施展）。
运维开关 `EUREKA_TOOL_POLICY=legacy` 逐字回退旧硬门（无词表意图即 `tools=None`），
用于对照与事故回退；缺省/其它值 = `default`（默认给工具）。

纪律：
- **确定性规则**（正则），不是 LLM 判定：同一输入永远同一输出。
- 工具名**从** ``builtin_tools.TOOL_SPECS`` **提取**，不硬编码——登记表新增工具自动生效。
- 词边界匹配：``toolbox`` / ``f701_echo_backup`` / ``xf701_echo`` 不得误命中
  （边界字符集只取 ASCII 字母 / 数字 / 下划线：中文不是词字符，``调用f701_echo工具`` 仍应命中）。
- 大小写不敏感（英文）；中文按字面。
- 只回答「用户这一轮是否表达了要用工具」，不做语义理解，也不承担安全裁决。
"""

from __future__ import annotations

import os
import re

import builtin_tools

# 通用英文短语（不依赖具体工具名）
_GENERIC_EN = (
    re.compile(r"\btool\s*calls?\b", re.IGNORECASE),      # tool call / tool calls
    re.compile(r"\buse\s+the\s+tool\b", re.IGNORECASE),   # use the tool
)

# 通用中文短语
_GENERIC_ZH = (
    re.compile(r"使用工具"),
    re.compile(r"调用工具"),
    re.compile(r"用[^\n]{0,20}?工具"),                     # 用 <...> 工具
)

_WORD_CHARS = "A-Za-z0-9_"

# (工具名元组, 已编译规则元组)——登记表变化时自动重建（缓存键 = 工具名元组）。
_cache: tuple[tuple[str, ...], tuple[re.Pattern[str], ...]] | None = None


def _tool_names() -> tuple[str, ...]:
    """从 ``TOOL_SPECS`` 提取已注册工具名（按登记顺序，去重保序）。"""
    names: list[str] = []
    for spec in builtin_tools.TOOL_SPECS:
        if not isinstance(spec, dict):
            continue
        function = spec.get("function")
        if not isinstance(function, dict):
            continue
        name = function.get("name")
        if isinstance(name, str) and name.strip() and name.strip() not in names:
            names.append(name.strip())
    return tuple(names)


def _name_pattern(names: tuple[str, ...]) -> re.Pattern[str]:
    alternatives = "|".join(re.escape(name) for name in names)
    # ``use the <tool>`` / ``call <tool>`` / 裸工具名 均由该词边界规则覆盖。
    return re.compile(
        rf"(?<![{_WORD_CHARS}])(?:{alternatives})(?![{_WORD_CHARS}])",
        re.IGNORECASE,
    )


def _patterns() -> tuple[re.Pattern[str], ...]:
    global _cache
    names = _tool_names()
    if _cache is not None and _cache[0] == names:
        return _cache[1]
    patterns: list[re.Pattern[str]] = []
    if names:
        patterns.append(_name_pattern(names))
    patterns.extend(_GENERIC_EN)
    patterns.extend(_GENERIC_ZH)
    compiled = tuple(patterns)
    _cache = (names, compiled)
    return compiled


def has_tool_intent(text: str) -> bool:
    """本轮用户文本是否表达了「使用工具」的意图（确定性判定）。

    **观测/提示用**（写入 ``message.assistant.tool_intent``）；V5=A 起**不作为**是否
    向模型提供工具的裁决门（裁决见 :func:`should_provide_tools`）。
    """
    if not isinstance(text, str) or not text:
        return False
    return any(pattern.search(text) for pattern in _patterns())


# ---------------------------------------------------------------------------
# V5=A tool-offer policy (default give tools; legacy = old word-list gate)
# ---------------------------------------------------------------------------
TOOL_POLICY_ENV = "EUREKA_TOOL_POLICY"
POLICY_DEFAULT = "default"
POLICY_LEGACY = "legacy"


def resolve_tool_policy(environ=None) -> str:
    """解析工具提供策略：``legacy`` 逐字回退旧硬门；其它/缺省 = ``default``。"""
    source = os.environ if environ is None else environ
    raw = source.get(TOOL_POLICY_ENV, POLICY_DEFAULT)
    return POLICY_LEGACY if str(raw).strip().lower() == POLICY_LEGACY else POLICY_DEFAULT


def is_obviously_no_tool(text) -> bool:
    """「明显不需要工具」的窄判定：仅空 / 纯空白文本。

    确定性、可辩护：用户这一轮没有任何可作用的内容，工具无从施展。**不**做语义
    猜测（「What is 2+2?」等虽简单，但仍有对象、仍可能用工具，故**不**在此列）。
    """
    return not isinstance(text, str) or not text.strip()


def should_provide_tools(text, *, policy: str | None = None, environ=None) -> bool:
    """本轮是否向模型提供工具（V5=A 裁决门）。

    - ``default``：除非 :func:`is_obviously_no_tool`（空/纯空白），一律提供工具；
    - ``legacy``：逐字回退旧硬门 ``has_tool_intent``（无词表意图即不提供）。
    """
    if policy is None:
        policy = resolve_tool_policy(environ)
    if policy == POLICY_LEGACY:
        return has_tool_intent(text)
    return not is_obviously_no_tool(text)
