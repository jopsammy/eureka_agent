# -*- coding: utf-8 -*-
"""f23 P-04 段栈装配契约在模块0 的落点 · f26 WP3/WP9 提示词段注册表。

职责：登记提示词段，并按「档位（mode_name）+ 能力特性（features）」装配为单段文本。

设计约束（变更档 `20261101_模块0_段栈与能力暴露桥接.md` §二）：

- **不做自动发现**：自动发现会把导入副作用交给文件系统，缺段/多段都不可控；
  本包在模块末尾**显式导入**并各注册一次，导入失败即抛（禁止静默缺段）。
- **装配无匹配返回空串**：档位未匹配、特性未满足都不是错误，`collect_segments`
  必须返回 `""` 而不是抛错（调用方按「不注入」处理）。
- **段序 = order 升序**（同 order 按 key 兜底），以 `\\n\\n` 连接。
"""

from dataclasses import dataclass
from typing import Callable, Iterable

__all__ = [
    "Segment",
    "SEGMENT_SEPARATOR",
    "register_segment",
    "collect_segments",
    "list_segments",
]

SEGMENT_SEPARATOR = "\n\n"


@dataclass(frozen=True)
class Segment:
    """一个提示词段。

    Attributes:
        key: 段唯一标识（注册表主键，重名注册抛 ``ValueError``）。
        text: 段正文（中文提示词）。
        modes: 允许注入的档位名；``None`` = 全档可注入。
        features: 注入所需的**能力特性**集合（如 ``{"compaction"}``）；
            必须是本轮实际暴露特性的子集才命中。**档位不得用本字段表达**。
        order: 装配序号，升序在前。
        text_resolver: 可选的文本解析器；非 ``None`` 时装配取 ``text_resolver()``
            而非静态 ``text``（用于人类可覆盖的段，如议会纪律段）。默认 ``None``，
            既有静态段行为逐字节不变。
    """

    key: str
    text: str
    modes: frozenset[str] | None = None
    features: frozenset[str] = frozenset()
    order: int = 0
    text_resolver: Callable[[], str] | None = None


_REGISTRY: dict[str, Segment] = {}


def register_segment(segment: Segment) -> None:
    """登记一个提示词段。

    Raises:
        TypeError: 入参不是 :class:`Segment`。
        ValueError: ``key`` 已被登记（重名即抛，禁止静默覆盖）。
    """
    if not isinstance(segment, Segment):
        raise TypeError(
            f"register_segment expects Segment, got {type(segment).__name__}"
        )
    if segment.key in _REGISTRY:
        raise ValueError(f"prompt segment already registered: {segment.key!r}")
    _REGISTRY[segment.key] = segment


def _sorted_segments() -> list[Segment]:
    return sorted(_REGISTRY.values(), key=lambda seg: (seg.order, seg.key))


def _segment_text(seg: Segment) -> str:
    """取段文本：有 ``text_resolver`` 走解析器（动态覆盖），否则用静态 ``text``。"""
    return seg.text_resolver() if seg.text_resolver is not None else seg.text


def collect_segments(mode_name: str, features: Iterable[str] = ()) -> str:
    """装配当前档位下应注入的段文本。

    Args:
        mode_name: 当前档位名（契约键：``常规档`` / ``指挥档`` / ``指挥·议会档`` /
            ``狂奔档``）。
        features: 本轮实际暴露的能力特性集合。

    Returns:
        命中段的文本以 ``"\\n\\n"`` 连接；**无命中返回空串**（不抛错）。
    """
    wanted = frozenset(features)
    selected = [
        seg
        for seg in _sorted_segments()
        if (seg.modes is None or mode_name in seg.modes) and seg.features <= wanted
    ]
    return SEGMENT_SEPARATOR.join(_segment_text(seg) for seg in selected)


def list_segments() -> list[str]:
    """返回已登记段的 key 列表（按 order 升序，同 order 按 key）。"""
    return [seg.key for seg in _sorted_segments()]


# 显式注册（f26 WP3 / WP9 各一文件，区段所有权隔离；command_discipline 承载
# 指挥档与疯狂档两个派生段，各自 key 独立、档位不重叠）。
# 导入失败即抛 —— 缺段属于契约破坏，不得静默降级为「少注入一段」。
from .compaction_discipline import COMPACTION_DISCIPLINE_SEGMENT  # noqa: E402
from .command_discipline import (  # noqa: E402
    COMMAND_DISCIPLINE_SEGMENT,
    MADNESS_DISCIPLINE_SEGMENT,
)
from .council_discipline import COUNCIL_DISCIPLINE_SEGMENT  # noqa: E402

register_segment(COMPACTION_DISCIPLINE_SEGMENT)
register_segment(COMMAND_DISCIPLINE_SEGMENT)
register_segment(MADNESS_DISCIPLINE_SEGMENT)
register_segment(COUNCIL_DISCIPLINE_SEGMENT)
