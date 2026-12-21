"""设置页只读遥测（无写路径副作用）。

数据来源：
- 分片数 / 目标 / 会话数：`Pool.snapshot()`（已有快照，不额外遍历）；
- RSS：`aep.pool.read_rss_bytes`（Windows `GetProcessMemoryInfo` / POSIX `/proc`），
  覆盖 **本实例 PID 集合**（exec 主进程 + 各 shard 子进程，去重）；
- `scale_count` / `migration_count`：池与控制器已有计数器。

本模块**只读**：不调用 `scale/spawn/stop/bind/...`，不落盘。
"""

from __future__ import annotations

import os
import time

SCHEMA_VERSION = 1


def _read_rss(pid: int) -> int:
    try:
        from pool import read_rss_bytes
    except Exception:  # noqa: BLE001 - 遥测不得因导入路径缺失而炸
        return 0
    try:
        value = read_rss_bytes(int(pid))
    except Exception:  # noqa: BLE001
        return 0
    return int(value) if isinstance(value, int) and value > 0 else 0


def collect_telemetry(pool, *, controller=None, self_pid: int | None = None) -> dict:
    """返回只读遥测快照；任何探针失败降级为 0/None，不冒充真实读数。"""
    snap = pool.snapshot() if pool is not None else {}
    shards = list(snap.get("shards") or [])
    current = int(snap.get("n_current", len(shards)) or 0)
    target = int(snap.get("n_target", current) or 0)
    active = sum(int(item.get("sessions_active", 0) or 0) for item in shards)
    total = sum(int(item.get("sessions_total", 0) or 0) for item in shards)

    pids: list[int] = []
    seen: set[int] = set()
    for pid in [int(self_pid if self_pid is not None else os.getpid())] + \
            [int(item.get("pid", 0) or 0) for item in shards]:
        if pid > 0 and pid not in seen:
            seen.add(pid)
            pids.append(pid)
    rss_bytes = sum(_read_rss(pid) for pid in pids)

    if controller is not None:
        migration_count = int(getattr(controller, "migrations_total", 0) or 0)
    else:
        migration_count = int(getattr(pool, "migrations_total", 0) or 0)
    scale_count = int(getattr(pool, "scale_events_total", 0) or 0)

    return {
        "schema_version": SCHEMA_VERSION,
        "N": target,
        "sessions_per_process": round(float(active) / current, 3) if current else 0.0,
        "active_sessions": int(active),
        "sessions_total": int(total),
        "session_count": int(total),
        "rss_bytes": int(rss_bytes),
        "pids": pids,
        "shards": {
            "current": current,
            "min": int(snap.get("min_shards", current) or current),
            "max": int(snap.get("max_shards", current) or current),
            "target": target,
        },
        "scale_count": scale_count,
        "migration_count": migration_count,
        "sampled_at_ms": int(time.time() * 1000),
    }
