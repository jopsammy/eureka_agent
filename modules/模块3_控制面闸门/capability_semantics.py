# -*- coding: utf-8 -*-
"""f28 WP1 · 能力语义与幂等策略（机制层 · 纯函数）。

定位
    f28「能力融汇」的**机制层语义定义点**：为受控的 12 个能力逐项给出
    ① eureka 语义（回滚不改会话主权、压缩点边界、分叉主权归子会话、删除终态…）；
    ② 幂等分类；③ 幂等键来源指针（唯一来源 = ``capability_keys.idempotency_key``）。

边界
    - **不 import 模块0**（I4 / 红线 5）；与桥层 ``CAPABILITY_ROUTES`` 的一致性
      只在测试里交叉核对。
    - **不拼串**：本模块不自行构造幂等键；``derive_key`` 直接委托
      ``capability_keys.idempotency_key``。
    - **纯函数、无 IO、无状态**：同输入必得同语义/同键。

幂等分类（``IDEMPOTENCY_KINDS``）
    - ``natural``     自然幂等：同一目标值重复写入不产生额外副作用。
    - ``convergent``  收敛幂等：以目标/内容边界为收敛点，重复触发收敛到同一状态。
    - ``replay``      账本回放幂等：重复键由桥层账本直接回放（不发核请求），且非创造型。
    - ``creative``    创造型：产生新资源，必须携带 requestID，重复键经回放收敛。
    - ``terminal``    终态幂等：删除类，二次触发稳定返回「已不存在/成功」。
    - ``local``       本地能力：无核路由，不改变会话状态。

与 ``capability_keys`` / C6 实现的一致性
    - ``creative`` ⟺ ``capability_keys.CREATIVE_CAPABILITIES``
    - ``requires_target`` ⟺ ``capability_keys._TARGET_REQUIRED``
    - ``replay`` ⟺ C6 账本 ``REPLAYABLE_CAPABILITIES - CREATIVE_CAPABILITIES``
      （即 ``{compact}``；跨模块核对只在测试内，生产不 import 模块0）

    前两处由 ``validate_semantics`` 断言；C6 实现一致性由测试交叉核对。本模块不复制
    第二套能力清单定义。
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterable, Mapping, Optional, Tuple

from . import capability_keys

#: 语义契约版本（新增能力/改变分类即升 MINOR；改语义口径即升 MINOR/MAJOR）。
#: 1.1.0（2026-11-04）：compact 分类 convergent → replay（对齐 C6 账本回放/内容边界键）。
SEMANTIC_VERSION = "1.1.0"

#: 幂等键唯一来源（不得在本模块另拼串）。
KEY_SOURCE = "模块3_控制面闸门.capability_keys.idempotency_key"

#: 合法幂等分类。
IDEMPOTENCY_KINDS: Tuple[str, ...] = (
    "natural",
    "convergent",
    "replay",
    "creative",
    "terminal",
    "local",
)


@dataclass(frozen=True)
class CapabilitySemantic:
    """单个能力的 eureka 语义与幂等策略（不可变值对象）。"""

    capability: str
    eureka_semantic: str
    idempotency: str
    key_source: str
    requires_target: bool


def _s(
    capability: str,
    eureka_semantic: str,
    idempotency: str,
    requires_target: bool,
) -> CapabilitySemantic:
    return CapabilitySemantic(
        capability=capability,
        eureka_semantic=eureka_semantic,
        idempotency=idempotency,
        key_source=KEY_SOURCE,
        requires_target=requires_target,
    )


#: 12 能力语义（顺序与 ``capability_keys.CAPABILITIES`` 一致）。
_ALL_SEMANTICS: Tuple[CapabilitySemantic, ...] = (
    _s(
        "revert",
        "回滚到指定消息：撤销其后的会话效果，但不改变会话主权与既有压缩点边界；"
        "重复回滚到同一消息收敛到同一回滚点。",
        "convergent",
        True,
    ),
    _s(
        "unrevert",
        "恢复全部已回滚消息：会话级操作，不改变会话主权；重复恢复无额外副作用。",
        "natural",
        False,
    ),
    _s(
        "compact",
        "压缩会话上下文并生成压缩点：以内容边界键（排除 compaction 消息的稳定指纹）"
        "收敛，重复压缩同一内容边界由账本回放、不发核请求，不产生第二条压缩入库，"
        "也不改变会话主权。",
        "replay",
        True,
    ),
    _s(
        "fork",
        "在指定消息点分叉出新会话：分叉出的会话主权归子会话、父会话不被改写；"
        "创造型操作按 requestID 收敛到同一子会话。",
        "creative",
        True,
    ),
    _s(
        "title.update",
        "更新会话标题：只改标题字段，不触发会话重建，不改变会话主权。",
        "natural",
        False,
    ),
    _s(
        "session.delete",
        "删除会话及其数据：终态操作，二次触发稳定返回「已不存在/成功」，"
        "不产生第二个副作用。",
        "terminal",
        False,
    ),
    _s(
        "message.delete",
        "删除单条消息：不回收该消息已产生的文件变更；终态操作，"
        "重复删除稳定收敛到「已不存在」。",
        "terminal",
        True,
    ),
    _s(
        "part.delete",
        "删除消息片段：终态操作，重复删除稳定收敛到「已不存在」，"
        "不改动同消息其他片段。",
        "terminal",
        True,
    ),
    _s(
        "part.update",
        "更新消息片段内容：以目标片段为收敛点，同内容重复更新不产生额外副作用"
        "（版本/hash 依据）。",
        "natural",
        True,
    ),
    _s(
        "regenerate",
        "重新生成 assistant 回合：创造型操作，按 requestID 收敛，"
        "不重复消耗同一请求的生成副作用。",
        "creative",
        True,
    ),
    _s(
        "branch",
        "UI 消息分支：复用核 fork 端点但保留独立能力 id；创造型操作，"
        "按 requestID 收敛到同一分支，不改父会话主权。",
        "creative",
        True,
    ),
    _s(
        "export",
        "本地导出能力（无核路由）：纯本地副作用，不改变会话状态，"
        "重复导出得到同一内容快照。",
        "local",
        False,
    ),
)

#: 只读映射：能力 id → 语义。
SEMANTICS: Mapping[str, CapabilitySemantic] = MappingProxyType(
    {sem.capability: sem for sem in _ALL_SEMANTICS}
)


def semantics_for(capability: str) -> CapabilitySemantic:
    """取单个能力的语义（未知能力 → ``UnknownCapabilityError``）。"""
    cap = capability_keys.normalize_capability(capability)
    return SEMANTICS[cap]


def all_capabilities() -> Tuple[CapabilitySemantic, ...]:
    """按受控顺序返回全部 12 项语义（不可变元组）。"""
    return _ALL_SEMANTICS


def derive_key(
    capability: str,
    session_id: str,
    targets: Iterable[str] = (),
    request_id: Optional[str] = None,
) -> str:
    """派生幂等键——**唯一来源** = ``capability_keys.idempotency_key``。

    本函数只做委托，不自行拼串；缺 target / 缺 requestID 等错误由底层
    ``capability_keys`` 以稳定 ``ValueError`` 抛出（fail-closed）。
    """
    return capability_keys.idempotency_key(
        capability=capability,
        session_id=session_id,
        targets=targets,
        request_id=request_id,
    )


def validate_semantics(
    semantics: Optional[Mapping[str, CapabilitySemantic]] = None,
) -> None:
    """断言语义表与 ``capability_keys`` 一致（机判；不一致即 ``AssertionError``）。

    校验项：
    1. 能力集合 == ``capability_keys.CAPABILITIES``（12/12，无多余/无缺失）；
    2. 每项分类 ∈ ``IDEMPOTENCY_KINDS``；
    3. ``creative`` ⟺ ``CREATIVE_CAPABILITIES``；
    4. ``requires_target`` ⟺ ``_TARGET_REQUIRED``；
    5. ``key_source`` 唯一且等于 ``KEY_SOURCE``；语义文本非空。
    """
    table = SEMANTICS if semantics is None else semantics

    expected = set(capability_keys.CAPABILITIES)
    actual = set(table)
    assert actual == expected, (
        f"能力集合与 capability_keys 不一致：缺失={sorted(expected - actual)} "
        f"多余={sorted(actual - expected)}"
    )

    creative = set(capability_keys.CREATIVE_CAPABILITIES)
    target_required = set(capability_keys._TARGET_REQUIRED)  # noqa: SLF001

    for cap in capability_keys.CAPABILITIES:
        sem = table[cap]
        assert sem.capability == cap, f"{cap}: capability 字段漂移 {sem.capability!r}"
        assert isinstance(sem.eureka_semantic, str) and sem.eureka_semantic.strip(), (
            f"{cap}: eureka_semantic 缺失"
        )
        assert sem.idempotency in IDEMPOTENCY_KINDS, (
            f"{cap}: 非法幂等分类 {sem.idempotency!r}；合法值={IDEMPOTENCY_KINDS}"
        )
        assert (sem.idempotency == "creative") == (cap in creative), (
            f"{cap}: creative 分类与 CREATIVE_CAPABILITIES 不一致 "
            f"(semantics={sem.idempotency!r}, creative={cap in creative})"
        )
        assert sem.requires_target == (cap in target_required), (
            f"{cap}: requires_target 与 _TARGET_REQUIRED 不一致 "
            f"(semantics={sem.requires_target}, expected={cap in target_required})"
        )
        assert sem.key_source == KEY_SOURCE, (
            f"{cap}: key_source 必须指向 {KEY_SOURCE}，实际 {sem.key_source!r}"
        )


validate_semantics()
