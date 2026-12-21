"""激活 / 版本握手（R6，wave-3，2026-12-10）。

让「源码已修但运行未加载」（activation skew）可见——add-only 观测面，不改变任何
既有健康判定 / 启动门。

核心：
- ``contract_version``：进程期望的 terminal 契约版本（单值，供跨组件对账）。
- ``contracts``：各 terminal schema 版本明细。
- ``build``：进程启动时刻 + **加载时**关键模块 mtime 快照 + **请求时**当前 mtime +
  ``stale`` 标志。``stale = current_mtime_max > loaded_mtime_max``——磁盘源码比进程
  加载的新，须重启才生效。

判据不可恒真：``compute_build`` 为纯函数，可注入任意 loaded/current 快照证明
``stale`` 能真/能假。
"""

from __future__ import annotations

import hashlib
import os
import time
from typing import Iterable, Sequence

# 进程期望的 terminal 契约版本（单值）。与 `public/schema/terminal/*` 对齐。
#   terminal_event 1.1.0 / terminal_view 1.2.0 / session_state_view 1.4.0 /
#   terminal_error_codes 1.1.0（1.2.0 见 CHANGELOG 2026-12-10；1.3.0→1.4.0 见 CHANGELOG 2026-12-15）。
KERNEL_CONTRACT_VERSION: str = "terminal_event@1.1.0"
TERMINAL_CONTRACTS: dict[str, str] = {
    "terminal_event": "1.1.0",
    "terminal_view": "1.2.0",
    "session_state_view": "1.4.0",
    "terminal_error_codes": "1.1.0",
}

_SESSION_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_SESSION_DIR)
# 关键模块：承载终态语义 / 路由 / 事件存储 / 健康端点的实现文件。
_KEY_MODULES: tuple[str, ...] = (
    os.path.join(_SESSION_DIR, "execution.py"),
    os.path.join(_SESSION_DIR, "router.py"),
    os.path.join(_SESSION_DIR, "event_port.py"),
    os.path.join(_SESSION_DIR, "http_api.py"),
    os.path.join(_SESSION_DIR, "server.py"),
    os.path.join(_MODULE_DIR, "event", "store.py"),
)

# 进程启动时刻（模块 import 即 ≈ 进程启动；server.main 会再调用 record_process_start 精确化）。
_STARTED_AT_MS: int = int(time.time() * 1000)


def record_process_start(ts_ms: int | None = None) -> int:
    """登记进程启动时刻（epoch ms）；缺省取当前墙钟。返回登记值。"""
    global _STARTED_AT_MS
    _STARTED_AT_MS = int(ts_ms if ts_ms is not None else time.time() * 1000)
    return _STARTED_AT_MS


def _module_stat(path: str) -> dict | None:
    try:
        st = os.stat(path)
    except OSError:
        return None
    return {
        "path": os.path.basename(path),
        "mtime_ms": int(st.st_mtime * 1000),
        "size": int(st.st_size),
    }


def snapshot_modules(paths: Sequence[str] | None = None) -> list[dict]:
    """对关键模块取 mtime/size 快照（缺失文件跳过，不抛错）。"""
    entries: list[dict] = []
    for path in (paths if paths is not None else _KEY_MODULES):
        stat = _module_stat(path)
        if stat is not None:
            entries.append(stat)
    return entries


def _fingerprint(entries: Iterable[dict]) -> str:
    digest = hashlib.sha256()
    for entry in sorted(entries, key=lambda item: str(item.get("path") or "")):
        digest.update(
            f"{entry.get('path')}:{entry.get('mtime_ms')}:{entry.get('size')};".encode("utf-8")
        )
    return digest.hexdigest()[:16]


def compute_build(
    loaded_entries: Sequence[dict],
    current_entries: Sequence[dict],
    started_at_ms: int,
) -> dict:
    """纯函数：由加载快照 + 当前快照计算 build 块（add-only，`stale` 供激活 skew 判定）。"""
    loaded_max = max((int(e.get("mtime_ms") or 0) for e in loaded_entries), default=0)
    current_max = max((int(e.get("mtime_ms") or 0) for e in current_entries), default=0)
    return {
        "started_at_ms": int(started_at_ms),
        "loaded_mtime_max_ms": loaded_max,
        "current_mtime_max_ms": current_max,
        "stale": bool(current_max > loaded_max),
        "loaded_fingerprint": _fingerprint(loaded_entries),
        "contract_version": KERNEL_CONTRACT_VERSION,
        "modules": {str(e.get("path")): int(e.get("mtime_ms") or 0) for e in current_entries},
    }


# 模块加载时快照（= 运行中进程实际加载的源码面），冻结一次。
_LOADED_SNAPSHOT: list[dict] = snapshot_modules()


def build_block() -> dict:
    """当前 build 块：加载快照 vs 请求时重读磁盘。"""
    return compute_build(_LOADED_SNAPSHOT, snapshot_modules(), _STARTED_AT_MS)


def activation_block() -> dict:
    """完整 add-only 激活块。"""
    return {
        "contract_version": KERNEL_CONTRACT_VERSION,
        "contracts": dict(TERMINAL_CONTRACTS),
        "build": build_block(),
    }


def augment_healthz(body):
    """对 healthz 响应体 **add-only** 注入激活握手字段。

    - 非 dict 原样返回；
    - 使用 setdefault：绝不覆盖 service 已给出的同名字段（不改既有语义）。
    """
    if not isinstance(body, dict):
        return body
    block = activation_block()
    body.setdefault("contract_version", block["contract_version"])
    body.setdefault("contracts", block["contracts"])
    body.setdefault("build", block["build"])
    return body
