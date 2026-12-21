# -*- coding: utf-8 -*-
"""f28 I4 · 能力语义投影**消费者**（模块0 只读 public 契约）。

定位
    模块0（核适配层）**只依赖 public 契约**读取能力语义投影，**不 import 模块3**。
    数据流：模块3 生产者写投影 → 本消费者读文件 + 按
    ``public/schema/capability/capability_semantics.schema.json`` 校验 → 桥路由
    ``GET /api/capability/semantics`` 原样返回。

边界
    - 本文件**零** ``模块3`` import（也不 import 其内部实现）。
    - 只读：不写投影、不改模块3 状态；校验失败 fail-closed（抛
      ``CapabilitySemanticsContractError``，由桥层映射为 5xx/启动失败）。
    - JSON Schema 校验只在**冷路径**（首次读取 / 文件 mtime 变化）执行一次并缓存；
      端点每次返回深拷贝，不在请求热路径重复跑校验器（对齐模块0 热路径纪律）。
    - 契约结构版本 = ``SUPPORTED_SCHEMA_VERSION``；与 ``semanticVersion``（模块3
      内容版本）正交，后者只透传、不解释。
"""

from __future__ import annotations

import copy
import json
import os
import threading
from typing import Any, Dict, Optional, Tuple

#: 本消费者支持的公共契约结构版本。
SUPPORTED_SCHEMA_VERSION = "1.0.0"

#: 幂等分类合法值（与 public schema enum 对齐；防御性重复校验）。
IDEMPOTENCY_KINDS = frozenset(
    {"natural", "convergent", "replay", "creative", "terminal", "local"}
)

#: 生产者发布物的默认相对路径（可被 EUREKA_CAPABILITY_SEMANTICS_PATH 覆盖）。
DEFAULT_PROJECTION_REL = os.path.join(
    "modules", "模块3_控制面闸门", "data", "capability_semantics.projection.json"
)

#: 公共契约 schema 的默认相对路径（可被 EUREKA_CAPABILITY_SEMANTICS_SCHEMA 覆盖）。
DEFAULT_SCHEMA_REL = os.path.join(
    "public", "schema", "capability", "capability_semantics.schema.json"
)


def _find_repo_root(start: str) -> str:
    current = os.path.abspath(start)
    while True:
        if os.path.isdir(os.path.join(current, "modules")) and os.path.isdir(
            os.path.join(current, "public")
        ):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            return os.path.abspath(start)
        current = parent


_REPO_ROOT = _find_repo_root(os.path.dirname(__file__))

_lock = threading.RLock()
_cache: Optional[Tuple[Tuple[Any, ...], Dict[str, Any]]] = None


class CapabilitySemanticsContractError(ValueError):
    """投影缺失 / JSON 损坏 / 契约校验失败（fail-closed）。"""

    def __init__(self, message: str, pointer: str = "") -> None:
        self.pointer = pointer
        self.detail = message
        super().__init__(f"{message}" + (f" @ {pointer}" if pointer else ""))


def _env_path(name: str) -> Optional[str]:
    value = (os.environ.get(name) or "").strip()
    return os.path.abspath(value) if value else None


def projection_path(path: Optional[str] = None) -> str:
    """投影文件路径：显式参数 > env > 生产者默认发布位置。"""
    if path:
        return os.path.abspath(path)
    override = _env_path("EUREKA_CAPABILITY_SEMANTICS_PATH")
    if override:
        return override
    return os.path.join(_REPO_ROOT, DEFAULT_PROJECTION_REL)


def schema_path(path: Optional[str] = None) -> str:
    """公共契约 schema 路径：显式参数 > env > public/schema 默认位置。"""
    if path:
        return os.path.abspath(path)
    override = _env_path("EUREKA_CAPABILITY_SEMANTICS_SCHEMA")
    if override:
        return override
    return os.path.join(_REPO_ROOT, DEFAULT_SCHEMA_REL)


def load_schema(path: Optional[str] = None) -> Dict[str, Any]:
    target = schema_path(path)
    try:
        with open(target, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as exc:
        raise CapabilitySemanticsContractError(
            f"公共契约 schema 不存在：{target}", pointer="$schema"
        ) from exc
    except json.JSONDecodeError as exc:
        raise CapabilitySemanticsContractError(
            f"公共契约 schema 不是合法 JSON：{target}（{exc}）", pointer="$schema"
        ) from exc


def _pointer_of(err: Any) -> str:
    parts = [str(p) for p in getattr(err, "absolute_path", [])]
    import re

    if getattr(err, "validator", "") == "required":
        match = re.search(r"'([^']+)' is a required property", err.message)
        if match:
            parts.append(match.group(1))
    elif getattr(err, "validator", "") == "additionalProperties":
        match = re.search(r"'([^']+)' was unexpected", err.message)
        if match:
            parts.append(match.group(1))
    escaped = [p.replace("~", "~0").replace("/", "~1") for p in parts]
    return "/" + "/".join(escaped) if escaped else ""


def _schema_errors(payload: Dict[str, Any], schema: Dict[str, Any]) -> list:
    # 冷路径导入：模块0 的 SSE / 工具热路径不得依赖本校验器。
    import jsonschema  # type: ignore

    validator = jsonschema.Draft7Validator(schema)
    return sorted(
        validator.iter_errors(payload),
        key=lambda err: (len(list(err.absolute_path)), _pointer_of(err)),
    )


def validate_payload(
    payload: Any,
    schema: Optional[Dict[str, Any]] = None,
    enforce_semantic_guards: bool = True,
) -> Dict[str, Any]:
    """按公共契约校验投影载荷；通过则原样返回（不做字段改写）。

    Args:
        enforce_semantic_guards: 仅供红先证反事实关闭跨字段守卫；生产恒 True。

    Raises:
        CapabilitySemanticsContractError: schema 违规或跨字段语义守卫失败。
    """
    if not isinstance(payload, dict):
        raise CapabilitySemanticsContractError(
            "投影顶层必须是 object", pointer="$"
        )

    active_schema = schema if schema is not None else load_schema()

    errors = _schema_errors(payload, active_schema)
    if errors:
        first = errors[0]
        raise CapabilitySemanticsContractError(
            f"schema 校验失败：{first.message}", pointer=_pointer_of(first)
        )

    if not enforce_semantic_guards:
        return payload

    # ---- 跨字段语义守卫（draft-07 无法表达） --------------------------------
    capabilities = payload["capabilities"]
    if payload["count"] != len(capabilities):
        raise CapabilitySemanticsContractError(
            f"count 与 capabilities.length 不一致：count={payload['count']!r} "
            f"len={len(capabilities)}",
            pointer="/count",
        )
    if payload["schemaVersion"] != SUPPORTED_SCHEMA_VERSION:
        raise CapabilitySemanticsContractError(
            f"不支持的 schemaVersion：{payload['schemaVersion']!r}",
            pointer="/schemaVersion",
        )

    seen = set()
    for index, item in enumerate(capabilities):
        cap = item["capability"]
        if cap in seen:
            raise CapabilitySemanticsContractError(
                f"capability id 重复：{cap!r}", pointer=f"/capabilities/{index}/capability"
            )
        seen.add(cap)
        if item["idempotency"] not in IDEMPOTENCY_KINDS:
            raise CapabilitySemanticsContractError(
                f"非法幂等分类：{item['idempotency']!r}",
                pointer=f"/capabilities/{index}/idempotency",
            )
        if not isinstance(item["requiresTarget"], bool):
            raise CapabilitySemanticsContractError(
                "requiresTarget 必须是 boolean",
                pointer=f"/capabilities/{index}/requiresTarget",
            )
        if not item["eurekaSemantic"].strip():
            raise CapabilitySemanticsContractError(
                "eurekaSemantic 不得为空白",
                pointer=f"/capabilities/{index}/eurekaSemantic",
            )

    return payload


def _cache_key(proj: str, schema: str) -> Tuple[Any, ...]:
    proj_stat = os.stat(proj)
    schema_stat = os.stat(schema)
    return (
        proj,
        proj_stat.st_mtime_ns,
        proj_stat.st_size,
        schema,
        schema_stat.st_mtime_ns,
        schema_stat.st_size,
    )


def load_projection(
    path: Optional[str] = None, schema_file: Optional[str] = None
) -> Dict[str, Any]:
    """读取 + 校验投影；失败抛 ``CapabilitySemanticsContractError``（fail-closed）。"""
    proj = projection_path(path)
    schema_file_resolved = schema_path(schema_file)

    try:
        with open(proj, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except FileNotFoundError as exc:
        raise CapabilitySemanticsContractError(
            f"能力语义投影不存在：{proj}（生产者未运行？）", pointer="$"
        ) from exc
    except json.JSONDecodeError as exc:
        raise CapabilitySemanticsContractError(
            f"能力语义投影不是合法 JSON：{proj}（{exc}）", pointer="$"
        ) from exc

    schema = load_schema(schema_file_resolved)
    validate_payload(payload, schema)
    return payload


def get_projection(
    path: Optional[str] = None, schema_file: Optional[str] = None
) -> Dict[str, Any]:
    """带 mtime 缓存的投影读取；每次返回深拷贝（调用方不可改内部缓存）。"""
    global _cache

    proj = projection_path(path)
    schema_file_resolved = schema_path(schema_file)

    # 文件缺失时交回 load_projection：统一 fail-closed 为契约异常（不泄漏裸 OSError）。
    try:
        key = _cache_key(proj, schema_file_resolved)
    except OSError:
        return copy.deepcopy(load_projection(proj, schema_file_resolved))

    with _lock:
        if _cache is not None and _cache[0] == key:
            return copy.deepcopy(_cache[1])
        payload = load_projection(proj, schema_file_resolved)
        _cache = (key, payload)
        return copy.deepcopy(payload)


def clear_cache() -> None:
    """测试/热重载用：清空进程内缓存。"""
    global _cache
    with _lock:
        _cache = None
