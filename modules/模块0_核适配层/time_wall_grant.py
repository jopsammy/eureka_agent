# -*- coding: utf-8 -*-
"""Madoka 时间墙特批 grant ledger（WP-D / spec §5.1 冻结接口）。

定位：审批式时间墙破墙的**执行侧唯一凭证库**。治理链（u0_governance_consumer）
在人类批准 / 狂奔档显式预授权后 `issue_grant`；命令执行侧（builtin bash）与 f34
挂起守卫只在拿到合法 grant 时放行/延长窗口，否则一律 clamp 默认值。

冻结接口（spec §5.1，签名不得漂移）：

    WALL_BASH  = "bash"    # 产品 builtin bash 300s
    WALL_SHELL = "shell"   # 核 shell timeout
    WALL_HANG  = "hang"    # f34 15min 窗口

    command_digest(command) -> str
    issue_grant(*, session_id, wall, command_digest, timeout_s, request_id,
                ttl_ms, actor, reason) -> dict
    consume_grant(*, session_id, wall, command_digest, now_ms=None) -> dict | None
    active_grant(*, session_id, wall, now_ms=None) -> dict | None
    renew_grant(*, session_id, wall, command_digest, ttl_ms) -> bool

语义：
- 键 = session_id + wall + command_digest；`bash`/`shell` 为**单次消费**（消费即失
  效），`hang` 为**租约**（不消费，靠 `renew_grant` 续租，`active_grant` 读未过期
  租约；租约过期即回默认窗口）。
- TTL 在 `issue_grant` 时确定；`consume_grant` / `active_grant` 都按 `expires_at_ms`
  判定，过期返回 `None`。
- 命令指纹防伪造：执行侧用**实际命令**重算 digest 去消费；命令不同则命中不到。
- 跨进程锁：JSON 索引读-改-写与 JSONL 审计追加都在 `<index>.lock` 独占锁内完成，
  消除并发消费的 TOCTOU。
- 持久化：JSON 索引落盘（原子 replace），重启后已批 grant 仍生效。
- 落点：`EUREKA_TIME_WALL_GRANT_PATH`（full 按实例派生；shared 全局单文件），缺省
  `modules/模块0_核适配层/data/logs/time_wall_grants.json`；审计 JSONL 为同目录同名
  `time_wall_grants.jsonl`。
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import threading
import time
import uuid
from typing import Any, Dict, List, Optional

if os.name == "nt":
    import msvcrt
else:
    import fcntl

WALL_BASH = "bash"
WALL_SHELL = "shell"
WALL_HANG = "hang"

WALLS = (WALL_BASH, WALL_SHELL, WALL_HANG)
# 单次消费墙（hang 为租约，不消费）。
_SINGLE_CONSUME_WALLS = frozenset({WALL_BASH, WALL_SHELL})

DEFAULT_TTL_MS = 5 * 60 * 1000  # 5 分钟：grant 从发放到被消费/续租的有效期
GRANT_PATH_ENV = "EUREKA_TIME_WALL_GRANT_PATH"

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_PATH = os.path.join(_MODULE_DIR, "data", "logs", "time_wall_grants.json")

_KEY_SEP = "\x1f"
_PROCESS_LOCK = threading.RLock()
_LOCK_TIMEOUT_S = 5.0


class GrantStoreError(RuntimeError):
    """grant 索引损坏 / 锁超时 / 非法参数。"""


# ---------------------------------------------------------------------------
# 路径 / 键 / 时间
# ---------------------------------------------------------------------------


def _now_ms() -> int:
    return int(time.time() * 1000)


def _grant_path() -> str:
    """当前实例的索引落点（env 覆盖优先，full 模式按实例派生）。"""
    raw = os.environ.get(GRANT_PATH_ENV)
    if raw and raw.strip():
        return os.path.abspath(raw)
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return os.path.join(
            os.path.abspath(os.path.expanduser(user_data)), "f34", "time_wall_grants.json")
    return _DEFAULT_PATH


def _audit_path(grant_path: str) -> str:
    base, ext = os.path.splitext(grant_path)
    return base + ".jsonl"


def _norm(value: Any) -> str:
    return str(value or "").strip()


def _make_key(session_id: str, wall: str, digest: str) -> str:
    return _KEY_SEP.join((_norm(session_id), _norm(wall), _norm(digest)))


def command_digest(command: str) -> str:
    """命令指纹：对**逐字命令字符串**做 sha256（执行侧须用同一字符串重算）。"""
    if not isinstance(command, str):
        raise TypeError("command 必须是字符串")
    return hashlib.sha256(command.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# 跨进程锁 + 原子落盘 + 审计
# ---------------------------------------------------------------------------


class _InterProcessLock:
    """独占 `<index>.lock`（win32 msvcrt / POSIX flock），带墙钟超时防呆滞。"""

    def __init__(self, target_path: str, timeout_s: float = _LOCK_TIMEOUT_S) -> None:
        self._lock_path = target_path + ".lock"
        self._timeout_s = float(timeout_s)
        self._fd: Optional[int] = None

    def __enter__(self) -> "_InterProcessLock":
        lock_dir = os.path.dirname(self._lock_path)
        if lock_dir:
            os.makedirs(lock_dir, exist_ok=True)
        fd = os.open(self._lock_path, os.O_RDWR | os.O_CREAT, 0o644)
        self._fd = fd
        try:
            if os.name == "nt":
                if os.fstat(fd).st_size < 1:
                    os.write(fd, b"\0")
                    os.fsync(fd)
                deadline = time.monotonic() + self._timeout_s
                while True:
                    try:
                        os.lseek(fd, 0, os.SEEK_SET)
                        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                        break
                    except OSError:
                        if time.monotonic() >= deadline:
                            raise GrantStoreError("获取 grant 跨进程锁超时：%s" % self._lock_path)
                        time.sleep(0.01)
            else:
                fcntl.flock(fd, fcntl.LOCK_EX)
        except Exception:
            os.close(fd)
            self._fd = None
            raise
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        fd = self._fd
        self._fd = None
        if fd is None:
            return
        try:
            if os.name == "nt":
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _load_index(path: str) -> Dict[str, Dict[str, Any]]:
    if not os.path.isfile(path):
        return {}
    with open(path, "rb") as handle:
        raw = handle.read()
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise GrantStoreError("grant 索引损坏：%s（%s）" % (path, exc)) from exc
    if not isinstance(data, dict):
        raise GrantStoreError("grant 索引必须是 JSON 对象：%s" % path)
    return data


def _atomic_write_index(path: str, data: Dict[str, Any]) -> None:
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".time_wall_grants_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(data, handle, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def _append_audit(path: str, record: Dict[str, Any]) -> None:
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    entry = dict(record)
    entry.setdefault("ts_ms", _now_ms())
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


# ---------------------------------------------------------------------------
# 冻结接口实现
# ---------------------------------------------------------------------------


def issue_grant(
    *,
    session_id: str,
    wall: str,
    command_digest: str,
    timeout_s: float,
    request_id: str,
    ttl_ms: Optional[int],
    actor: str,
    reason: str,
) -> Dict[str, Any]:
    """发放 grant（幂等键 = request_id）。

    - 同 request_id 已发放 → 原样返回既有记录（幂等，不重复审计）。
    - 同键已有旧 grant → 覆盖为本次新 grant（审计 `reissued`）。
    - `ttl_ms` 缺省用 `DEFAULT_TTL_MS`；`timeout_s` 为批准的执行时长（>0）。
    """
    if wall not in WALLS:
        raise GrantStoreError("未知时间墙：%r（合法：%s）" % (wall, list(WALLS)))
    sid = _norm(session_id)
    if not sid:
        raise GrantStoreError("session_id 不能为空")
    rid = _norm(request_id)
    if not rid:
        raise GrantStoreError("request_id 不能为空")
    try:
        timeout_value = float(timeout_s)
    except (TypeError, ValueError):
        raise GrantStoreError("timeout_s 必须是数字：%r" % (timeout_s,))
    if timeout_value <= 0:
        raise GrantStoreError("timeout_s 必须 > 0：%r" % (timeout_s,))
    ttl_value = DEFAULT_TTL_MS if ttl_ms is None else int(ttl_ms)
    if ttl_value <= 0:
        raise GrantStoreError("ttl_ms 必须 > 0：%r" % (ttl_ms,))

    digest = _norm(command_digest)
    key = _make_key(sid, wall, digest)
    path = _grant_path()
    audit = _audit_path(path)
    now = _now_ms()

    with _PROCESS_LOCK:
        with _InterProcessLock(path):
            index = _load_index(path)
            existing = index.get(key)
            if existing and _norm(existing.get("request_id")) == rid:
                return dict(existing)
            record = {
                "grant_id": str(uuid.uuid4()),
                "key": key,
                "session_id": sid,
                "wall": wall,
                "command_digest": digest,
                "timeout_s": timeout_value,
                "request_id": rid,
                "issued_at_ms": now,
                "expires_at_ms": now + ttl_value,
                "ttl_ms": ttl_value,
                "consumed_at_ms": None,
                "consumed_by": None,
                "renewed_at_ms": None,
                "renew_count": 0,
                "actor": str(actor or ""),
                "reason": str(reason or ""),
            }
            index[key] = record
            _atomic_write_index(path, index)
            _append_audit(audit, {
                "action": "reissued" if existing else "issued",
                "grant_id": record["grant_id"],
                "session_id": sid,
                "wall": wall,
                "command_digest": digest,
                "request_id": rid,
                "timeout_s": timeout_value,
                "ttl_ms": ttl_value,
                "expires_at_ms": record["expires_at_ms"],
                "actor": record["actor"],
            })
            return dict(record)


def consume_grant(
    *,
    session_id: str,
    wall: str,
    command_digest: str,
    now_ms: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """单次消费 grant；未命中 / 过期 / 已消费 → `None`（执行侧据此 clamp）。"""
    if wall not in WALLS:
        return None
    digest = _norm(command_digest)
    key = _make_key(session_id, wall, digest)
    now = _now_ms() if now_ms is None else int(now_ms)
    path = _grant_path()
    audit = _audit_path(path)

    with _PROCESS_LOCK:
        with _InterProcessLock(path):
            index = _load_index(path)
            record = index.get(key)
            if record is None:
                # 常态 clamp 路径：绝大多数 bash 本就无 grant（执行侧对每条命令都探测
                # 一次）。若逐条审计 not_found，该 JSONL 将随 bash 执行次数无界增长
                # （H11/H14 持久面膨胀）。故 not_found 不落审计；仅 already_consumed /
                # expired（grant 曾存在却被误用/过期）这类真实异常落审计，保留取证价值。
                return None
            if record.get("consumed_at_ms") is not None:
                _append_audit(audit, {
                    "action": "consume_miss", "reason": "already_consumed",
                    "grant_id": record.get("grant_id"), "session_id": _norm(session_id),
                    "wall": wall, "command_digest": digest,
                })
                return None
            expires_at = int(record.get("expires_at_ms") or 0)
            if now >= expires_at:
                _append_audit(audit, {
                    "action": "consume_miss", "reason": "expired",
                    "grant_id": record.get("grant_id"), "session_id": _norm(session_id),
                    "wall": wall, "command_digest": digest,
                    "expires_at_ms": expires_at, "now_ms": now,
                })
                return None
            if wall not in _SINGLE_CONSUME_WALLS:
                # hang 为租约：允许读取但不置消费标记（保持可续租）。
                return dict(record)
            record["consumed_at_ms"] = now
            record["consumed_by"] = "consumer"
            index[key] = record
            _atomic_write_index(path, index)
            _append_audit(audit, {
                "action": "consumed",
                "grant_id": record.get("grant_id"),
                "session_id": _norm(session_id),
                "wall": wall,
                "command_digest": digest,
                "consumed_at_ms": now,
            })
            return dict(record)


def active_grant(
    *,
    session_id: str,
    wall: str,
    now_ms: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """返回该 session+wall 下未过期的租约（f34 用；取 expires_at_ms 最大者）。"""
    if wall not in WALLS:
        return None
    sid = _norm(session_id)
    now = _now_ms() if now_ms is None else int(now_ms)
    path = _grant_path()
    with _PROCESS_LOCK:
        with _InterProcessLock(path):
            index = _load_index(path)
    best: Optional[Dict[str, Any]] = None
    for record in index.values():
        if _norm(record.get("session_id")) != sid or _norm(record.get("wall")) != wall:
            continue
        if int(record.get("expires_at_ms") or 0) <= now:
            continue
        if best is None or int(record.get("expires_at_ms") or 0) > int(best.get("expires_at_ms") or 0):
            best = record
    return dict(best) if best is not None else None


def renew_grant(
    *,
    session_id: str,
    wall: str,
    command_digest: str,
    ttl_ms: int,
) -> bool:
    """租约续租（命令执行侧等待循环内调用）；无记录 / 已消费 / 已过期 → `False`。"""
    if wall not in WALLS:
        return False
    try:
        ttl_value = int(ttl_ms)
    except (TypeError, ValueError):
        return False
    if ttl_value <= 0:
        return False
    digest = _norm(command_digest)
    key = _make_key(session_id, wall, digest)
    now = _now_ms()
    path = _grant_path()
    audit = _audit_path(path)

    with _PROCESS_LOCK:
        with _InterProcessLock(path):
            index = _load_index(path)
            record = index.get(key)
            if record is None:
                return False
            if record.get("consumed_at_ms") is not None:
                return False
            expires_at = int(record.get("expires_at_ms") or 0)
            if now >= expires_at:
                return False
            new_expires = max(expires_at, now + ttl_value)
            record["expires_at_ms"] = new_expires
            record["renewed_at_ms"] = now
            record["renew_count"] = int(record.get("renew_count") or 0) + 1
            index[key] = record
            _atomic_write_index(path, index)
            _append_audit(audit, {
                "action": "renewed",
                "grant_id": record.get("grant_id"),
                "session_id": _norm(session_id),
                "wall": wall,
                "command_digest": digest,
                "expires_at_ms": new_expires,
                "renew_count": record["renew_count"],
            })
            return True


def describe_grant(grant: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """给消费方/证据面用的摘要（只读派生，不含内部键分隔符）。"""
    if not grant:
        return {"active": False}
    return {
        "active": True,
        "grant_id": grant.get("grant_id"),
        "session_id": grant.get("session_id"),
        "wall": grant.get("wall"),
        "command_digest": grant.get("command_digest"),
        "timeout_s": grant.get("timeout_s"),
        "request_id": grant.get("request_id"),
        "expires_at_ms": grant.get("expires_at_ms"),
        "consumed_at_ms": grant.get("consumed_at_ms"),
        "renew_count": grant.get("renew_count", 0),
    }


__all__ = [
    "WALL_BASH",
    "WALL_SHELL",
    "WALL_HANG",
    "WALLS",
    "DEFAULT_TTL_MS",
    "GRANT_PATH_ENV",
    "GrantStoreError",
    "command_digest",
    "issue_grant",
    "consume_grant",
    "active_grant",
    "renew_grant",
    "describe_grant",
]
