# -*- coding: utf-8 -*-
"""能力幂等键派生（f28 WP1 机制层 · 纯函数）。

定位
    f28 能力融汇的「机制层幂等键唯一派生点」：桥层与渲染层**引用同一格式/同一
    函数结果**，不得各自拼串（f28-C6 三处同源）。

格式
    ``cap.<capability>:<sessionID>:<target...>[:<requestID>]``

规则
    - 能力 id 必须属于受控清单（未知 → `UnknownCapabilityError`）。
    - 会话 id / 目标段不得为空串或含 ``:``（避免键歧义）。
    - ``requestID`` 只用于「创造型」能力（fork / branch / regenerate）：
      创造型必须给，非创造型不得给（防幂等键双源漂移）。
    - 纯函数、无状态、无 IO：同输入必得同键。
"""

from __future__ import annotations

from typing import Iterable, List, Optional, Tuple

CAPABILITIES: Tuple[str, ...] = (
    "revert",
    "unrevert",
    "compact",
    "fork",
    "title.update",
    "session.delete",
    "message.delete",
    "part.delete",
    "part.update",
    "regenerate",
    "branch",
    "export",
)

#: 创造型能力：key 必须携带 requestID（重复触发据此收敛到同一资源）
CREATIVE_CAPABILITIES: frozenset = frozenset({"fork", "branch", "regenerate"})

#: 需要至少一个 target 段的能力（其余允许会话级键）
_TARGET_REQUIRED = frozenset(
    {
        "revert",
        "compact",
        "fork",
        "message.delete",
        "part.delete",
        "part.update",
        "regenerate",
        "branch",
    }
)


class UnknownCapabilityError(ValueError):
    """能力 id 不在受控清单内。"""


def normalize_capability(capability: str) -> str:
    if not isinstance(capability, str) or not capability:
        raise UnknownCapabilityError(f"非法能力 id: {capability!r}")
    normalized = capability.strip()
    if normalized not in CAPABILITIES:
        raise UnknownCapabilityError(
            f"未登记能力 id: {capability!r}；受控清单 = {list(CAPABILITIES)}"
        )
    return normalized


def requires_request_id(capability: str) -> bool:
    return normalize_capability(capability) in CREATIVE_CAPABILITIES


def _segment(name: str, value: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} 不得为空")
    if ":" in value:
        raise ValueError(f"{name} 不得包含 ':'（键歧义）：{value!r}")
    return value


def idempotency_key(
    capability: str,
    session_id: str,
    targets: Iterable[str] = (),
    request_id: Optional[str] = None,
) -> str:
    """派生能力幂等键（机制层唯一派生点）。"""
    cap = normalize_capability(capability)
    sid = _segment("session_id", session_id)
    target_list: List[str] = [_segment("target", t) for t in targets]

    if cap in _TARGET_REQUIRED and not target_list:
        raise ValueError(f"能力 {cap} 至少需要一个 target 段")

    if cap in CREATIVE_CAPABILITIES:
        if request_id is None:
            raise ValueError(f"创造型能力 {cap} 必须提供 request_id")
        request_segment = _segment("request_id", request_id)
    else:
        if request_id is not None:
            raise ValueError(f"非创造型能力 {cap} 不得携带 request_id")
        request_segment = None

    parts = ["cap." + cap, sid, *target_list]
    key = ":".join(parts)
    if request_segment is not None:
        key = f"{key}:{request_segment}"
    return key


def parse_key(key: str) -> dict:
    """解析幂等键（供桥层/渲染层同源核对；不合法即抛错）。"""
    if not isinstance(key, str) or not key.startswith("cap."):
        raise ValueError(f"非法幂等键: {key!r}")
    segments = key.split(":")
    if len(segments) < 2:
        raise ValueError(f"幂等键段数不足: {key!r}")
    cap = normalize_capability(segments[0][4:])
    sid = _segment("session_id", segments[1])
    rest = segments[2:]
    request_id = None
    if cap in CREATIVE_CAPABILITIES:
        if not rest:
            raise ValueError(f"创造型能力 {cap} 的键缺少 request_id")
        request_id = rest.pop()
    return {
        "capability": cap,
        "session_id": sid,
        "targets": rest,
        "request_id": request_id,
    }
