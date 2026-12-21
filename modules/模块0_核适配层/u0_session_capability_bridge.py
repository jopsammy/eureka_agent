# -*- coding: utf-8 -*-
"""f28 WP2 · 桥层核能力路由适配（请求描述层，不直连核）。

定位
    f28 能力融汇的「桥层」：把能力 id 映射为核会话路由形状，供
    ``u0_http_bridge`` 在自身路由表中装配。本模块**不**启动 HTTP server、
    **不**发起网络请求、**不** import 核适配实现（``u0_kernel_adapter``）。

路径形状
    本模块只产出**核形状**路径，例如 ``/session/{session_id}/revert``。
    对外 ``/api/session/...`` 由 ``u0_http_bridge`` 统一前缀，本模块**不**自行
    加 ``/api``（避免双前缀漂移）。

幂等键同源（f28-C6）
    本模块**不拼串**。幂等键来源二选一：

    1. 调用方通过 ``idempotency_key=`` 显式传入（若已注入派生函数，则做同源
       校验，不一致即拒）；
    2. 通过 ``register_key_deriver(fn)`` 注入机制层派生函数（f28 WP1
       ``模块3.capability_keys.idempotency_key``）。

    两者都没有 → :class:`BridgeCapabilityError`（拒绝静默产出无键请求）。

能力 id 与核路由名
    ``compact`` 对外（桥/渲染/f26 词表）用 ``compact``，核端点为
    ``POST /session/{session_id}/summarize``——这是**显式映射**，见
    ``CAPABILITY_ROUTES["compact"]``。

异常分型
    ``map_error`` 把核/网络返回压成稳定形状
    ``{category, retryable, status, message}``，供桥层与渲染层共用。
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

#: 受控能力清单（顺序与 ``模块3.capability_keys.CAPABILITIES`` 一致；测试断言集合相等）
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

#: 能力 id → 核路由形状（``method=None`` / ``path=None`` = 无核路由的本地能力）
CAPABILITY_ROUTES: Dict[str, Dict[str, Any]] = {
    "revert": {
        "method": "POST",
        "path": "/session/{session_id}/revert",
        "idempotent": True,
        "reuse": None,
        "note": "回滚到指定消息（message_id 进载荷）；重复触发收敛到同一回滚点",
    },
    "unrevert": {
        "method": "POST",
        "path": "/session/{session_id}/unrevert",
        "idempotent": True,
        "reuse": None,
        "note": "恢复全部已回滚消息（会话级）",
    },
    "compact": {
        "method": "POST",
        "path": "/session/{session_id}/summarize",
        "idempotent": True,
        "reuse": None,
        "note": "对外 id=compact，核路由名=summarize（显式映射；f26 词表一致）",
    },
    "fork": {
        "method": "POST",
        "path": "/session/{session_id}/fork",
        "idempotent": True,
        "reuse": None,
        "note": "在指定消息点分叉；创造型（必须 request_id），重复键返回同一子会话",
    },
    "title.update": {
        "method": "PATCH",
        "path": "/session/{session_id}",
        "idempotent": True,
        "reuse": None,
        "note": "改会话标题（UpdatePayload.title）",
    },
    "session.delete": {
        "method": "DELETE",
        "path": "/session/{session_id}",
        "idempotent": True,
        "reuse": None,
        "note": "删除会话（终态幂等：二次调用稳定返回已不存在/成功）",
    },
    "message.delete": {
        "method": "DELETE",
        "path": "/session/{session_id}/message/{message_id}",
        "idempotent": True,
        "reuse": None,
        "note": "删除消息（不回滚文件变更）",
    },
    "part.delete": {
        "method": "DELETE",
        "path": "/session/{session_id}/message/{message_id}/part/{part_id}",
        "idempotent": True,
        "reuse": None,
        "note": "删除消息片段",
    },
    "part.update": {
        "method": "PATCH",
        "path": "/session/{session_id}/message/{message_id}/part/{part_id}",
        "idempotent": True,
        "reuse": None,
        "note": "修改消息片段（幂等依据版本/hash）",
    },
    "regenerate": {
        "method": "POST",
        "path": "/session/{session_id}/prompt",
        "idempotent": False,
        "reuse": "prompt",
        "note": "复用既有 prompt 通道（reuse）；属创造型，产生新 assistant 回合",
    },
    "branch": {
        "method": "POST",
        "path": "/session/{session_id}/fork",
        "idempotent": True,
        "reuse": "fork",
        "note": "UI 分支与核 fork 语义不同，但桥端点同构（复用 fork 路由）；capability id 保留 branch",
    },
    "export": {
        "method": None,
        "path": None,
        "idempotent": False,
        "reuse": None,
        "note": "无核路由（本地能力）；不得构造桥请求",
    },
}


class BridgeCapabilityError(ValueError):
    """桥层能力请求构造失败（缺参 / 无键 / 同源校验失败等）。"""


class UnknownCapabilityError(BridgeCapabilityError):
    """能力 id 不在本模块受控清单内。"""


_key_deriver: Optional[Callable[..., str]] = None


def register_key_deriver(fn: Callable[..., str]) -> None:
    """注入机制层幂等键派生函数（唯一允许的自动派生来源）。

    ``fn`` 的调用形状与 ``模块3.capability_keys.idempotency_key`` 一致：
    ``fn(capability, session_id, targets, request_id) -> str``。
    """
    global _key_deriver
    if not callable(fn):
        raise BridgeCapabilityError("幂等键派生函数必须可调用")
    _key_deriver = fn


def get_key_deriver() -> Optional[Callable[..., str]]:
    return _key_deriver


def reset_key_deriver() -> None:
    """清除已注入的派生函数（测试隔离用）。"""
    global _key_deriver
    _key_deriver = None


def normalize_capability(capability: str) -> str:
    if not isinstance(capability, str) or not capability.strip():
        raise UnknownCapabilityError(f"非法能力 id: {capability!r}")
    normalized = capability.strip()
    if normalized not in CAPABILITY_ROUTES:
        raise UnknownCapabilityError(
            f"未登记能力 id: {capability!r}；受控清单 = {list(CAPABILITIES)}"
        )
    return normalized


def _require_segment(name: str, value: Optional[str]) -> str:
    if not isinstance(value, str) or not value:
        raise BridgeCapabilityError(f"{name} 不得为空")
    if ":" in value:
        raise BridgeCapabilityError(f"{name} 不得包含 ':'（幂等键歧义）：{value!r}")
    return value


def _title_target(body: Any) -> List[str]:
    if isinstance(body, dict):
        title = body.get("title")
        if isinstance(title, str) and title.strip():
            return [title.strip()]
    return []


def _targets_for(
    capability: str,
    *,
    message_id: Optional[str],
    part_id: Optional[str],
    request_id: Optional[str],
    body: Any,
) -> List[str]:
    if capability == "revert":
        targets = [_require_segment("message_id", message_id)]
        if part_id:
            targets.append(_require_segment("part_id", part_id))
        return targets
    if capability == "compact":
        # compact 是**会话级**能力（渲染层不传 messageID）；缺省用会话级
        # target "session"（向后兼容旧调用）。生产桥 f28-C6 会改为传入
        # **内容边界键**（排除 compaction 消息的稳定指纹），见 `targets=` 覆盖。
        if message_id:
            targets = [_require_segment("message_id", message_id)]
            if part_id:
                targets.append(_require_segment("part_id", part_id))
            return targets
        return ["session"]
    if capability in ("fork", "branch", "regenerate"):
        if request_id is None:
            raise BridgeCapabilityError(f"创造型能力 {capability} 必须提供 request_id")
        if message_id:
            return [_require_segment("message_id", message_id)]
        if capability == "regenerate":
            raise BridgeCapabilityError("regenerate 必须提供 message_id")
        # fork/branch 在无 messageID 时按会话级分叉（既有生产行为），target 用 "session"。
        return ["session"]
    if capability == "title.update":
        return _title_target(body)
    if capability == "message.delete":
        return [_require_segment("message_id", message_id)]
    if capability in ("part.delete", "part.update"):
        return [
            _require_segment("message_id", message_id),
            _require_segment("part_id", part_id),
        ]
    return []


def build_request(
    capability: str,
    session_id: str,
    *,
    message_id: Optional[str] = None,
    part_id: Optional[str] = None,
    request_id: Optional[str] = None,
    body: Any = None,
    idempotency_key: Optional[str] = None,
    targets: Optional[Iterable[str]] = None,
) -> Dict[str, Any]:
    """构造核形状请求描述 ``{capability, method, path, idempotency_key, body}``。

    - ``path`` 为核形状（``/session/...``），**不含** ``/api`` 前缀。
    - ``idempotency_key`` 由机制层派生函数注入或调用方显式传入；两者都没有即抛
      :class:`BridgeCapabilityError`。显式传入时若已注入派生函数，会做同源校验。
    - ``targets`` 显式覆盖键目标段（f28-C6：compact 内容边界键由调用方按核消息
      计算后传入；缺省仍走 ``_targets_for`` 的既有规则）。
    - ``export`` 等无核路由能力不得构造桥请求。
    """
    cap = normalize_capability(capability)
    route = CAPABILITY_ROUTES[cap]
    if route["path"] is None:
        raise BridgeCapabilityError(f"能力 {cap} 无核路由（本地能力），不得构造桥请求")

    sid = _require_segment("session_id", session_id)
    path = route["path"]
    if "{message_id}" in path:
        message_id = _require_segment("message_id", message_id)
    if "{part_id}" in path:
        part_id = _require_segment("part_id", part_id)
    path = path.format(session_id=sid, message_id=message_id, part_id=part_id)

    if targets is None:
        target_list = _targets_for(
            cap,
            message_id=message_id,
            part_id=part_id,
            request_id=request_id,
            body=body,
        )
    else:
        target_list = [_require_segment("target", str(item)) for item in targets]

    deriver = _key_deriver
    if idempotency_key is None:
        if deriver is None:
            raise BridgeCapabilityError(
                "未注入幂等键派生函数：请 register_key_deriver(...) 或显式传入 idempotency_key"
            )
        try:
            derived = deriver(cap, sid, target_list, request_id)
        except BridgeCapabilityError:
            raise
        except Exception as exc:
            raise BridgeCapabilityError(f"幂等键派生失败：{exc}") from exc
        if not isinstance(derived, str) or not derived:
            raise BridgeCapabilityError(f"幂等键派生结果非法：{derived!r}")
        idempotency_key = derived
    elif deriver is not None:
        try:
            expected = deriver(cap, sid, target_list, request_id)
        except BridgeCapabilityError:
            raise
        except Exception as exc:
            raise BridgeCapabilityError(f"幂等键同源校验失败：{exc}") from exc
        if idempotency_key != expected:
            raise BridgeCapabilityError(
                "幂等键与机制层派生不一致（三处同源校验）："
                f"传入={idempotency_key!r} 期望={expected!r}"
            )

    return {
        "capability": cap,
        "method": route["method"],
        "path": path,
        "idempotency_key": idempotency_key,
        "body": body,
    }


def is_idempotent(capability: str) -> bool:
    """能力是否幂等（``regenerate`` 属创造型、``export`` 为本地能力 → False）。"""
    return bool(CAPABILITY_ROUTES[normalize_capability(capability)]["idempotent"])


_ERROR_MESSAGES = {
    "not_found": "目标资源不存在",
    "invalid": "请求不合法",
    "conflict": "目标状态冲突",
    "server": "核服务端错误",
    "network": "网络不可达",
    "unknown": "未分类错误",
}


def _error_message(body: Any, category: str) -> str:
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            message = error.get("message") or error.get("name")
            if isinstance(message, str) and message:
                return message
        elif isinstance(error, str) and error:
            return error
        for key in ("message", "detail"):
            value = body.get(key)
            if isinstance(value, str) and value:
                return value
    elif isinstance(body, str) and body:
        return body
    return _ERROR_MESSAGES.get(category, _ERROR_MESSAGES["unknown"])


def map_error(status_code: Optional[int], body: Any) -> Dict[str, Any]:
    """把核/网络错误压成稳定分型 ``{category, retryable, status, message}``。

    - ``None`` → ``network``（可重试）
    - ``404`` → ``not_found``（不可重试）
    - ``400`` / ``422`` → ``invalid``（不可重试）
    - ``409`` → ``conflict``（不可重试）
    - ``5xx`` → ``server``（可重试）
    - 其余 → ``unknown``（不可重试）
    """
    if status_code is None:
        category, retryable = "network", True
    elif status_code == 404:
        category, retryable = "not_found", False
    elif status_code in (400, 422):
        category, retryable = "invalid", False
    elif status_code == 409:
        category, retryable = "conflict", False
    elif isinstance(status_code, int) and 500 <= status_code <= 599:
        category, retryable = "server", True
    else:
        category, retryable = "unknown", False
    return {
        "category": category,
        "retryable": retryable,
        "status": status_code,
        "message": _error_message(body, category),
    }
