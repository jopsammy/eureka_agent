"""Machine / worktree single-writer locks and read-only later-joiner semantics."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any

from .util import ensure_dir, now_iso


def pid_alive(pid: int | None) -> bool:
    if pid is None or int(pid) <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes

            handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
            if not handle:
                return False
            ctypes.windll.kernel32.CloseHandle(handle)
            return True
        except Exception:
            return False
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def _read_lock(path: str) -> dict[str, Any] | None:
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


@dataclass(frozen=True)
class AcquireResult:
    acquired: bool
    read_only: bool
    holder_pid: int | None
    reason: str
    lock_path: str
    worktree_lock_path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "acquired": self.acquired,
            "read_only": self.read_only,
            "holder_pid": self.holder_pid,
            "reason": self.reason,
            "lock_path": self.lock_path,
            "worktree_lock_path": self.worktree_lock_path,
        }


class InstanceLock:
    """A ``machine lock + worktree lock`` pair.

    A later instance that cannot acquire either lock degrades to read-only; it
    never steals the lock and never kills the holder.
    """

    def __init__(
        self,
        machine_lock_path: str,
        worktree_lock_path: str,
        lease_ttl_ms: int = 30000,
        instance_id: str | None = None,
        takeover: bool = False,
    ) -> None:
        self.machine_lock_path = os.path.abspath(machine_lock_path)
        self.worktree_lock_path = os.path.abspath(worktree_lock_path)
        self.lease_ttl_ms = int(lease_ttl_ms)
        self.instance_id = instance_id or f"pid-{os.getpid()}-{os.urandom(4).hex()}"
        self.takeover = bool(takeover)
        self.acquired = False
        self.read_only = False
        self.result: AcquireResult | None = None

    def _create(self, path: str) -> tuple[bool, int | None, str]:
        ensure_dir(os.path.dirname(path))
        payload = json.dumps(
            {"pid": os.getpid(), "instance_id": self.instance_id, "ts": now_iso()},
            ensure_ascii=False,
        ).encode("utf-8")
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            existing = _read_lock(path) or {}
            holder = existing.get("pid")
            holder_pid = int(holder) if isinstance(holder, int) else None
            if self.takeover and not pid_alive(holder_pid):
                try:
                    age_ms = (time.time() - os.path.getmtime(path)) * 1000.0
                except OSError:
                    age_ms = 0.0
                if age_ms > 2 * self.lease_ttl_ms:
                    with open(path, "wb") as f:
                        f.write(payload)
                        f.flush()
                        os.fsync(f.fileno())
                    return True, holder_pid, "takeover_stale"
            return False, holder_pid, "lock_held"
        with os.fdopen(fd, "wb") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        return True, None, "acquired"

    def acquire(self) -> AcquireResult:
        ok, holder, reason = self._create(self.machine_lock_path)
        if not ok:
            self.read_only = True
            self.result = AcquireResult(False, True, holder, f"machine_{reason}", self.machine_lock_path)
            return self.result
        ok2, holder2, reason2 = self._create(self.worktree_lock_path)
        if not ok2:
            self._release_path(self.machine_lock_path)
            self.read_only = True
            self.result = AcquireResult(
                False,
                True,
                holder2,
                f"worktree_{reason2}",
                self.machine_lock_path,
                self.worktree_lock_path,
            )
            return self.result
        self.acquired = True
        self.read_only = False
        self.result = AcquireResult(True, False, None, "acquired", self.machine_lock_path, self.worktree_lock_path)
        return self.result

    def _owns(self, path: str) -> bool:
        data = _read_lock(path) or {}
        return int(data.get("pid", -1)) == os.getpid() and data.get("instance_id") == self.instance_id

    def _release_path(self, path: str) -> None:
        if not os.path.exists(path):
            return
        if self._owns(path):
            try:
                os.remove(path)
            except OSError:
                pass

    def release(self) -> None:
        self._release_path(self.worktree_lock_path)
        self._release_path(self.machine_lock_path)
        self.acquired = False

    def holder(self) -> dict[str, Any] | None:
        return _read_lock(self.machine_lock_path)
