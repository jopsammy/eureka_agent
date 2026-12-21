"""Per-worktree cross-process single-writer lock (lease + stale takeover).

The unified base keeps exactly one writer per worktree.  A later process that
cannot acquire the worktree lock degrades to read-only; it never steals a live
lease and never kills the holder.

Lock protocol (``cui.lock/1``)::

    <data-dir>/lock.json = {
        "v": "cui.lock/1",
        "pid": int,
        "instance_id": str,
        "hostname": str,
        "worktree": str,
        "acquired_at": iso8601,
        "heartbeat_at": epoch-seconds,
        "lease_expires_at": epoch-seconds,
        "lease_ttl_ms": int,
        "op": {"op_id", "kind", "owner", "started_at", "lease"} | None
    }

File creation is ``O_CREAT|O_EXCL``.  Stale takeover is allowed only when the
holder pid is dead *and* the lock mtime is older than ``2 * lease_ttl_ms``;
takeover atomically renames the stale file aside before creating the new one,
so two concurrent takers cannot both win.
"""

from __future__ import annotations

import json
import os
import socket
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Mapping


def pid_alive(pid: int | None) -> bool:
    if pid is None or int(pid) <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            handle = kernel32.OpenProcess(0x1000, False, int(pid))
            if handle:
                kernel32.CloseHandle(handle)
                return True
            # ACCESS_DENIED means the process exists but we may not query it;
            # treating that as "dead" would allow a live lease to be stolen.
            if ctypes.get_last_error() == 5:
                return True
            return False
        except Exception:
            return False
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def _read_json(path: str) -> dict[str, Any] | None:
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _write_json_atomic(path: str, payload: Mapping[str, Any]) -> None:
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    temp = os.path.join(directory, f".{os.path.basename(path)}.tmp.{os.getpid()}.{uuid.uuid4().hex}")
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    try:
        with open(temp, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            try:
                os.unlink(temp)
            except OSError:
                pass


@dataclass(frozen=True)
class AcquireResult:
    acquired: bool
    read_only: bool
    reason: str
    holder_pid: int | None
    holder_instance: str | None
    lock_path: str
    lease_expires_at: float | None = None
    takeover: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "acquired": self.acquired,
            "read_only": self.read_only,
            "reason": self.reason,
            "holder_pid": self.holder_pid,
            "holder_instance": self.holder_instance,
            "lock_path": self.lock_path,
            "lease_expires_at": self.lease_expires_at,
            "takeover": self.takeover,
        }


# One holder per lock path inside a process.  A second runtime instance in the
# same process must also degrade to read-only: each instance owns its own
# journal head and cannot safely share the append position.
_REGISTRY_GUARD = threading.Lock()
_REGISTRY: dict[str, str] = {}


class WriteLock:
    def __init__(
        self,
        lock_path: str,
        *,
        lease_ttl_ms: int = 30000,
        instance_id: str | None = None,
        takeover: bool = True,
        worktree: str | None = None,
    ) -> None:
        self.lock_path = os.path.abspath(lock_path)
        self.lease_ttl_ms = max(1000, int(lease_ttl_ms))
        self.pid = os.getpid()
        self.instance_id = instance_id or f"pid-{os.getpid()}-{uuid.uuid4().hex[:12]}"
        self.takeover = bool(takeover)
        self.worktree = worktree or os.getcwd()
        self._io_lock = threading.RLock()
        self._held = False
        self._refcount = 0
        self._result: AcquireResult | None = None
        self._op: dict[str, Any] | None = None

    # ------------------------------------------------------------ acquire
    def _payload(self, *, taken_from: dict[str, Any] | None = None) -> dict[str, Any]:
        now = time.time()
        return {
            "v": "cui.lock/1",
            "pid": os.getpid(),
            "instance_id": self.instance_id,
            "hostname": socket.gethostname(),
            "worktree": self.worktree,
            "acquired_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
            "heartbeat_at": now,
            "lease_expires_at": now + self.lease_ttl_ms / 1000.0,
            "lease_ttl_ms": self.lease_ttl_ms,
            "op": None,
        }

    def _try_create_file(self) -> AcquireResult:
        os.makedirs(os.path.dirname(self.lock_path) or ".", exist_ok=True)
        payload = self._payload()
        try:
            fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            existing = _read_json(self.lock_path) or {}
            holder_pid = existing.get("pid")
            holder_pid = int(holder_pid) if isinstance(holder_pid, int) else None
            holder_instance = existing.get("instance_id")
            reason = "lock_held"
            takeover = False
            if self.takeover and not pid_alive(holder_pid):
                try:
                    age_ms = (time.time() - os.path.getmtime(self.lock_path)) * 1000.0
                except OSError:
                    age_ms = 0.0
                if age_ms > 2 * self.lease_ttl_ms:
                    stale = f"{self.lock_path}.stale.{os.getpid()}.{uuid.uuid4().hex}"
                    try:
                        os.replace(self.lock_path, stale)
                    except OSError:
                        reason = "takeover_race_lost"
                    else:
                        try:
                            os.unlink(stale)
                        except OSError:
                            pass
                        try:
                            fd = os.open(
                                self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644
                            )
                        except FileExistsError:
                            reason = "takeover_race_lost"
                        else:
                            self._write_fd(fd, payload)
                            return AcquireResult(
                                True,
                                False,
                                "takeover_stale",
                                holder_pid,
                                str(holder_instance) if holder_instance else None,
                                self.lock_path,
                                payload["lease_expires_at"],
                                True,
                            )
            return AcquireResult(
                False,
                True,
                reason,
                holder_pid,
                str(holder_instance) if holder_instance else None,
                self.lock_path,
            )
        self._write_fd(fd, payload)
        return AcquireResult(
            True,
            False,
            "acquired",
            None,
            None,
            self.lock_path,
            payload["lease_expires_at"],
        )

    @staticmethod
    def _write_fd(fd: int, payload: Mapping[str, Any]) -> None:
        with os.fdopen(fd, "wb") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())

    def acquire(self, *, wait_ms: int = 0) -> AcquireResult:
        """Acquire (optionally wait up to ``wait_ms`` for a safe point)."""

        deadline = time.monotonic() + max(0, int(wait_ms)) / 1000.0
        while True:
            result = self._acquire_once()
            if result.acquired or time.monotonic() >= deadline:
                return result
            time.sleep(0.02)

    def _acquire_once(self) -> AcquireResult:
        with self._io_lock:
            if self._held:
                self._refcount += 1
                assert self._result is not None
                return self._result
            with _REGISTRY_GUARD:
                holder = _REGISTRY.get(self.lock_path)
                if holder is not None and holder != self.instance_id:
                    result = AcquireResult(
                        False,
                        True,
                        "lock_held_in_process",
                        os.getpid(),
                        holder,
                        self.lock_path,
                    )
                    self._result = result
                    return result
                result = self._try_create_file()
                if result.acquired:
                    _REGISTRY[self.lock_path] = self.instance_id
            if result.acquired:
                self._held = True
                self._refcount = 1
            # A-C02: every outcome (held-in-process / file-held / takeover race /
            # acquired) is recorded so ``status()`` can expose reason + holder.
            self._result = result
            return result

    # ------------------------------------------------------------- renew
    def renew(self) -> bool:
        with self._io_lock:
            if not self._held or not self._owns():
                return False
            current = _read_json(self.lock_path) or {}
            now = time.time()
            current.update(
                {
                    "v": "cui.lock/1",
                    "pid": os.getpid(),
                    "instance_id": self.instance_id,
                    "hostname": socket.gethostname(),
                    "worktree": self.worktree,
                    "heartbeat_at": now,
                    "lease_expires_at": now + self.lease_ttl_ms / 1000.0,
                    "lease_ttl_ms": self.lease_ttl_ms,
                    "op": self._op,
                }
            )
            try:
                _write_json_atomic(self.lock_path, current)
            except OSError:
                return False
            return True

    # --------------------------------------------------------------- op
    def set_op(self, op: Mapping[str, Any] | None) -> None:
        with self._io_lock:
            self._op = None if op is None else dict(op)
            if self._held:
                self.renew()

    def clear_op(self) -> None:
        self.set_op(None)

    def op_info(self) -> dict[str, Any] | None:
        if self._op is not None:
            return dict(self._op)
        data = _read_json(self.lock_path) or {}
        op = data.get("op")
        return dict(op) if isinstance(op, dict) else None

    # ------------------------------------------------------------ release
    def _owns(self) -> bool:
        data = _read_json(self.lock_path) or {}
        return (
            int(data.get("pid", -1)) == os.getpid()
            and str(data.get("instance_id")) == self.instance_id
        )

    def release(self) -> None:
        with self._io_lock:
            if not self._held:
                return
            if self._refcount > 1:
                self._refcount -= 1
                return
            self._refcount = 0
            self._held = False
            self._result = None
            with _REGISTRY_GUARD:
                if _REGISTRY.get(self.lock_path) == self.instance_id:
                    del _REGISTRY[self.lock_path]
            if os.path.exists(self.lock_path) and self._owns():
                try:
                    os.unlink(self.lock_path)
                except OSError:
                    pass
            self._op = None

    # ------------------------------------------------------------- views
    @property
    def held(self) -> bool:
        return self._held

    @property
    def read_only(self) -> bool:
        return not self._held

    @property
    def lease_expires_at(self) -> float | None:
        if not self._held:
            return None
        data = _read_json(self.lock_path) or {}
        expires = data.get("lease_expires_at")
        return float(expires) if isinstance(expires, (int, float)) else None

    def holder(self) -> dict[str, Any] | None:
        return _read_json(self.lock_path)

    # ---------------------------------------------------------- preempt
    @property
    def preempt_path(self) -> str:
        return os.path.join(os.path.dirname(self.lock_path), "preempt.json")

    def write_preempt(self, payload: Mapping[str, Any]) -> bool:
        try:
            _write_json_atomic(self.preempt_path, payload)
            return True
        except OSError:
            return False

    def read_preempt(self) -> dict[str, Any] | None:
        return _read_json(self.preempt_path)

    def clear_preempt(self) -> None:
        if os.path.exists(self.preempt_path):
            try:
                os.unlink(self.preempt_path)
            except OSError:
                pass

    def status(self) -> dict[str, Any]:
        data = _read_json(self.lock_path) or {}
        return {
            "path": self.lock_path,
            "held": self._held,
            "instance_id": self.instance_id,
            "holder_pid": data.get("pid"),
            "holder_instance": data.get("instance_id"),
            "lease_expires_at": data.get("lease_expires_at"),
            "op": data.get("op"),
            "result": self._result.to_dict() if self._result is not None else None,
        }


__all__ = ["AcquireResult", "WriteLock", "pid_alive"]
