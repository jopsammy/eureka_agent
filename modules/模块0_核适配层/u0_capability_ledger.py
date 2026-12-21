# -*- coding: utf-8 -*-
"""f28 WP2/WP5 · 桥层能力幂等账本（tombstone 失效版）。

定位
    f28「能力融汇」桥层的幂等落点：把**可回放能力**（fork/branch/compact）的
    ``(capability, session, target, request_id)`` 结果记录到 append-only
    JSONL，重复触发命中后直接回放同一响应，避免重复副作用（I2）。

失效（tombstone，append-only）
    - ``invalidate(key)`` 追加一行 ``{"key": ..., "invalidated": true, ...}``；
      ``_load`` 见到 tombstone 即从活跃表移除该 key（**旧账本无 tombstone 行 =
      活跃，向后兼容**）。
    - ``invalidate_session(session_id)`` 按被删 session id 失效**所有引用该
      resource 的活跃行**（``session_id`` 命中 / ``resource_ids`` 命中）。
    - 同一 key 失效后再次 ``record`` → 后写行覆盖 tombstone（重新活跃）。

    本模块**不直连核**：资源存活性校验由调用方（U0 桥）负责，本模块只提供
    ``row_resource_ids`` 与 ``invalidate``/``invalidate_session`` 的落账能力。

键派生（三处同源）
    本模块**不拼串**。键派生唯一来源 =
    ``模块3_控制面闸门.capability_keys.idempotency_key``（机制层唯一派生点）。
    渲染层可传 `X-Eureka-Idempotency-Key` 做同源校验；不一致即拒绝。

持久化
    默认 ``<模块0>/data/capability_ledger.jsonl``；env
    ``EUREKA_CAPABILITY_LEDGER_PATH`` 可覆盖（测试隔离）。
    append-only + 进程内缓存 + 线程锁。跨进程并发不在此最小实现内。

边界
    - 创意型能力（``fork``/``branch``）走回放去重；``compact`` 纳入可回放类
      （内容边界键，见桥层）；其余能力可记录但不回放（状态类响应可能随时序过期）。
    - 账本记录不含密钥/用户输入，仅记录键、能力 id、结果、资源 id、时间戳。
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import os
import re
import threading
import time
from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple

logger = logging.getLogger("u0.capability_ledger")

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_LEDGER_PATH = os.path.join(_MODULE_DIR, "data", "capability_ledger.jsonl")

#: 账本侧「创意型」能力（重复触发须收敛到同一资源）。
#: **与模块3 `capability_keys.CREATIVE_CAPABILITIES`（{fork, branch, regenerate}）
#: 语义不同**：本集合仅用于账本回放/失效判定（regenerate 是 prompt 复用、无独立
#: 可回放资源，故不在本集合），不得作为机制层键派生口径复用（I5）。
LEDGER_CREATIVE_CAPABILITIES: frozenset = frozenset({"fork", "branch"})

#: 可回放能力（桥层命中账本即回放；compact 依赖内容边界键）
REPLAYABLE_CAPABILITIES: frozenset = frozenset({"fork", "branch", "compact"})

#: 资源形态为「子会话」的能力（回放前须校验子会话存活）
SESSION_RESOURCE_CAPABILITIES: frozenset = frozenset({"fork", "branch"})

#: B7（F702 面-C，INV-C-3）· 四类入账：**子会话结构归属**分类（parentID 结构化为主）。
#: **与「可重放」不是同一集合**——`spawn`（拉起子代理会话）可入账但**不回放**
#: （回放 = 重复拉起子代理，副作用不可收敛）；``REPLAYABLE_CAPABILITIES`` 只含
#: fork/branch/compact。不得把本集合当回放判据复用（I5 同源纪律）。
ADMITTED_SESSION_KINDS: frozenset = frozenset({"fork", "branch", "compact", "spawn"})

_MAX_DERIVE_DEPTH = 3

_lock = threading.RLock()
_cache: Optional[Dict[str, Dict[str, Any]]] = None


class CapabilityLedgerError(ValueError):
    """账本/键派生失败（缺参、同源不一致、模块3 不可导入等）。"""


def ledger_path() -> str:
    override = (os.environ.get("EUREKA_CAPABILITY_LEDGER_PATH") or "").strip()
    if override:
        return override
    user_data = (os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return os.path.join(
            os.path.abspath(os.path.expanduser(user_data)), "capability_ledger.jsonl")
    return _DEFAULT_LEDGER_PATH


def is_creative(capability: str) -> bool:
    """账本侧创意型判定（fork/branch；语义见 `LEDGER_CREATIVE_CAPABILITIES`）。"""
    return capability in LEDGER_CREATIVE_CAPABILITIES


def is_replayable(capability: str) -> bool:
    """是否允许命中即回放（fork/branch/compact）。"""
    return capability in REPLAYABLE_CAPABILITIES


# ---- B7（F702 面-C）：四类入账 + 归属核对（纯函数，零 IO） ------------------------


def is_admitted_session_kind(kind: Any) -> bool:
    """四类入账判定（fork/branch/compact/spawn）。与「可重放」是两个不同集合。"""
    return isinstance(kind, str) and kind.strip().lower() in ADMITTED_SESSION_KINDS


def normalize_session_kind(value: Any) -> Optional[str]:
    """把来源/类别字面量归一到四类之一；不可识别返回 None（**不静默冒充**）。"""
    if not isinstance(value, str):
        return None
    normalized = value.strip().lower()
    return normalized if normalized in ADMITTED_SESSION_KINDS else None


def admit_session_entry(
    kind: Any, child_session_id: Any, parent_session_id: Any
) -> Dict[str, Any]:
    """构造一条四类入账记录（归一 + 归属校验，纯函数、零 IO）。

    ``admitted`` 为真的条件：kind ∈ 四类 且 child 非空 且 parent 非空 且 child != parent。
    parent 空 / child==parent（自挂）一律判为**归属错配**（由审计计入，绝不静默挂根）。
    """
    normalized = normalize_session_kind(kind)
    child = child_session_id if isinstance(child_session_id, str) else ""
    parent = parent_session_id if isinstance(parent_session_id, str) else ""
    reasons: List[str] = []
    if normalized is None:
        reasons.append("kind 非法:%r" % (kind,))
    if not child:
        reasons.append("child_session_id 为空")
    if not parent:
        reasons.append("parent_session_id 为空")
    elif child and child == parent:
        reasons.append("child==parent（自挂/误判根）")
    return {
        "kind": normalized,
        "child_session_id": child,
        "parent_session_id": parent,
        "admitted": len(reasons) == 0,
        "reasons": reasons,
    }


def audit_session_admissions(entries: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """从一组入账记录计算 B7 归属核对指标（纯函数、零 IO）。

    Returns:
        ``{"misattributed_entry_count": int, "cluster_tree_parent_correct": bool}``
        —— 与 RED-B7-11 的 P4 / P5 ring_criteria 同名同义。
        同一 child 出现两个不同 parent（树冲突）同样计入错配。
    """
    misattributed = 0
    child_parents: Dict[str, str] = {}
    for entry in entries or ():
        entry = entry if isinstance(entry, dict) else {}
        record = admit_session_entry(
            entry.get("kind"),
            entry.get("child_session_id"),
            entry.get("parent_session_id"),
        )
        if not record["admitted"]:
            misattributed += 1
            continue
        child = record["child_session_id"]
        parent = record["parent_session_id"]
        prior = child_parents.get(child)
        if prior is not None and prior != parent:
            misattributed += 1  # 同 child 两个不同 parent = 集群树冲突
            continue
        child_parents[child] = parent
    return {
        "misattributed_entry_count": misattributed,
        "cluster_tree_parent_correct": misattributed == 0,
    }


#: 四类入账进程内有界内存表（parentID 结构化归属的审计账；**纯内存零 IO**，
#: 与能力幂等 JSONL 账分离，避免合成热路径触发磁盘写）。
_ADMISSION_MAX = 4096
_admission_lock = threading.RLock()
_admission_entries: List[Dict[str, Any]] = []


def admit_session(
    kind: Any, child_session_id: Any, parent_session_id: Any
) -> Dict[str, Any]:
    """登记一条四类入账（进程内有界内存表，FIFO 淘汰；纯内存、不落盘）。"""
    record = admit_session_entry(kind, child_session_id, parent_session_id)
    with _admission_lock:
        _admission_entries.append(record)
        if len(_admission_entries) > _ADMISSION_MAX:
            del _admission_entries[: len(_admission_entries) - _ADMISSION_MAX]
    return record


def admitted_entries() -> List[Dict[str, Any]]:
    """当前四类入账表快照（只读副本；测试/对账用）。"""
    with _admission_lock:
        return [dict(item) for item in _admission_entries]


def audit_admissions() -> Dict[str, Any]:
    """对进程内四类入账表做归属核对（返回 misattributed/tree 指标）。"""
    return audit_session_admissions(admitted_entries())


def reset_admissions_for_tests() -> None:
    """清空进程内四类入账表（测试隔离）。"""
    with _admission_lock:
        _admission_entries.clear()


def derive_key(
    capability: str,
    session_id: str,
    targets: Iterable[str] = (),
    request_id: Optional[str] = None,
) -> str:
    """调用机制层唯一派生点生成 canonical 幂等键（不在此拼串）。"""
    try:
        from 模块3_控制面闸门 import capability_keys as keys
    except Exception as exc:  # pragma: no cover - 运行环境缺失时 fail-closed
        raise CapabilityLedgerError(f"机制层 capability_keys 不可用：{exc}") from exc

    try:
        return keys.idempotency_key(capability, session_id, tuple(targets), request_id)
    except Exception as exc:
        raise CapabilityLedgerError(f"幂等键派生失败：{exc}") from exc


def canonical_key(
    capability: str,
    session_id: str,
    targets: Iterable[str] = (),
    request_id: Optional[str] = None,
    candidate: Optional[str] = None,
) -> str:
    """派生 canonical 键；若调用方传入 candidate，则做**同源校验**。"""
    canonical = derive_key(capability, session_id, targets, request_id)
    if candidate is not None and candidate != canonical:
        raise CapabilityLedgerError(
            "幂等键与机制层派生不一致（三处同源校验）："
            f"传入={candidate!r} 期望={canonical!r}"
        )
    return canonical


def _response_resource_ids(response: Any) -> List[str]:
    """从核响应里提取资源 id（仅 ``id`` 字段，深度受限，避免误收 parentID）。"""
    found: List[str] = []

    def walk(value: Any, depth: int) -> None:
        if depth > _MAX_DERIVE_DEPTH:
            return
        if isinstance(value, dict):
            for key, item in value.items():
                if key == "id" and isinstance(item, str) and item:
                    if item not in found:
                        found.append(item)
                elif isinstance(item, (dict, list)):
                    walk(item, depth + 1)
        elif isinstance(value, list):
            for item in value:
                walk(item, depth + 1)

    walk(response, 0)
    return found


def row_resource_ids(row: Optional[Dict[str, Any]]) -> List[str]:
    """账本行引用的资源 id：显式字段优先，否则从 response 衍生（兼容旧行）。"""
    if not isinstance(row, dict):
        return []
    explicit = row.get("resource_ids")
    if isinstance(explicit, list):
        return [item for item in explicit if isinstance(item, str) and item]
    return _response_resource_ids(row.get("response"))


def _normalize_resource_ids(
    resource_ids: Optional[Iterable[str]], response: Any
) -> List[str]:
    result: List[str] = []
    for item in resource_ids or ():
        if isinstance(item, str) and item and item not in result:
            result.append(item)
    for item in _response_resource_ids(response):
        if item not in result:
            result.append(item)
    return result


def _load() -> Dict[str, Dict[str, Any]]:
    global _cache
    path = ledger_path()
    if _cache is not None:
        return _cache
    rows: Dict[str, Dict[str, Any]] = {}
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                key = row.get("key")
                if not isinstance(key, str) or not key:
                    continue
                if row.get("invalidated") is True:
                    rows.pop(key, None)
                    continue
                rows[key] = row
    _cache = rows
    return rows


def lookup(key: str) -> Optional[Dict[str, Any]]:
    """按 canonical 键查账本；未命中 / 已 tombstone 返回 None。"""
    with _lock:
        return _load().get(key)


def record(
    key: str,
    capability: str,
    response: Any,
    *,
    request_id: Optional[str] = None,
    session_id: Optional[str] = None,
    resource_ids: Optional[Iterable[str]] = None,
) -> None:
    """记录一次成功结果（append-only）；同 key 后写行覆盖 tombstone。"""
    row = {
        "key": key,
        "capability": capability,
        "request_id": request_id,
        "session_id": session_id,
        "resource_ids": _normalize_resource_ids(resource_ids, response),
        "response": response,
        "ts": int(time.time() * 1000),
    }
    path = ledger_path()
    with _lock:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        _load()[key] = row


def _append_tombstone(key: str, reason: Optional[str]) -> Dict[str, Any]:
    row = {
        "key": key,
        "invalidated": True,
        "reason": reason,
        "ts": int(time.time() * 1000),
    }
    path = ledger_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return row


def invalidate(key: str, *, reason: Optional[str] = None) -> Dict[str, Any]:
    """追加 tombstone 使该 key 失效（append-only；幂等）。"""
    with _lock:
        row = _append_tombstone(key, reason)
        _load().pop(key, None)
        return row


def _references_session(row: Dict[str, Any], session_id: str) -> bool:
    if row.get("session_id") == session_id:
        return True
    return session_id in row_resource_ids(row)


def invalidate_session(
    session_id: str, *, reason: str = "session_invalidated"
) -> List[str]:
    """按被删除 session id 失效所有引用该 resource 的活跃账本行。

    Returns:
        被失效的 key 列表（按活跃表顺序）。
    """
    if not isinstance(session_id, str) or not session_id:
        return []
    with _lock:
        rows = _load()
        keys = [key for key, row in rows.items() if _references_session(row, session_id)]
        for key in keys:
            _append_tombstone(key, reason)
            rows.pop(key, None)
        return keys


def active_rows() -> Dict[str, Dict[str, Any]]:
    """当前活跃行快照（只读副本；测试/对账用）。"""
    with _lock:
        return {key: dict(row) for key, row in _load().items()}


def reset_cache() -> None:
    """清空进程内缓存（测试/热重载用；不删除文件）。"""
    global _cache
    with _lock:
        _cache = None


def reset_for_tests(path: Optional[str] = None) -> None:
    """测试隔离：切路径 + 清缓存 + 删除目标文件。"""
    with _lock:
        if path:
            os.environ["EUREKA_CAPABILITY_LEDGER_PATH"] = path
            if os.path.isfile(path):
                os.remove(path)
        else:
            env_path = (os.environ.get("EUREKA_CAPABILITY_LEDGER_PATH") or "").strip()
            if env_path and os.path.isfile(env_path):
                os.remove(env_path)
        reset_cache()


# ---- f28 Q6：跨进程互斥锁（目录锁；单进程锁之外的补充） ------------------------------
# 背景：`_forward_kernel` 的进程内 `threading.Lock` 不能跨进程；多桥/多进程并发同 key
# 可能各执行一次（f28 C6 跨进程 in-flight 残余）。本实现用原子 `os.mkdir` 作锁：
# - 持有者 = 锁目录存在；释放 = 删除目录；
# - stale 回收：目录 mtime 超过 stale_s 视为死锁持有，强制回收；
# - 有界等待；超时**降级**为「无跨进程锁」（返回 acquired=False），可用性优先并告警。

_LOCK_DIR_ENV = "EUREKA_CAPABILITY_LOCK_DIR"
_DEFAULT_STALE_S = 120.0
_DEFAULT_LOCK_TIMEOUT_S = 30.0
_DEFAULT_LOCK_POLL_S = 0.02


def locks_dir() -> str:
    override = (os.environ.get(_LOCK_DIR_ENV) or "").strip()
    if override:
        return override
    return os.path.join(os.path.dirname(ledger_path()), "capability_locks")


def _lock_path(key: str) -> str:
    tag = hashlib.sha256(str(key).encode("utf-8")).hexdigest()[:16]
    return os.path.join(locks_dir(), tag + ".lock")


def _acquire_interprocess_lock(
    key: str,
    timeout_s: float = _DEFAULT_LOCK_TIMEOUT_S,
    stale_s: float = _DEFAULT_STALE_S,
    poll_s: float = _DEFAULT_LOCK_POLL_S,
) -> bool:
    """尝试获取跨进程目录锁；返回是否真正持有（超时/异常 → False 降级）。"""
    if not isinstance(key, str) or not key:
        return False
    try:
        os.makedirs(locks_dir(), exist_ok=True)
        path = _lock_path(key)
    except OSError as exc:  # 锁目录不可用 → 降级（进程内锁仍在）
        logger.warning("[WARN] 跨进程能力锁目录不可用（降级）：%s", exc)
        return False
    deadline = time.monotonic() + max(0.0, float(timeout_s))
    while True:
        try:
            os.mkdir(path)
            return True
        except FileExistsError:
            try:
                age = time.time() - os.path.getmtime(path)
            except OSError:
                age = 0.0
            if age > float(stale_s):
                # stale 持有者：强制回收后重试
                try:
                    os.rmdir(path)
                except OSError:
                    pass
                continue
            if time.monotonic() >= deadline:
                logger.warning(
                    "[WARN] 跨进程能力锁等待超时（降级为进程内互斥）key=%s", key
                )
                return False
            time.sleep(max(0.001, float(poll_s)))
        except OSError as exc:
            logger.warning("[WARN] 跨进程能力锁获取异常（降级）：%s", exc)
            return False


def _release_interprocess_lock(key: str) -> None:
    try:
        os.rmdir(_lock_path(key))
    except OSError:
        # 已被 stale 回收 / 从未持有：静默（释放失败不影响正确性）
        pass


@contextlib.contextmanager
def interprocess_key_lock(
    key: str,
    timeout_s: float = _DEFAULT_LOCK_TIMEOUT_S,
    stale_s: float = _DEFAULT_STALE_S,
) -> Iterator[bool]:
    """跨进程同 key 互斥上下文（yield 是否真实持有；异常路径保证 finally 释放）。"""
    acquired = False
    try:
        acquired = _acquire_interprocess_lock(key, timeout_s=timeout_s, stale_s=stale_s)
        yield acquired
    finally:
        if acquired:
            _release_interprocess_lock(key)


# ---- f28 Q6：旧 compact 账本键迁移 ------------------------------------------------
# 旧键 target 形如 ``content-<count>-<sha1(messageIdSequence)[:16]>``；新键（content-v2）
# 含内容哈希 + provider-model。旧键语义已不安全（O3：编辑 part / 换模型可能回放旧摘要），
# 故迁移 = **tombstone 旧键**（append-only 失效），而非静默复用到新语义。
_LEGACY_COMPACT_TARGET_RE = re.compile(r"^content-\d+-[0-9a-f]{16}$")


def is_legacy_compact_key(key: str) -> bool:
    """是否旧格式 compact 账本键（content-<count>-<hash>，无 v2）。"""
    if not isinstance(key, str) or not key.startswith("cap.compact:"):
        return False
    target = key.rsplit(":", 1)[-1]
    return bool(_LEGACY_COMPACT_TARGET_RE.match(target))


def migrate_legacy_compact_keys(
    *, reason: str = "legacy_compact_key_migrated"
) -> List[str]:
    """把旧格式 compact 活跃行 tombstone（迁移失效），返回迁移键列表。

    - append-only：不改旧行字节，只追加 tombstone 行；
    - 幂等：已 tombstone 的键不在活跃表，重复调用不再追加；
    - 不改写为「新键」：账本加载期无会话内容，无法重算新键（不伪造）。
    """
    migrated: List[str] = []
    with _lock:
        for key in list(_load().keys()):
            if is_legacy_compact_key(key):
                _append_tombstone(key, reason)
                _load().pop(key, None)
                migrated.append(key)
    return migrated
