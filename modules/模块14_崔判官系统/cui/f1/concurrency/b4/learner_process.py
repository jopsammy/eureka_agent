# -*- coding: utf-8 -*-
"""B4 learner-process entry point (runs in a ``multiprocessing`` child).

The child is **event-driven**: it blocks on a cross-process wake ``Event`` (with a
bounded timeout so it can still flush on silence) and drains the shared ring in
batches.  It never busy-spins (W69 red-first: a busy learner halved decision
throughput).  On every drain it updates the policy, recomputes the q table for all
buckets, and publishes a fresh double-buffered snapshot (see :mod:`q_snapshot`).

The child also maintains a shared heartbeat counter and a shared error counter so
the decision process can detect a hung / crashed learner and restart it.

This module must be importable **by name** in the spawn child (it is a top-level
function in a real module, not a closure) — see ``process_learner.py``.

Claim ceiling ``model-conditional`` (f38-b W81).
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time

from .codec import BUCKET_SPACE, decode_observation, feature_for_bucket
from .q_snapshot import QSnapshot
from .shared_ring import SharedRing
from .snapshot_guard import write_checkpoint

VERSION = "f1-b4-learner-process/1.0.0"


# ---------------------------------------------------------------------------
# S1b：learner 侧「父死即自退」看门狗（无守护/无 atexit 兜底）
# ---------------------------------------------------------------------------


def _pid_alive(pid: int) -> bool:
    """进程存活（Windows OpenProcess + GetExitCodeProcess；POSIX os.kill(0)）。"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x1000, False, pid)
            if not handle:
                return False
            try:
                code = ctypes.c_ulong()
                ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
                return bool(ok) and code.value == 259  # STILL_ACTIVE
            finally:
                kernel32.CloseHandle(handle)
        except Exception:  # noqa: BLE001
            return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _kill_own_children() -> list:
    """best-effort 递归终止本 learner 的子进程（当前应为叶子，防御式）。"""
    killed: list = []
    try:
        import psutil  # type: ignore
        for child in psutil.Process(os.getpid()).children(recursive=True):
            try:
                killed.append(int(child.pid))
                child.kill()
            except Exception:  # noqa: BLE001
                pass
    except Exception:  # noqa: BLE001
        pass
    return killed


def start_learner_parent_watchdog(
    parent_pid=None,
    *,
    interval_s: float = 1.0,
    alive_fn=None,
    exit_fn=None,
    cleanup_fn=None,
    kill_children_fn=None,
    use_module0: bool = True,
):
    """在 learner 子进程内启动「父死即自退」看门狗。

    - ``parent_pid`` 缺省 = ``os.getppid()``（spawn 子进程里即 producer PID）；
    - 父 pid 为 0 / 自身 / 不可判定 → 记日志并**不启用**（fail-open 到原行为）；
    - 优先复用 module0 ``u0_parent_watchdog.start_parent_watchdog``（含 cleanup +
      递归子进程 kill）；import 失败则内联等价最小看门狗（不阻断 learner 启动）。
    """
    if parent_pid is None:
        try:
            parent_pid = int(os.getppid())
        except (TypeError, ValueError, OSError):
            parent_pid = 0
    try:
        parent_pid = int(parent_pid or 0)
    except (TypeError, ValueError):
        parent_pid = 0
    if parent_pid <= 0 or parent_pid == os.getpid():
        return None  # fail-open：不误杀自己 / 不因不可判定而退出
    if use_module0:
        try:
            from 模块0_核适配层.u0_parent_watchdog import start_parent_watchdog
            return start_parent_watchdog(parent_pid, interval_s=interval_s,
                                         cleanup_fn=cleanup_fn)
        except Exception:  # noqa: BLE001 —— import 失败回退内联看门狗
            pass
    alive = alive_fn or _pid_alive
    do_exit = exit_fn or (lambda code: os._exit(int(code)))
    kill_children = kill_children_fn or _kill_own_children

    def _loop() -> None:
        while True:
            try:
                dead = not bool(alive(parent_pid))
            except Exception:  # noqa: BLE001 —— 探测异常 fail-open（不杀）
                dead = False
            if dead:
                if cleanup_fn is not None:
                    try:
                        cleanup_fn()
                    except Exception:  # noqa: BLE001
                        pass
                try:
                    kill_children()
                except Exception:  # noqa: BLE001
                    pass
                try:
                    do_exit(0)
                except Exception:  # noqa: BLE001
                    os._exit(0)
                return
            time.sleep(interval_s)

    thread = threading.Thread(target=_loop, daemon=True,
                              name="learner-parent-watchdog")
    thread.start()
    return thread


def _atomic_json_dump(path: str, obj) -> None:
    """Write ``obj`` to ``path`` atomically (tmp + ``os.replace``).

    Kept for compatibility; checkpoints go through :func:`write_checkpoint` so
    they carry the integrity hash the decision side validates (W85 / H2).
    """

    tmp = path + ".tmp"
    directory = os.path.dirname(os.path.abspath(path))
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(obj, handle, ensure_ascii=False)
    os.replace(tmp, path)


def compute_q_table(policy) -> list:
    """q[bucket_id] == ``policy.p(representative features for bucket_id)``."""

    q = [0.0] * BUCKET_SPACE
    for bucket_id in range(BUCKET_SPACE):
        q[bucket_id] = float(policy.p(feature_for_bucket(bucket_id)))
    return q


def run_learner(
    shm_buf,
    shm_head,
    shm_tail,
    q_bufs,
    q_versions,
    q_active,
    q_seq,
    q_published,
    heartbeat,
    error_count,
    wake_conn,
    stop_flag,
    snapshot: dict,
    config: dict,
) -> None:
    """Child process target: consume observations, learn, publish q snapshots.

    Wake/stop are a unidirectional :class:`multiprocessing.Pipe` (wake) plus a
    ``RawValue('b')`` stop flag — deliberately **not** a ``multiprocessing.Event``
    so a hard ``terminate()`` of the child can never leave a semaphore held and
    deadlock the parent during crash handling.
    """

    # S1b：父（producer）被外部硬杀时 daemon=True 的 atexit 不执行 → 此看门狗让
    # learner 随父死自退（不依赖守护/atexit）。**入口尽早启动**，失败绝不阻止 learner。
    try:
        start_learner_parent_watchdog()
    except Exception:  # noqa: BLE001
        pass

    # Resolve the v2 policy inside the child (spawn re-imports by name).
    from ...policy_v2 import F1PolicyV2

    capacity = int(config["capacity"])
    batch = max(1, int(config.get("batch", 32)))
    wake_interval = max(0.005, float(config.get("wake_interval_s", 0.05)))
    snapshot_every = max(0, int(config.get("snapshot_every", 2048)))
    snapshot_out_path = config.get("snapshot_out_path") or None

    ring = SharedRing.attach(shm_buf, shm_head, shm_tail, capacity)
    snap = QSnapshot.attach(
        q_bufs, q_versions, q_active, q_seq, q_published, BUCKET_SPACE
    )

    # W85 / H2: never let a bad snapshot crash the child outside a try (that was
    # the restart-loop root).  The parent already validates+quarantines the file;
    # this is defence-in-depth: on any load failure cold-start a fresh policy.
    policy = F1PolicyV2()
    try:
        policy.load(snapshot)
    except Exception:  # noqa: BLE001 — bad snapshot: cold start, do not crash
        error_count.value = int(error_count.value) + 1
        policy = F1PolicyV2()

    scratch: list = []
    updates = 0
    last_checkpoint = 0
    heartbeat.value = int(heartbeat.value) + 1

    def _publish() -> None:
        nonlocal last_checkpoint
        try:
            q = compute_q_table(policy)
            snap.write(q, mark_published=True)
        except Exception:  # noqa: BLE001 — never crash the child on a bad publish
            error_count.value = int(error_count.value) + 1
            return
        if snapshot_out_path and snapshot_every and (updates - last_checkpoint) >= snapshot_every:
            try:
                write_checkpoint(snapshot_out_path, dict(policy.snapshot()))
                last_checkpoint = updates
            except Exception:  # noqa: BLE001
                error_count.value = int(error_count.value) + 1

    # Publish the initial (cold-start) q immediately so the decision side has a
    # learner-produced snapshot from the moment the child is warm.
    _publish()

    try:
        while not int(stop_flag.value):
            # Block on the OS pipe (no Python lock) until a push wakes us or the
            # bounded interval elapses — never a busy loop.
            try:
                woke = wake_conn.poll(wake_interval)
            except (EOFError, OSError):
                woke = False
            if woke:
                try:
                    while wake_conn.poll(0):
                        wake_conn.recv_bytes()
                except (EOFError, OSError):
                    pass
            drained = False
            while True:
                scratch.clear()
                n = ring.pop_batch(batch, scratch)
                if n <= 0:
                    break
                drained = True
                for code in scratch:
                    bucket_id, hit = decode_observation(code)
                    try:
                        policy.observe(feature_for_bucket(bucket_id), hit)
                    except Exception:  # noqa: BLE001
                        error_count.value = int(error_count.value) + 1
                updates += n
            if drained:
                _publish()
            heartbeat.value = int(heartbeat.value) + 1
        # final drain after stop so no accepted observation is lost
        while True:
            scratch.clear()
            n = ring.pop_batch(batch, scratch)
            if n <= 0:
                break
            for code in scratch:
                bucket_id, hit = decode_observation(code)
                try:
                    policy.observe(feature_for_bucket(bucket_id), hit)
                except Exception:  # noqa: BLE001
                    error_count.value = int(error_count.value) + 1
            updates += n
        _publish()
        if snapshot_out_path:
            try:
                write_checkpoint(snapshot_out_path, dict(policy.snapshot()))
            except Exception:  # noqa: BLE001
                error_count.value = int(error_count.value) + 1
    finally:
        heartbeat.value = int(heartbeat.value) + 1


__all__ = ["VERSION", "run_learner", "compute_q_table",
           "start_learner_parent_watchdog"]
