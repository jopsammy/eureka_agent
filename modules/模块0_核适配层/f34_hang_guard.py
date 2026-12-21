# -*- coding: utf-8 -*-
"""F34-D 本工程侧 subagent 无响应仲裁（外部看护进程）。

定位
----
本模块是 **独立看护进程** 的本体（F34-D），不依赖 dev/cherry 主进程：
被监视会话（父/子/孙）冻结时，看护进程仍能读取核 HTTP 面并按 B0 设计动作。

判据（`ledger/B0_design.md` v7 §1.1）
------------------------------------
    busy(s)            := /session/status 中 s 的 type != idle（retry 计入无活动）
    awaiting_human(s)  := GET /permission ∪ GET /question 中存在该 session
    known(s)           := 活动注册表已播种（seeded_at）
    arbitrable(s)      := busy AND !awaiting_human AND known
                          AND now - seeded_at >= window
                          AND now - max(last_activity, grace_until) >= window
                          AND now - tree_last_activity >= window
    safe_target(s)     := arbitrable(s)
                          AND 所有后代 known 且 !busy 且 !awaiting_human
                          AND s = deepest eligible
                          AND (s 非树根 OR root_strict_met(s))

动作：对 deepest eligible 调 `POST /session/:id/terminate`（P1 仅接受
`mode:"subtree"`），随后用 `/session/status` 确认 idle；失败降级并如实记录。
根：普通窗口不终止；连续 `root_strict_windows` 个窗口零活动且无 in-flight
part 才终止；起搏（重启/恢复）不在 F34-D 范围（F34-D 仅有核 API），因此只
记录 `root_repacing_unsupported`，不冒充完成。

数据源与隔离
------------
- lease 只读：`modules/模块0_核适配层/data/logs/kernel_instance.json`
  （缺失/无效时只对 canonical 4096 做一次探测，**不扫描** 4097+）。
- 活动白名单严格按 B0 §3.2：`message.part.delta` /
  `session.next.tool.progress` / 非仲裁注入的 `message.part.updated` 计活动；
  `session.status|idle|updated|created|deleted`、`server.*`、仲裁注入、abort
  引起的 task part error 均不计。
- 事件 JSONL / heartbeat / pidfile 全部落 `runtime/f34/f34d/`。

安全边界
--------
- 不启动真实核/dev；不在导入期触网。
- 有界：事件队列有上界、注册表有上界、每 tick 扫描有上界、确认轮询有 deadline。
- 资源护栏：RSS > 1GB 或系统可用内存 < 3072MB ⇒ 停手上报（`resource_guard_stop`）；
  6144MB 仅作警告参考（不阻断）。
- 单实例 pidfile；不按进程名杀进程。
"""

from __future__ import annotations

import argparse
import ctypes
import http.client
import json
import os
import queue
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_prokaryon_adapter as prokaryon_adapter  # noqa: E402
try:  # 阈值单源 = 模块17（经 guardian_config 映射）
    import guardian_config as _gc  # noqa: E402
    _F34_WINDOW_MS_DEFAULT = int(_gc.F34_THRESHOLDS["window_ms"])
except Exception:  # noqa: BLE001
    _gc = None
    _F34_WINDOW_MS_DEFAULT = 900_000

# ---------------------------------------------------------------------------
# 路径 / 常量
# ---------------------------------------------------------------------------

MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_ROOT = os.path.dirname(os.path.dirname(MODULE_DIR))
_USER_DATA_DIR = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
_USER_DATA_PATH = os.path.abspath(os.path.expanduser(_USER_DATA_DIR)) if _USER_DATA_DIR else ""

DEFAULT_LEASE_PATH = (
    os.environ.get("EUREKA_KERNEL_LEASE_PATH")
    or (os.path.join(_USER_DATA_PATH, "kernel", "kernel_instance.json")
        if _USER_DATA_PATH else os.path.join(MODULE_DIR, "data", "logs", "kernel_instance.json"))
)
EVIDENCE_DIR = (
    os.path.join(_USER_DATA_PATH, "f34") if _USER_DATA_PATH
    else os.path.join(WORKSPACE_ROOT, "runtime", "f34", "f34d")
)
DEFAULT_EVENTS_PATH = os.environ.get("EUREKA_F34_GUARD_EVENTS_PATH") or os.path.join(
    EVIDENCE_DIR, "events.jsonl")
DEFAULT_HEARTBEAT_PATH = os.environ.get("EUREKA_F34_GUARD_HEARTBEAT_PATH") or os.path.join(
    EVIDENCE_DIR, "heartbeat.json")
DEFAULT_PIDFILE_PATH = os.environ.get("EUREKA_F34_GUARD_PIDFILE_PATH") or os.path.join(
    EVIDENCE_DIR, "hang_guard.pid")
DEFAULT_LOG_PATH = os.environ.get("EUREKA_F34_GUARD_LOG_PATH") or os.path.join(
    EVIDENCE_DIR, "hang_guard.log")

SCHEMA_VERSION = "1.0.0"
KIND = "f34d_hang_guard"
STATE_SCHEMA_VERSION = "1.0.0"
STATE_KIND = "f34_hang_guard_state"
DEFAULT_INVENTORY_REFRESH_MS = 30_000
DEFAULT_MAX_RESPONSE_BYTES = 8 * 1024 * 1024
DEFAULT_INCOMPLETE_READ_RETRIES = 1
# 2026-12-15 加固批（红队 GAP / R-F03、R-F07、R-F08）
DEFAULT_MAX_STATE_BYTES = 32 * 1024 * 1024
DEFAULT_MAX_TERMINATED_SESSIONS = 1024
PROBE_BODY_LIMIT = 64 * 1024
DEGRADE_EVENT_BURST = 2

# 资源护栏（§4.16；2026-12-19 人类裁决：3072 硬底 / 6144 仅警告）
# 阈值与 kernel_guardian.MIN_AVAIL_MB / EurekaRuntimeManager.ts 的
# RESOURCE_GATE_MB=3072 / RESOURCE_WARN_MB=6144 同源。目标机 8GB / 可用 3.5–4.1GB
# 必须允许 F34 守卫继续工作——6144 作为硬门会在核就绪后令守卫首 tick 自停。
DEFAULT_MIN_AVAIL_MB = 3072
RESOURCE_WARN_MB = 6144

CANONICAL_PORT = 4096
DEFAULT_WINDOW_MS = _F34_WINDOW_MS_DEFAULT  # 阈值单源=模块17 f34_guard_window_ms（默认 15min）
DEFAULT_TICK_MS = 5_000
DEFAULT_GRACE_MS = 30_000              # B0 §3.2 一次性过渡窗默认值
DEFAULT_CONFIRM_MS = 5_000             # B0 §1.2 N=5s
# Kernel SSE heartbeat is 15s (prokaryon config.py sse_heartbeat_ms=15000);
# a read timeout must be >1 heartbeat gap, use 3x so a single heartbeat miss
# does not force a reconnect (which would reset the stream frontier).
DEFAULT_SSE_READ_TIMEOUT_S = 45.0
DEFAULT_STALE_FACTOR = 3               # now-asOf > 3*tick => blind
DEFAULT_MAX_ROOT_ATTEMPTS = 42         # B0 §1.2 / §十五
MIN_HANG_WINDOW_MS = 1_000
MAX_HANG_WINDOW_MS = 86_400_000

# f34 G-5：timeouts.graceMs / confirmMs 的唯一真相源 = public 配置契约。
SUBAGENT_LIMITS_REL = os.path.join(
    "public", "config_template", "subagent_limits.schema.json"
)
ENV_SUBAGENT_LIMITS_PATH = "EUREKA_SUBAGENT_LIMITS_PATH"

CANCEL_SOURCES = frozenset({"arbiter", "engine", "interrupted", "human"})

# B0 §3.2 活动白名单（严格）
ACTIVITY_EVENT_TYPES = frozenset(
    {
        "message.part.delta",
        "session.next.tool.progress",
        # prokaryon native frames (WP-B/E): real model/tool progress.
        "part.text.delta",
        "part.reasoning.delta",
        "tool.call",
        "tool.result",
    }
)
# 生命周期 / 噪声：明确不计活动（保留为可读清单，便于审计）
NON_ACTIVITY_EVENT_TYPES = frozenset(
    {
        "session.status",
        "session.idle",
        "session.updated",
        "session.created",
        "session.deleted",
        "server.heartbeat",
        "server.connected",
        "server.instance.disposed",
        "permission.asked",
        "permission.replied",
        "question.asked",
        "question.replied",
        "question.rejected",
        # W3：Prokaryon 原生 question 控制事件（v2 命名）。
        "question.v2.asked",
        "question.v2.replied",
        "question.v2.rejected",
    }
)

# question 挂起 / 结束事件：从内核事件流自建「等待人类」状态（D）。
QUESTION_ASKED_EVENT_TYPES = frozenset(
    {
        "question.asked",
        "question.v2.asked",
    }
)
QUESTION_SETTLED_EVENT_TYPES = frozenset(
    {
        "question.replied",
        "question.rejected",
        "question.v2.replied",
        "question.v2.rejected",
        "session.idle",
        "session.deleted",
    }
)
# `session.status` 的 status 值中视为「回合结束」的等价终止态（不含 busy）。
TERMINAL_SESSION_STATUS_TYPES = frozenset(
    {
        "idle",
        "deleted",
        "terminal",
        "completed",
        "stopped",
        "aborted",
    }
)

GUIDANCE_SILENT_LONG_TOOL = {
    "suspected": "legitimate-silent-long-tool",
    "advice": [
        "next delegation: pass an explicit hangWindow exemption",
        "or make the silent script emit progress/feedback",
        "or split the long job into bounded steps with observable checkpoints",
    ],
    "warning": "do not use the exemption unless absolutely necessary; it degrades global efficiency",
}


class HangGuardError(Exception):
    """看护进程基类异常。"""


class KernelUnavailable(HangGuardError):
    """核 HTTP 面不可达（endpoint 解析失败）。"""


class SourceUnavailable(HangGuardError):
    """判据所需数据源不可达/不完整（fail-closed：undecidable）。"""


class TerminateFailed(HangGuardError):
    """terminate 端点调用失败。"""


# ---------------------------------------------------------------------------
# 时间 / 时钟
# ---------------------------------------------------------------------------


def now_ms() -> int:
    return int(time.time() * 1000)


def iso_from_ms(value: Optional[int]) -> Optional[str]:
    if value is None:
        return None
    try:
        return datetime.fromtimestamp(int(value) / 1000.0).astimezone().isoformat()
    except (OverflowError, OSError, ValueError):
        return None


class SystemClock:
    def now_ms(self) -> int:
        return now_ms()

    def sleep(self, seconds: float) -> None:
        time.sleep(max(0.0, float(seconds)))


# ---------------------------------------------------------------------------
# 配置契约：subagent_limits.timeouts（f34 G-5）
# ---------------------------------------------------------------------------


def subagent_limits_path(path: Optional[str] = None) -> str:
    """subagent_limits 契约路径：显式参数 > env > 工程根 public 默认位置。"""
    if path:
        return os.path.abspath(path)
    override = (os.environ.get(ENV_SUBAGENT_LIMITS_PATH) or "").strip()
    if override:
        return os.path.abspath(override)
    return os.path.join(WORKSPACE_ROOT, SUBAGENT_LIMITS_REL)


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _contract_timeout_default(doc: Mapping[str, Any], key: str) -> Optional[int]:
    """从契约 ``properties.timeouts.properties.<key>``（再回退 defaults 段）取默认值。"""
    props = _mapping(doc.get("properties"))
    candidates = [
        _mapping(_mapping(props.get("timeouts")).get("properties")).get(key),
        _mapping(
            _mapping(_mapping(_mapping(props.get("defaults")).get("properties")).get("timeouts")).get(
                "properties"
            )
        ).get(key),
    ]
    for spec in candidates:
        if isinstance(spec, Mapping):
            if "default" in spec:
                return spec["default"]
            if "const" in spec:
                return spec["const"]
    return None


def _validate_timeout_ms(name: str, value: Any) -> int:
    # 注意：bool 是 int 子类，必须显式排除（防 ``True`` 被当 1）。
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise HangGuardError(
            "subagent_limits.timeouts.%s 非法（须为非负整数）：%r" % (name, value)
        )
    return value


def load_subagent_timeout_defaults(path: Optional[str] = None) -> Dict[str, int]:
    """读取 ``subagent_limits.timeouts.graceMs/confirmMs``（fail-loud）。

    - 契约缺失 / 不可解析 ⇒ ``HangGuardError``（禁止静默兜底）。
    - 字段缺失 ⇒ 回退契约 defaults 段，再回退内置默认（= 契约默认 30000/5000）。
    - 非法值（负数 / 非 int / bool）⇒ ``HangGuardError``。
    """
    target = subagent_limits_path(path)
    try:
        with open(target, "r", encoding="utf-8") as handle:
            doc = json.load(handle)
    except Exception as exc:  # noqa: BLE001 —— 契约缺失/畸形属启动期 fail-loud
        raise HangGuardError(
            "subagent_limits 契约不可读/不可解析：%s -> %s" % (target, exc)
        ) from exc
    if not isinstance(doc, Mapping):
        raise HangGuardError("subagent_limits 契约顶层必须是 object：%s" % target)

    out: Dict[str, int] = {}
    for key, builtin in (
        ("graceMs", DEFAULT_GRACE_MS),
        ("confirmMs", DEFAULT_CONFIRM_MS),
    ):
        value = _contract_timeout_default(doc, key)
        if value is None:
            value = builtin
        out[key] = _validate_timeout_ms(key, value)
    return out


# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------


@dataclass
class Config:
    lease_path: str = DEFAULT_LEASE_PATH
    event_path: str = "/api/event"
    events_path: str = DEFAULT_EVENTS_PATH
    heartbeat_path: str = DEFAULT_HEARTBEAT_PATH
    pidfile_path: str = DEFAULT_PIDFILE_PATH
    log_path: str = DEFAULT_LOG_PATH
    subagent_limits_path: Optional[str] = None

    window_ms: int = DEFAULT_WINDOW_MS
    tick_ms: int = DEFAULT_TICK_MS
    grace_ms: int = DEFAULT_GRACE_MS
    confirm_ms: int = DEFAULT_CONFIRM_MS
    stale_factor: int = DEFAULT_STALE_FACTOR

    request_timeout_s: float = 2.0
    sse_read_timeout_s: float = DEFAULT_SSE_READ_TIMEOUT_S
    stream_connect_grace_ms: int = 15_000
    stream_mode: bool = True
    require_stream: bool = True

    canonical_port: int = CANONICAL_PORT
    canonical_probe_timeout_s: float = 2.0

    # 核 HTTP 契约开关（WP-B）：auto 按 inventory 形状自动识别；
    # prokaryon 走兼容适配；opencode 保留旧兼容分支（回退路径）。
    kernel_protocol: str = "auto"

    # 根策略（B0 §1.2 / D9）
    root_mode: str = "strict"              # strict | never
    root_strict_windows: int = 3
    max_root_attempts: int = DEFAULT_MAX_ROOT_ATTEMPTS
    # GAP-06（2026-12-15）：重启后 inventory 完整 + stream ready + 既有 treeSilence
    # 已超 rootStrict 时跳过重新 warm-up（stream 未 ready / inventory 不完整仍等待）。
    root_strict_restart_fast_path: bool = True

    # 树级长期活跃告警（不杀）
    long_active_alert_ms: int = 1_800_000
    long_active_alert_repeat_ms: int = 900_000

    # 所有权谓词（B0 §二）：只监控本工程目录/项目（None = 不过滤）
    scope_directory: Optional[str] = WORKSPACE_ROOT
    scope_project_id: Optional[str] = None
    root_session_id: Optional[str] = None

    # 有界集合
    # 2026-12-12 累积超载修复：预算从 500 提升到 4096，覆盖当前 eureka 作用域
    # （现场 1422，且 archival 后更低），使 ingestedCount == scopedCount（盲区=0）。
    # 仍为有界集合；超 4096 时回落到「有界子集 + fail-closed 终止」旧降级语义。
    # env EUREKA_F34_MAX_SESSIONS 可覆盖（经 kernel_guardian 传到 standalone）。
    max_sessions: int = 4096
    max_events_per_tick: int = 2_000
    max_event_queue: int = 10_000
    max_window_resolves_per_tick: int = 20
    max_messages_scan: int = 50
    max_parts_scan: int = 400

    # 资源护栏（AGENTS §4.16）
    rss_limit_mb: int = 1_024
    min_avail_mb: int = DEFAULT_MIN_AVAIL_MB
    max_iterations: int = 0                # 0 = 常驻（每一轮仍有界）
    deadline_s: float = 0.0                # 0 = 不设总 deadline（常驻）

    dry_run: bool = False
    verify_parent_notification: bool = True
    verify_children: bool = True
    max_tree_verify_sessions: int = 200

    # 观测/守护韧性（2026-12-15 核读面事故根治批）
    state_path: Optional[str] = None
    state_persist: bool = True
    max_state_bytes: int = DEFAULT_MAX_STATE_BYTES
    inventory_refresh_ms: int = DEFAULT_INVENTORY_REFRESH_MS
    max_response_bytes: int = DEFAULT_MAX_RESPONSE_BYTES
    incomplete_read_retries: int = DEFAULT_INCOMPLETE_READ_RETRIES

    def state_file_path(self) -> str:
        if self.state_path:
            return str(self.state_path)
        if self.events_path:
            base_dir = os.path.dirname(os.path.abspath(self.events_path))
        else:
            base_dir = EVIDENCE_DIR
        return os.path.join(base_dir, "guard_state.json")

    def to_dict(self) -> Dict[str, Any]:
        return {
            k: v
            for k, v in self.__dict__.items()
            if isinstance(v, (str, int, float, bool, type(None)))
        }


# ---------------------------------------------------------------------------
# 小工具
# ---------------------------------------------------------------------------


def _ensure_parent(path: str) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)


def _norm_path(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    try:
        return os.path.normcase(os.path.normpath(os.path.abspath(value)))
    except (OSError, ValueError):
        return None


def _norm_path_loose(value: Optional[str]) -> Optional[str]:
    """不依赖当前盘符的规范化（测试里可用 POSIX 风格路径）。"""
    if not value:
        return None
    return os.path.normcase(os.path.normpath(value))


def _iso_now(ms: int) -> str:
    return iso_from_ms(ms) or ""


def _int_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(float(value.strip()))
        except ValueError:
            return None
    return None


def _bool_or_false(value: Any) -> bool:
    return value is True or value == 1 or value == "true" or value == "True"


def _valid_window_ms(value: Any, floor: int = MIN_HANG_WINDOW_MS) -> Optional[int]:
    """Return int window if within [floor, MAX_HANG_WINDOW_MS], else None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if int(floor) <= value <= MAX_HANG_WINDOW_MS:
        return value
    return None


def _get_dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _get_list(value: Any) -> List[Any]:
    return value if isinstance(value, list) else []


# ---------------------------------------------------------------------------
# WP-D5 预留 hook：Madoka 时间墙 hang 租约（可选，不得硬依赖）
# ---------------------------------------------------------------------------

_TIME_WALL_GRANT: Optional[Any] = None
_TIME_WALL_GRANT_TRIED = False


def _load_time_wall_grant() -> Optional[Any]:
    """Lazily import ``time_wall_grant``; any failure is a silent no-op."""
    global _TIME_WALL_GRANT, _TIME_WALL_GRANT_TRIED
    if not _TIME_WALL_GRANT_TRIED:
        _TIME_WALL_GRANT_TRIED = True
        try:
            import time_wall_grant as module  # type: ignore[import-not-found]
        except Exception:  # noqa: BLE001 - optional dependency
            module = None
        _TIME_WALL_GRANT = module
    return _TIME_WALL_GRANT


def _hang_grant_deadline_ms(session_id: str, now_ms: Optional[int] = None) -> Optional[int]:
    """Return the active hang-grant expiry for a session, or None.

    Uses the frozen ``time_wall_grant.active_grant(*, session_id, wall, now_ms)``
    interface and the ``WALL_HANG`` constant.  The grant only *extends* the
    default window; when absent/expired the guard falls back to its normal
    per-session window (no hard dependency on WP-D).
    """
    module = _load_time_wall_grant()
    if module is None:
        return None
    wall = getattr(module, "WALL_HANG", "hang")
    try:
        grant = module.active_grant(session_id=session_id, wall=wall, now_ms=now_ms)
    except Exception:  # noqa: BLE001 - optional dependency
        return None
    if not isinstance(grant, Mapping):
        return None
    try:
        return int(grant.get("expires_at_ms"))
    except (TypeError, ValueError):
        return None


def pid_alive(pid: Any) -> bool:
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            return bool(ok) and code.value == STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def terminate_pid(pid: Any, timeout_s: float = 5.0) -> bool:
    """只终止指定 PID（禁树杀、禁按名杀）。"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0 or not pid_alive(pid):
        return not pid_alive(pid)
    if os.name == "nt":
        PROCESS_TERMINATE = 0x0001
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(PROCESS_TERMINATE, False, pid)
        if not handle:
            return False
        try:
            kernel32.TerminateProcess(handle, 1)
        finally:
            kernel32.CloseHandle(handle)
    else:
        try:
            os.kill(pid, 15)
        except OSError:
            return False
    deadline = time.monotonic() + max(0.1, float(timeout_s))
    while time.monotonic() < deadline:
        if not pid_alive(pid):
            return True
        time.sleep(0.1)
    return not pid_alive(pid)


def read_json(path: str) -> Optional[dict]:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            value = json.load(handle)
        return value if isinstance(value, dict) else None
    except (OSError, ValueError):
        return None


def atomic_write_json(path: str, payload: Mapping[str, Any]) -> bool:
    """原子写 JSON；失败时**有界重试 replace + 降级直写**（wave-6 心跳韧性）。

    心跳（heartbeat）是外部判活唯一证据；Windows 上目标文件可能被扫描器/读方短暂
    占用使 `os.replace` 失败。原实现直接返回 False → 外部判活进入盲区。现在：
    1) 建目录纳入 try（不再让 makedirs 异常外抛打断守卫 tick）；
    2) 先写同目录 tmp + fsync（原子主路径）；
    3) `os.replace` 有界重试；
    4) 仍失败 → 降级直接写目标 + fsync（非原子，但保心跳/liveness 可写；
       读取方对半截 JSON 只会得到 None，不会误判为有效值）。
    """
    tmp = "%s.%d.tmp" % (path, os.getpid())
    try:
        _ensure_parent(path)
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
    except OSError:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        return False
    for attempt in range(3):
        try:
            os.replace(tmp, path)
            return True
        except OSError:
            if attempt < 2:
                time.sleep(0.02)
    # 降级：原子替换连续失败（目标被短占）→ 直接写目标，保 liveness 证据可写。
    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
    except OSError:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        return False
    try:
        if os.path.exists(tmp):
            os.remove(tmp)
    except OSError:
        pass
    return True


class JsonlWriter:
    """append-only 事件写入（带锁；本进程内）。"""

    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.Lock()

    def append(self, payload: Mapping[str, Any]) -> bool:
        line = json.dumps(payload, ensure_ascii=False)
        with self._lock:
            try:
                _ensure_parent(self.path)
                with open(self.path, "a", encoding="utf-8") as handle:
                    handle.write(line + "\n")
                    handle.flush()
                return True
            except OSError:
                return False


# ---------------------------------------------------------------------------
# lease 解析（只读；缺失时 canonical 4096 单次探测，不扫描）
# ---------------------------------------------------------------------------


@dataclass
class Endpoint:
    base_url: str
    source: str                    # lease | canonical-probe
    actual_port: int
    lease_id: Optional[str] = None
    probe_ports: Tuple[int, ...] = ()
    lease: Optional[dict] = None


def lease_base_url(lease: Mapping[str, Any]) -> Optional[str]:
    if not isinstance(lease, Mapping):
        return None
    state = str(lease.get("state") or "").lower()
    if state in {"stopped", "failed", "dead", "exited"}:
        return None
    # f36 D15: lease.actualPort 是运行期唯一权威；kernelBaseUrl 仅作投影/兜底。
    port = _int_or_none(lease.get("actualPort")) or _int_or_none(lease.get("port"))
    if port is not None and 1 <= port <= 65_535:
        host = lease.get("kernelHost") or lease.get("host") or "127.0.0.1"
        return "http://%s:%d" % (host, port)
    base = lease.get("kernelBaseUrl")
    if isinstance(base, str) and base.strip():
        return base.strip().rstrip("/")
    return None


def resolve_endpoint(
    config: Config,
    *,
    probe_fn: Optional[Callable[[str, int, float], bool]] = None,
) -> Endpoint:
    """lease 优先；缺失/无效 -> canonical 4096 单次探测（绝不扫描）。"""
    lease = read_json(config.lease_path)
    if lease:
        base = lease_base_url(lease)
        if base:
            port = _int_or_none(lease.get("actualPort")) or _int_or_none(lease.get("port")) or 0
            return Endpoint(
                base_url=base,
                source="lease",
                actual_port=int(port),
                lease_id=str(lease.get("leaseId") or "") or None,
                probe_ports=(),
                lease=lease,
            )
    probe = probe_fn or default_canonical_probe
    port = int(config.canonical_port)
    if probe("127.0.0.1", port, float(config.canonical_probe_timeout_s)):
        return Endpoint(
            base_url="http://127.0.0.1:%d" % port,
            source="canonical-probe",
            actual_port=port,
            lease_id=None,
            probe_ports=(port,),
            lease=lease,
        )
    raise KernelUnavailable(
        "kernel endpoint unresolved: lease missing/invalid and canonical %d probe failed"
        % port
    )


def _probe_response_is_kernel_json(response: Any) -> bool:
    """2xx probe body validation: empty body tolerated (legacy/test contract),
    non-empty body must be a JSON object (rejects HTML/garbage/null/arrays)."""
    try:
        body = response.read(PROBE_BODY_LIMIT + 1)
    except Exception:
        return False
    if not body:
        return True
    if len(body) > PROBE_BODY_LIMIT:
        return False
    try:
        value = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return False
    return isinstance(value, dict)


def default_canonical_probe(host: str, port: int, timeout_s: float) -> bool:
    """单次探测 canonical 端口：优先纯内存 `/healthz`，旧核回退 `/session/status`。"""
    base = "http://%s:%d" % (host, port)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    timeout = max(0.2, timeout_s)
    for path in ("/healthz", "/session/status"):
        url = base + path
        try:
            with opener.open(url, timeout=timeout) as response:
                status = int(getattr(response, "status", 0))
                if 200 <= status < 300:
                    if _probe_response_is_kernel_json(response):
                        return True
                    # 200 但不是内核 JSON 对象（代理错误页/垃圾）→ 回落下一路径
                    continue
        except urllib.error.HTTPError as exc:
            # 404/405 = 旧核无该路由 -> 继续回退；其余明确错误视为探测失败。
            if exc.code in (404, 405):
                continue
            return False
        except Exception:
            return False
    return False


# ---------------------------------------------------------------------------
# 核 HTTP 客户端
# ---------------------------------------------------------------------------


class KernelHTTPClient:
    def __init__(
        self,
        base_url: str,
        timeout_s: float = 2.0,
        event_path: str = "/api/event",
        *,
        protocol: str = "auto",
        terminate_poll_timeout_s: float = 2.0,
        max_response_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
        max_incomplete_retries: int = DEFAULT_INCOMPLETE_READ_RETRIES,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_s = max(0.2, float(timeout_s))
        self.event_path = event_path or "/api/event"
        self.protocol_requested = (
            protocol if protocol in prokaryon_adapter.PROTOCOLS else "auto"
        )
        self._protocol_detected: Optional[str] = None
        # True when pagination hit the bounded page cap before reaching the end.
        self._inventory_truncated = False
        self.terminate_poll_timeout_s = max(0.0, float(terminate_poll_timeout_s))
        self.max_response_bytes = max(1024, int(max_response_bytes))
        self.max_incomplete_retries = max(0, int(max_incomplete_retries))
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    @property
    def protocol(self) -> str:
        if self._protocol_detected:
            return self._protocol_detected
        if self.protocol_requested != "auto":
            return self.protocol_requested
        return "opencode"

    def _is_prokaryon(self) -> bool:
        return self.protocol == "prokaryon"

    def _url(self, path: str, query: Optional[Mapping[str, Any]] = None) -> str:
        if not path.startswith("/"):
            path = "/" + path
        url = self.base_url + path
        if query:
            pairs = [(k, str(v)) for k, v in query.items() if v is not None]
            if pairs:
                url += "?" + urllib.parse.urlencode(pairs)
        return url

    def request(
        self,
        method: str,
        path: str,
        *,
        payload: Optional[Mapping[str, Any]] = None,
        query: Optional[Mapping[str, Any]] = None,
        timeout: Optional[float] = None,
        return_status: bool = False,
        max_bytes: Optional[int] = None,
        retries: Optional[int] = None,
    ) -> Any:
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            self._url(path, query), data=data, headers=headers, method=method.upper()
        )
        limit = self.max_response_bytes if max_bytes is None else max(1024, int(max_bytes))
        if retries is None:
            retries = self.max_incomplete_retries if method.upper() == "GET" else 0
        retries = max(0, int(retries))
        last_incomplete: Optional[BaseException] = None
        body = b""
        status = 0
        for attempt in range(retries + 1):
            try:
                with self._opener.open(
                    request, timeout=timeout or self.timeout_s
                ) as response:
                    status = int(getattr(response, "status", 0) or 0)
                    response_headers = getattr(response, "headers", None)
                    cl = None
                    if response_headers is not None:
                        try:
                            cl = response_headers.get("Content-Length")
                        except Exception:
                            cl = None
                    if cl is not None:
                        try:
                            expected = int(cl)
                        except (TypeError, ValueError):
                            expected = None
                        if expected is not None and limit and expected > limit:
                            raise SourceUnavailable(
                                "%s %s: response too large (%d bytes > %d limit)"
                                % (method, path, expected, limit)
                            )
                    if limit:
                        body = response.read(limit + 1)
                        if len(body) > limit:
                            raise SourceUnavailable(
                                "%s %s: response body exceeds %d byte limit"
                                % (method, path, limit)
                            )
                    else:
                        body = response.read()
                break
            except urllib.error.HTTPError as exc:
                try:
                    detail = exc.read().decode("utf-8", "replace")
                except Exception:
                    detail = ""
                raise KernelHTTPError(exc.code, path, detail) from exc
            except http.client.IncompleteRead as exc:
                last_incomplete = exc
                if attempt < retries:
                    continue
                raise KernelUnavailable(
                    "%s %s: IncompleteRead(%s)" % (method, path, exc)
                ) from exc
            except http.client.HTTPException as exc:
                last_incomplete = exc
                if attempt < retries:
                    continue
                raise KernelUnavailable(
                    "%s %s: %s: %s" % (method, path, type(exc).__name__, exc)
                ) from exc
            except (urllib.error.URLError, socket.timeout, TimeoutError, OSError) as exc:
                raise KernelUnavailable("%s %s: %s" % (method, path, exc)) from exc
        if last_incomplete is not None and not body and not status:
            raise KernelUnavailable(
                "%s %s: %s" % (method, path, last_incomplete)
            )
        if not body:
            return (status, None) if return_status else None
        try:
            value = json.loads(body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise SourceUnavailable("%s %s: invalid JSON (%s)" % (method, path, exc)) from exc
        return (status, value) if return_status else value

    def healthz(self) -> bool:
        """纯内存健康探针（旧核 404 时返回 False，由调用方回退 status）。"""
        try:
            value = self.request(
                "GET", "/healthz", timeout=min(1.0, self.timeout_s), retries=0
            )
            # 只接受 JSON 对象（拒绝 null/字符串/数组等假健康载荷）。
            return isinstance(value, dict)
        except (KernelUnavailable, KernelHTTPError, SourceUnavailable):
            return False

    def status(self) -> Dict[str, Any]:
        # 体积（2026-12-12 累积超载修复）：只取 busy 子集（缺席 = idle，与
        # `busy(s) := type != idle` 及 ingest_status 的「缺失即 idle」语义一致），
        # 避免 1422 会话 ~74KB 响应触发 IncompleteRead。旧核忽略未知查询参数。
        value = self.request("GET", "/session/status", query={"busy_only": "1"})
        if not isinstance(value, dict):
            raise SourceUnavailable("/session/status: expected object")
        return value

    def list_sessions(self) -> List[dict]:
        self._inventory_truncated = False
        value = self.request("GET", "/session", query={"scope": "project"})
        if (
            self.protocol_requested in ("auto", "prokaryon")
            and prokaryon_adapter.is_prokaryon_inventory(value)
        ):
            self._protocol_detected = "prokaryon"
            rows = prokaryon_adapter.extract_session_rows(value)
            # prokaryon pages `{sessions, next_cursor}` (default limit 50);
            # bounded follow-up pages so large inventories are not truncated.
            cursor = value.get("next_cursor") if isinstance(value, Mapping) else None
            pages = 1
            while cursor and pages < 25:
                page = self.request(
                    "GET", "/session", query={"limit": 200, "cursor": cursor}
                )
                if not prokaryon_adapter.is_prokaryon_inventory(page):
                    raise SourceUnavailable("/session: invalid prokaryon page")
                rows.extend(prokaryon_adapter.extract_session_rows(page))
                cursor = page.get("next_cursor") if isinstance(page, Mapping) else None
                pages += 1
            # A remaining cursor means we stopped at the page cap with more pages
            # unread; callers must treat this inventory as incomplete.
            self._inventory_truncated = bool(cursor)
            return rows
        if isinstance(value, dict) and isinstance(value.get("data"), list):
            value = value["data"]
        if not isinstance(value, list):
            raise SourceUnavailable("/session: expected array")
        if self.protocol_requested == "auto":
            self._protocol_detected = "opencode"
        return [item for item in value if isinstance(item, dict)]

    def children(self, session_id: str) -> List[dict]:
        # prokaryon has no /children route; the parent tree is built locally
        # from inventory `parentID`, so a missing capability is an empty set.
        if self._is_prokaryon():
            return []
        value = self.request("GET", "/session/%s/children" % session_id)
        if isinstance(value, dict) and isinstance(value.get("data"), list):
            value = value["data"]
        if not isinstance(value, list):
            raise SourceUnavailable("/session/%s/children: expected array" % session_id)
        return [item for item in value if isinstance(item, dict)]

    def messages(self, session_id: str) -> List[dict]:
        # 巨量 /message 不做 IncompleteRead 重试放大；body 上限 + 超时约束，失败降级。
        value = self.request(
            "GET",
            "/session/%s/message" % session_id,
            max_bytes=self.max_response_bytes,
            retries=0,
        )
        if self._is_prokaryon():
            return prokaryon_adapter.extract_messages(value)
        if isinstance(value, dict) and isinstance(value.get("data"), list):
            value = value["data"]
        if not isinstance(value, list):
            raise SourceUnavailable("/session/%s/message: expected array" % session_id)
        return [item for item in value if isinstance(item, dict)]

    def pending_permissions(self) -> List[dict]:
        # prokaryon has no GET /permission; absence != undecidable.
        if self._is_prokaryon():
            return []
        value = self.request("GET", "/permission")
        if not isinstance(value, list):
            raise SourceUnavailable("/permission: expected array")
        return [item for item in value if isinstance(item, dict)]

    def pending_questions(self) -> List[dict]:
        if self._is_prokaryon():
            return []
        value = self.request("GET", "/question")
        if not isinstance(value, list):
            raise SourceUnavailable("/question: expected array")
        return [item for item in value if isinstance(item, dict)]

    def terminate(self, session_id: str, silence_ms: int) -> Dict[str, Any]:
        if self._is_prokaryon():
            return self._terminate_prokaryon(session_id)
        value = self.request(
            "POST",
            "/session/%s/terminate" % session_id,
            payload={"mode": "subtree", "reason": "hung", "silenceMs": int(silence_ms)},
        )
        if not isinstance(value, dict):
            raise TerminateFailed("/session/%s/terminate: expected receipt object" % session_id)
        return value

    def _terminate_prokaryon(self, session_id: str) -> Dict[str, Any]:
        """Send durable V2 terminate; 202=accepted, 409=idempotent replay.

        Acceptance is not completion: poll ``/session/status`` until idle (or a
        bounded deadline).  Never claims success when the session stays busy.
        """
        request_id = uuid.uuid4().hex
        payload = prokaryon_adapter.build_terminate_request(session_id, request_id)
        path = "/session/%s/terminate" % session_id
        idempotent = False
        try:
            status_code, value = self.request(
                "POST", path, payload=payload, return_status=True
            )
        except KernelHTTPError as exc:
            if exc.status == 409:
                status_code, value, idempotent = 409, {}, True
            else:
                raise
        receipt: Dict[str, Any] = {
            "accepted": True,
            "idempotent": idempotent,
            "status_code": status_code,
            "request_id": request_id,
            "schema_version": payload["schema_version"],
            "confirmed": False,
            "state": "accepted" if not idempotent else "already_terminal",
        }
        if isinstance(value, Mapping):
            receipt["raw"] = dict(value)
            if value.get("transaction_id") is not None:
                receipt["transaction_id"] = value.get("transaction_id")
        confirmed, detail = self._poll_idle_prokaryon(session_id)
        receipt["confirmed"] = confirmed
        receipt["state"] = "idle" if confirmed else receipt["state"]
        receipt["confirmDetail"] = detail
        return receipt

    def _poll_idle_prokaryon(self, session_id: str) -> Tuple[bool, str]:
        deadline = time.monotonic() + self.terminate_poll_timeout_s
        last_type = "unknown"
        while True:
            try:
                status = self.status()
            except (KernelUnavailable, KernelHTTPError, SourceUnavailable) as exc:
                return False, "status unreachable during terminate poll: %s" % exc
            raw = status.get(session_id)
            last_type = raw if isinstance(raw, str) else str(_get_dict(raw).get("type") or "idle")
            if last_type == "idle":
                return True, "idle"
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return False, "still %s after %ss" % (last_type, self.terminate_poll_timeout_s)
            time.sleep(min(0.2, remaining))

    def open_event_stream(self, timeout_s: float):
        path = self.event_path
        request = urllib.request.Request(
            self._url(path),
            headers={"Accept": "text/event-stream", "Cache-Control": "no-cache"},
            method="GET",
        )
        try:
            return self._opener.open(request, timeout=max(0.2, timeout_s))
        except urllib.error.HTTPError as exc:
            raise KernelHTTPError(exc.code, path, "") from exc
        except (urllib.error.URLError, socket.timeout, TimeoutError, OSError) as exc:
            raise KernelUnavailable("%s: %s" % (path, exc)) from exc


class KernelHTTPError(HangGuardError):
    def __init__(self, status: int, path: str, detail: str = "") -> None:
        super().__init__("HTTP %s on %s: %s" % (status, path, detail[:300]))
        self.status = int(status)
        self.path = path
        self.detail = detail


# ---------------------------------------------------------------------------
# 活动分类（B0 §3.2）
# ---------------------------------------------------------------------------


@dataclass
class EventObservation:
    session_id: Optional[str]
    event_type: str
    activity: bool
    reason: str
    part_type: Optional[str] = None
    tool_state: Optional[str] = None
    emitted_at_ms: int = 0


def _part_cancel_source(part: Mapping[str, Any]) -> Optional[str]:
    for meta_owner in (part, _get_dict(part.get("state"))):
        meta = _get_dict(meta_owner.get("metadata"))
        cancel = _get_dict(meta.get("cancelReason"))
        source = cancel.get("source")
        if isinstance(source, str):
            return source
    return None


def _is_arbiter_part(part: Mapping[str, Any]) -> bool:
    for meta_owner in (part, _get_dict(part.get("state"))):
        meta = _get_dict(meta_owner.get("metadata"))
        if _bool_or_false(meta.get("arbiter")):
            return True
    return False


def classify_event(event: Mapping[str, Any]) -> EventObservation:
    """把 SSE 帧（{id,type,properties}）或归一化帧（{id,type,data}）分类。"""
    if not isinstance(event, Mapping):
        return EventObservation(None, "", False, "invalid")
    event_type = str(event.get("type") or "")
    props = event.get("properties")
    if not isinstance(props, dict):
        props = event.get("data")
    props = _get_dict(props)
    # prokaryon envelopes address the session at top-level `aggregate_id`;
    # projected opencode envelopes put it in `properties.sessionID`.
    aggregate_id = event.get("aggregate_id") or props.get("aggregate_id")
    session_id = (
        aggregate_id
        or props.get("sessionID")
        or props.get("sessionId")
        or props.get("session_id")
    )
    session_id = str(session_id) if isinstance(session_id, str) and session_id else None

    if event_type in ACTIVITY_EVENT_TYPES:
        return EventObservation(session_id, event_type, True, "whitelisted-stream")
    if event_type.startswith("session.next.") and event_type.endswith(".delta"):
        return EventObservation(session_id, event_type, True, "bridge-delta")
    if event_type == "message.part.updated":
        part = _get_dict(props.get("part"))
        part_type = str(part.get("type") or "") or None
        state = _get_dict(part.get("state"))
        tool_state = str(state.get("status") or "") or None
        if _is_arbiter_part(part):
            return EventObservation(
                session_id, event_type, False, "arbiter-injected",
                part_type=part_type, tool_state=tool_state,
            )
        source = _part_cancel_source(part)
        if source in CANCEL_SOURCES:
            return EventObservation(
                session_id, event_type, False, "arbiter-abort-part:%s" % source,
                part_type=part_type, tool_state=tool_state,
            )
        return EventObservation(
            session_id, event_type, True, "part-updated",
            part_type=part_type, tool_state=tool_state,
        )
    if event_type in {"session.next.tool.success", "session.next.tool.failed"}:
        return EventObservation(session_id, event_type, False, "tool-settled", tool_state="done")
    if event_type in NON_ACTIVITY_EVENT_TYPES:
        return EventObservation(session_id, event_type, False, "non-activity")
    return EventObservation(session_id, event_type, False, "non-whitelisted")


def _session_status_is_terminal(event: Mapping[str, Any]) -> bool:
    """`session.status` 帧的 status 是否为回合结束态（idle 或等价终止）。"""
    props = event.get("properties")
    if not isinstance(props, dict):
        props = event.get("data")
    props = _get_dict(props)
    status = props.get("status")
    if isinstance(status, Mapping):
        status = status.get("type")
    return str(status or "").lower() in TERMINAL_SESSION_STATUS_TYPES


# ---------------------------------------------------------------------------
# SSE 读取线程
# ---------------------------------------------------------------------------


class StreamState:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.connected = False
        self.connected_at_ms = 0
        self.disconnected_at_ms = 0
        self.last_frame_ms = 0
        self.ready_at_ms = 0
        self.ready_frontier_ms = 0
        self.frames_since_connect = 0
        self.last_error: Optional[str] = None
        self.reconnects = 0
        self.frames = 0
        self.dropped = 0

    def on_connect(self, at_ms: int) -> None:
        with self._lock:
            if self.connected:
                self.reconnects += 1
            self.connected = True
            self.connected_at_ms = at_ms
            # An HTTP 200 SSE connection is itself the ready signal. prokaryon
            # never sends an explicit `server.connected` frame, so requiring a
            # first frame would keep the guard permanently un-ready. Session
            # silence is judged by tree activity, not by frame arrival.
            #
            # A RECONNECT must NOT reset an established frontier: a 15s
            # heartbeat read gap would otherwise restart the 900s window
            # forever and the guard would never arbitrate.
            if self.ready_at_ms <= 0:
                self.ready_at_ms = at_ms
            if self.ready_frontier_ms <= 0:
                self.ready_frontier_ms = at_ms
            self.last_frame_ms = at_ms
            self.frames_since_connect = 0

    def on_frame(self, at_ms: int) -> None:
        with self._lock:
            self.last_frame_ms = at_ms
            self.frames += 1
            self.frames_since_connect += 1
            if self.ready_at_ms <= 0:
                self.ready_at_ms = at_ms
            if self.ready_frontier_ms <= 0:
                self.ready_frontier_ms = at_ms

    def reset_frontier(self) -> None:
        """Drop the ready frontier for a genuinely new stream.

        Called only after a long disconnect (connect grace + 2x read timeout),
        never on a normal reconnect.
        """
        with self._lock:
            self.ready_at_ms = 0
            self.ready_frontier_ms = 0

    def on_error(self, message: str, at_ms: Optional[int] = None) -> None:
        with self._lock:
            self.connected = False
            self.disconnected_at_ms = int(at_ms) if at_ms is not None else 0
            self.last_error = message

    def on_drop(self) -> None:
        with self._lock:
            self.dropped += 1

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "connected": self.connected,
                "connectedAtMs": self.connected_at_ms,
                "disconnectedAtMs": self.disconnected_at_ms,
                "lastFrameMs": self.last_frame_ms,
                "readyAtMs": self.ready_at_ms,
                "readyFrontierMs": self.ready_frontier_ms,
                "framesSinceConnect": self.frames_since_connect,
                "lastError": self.last_error,
                "reconnects": self.reconnects,
                "frames": self.frames,
                "dropped": self.dropped,
            }


class EventStreamReader(threading.Thread):
    def __init__(
        self,
        client: KernelHTTPClient,
        sink: "queue.Queue[dict]",
        state: StreamState,
        stop_event: threading.Event,
        *,
        read_timeout_s: float = 15.0,
        clock: Optional[Any] = None,
        max_backoff_s: float = 5.0,
    ) -> None:
        super().__init__(name="f34d-sse", daemon=True)
        self.client = client
        self.sink = sink
        self.state = state
        self.stop_event = stop_event
        self.read_timeout_s = read_timeout_s
        self.clock = clock or SystemClock()
        self.max_backoff_s = max_backoff_s
        self._response = None

    def close(self) -> None:
        self.stop_event.set()
        response = self._response
        if response is not None:
            try:
                response.close()
            except Exception:
                pass

    def _offer(self, event: dict) -> None:
        try:
            self.sink.put_nowait(event)
        except queue.Full:
            try:
                self.sink.get_nowait()
            except queue.Empty:
                pass
            try:
                self.sink.put_nowait(event)
            except queue.Full:
                pass
            self.state.on_drop()

    def run(self) -> None:  # pragma: no cover - 线程骨架由集成测试覆盖
        backoff = 0.5
        while not self.stop_event.is_set():
            try:
                response = self.client.open_event_stream(self.read_timeout_s)
                self._response = response
                self.state.on_connect(self.clock.now_ms())
                backoff = 0.5
                data_lines: List[str] = []
                for raw in response:
                    if self.stop_event.is_set():
                        break
                    line = raw.decode("utf-8", "replace").rstrip("\r\n")
                    self.state.on_frame(self.clock.now_ms())
                    if not line:
                        if data_lines:
                            payload = "\n".join(data_lines)
                            data_lines = []
                            try:
                                event = json.loads(payload)
                            except ValueError:
                                continue
                            if isinstance(event, dict):
                                self._offer(event)
                        continue
                    if line.startswith(":"):
                        continue
                    if line.startswith("data:"):
                        data_lines.append(line[5:].lstrip())
                try:
                    response.close()
                except Exception:
                    pass
                self._response = None
                self.state.on_error("stream closed", self.clock.now_ms())
            except Exception as exc:  # noqa: BLE001 - 重连路径必须吞掉所有传输异常
                self.state.on_error(str(exc), self.clock.now_ms())
                self._response = None
            if self.stop_event.wait(backoff):
                break
            backoff = min(self.max_backoff_s, backoff * 2)


# ---------------------------------------------------------------------------
# 注册表条目 / 决策
# ---------------------------------------------------------------------------


@dataclass
class SessionEntry:
    session_id: str
    parent_id: Optional[str] = None
    depth: int = 0
    project_id: Optional[str] = None
    directory: Optional[str] = None
    agent: Optional[str] = None
    seeded_at_ms: int = 0
    last_activity_ms: int = 0
    last_activity_type: str = "seed"
    last_source: str = "seed"
    window_ms: int = DEFAULT_WINDOW_MS
    window_source: str = "default"
    window_resolved: bool = False
    grace_until_ms: int = 0
    busy: bool = False
    status_type: str = "idle"
    awaiting: bool = False
    awaiting_sources: Tuple[str, ...] = ()
    # 从内核事件流自建的「未答复 question」标记：视同 awaiting human。
    # 不引入第二真相源（prokaryon 无 GET /question），仅消费事件流。
    question_pending: bool = False
    in_flight_part: bool = False
    terminated_at_ms: int = 0
    cycle: bool = False
    last_long_active_alert_ms: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sessionId": self.session_id,
            "parentId": self.parent_id,
            "depth": self.depth,
            "projectId": self.project_id,
            "directory": self.directory,
            "agent": self.agent,
            "seededAtMs": self.seeded_at_ms,
            "lastActivityMs": self.last_activity_ms,
            "lastActivityType": self.last_activity_type,
            "lastSource": self.last_source,
            "windowMs": self.window_ms,
            "windowSource": self.window_source,
            "windowResolved": self.window_resolved,
            "graceUntilMs": self.grace_until_ms,
            "busy": self.busy,
            "statusType": self.status_type,
            "awaitingHuman": self.awaiting,
            "awaitingSources": list(self.awaiting_sources),
            "questionPending": self.question_pending,
            "inFlightPart": self.in_flight_part,
            "terminatedAtMs": self.terminated_at_ms,
        }

    def to_state_dict(self) -> Dict[str, Any]:
        payload = self.to_dict()
        payload.update(
            {
                "cycle": self.cycle,
                "lastLongActiveAlertMs": self.last_long_active_alert_ms,
                # 瞬时抑制标志不跨进程持久化（红队 G11/R-F12）：
                # 重启后 stream frontier 重置，旧 awaiting 标记无事件可清会永久误抑制。
                "questionPending": False,
                "inFlightPart": False,
            }
        )
        return payload

    @classmethod
    def from_state_dict(cls, raw: Mapping[str, Any]) -> "SessionEntry":
        session_id = raw.get("sessionId")
        if not isinstance(session_id, str) or not session_id:
            raise ValueError("sessionId missing")
        awaiting_sources = raw.get("awaitingSources")
        sources: Tuple[str, ...] = ()
        if isinstance(awaiting_sources, (list, tuple)):
            sources = tuple(str(item) for item in awaiting_sources if isinstance(item, str))
        return cls(
            session_id=session_id,
            parent_id=raw.get("parentId") if isinstance(raw.get("parentId"), str) else None,
            depth=_int_or_none(raw.get("depth")) or 0,
            project_id=raw.get("projectId") if isinstance(raw.get("projectId"), str) else None,
            directory=raw.get("directory") if isinstance(raw.get("directory"), str) else None,
            agent=raw.get("agent") if isinstance(raw.get("agent"), str) else None,
            seeded_at_ms=_int_or_none(raw.get("seededAtMs")) or 0,
            last_activity_ms=_int_or_none(raw.get("lastActivityMs")) or 0,
            last_activity_type=str(raw.get("lastActivityType") or "seed"),
            last_source=str(raw.get("lastSource") or "seed"),
            window_ms=_int_or_none(raw.get("windowMs")) or DEFAULT_WINDOW_MS,
            window_source=str(raw.get("windowSource") or "default"),
            window_resolved=raw.get("windowResolved") is True,
            grace_until_ms=_int_or_none(raw.get("graceUntilMs")) or 0,
            busy=raw.get("busy") is True,
            status_type=str(raw.get("statusType") or "idle"),
            awaiting=raw.get("awaitingHuman") is True,
            awaiting_sources=sources,
            # 瞬时抑制标志不从持久化状态恢复（G11/R-F12）；等待态由当前数据源重新推导。
            question_pending=False,
            in_flight_part=False,
            terminated_at_ms=_int_or_none(raw.get("terminatedAtMs")) or 0,
            cycle=raw.get("cycle") is True,
            last_long_active_alert_ms=_int_or_none(raw.get("lastLongActiveAlertMs")) or 0,
        )


@dataclass
class Decision:
    kind: str                       # none | terminate | alert_root_pending | escalate_root | undecidable
    target: Optional[str] = None
    reason: str = ""
    silence_ms: int = 0
    tree_silence_ms: int = 0
    candidates: Tuple[str, ...] = ()
    alerts: Tuple[Dict[str, Any], ...] = ()
    details: Dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# 看护器
# ---------------------------------------------------------------------------


class HangGuard:
    def __init__(
        self,
        config: Config,
        *,
        clock: Optional[Any] = None,
        client_factory: Optional[Callable[[str], KernelHTTPClient]] = None,
        probe_fn: Optional[Callable[[str, int, float], bool]] = None,
        rss_probe: Optional[Callable[[], Optional[int]]] = None,
        avail_probe: Optional[Callable[[], Optional[int]]] = None,
        stream_reader_factory: Optional[Callable[..., EventStreamReader]] = None,
        death_evidence_provider: Optional[Callable[[], Optional[str]]] = None,
    ) -> None:
        self.config = config
        # 独立死亡证据提供者（默认 None = 无独立死亡证据 → terminate 显式拒绝）。
        self._death_evidence_provider = death_evidence_provider
        self.clock = clock or SystemClock()
        self.client_factory = client_factory or (
            lambda base: KernelHTTPClient(
                base,
                timeout_s=config.request_timeout_s,
                event_path=config.event_path,
                protocol=config.kernel_protocol,
                max_response_bytes=getattr(
                    config, "max_response_bytes", DEFAULT_MAX_RESPONSE_BYTES
                ),
                max_incomplete_retries=getattr(
                    config, "incomplete_read_retries", DEFAULT_INCOMPLETE_READ_RETRIES
                ),
            )
        )
        self.probe_fn = probe_fn
        self.rss_probe = rss_probe or current_rss_mb
        self.avail_probe = avail_probe or system_avail_mb
        self.stream_reader_factory = stream_reader_factory or EventStreamReader

        self.registry: Dict[str, SessionEntry] = {}
        self._children: Dict[str, List[str]] = {}
        self._scope_ids: Set[str] = set()
        self._event_queue: "queue.Queue[dict]" = queue.Queue(maxsize=config.max_event_queue)
        self.stream_state = StreamState()
        self._stop_event = threading.Event()
        self._stream: Optional[EventStreamReader] = None
        self._client: Optional[KernelHTTPClient] = None
        self._endpoint: Optional[Endpoint] = None
        self._endpoint_resolved_at_ms = 0
        self._kernel_started_at_ms = 0
        self._stream_started_at_ms = 0

        self._window_cache: Dict[str, Tuple[int, str, int]] = {}
        self._root_attempts: Counter = Counter()
        self._last_inventory_at_ms = 0
        self._window_resolve_alert_ms: Dict[str, int] = {}
        self._revision = 0
        self._seq = 0
        self._started_at_ms = 0
        self._last_tick_ms = 0
        self._last_blind_emit_ms = 0
        self._stop_requested = False
        self._stop_reason: Optional[str] = None
        self._terminated_sessions: Set[str] = set()
        self._degrade_emit_state: Dict[str, Dict[str, Any]] = {}
        self._inventory_error: Optional[str] = None

        # Inventory budget / heartbeat health (fail-open + non-silent).
        self._inventory_status: Dict[str, Any] = {
            "degraded": False,
            "reason": None,
            "inventoryTotal": 0,
            "scopedCount": 0,
            "ingestedCount": 0,
            "limit": int(config.max_sessions),
            "truncated": False,
            "atMs": 0,
        }
        self._last_inventory_alert_ms = 0
        self._last_suppress_alert_ms = 0
        self._heartbeat_fail_streak = 0
        # Full scoped-tree snapshot (pre-truncation) so a degradation decision can
        # tell whether a *specific* target subtree is fully readable.
        self._full_inventory_ids: Set[str] = set()
        self._full_inventory_children: Dict[str, List[str]] = {}

        self.writer = JsonlWriter(config.events_path)
        self.stats: Counter = Counter()

    # -- 基础 -------------------------------------------------------------

    def now(self) -> int:
        return int(self.clock.now_ms())

    def log(self, message: str) -> None:
        stamp = _iso_now(self.now())
        line = "[%s] %s" % (stamp, message)
        print(line, flush=True)
        try:
            _ensure_parent(self.config.log_path)
            with open(self.config.log_path, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        except OSError:
            pass

    def emit(self, payload: Dict[str, Any]) -> None:
        envelope = dict(payload)
        envelope.setdefault("kind", KIND)
        envelope.setdefault("schemaVersion", SCHEMA_VERSION)
        envelope.setdefault("tsMs", self.now())
        envelope.setdefault("ts", _iso_now(int(envelope["tsMs"])))
        envelope.setdefault("pid", os.getpid())
        self.writer.append(envelope)
        self.stats["events_emitted"] += 1

    # -- 跨 tick 状态持久化（重启不丢窗口/静默/重试计数） -------------------

    def _state_guard_kind(self) -> str:
        return "f34d"

    def _state_payload_extra(self) -> Dict[str, Any]:
        return {}

    def _restore_state_extra(self, extra: Mapping[str, Any]) -> None:
        return None

    def _state_instance(self) -> Dict[str, Any]:
        return {
            "eventsPath": _norm_path(self.config.events_path),
            "scopeDirectory": (
                _norm_path(self.config.scope_directory)
                if self.config.scope_directory
                else None
            ),
            "leaseId": self._endpoint.lease_id if self._endpoint else None,
        }

    def state_file_path(self) -> str:
        return self.config.state_file_path()

    def _state_sidecar_path(self, path: str) -> str:
        return "%s.%s.json" % (path, self._state_guard_kind())

    @staticmethod
    def _doc_guard_kind_conflicts(doc: Any, own_kind: str) -> bool:
        if not isinstance(doc, Mapping):
            return False
        kind = doc.get("guardKind")
        return isinstance(kind, str) and bool(kind) and kind != own_kind

    def _state_max_bytes(self) -> int:
        try:
            value = int(getattr(self.config, "max_state_bytes", DEFAULT_MAX_STATE_BYTES))
        except (TypeError, ValueError):
            value = DEFAULT_MAX_STATE_BYTES
        return max(1024, value)

    def _window_floor(self) -> int:
        """Lower bound for persisted windows: task-part sanity floor MIN (1000ms)
        unless the guard is explicitly configured with a smaller positive window
        (legitimate in tests/configs)."""
        cfg_window = _valid_window_ms(self.config.window_ms, 1)
        if cfg_window is None:
            return MIN_HANG_WINDOW_MS
        return min(MIN_HANG_WINDOW_MS, cfg_window)

    def _max_terminated_cap(self) -> int:
        try:
            max_sessions = int(self.config.max_sessions)
        except (TypeError, ValueError):
            max_sessions = DEFAULT_MAX_TERMINATED_SESSIONS
        return max(0, min(max_sessions, DEFAULT_MAX_TERMINATED_SESSIONS))

    def _remember_terminated(self, session_id: str) -> None:
        """Bounded informational set of guard-terminated session ids (G7/R-F08)."""
        cap = self._max_terminated_cap()
        if cap <= 0:
            return
        if session_id not in self._terminated_sessions and len(self._terminated_sessions) >= cap:
            try:
                self._terminated_sessions.pop()
            except KeyError:
                pass
            self.stats["terminated_sessions_evicted"] += 1
        if len(self._terminated_sessions) < cap or session_id in self._terminated_sessions:
            self._terminated_sessions.add(session_id)

    def _persist_state(self) -> bool:
        if not getattr(self.config, "state_persist", True):
            return False
        try:
            payload: Dict[str, Any] = {
                "schemaVersion": STATE_SCHEMA_VERSION,
                "kind": STATE_KIND,
                "guardKind": self._state_guard_kind(),
                "savedAtMs": self.now(),
                "instance": self._state_instance(),
                "registry": {
                    session_id: entry.to_state_dict()
                    for session_id, entry in self.registry.items()
                },
                "windowCache": {
                    session_id: {
                        "windowMs": item[0],
                        "source": item[1],
                        "resolvedAtMs": item[2],
                    }
                    for session_id, item in self._window_cache.items()
                    if isinstance(item, (tuple, list)) and len(item) >= 3
                },
                "rootAttempts": dict(self._root_attempts),
                "terminatedSessions": sorted(self._terminated_sessions),
                "lastTickMs": self._last_tick_ms,
                "extra": self._state_payload_extra(),
            }
            target = self.state_file_path()
            existing = read_json(target)
            if self._doc_guard_kind_conflicts(existing, self._state_guard_kind()):
                # 同路径已被另一 guardKind 占用：路由到 per-kind sidecar，避免互覆写（G2/R-F02）
                target = self._state_sidecar_path(target)
                self.stats["state_write_kind_conflict_routed"] += 1
            ok = bool(atomic_write_json(target, payload))
        except Exception as exc:  # noqa: BLE001 —— 状态写失败绝不打崩看护
            self.stats["state_write_failures"] += 1
            self.log("state persist failed: %s: %s" % (type(exc).__name__, exc))
            return False
        if ok:
            self.stats["state_writes"] += 1
        else:
            self.stats["state_write_failures"] += 1
        return ok

    def _restore_state(self) -> bool:
        path = self.state_file_path()
        if not os.path.exists(path):
            return False
        max_bytes = self._state_max_bytes()
        try:
            size = os.path.getsize(path)
        except OSError:
            self.stats["state_restore_failed"] += 1
            return False
        if size > max_bytes:
            self.stats["state_restore_failed"] += 1
            self.stats["state_restore_oversize"] += 1
            self.log("state restore rejected: oversize %d > %d" % (size, max_bytes))
            return False
        doc = read_json(path)
        if not isinstance(doc, dict):
            self.stats["state_restore_failed"] += 1
            return False
        own_kind = self._state_guard_kind()
        if self._doc_guard_kind_conflicts(doc, own_kind):
            sidecar = self._state_sidecar_path(path)
            try:
                side_doc = (
                    read_json(sidecar)
                    if os.path.exists(sidecar) and os.path.getsize(sidecar) <= max_bytes
                    else None
                )
            except OSError:
                side_doc = None
            if isinstance(side_doc, dict):
                doc = side_doc
        if (
            doc.get("schemaVersion") != STATE_SCHEMA_VERSION
            or doc.get("kind") != STATE_KIND
            or doc.get("guardKind") != own_kind
        ):
            self.stats["state_restore_failed"] += 1
            return False
        instance = doc.get("instance")
        if not isinstance(instance, Mapping):
            self.stats["state_restore_failed"] += 1
            return False
        if (
            "eventsPath" not in instance
            or "scopeDirectory" not in instance
            or "leaseId" not in instance
        ):
            self.stats["state_restore_failed"] += 1
            return False
        saved_events = instance.get("eventsPath")
        if not isinstance(saved_events, str) or not saved_events.strip():
            self.stats["state_restore_failed"] += 1
            return False
        if _norm_path(saved_events) != _norm_path(self.config.events_path):
            self.stats["state_restore_failed"] += 1
            return False
        saved_scope_raw = instance.get("scopeDirectory")
        if saved_scope_raw is not None and (
            not isinstance(saved_scope_raw, str) or not saved_scope_raw.strip()
        ):
            self.stats["state_restore_failed"] += 1
            return False
        saved_scope = _norm_path(saved_scope_raw) if saved_scope_raw else None
        cur_scope = (
            _norm_path(self.config.scope_directory)
            if self.config.scope_directory
            else None
        )
        if saved_scope != cur_scope:
            self.stats["state_restore_failed"] += 1
            return False
        saved_lease_raw = instance.get("leaseId")
        if saved_lease_raw is not None and not isinstance(saved_lease_raw, str):
            self.stats["state_restore_failed"] += 1
            return False
        saved_lease = saved_lease_raw or None
        if saved_lease:
            lease = read_json(self.config.lease_path) or {}
            current_id = str(lease.get("leaseId") or "") or None
            if current_id != saved_lease:
                self.stats["state_restore_failed"] += 1
                return False
        try:
            max_sessions = max(0, int(self.config.max_sessions))
            truncated = False
            transient_reset = 0
            invalid_cache = 0
            new_registry: Dict[str, SessionEntry] = {}
            reg_raw = doc.get("registry")
            if isinstance(reg_raw, Mapping):
                for _sid, item in reg_raw.items():
                    if len(new_registry) >= max_sessions:
                        truncated = True
                        break
                    if not isinstance(item, Mapping):
                        continue
                    entry = SessionEntry.from_state_dict(item)
                    new_registry[entry.session_id] = entry
                    if item.get("questionPending") is True or item.get("inFlightPart") is True:
                        transient_reset += 1
            new_cache: Dict[str, Tuple[int, str, int]] = {}
            cache_raw = doc.get("windowCache")
            if isinstance(cache_raw, Mapping):
                for sid, item in cache_raw.items():
                    if len(new_cache) >= max_sessions:
                        truncated = True
                        break
                    if not isinstance(item, Mapping):
                        continue
                    window = _valid_window_ms(
                        _int_or_none(item.get("windowMs")), self._window_floor()
                    )
                    if window is None:
                        invalid_cache += 1
                        continue
                    source = item.get("source")
                    resolved_at = _int_or_none(item.get("resolvedAtMs")) or 0
                    if isinstance(source, str):
                        new_cache[str(sid)] = (window, source, resolved_at)
            new_attempts: Counter = Counter()
            attempts_raw = doc.get("rootAttempts")
            if isinstance(attempts_raw, Mapping):
                for sid, value in attempts_raw.items():
                    if len(new_attempts) >= max_sessions:
                        truncated = True
                        break
                    count = _int_or_none(value)
                    if isinstance(sid, str) and count is not None and count > 0:
                        new_attempts[sid] = count
            new_terminated: Set[str] = set()
            terminated_raw = doc.get("terminatedSessions")
            if isinstance(terminated_raw, list):
                term_cap = self._max_terminated_cap()
                for item in terminated_raw:
                    if not isinstance(item, str):
                        continue
                    if len(new_terminated) >= term_cap:
                        truncated = True
                        break
                    new_terminated.add(item)
        except Exception as exc:  # noqa: BLE001 —— 损坏容错：忽略，不崩
            self.stats["state_restore_failed"] += 1
            self.log("state restore rejected: %s: %s" % (type(exc).__name__, exc))
            return False

        self.registry = new_registry
        self._scope_ids = set(new_registry)
        self._last_inventory_at_ms = 0
        self._reindex()
        self._window_cache = new_cache
        self._root_attempts = new_attempts
        self._terminated_sessions = new_terminated
        last_tick = _int_or_none(doc.get("lastTickMs"))
        if last_tick is not None:
            self._last_tick_ms = last_tick
        extra = doc.get("extra")
        if isinstance(extra, Mapping):
            try:
                self._restore_state_extra(extra)
            except Exception as exc:  # noqa: BLE001
                self.log("state extra restore skipped: %s: %s" % (type(exc).__name__, exc))
        if transient_reset:
            self.stats["transient_flags_reset"] += transient_reset
        if invalid_cache:
            self.stats["invalid_window_cache_rejected"] += invalid_cache
        if truncated:
            self.stats["state_restore_truncated"] += 1
        self.stats["state_restored"] += 1
        return True

    # -- endpoint / stream -------------------------------------------------

    def _resolve_endpoint(self) -> Optional[Endpoint]:
        try:
            endpoint = resolve_endpoint(self.config, probe_fn=self.probe_fn)
        except KernelUnavailable as exc:
            self.stats["endpoint_failures"] += 1
            self._endpoint = None
            self._client = None
            self.log(str(exc))
            return None
        previous = self._endpoint
        changed = previous is not None and (
            previous.base_url != endpoint.base_url or previous.lease_id != endpoint.lease_id
        )
        first = previous is None
        self._endpoint = endpoint
        self._endpoint_resolved_at_ms = self.now()
        if first:
            self._kernel_started_at_ms = self.now()
        if self._client is None or changed:
            self._client = self.client_factory(endpoint.base_url)
            if hasattr(self._client, "event_path"):
                self._client.event_path = self.config.event_path
        if changed:
            self._on_kernel_changed(previous, endpoint)
        return endpoint

    def _on_kernel_changed(self, previous: Optional[Endpoint], endpoint: Endpoint) -> None:
        self._stop_stream()
        self.registry.clear()
        self._children.clear()
        self._scope_ids.clear()
        self._window_cache.clear()
        self._root_attempts.clear()
        self._last_inventory_at_ms = 0
        self._window_resolve_alert_ms.clear()
        self._terminated_sessions.clear()
        self._event_queue = queue.Queue(maxsize=self.config.max_event_queue)
        self.stream_state = StreamState()
        self._full_inventory_ids = set()
        self._full_inventory_children = {}
        self._kernel_started_at_ms = self.now()
        self.emit(
            {
                "kind": "kernel_reseed",
                "previousBaseUrl": previous.base_url if previous else None,
                "kernelBaseUrl": endpoint.base_url,
                "leaseId": endpoint.lease_id,
                "source": endpoint.source,
                "reason": "kernel endpoint changed; registry reseeded (warm-up window = undecidable)",
            }
        )

    def _start_stream(self) -> None:
        if not self.config.stream_mode or self._client is None:
            return
        self._stop_stream()
        self._stop_event = threading.Event()
        self._stream = self.stream_reader_factory(
            self._client,
            self._event_queue,
            self.stream_state,
            self._stop_event,
            read_timeout_s=self.config.sse_read_timeout_s,
            clock=self.clock,
        )
        self._stream.start()
        self._stream_started_at_ms = self.now()

    def _stop_stream(self) -> None:
        if self._stream is not None:
            try:
                self._stop_event.set()
            except Exception:
                pass
            close = getattr(self._stream, "close", None)
            if close:
                try:
                    close()
                except Exception:
                    pass
            try:
                self._stream.join(timeout=2.0)
            except Exception:
                pass
            self._stream = None

    def _stream_blind(self, now: int) -> Optional[str]:
        """Blind ONLY when the stream cannot be trusted as a live channel.

        Blind means "the guard cannot observe", not "the session is silent":
        - not connected past the connect grace (allowing transient reconnects
          within grace to recover), or
        - the reader thread is dead while we did not ask it to stop.

        Frame silence / heartbeat gaps are *not* blindness. A silent session is
        the very thing the guard arbitrates via ``tree_last_activity``.
        """
        if not (self.config.stream_mode and self.config.require_stream):
            return None
        stream = self._stream
        is_alive = getattr(stream, "is_alive", None)
        if callable(is_alive) and not is_alive():
            stop_requested = bool(self._stop_event and self._stop_event.is_set())
            if not stop_requested:
                return "stream reader thread is not alive"
        snapshot = self.stream_state.snapshot()
        if not snapshot.get("connected"):
            anchor = int(snapshot.get("disconnectedAtMs") or 0)
            if anchor <= 0:
                anchor = (
                    self._stream_started_at_ms
                    or self._kernel_started_at_ms
                    or now
                )
            if now - anchor > self.config.stream_connect_grace_ms:
                # A genuinely lost stream (grace + 2x read timeout) starts a
                # new frontier when it reconnects; normal ~15s reconnects never
                # reach this threshold, so an established frontier persists.
                read_timeout_ms = int(self.config.sse_read_timeout_s * 1000)
                if now - anchor > (
                    self.config.stream_connect_grace_ms + 2 * read_timeout_ms
                ):
                    self.stream_state.reset_frontier()
                return "stream not connected (lastError=%s)" % snapshot.get("lastError")
            return None
        return None

    # -- 数据源 -----------------------------------------------------------

    def _in_scope(self, info: Mapping[str, Any]) -> bool:
        if self.config.scope_project_id:
            if str(info.get("projectID") or "") != self.config.scope_project_id:
                return False
        if self.config.scope_directory:
            location = _get_dict(info.get("location"))
            directory = location.get("directory")
            if isinstance(directory, str) and directory:
                scope = _norm_path_loose(self.config.scope_directory)
                candidate = _norm_path_loose(directory)
                if scope and candidate:
                    if candidate != scope and not candidate.startswith(scope + os.sep):
                        return False
        return True

    def _scope_inventory(
        self, sessions: Sequence[Mapping[str, Any]]
    ) -> List[Mapping[str, Any]]:
        """Return the in-scope subset that the inventory budget is measured on.

        Base scope = project/directory filter. Subclasses (eureka) narrow further
        to their product scope so the raw full inventory never trips the budget.
        """
        return [
            info
            for info in sessions
            if isinstance(info, Mapping) and self._in_scope(info)
        ]

    def _prune_scope(self) -> None:
        for session_id in list(self.registry):
            if session_id not in self._scope_ids:
                del self.registry[session_id]
                self._window_cache.pop(session_id, None)
        # 同步裁剪 per-session 侧表与孤儿缓存键（G10/R-F11），防止跨会话 churn 无界增长
        live = set(self.registry)
        for sid in list(self._window_cache):
            if sid not in live:
                del self._window_cache[sid]
        for sid in list(self._root_attempts):
            if sid not in live:
                del self._root_attempts[sid]
        for sid in list(self._terminated_sessions):
            if sid not in live:
                self._terminated_sessions.discard(sid)
        for sid in list(self._window_resolve_alert_ms):
            if sid not in live:
                del self._window_resolve_alert_ms[sid]

    def _reindex(self) -> None:
        self._children = {}
        for entry in self.registry.values():
            if entry.parent_id and entry.parent_id in self.registry:
                self._children.setdefault(entry.parent_id, []).append(entry.session_id)
        for children in self._children.values():
            children.sort()
        # depth（BFS；环检测）
        visited: Set[str] = set()
        queue_ids: List[str] = [
            sid
            for sid, entry in self.registry.items()
            if not entry.parent_id or entry.parent_id not in self.registry
        ]
        for root in queue_ids:
            self.registry[root].cycle = False
        while queue_ids:
            sid = queue_ids.pop(0)
            if sid in visited:
                continue
            visited.add(sid)
            entry = self.registry[sid]
            for child in self._children.get(sid, []):
                child_entry = self.registry.get(child)
                if child_entry is None:
                    continue
                child_entry.depth = entry.depth + 1
                child_entry.cycle = False
                queue_ids.append(child)
        for sid, entry in self.registry.items():
            if sid not in visited:
                entry.cycle = True
                entry.depth = 0

    def ingest_inventory(
        self,
        sessions: Sequence[Mapping[str, Any]],
        at_ms: int,
        *,
        allow_missing_root: bool = False,
    ) -> None:
        scoped: List[Mapping[str, Any]] = []
        scope_ids: Set[str] = set()
        for info in sessions:
            if not isinstance(info, Mapping) or not self._in_scope(info):
                continue
            session_id = info.get("id")
            if not isinstance(session_id, str) or not session_id:
                continue
            scoped.append(info)
            scope_ids.add(session_id)
        for info in scoped:
            session_id = str(info.get("id"))
            entry = self.registry.get(session_id)
            if entry is None:
                entry = SessionEntry(
                    session_id=session_id,
                    seeded_at_ms=at_ms,
                    last_activity_ms=at_ms,
                    last_activity_type="seed",
                    last_source="inventory-seed",
                    window_ms=self.config.window_ms,
                    window_source="default",
                )
                self.registry[session_id] = entry
            location = _get_dict(info.get("location"))
            entry.project_id = info.get("projectID") if isinstance(info.get("projectID"), str) else entry.project_id
            entry.directory = location.get("directory") if isinstance(location.get("directory"), str) else entry.directory
            entry.agent = info.get("agent") if isinstance(info.get("agent"), str) else entry.agent
            parent = info.get("parentID")
            entry.parent_id = parent if isinstance(parent, str) and parent in scope_ids else None
        if self.config.root_session_id and self.config.root_session_id not in scope_ids:
            if allow_missing_root:
                # Degraded inventory: the root is outside the readable window, so we
                # cannot observe it this tick. Record it (never silent) and continue
                # observing whatever scope is readable; termination is fail-closed.
                self._inventory_status["rootMissing"] = True
            else:
                raise SourceUnavailable(
                    "root session %s not present in scoped inventory" % self.config.root_session_id
                )
        if self.config.root_session_id:
            # Explicit root scope must be a *tree filter*, not just a presence check.
            keep: Set[str] = {self.config.root_session_id}
            changed = True
            while changed:
                changed = False
                for info in scoped:
                    session_id = info.get("id")
                    parent_id = info.get("parentID")
                    if (
                        isinstance(session_id, str)
                        and session_id not in keep
                        and isinstance(parent_id, str)
                        and parent_id in keep
                    ):
                        keep.add(session_id)
                        changed = True
            scoped = [
                info for info in scoped if str(info.get("id")) in keep
            ]
            scope_ids = keep
        self._scope_ids = scope_ids
        self._prune_scope()
        self._reindex()

    def _subtree_ids(self, session_id: str) -> List[str]:
        result: List[str] = []
        stack = [session_id]
        seen: Set[str] = set()
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            result.append(current)
            stack.extend(self._children.get(current, []))
        return result

    def ingest_status(self, status: Mapping[str, Any]) -> None:
        for session_id, entry in self.registry.items():
            raw = status.get(session_id)
            if isinstance(raw, str):
                status_type = raw
            elif isinstance(raw, Mapping):
                status_type = str(raw.get("type") or "idle")
            else:
                status_type = "idle"
            entry.status_type = status_type
            entry.busy = status_type != "idle"
            if status_type == "idle":
                # turn 结束兜底：防止 question 挂起标记残留导致永不仲裁。
                entry.question_pending = False

    def ingest_awaiting(self, awaiting: Mapping[str, Sequence[str]]) -> None:
        for entry in self.registry.values():
            entry.awaiting = False
            entry.awaiting_sources = ()
        for session_id, sources in awaiting.items():
            entry = self.registry.get(session_id)
            if entry is None:
                continue
            entry.awaiting = True
            entry.awaiting_sources = tuple(sorted(set(str(s) for s in sources)))

    def refresh_sources(self, at_ms: int) -> None:
        if self._client is None:
            raise KernelUnavailable("kernel client unavailable")
        interval = max(0, int(getattr(self.config, "inventory_refresh_ms", 0)))
        do_inventory = (
            interval <= 0
            or self._last_inventory_at_ms <= 0
            or at_ms < self._last_inventory_at_ms
            or (at_ms - self._last_inventory_at_ms) >= interval
        )
        degraded = False
        inventory_fetched = False
        ingested: List[Mapping[str, Any]] = []
        if do_inventory:
            try:
                sessions = self._client.list_sessions()
            except Exception as exc:  # noqa: BLE001 —— 源不可达一律折算为 SourceUnavailable
                # G12/R-F13：失败也推进 inventory 尝试时刻（退避），且仍执行廉价
                # status 观测后再 fail-closed 报错；错误保持到下一次成功刷新。
                self._last_inventory_at_ms = at_ms
                self._inventory_error = "session inventory: %s" % exc
                self.stats["inventory_fetch_failures"] += 1
                self._inventory_status = {
                    "degraded": True,
                    "reason": "inventory_unavailable",
                    "inventoryTotal": 0,
                    "scopedCount": 0,
                    "ingestedCount": 0,
                    "limit": int(self.config.max_sessions),
                    "truncated": False,
                    "atMs": at_ms,
                    "error": str(exc),
                }
            else:
                self._inventory_error = None
                self._last_inventory_at_ms = at_ms
                inventory_fetched = True

                # Fail-open budget: measure the *scoped* subset, never the raw full
                # inventory. Over-budget degrades observation (termination fail-closed)
                # instead of failing the whole tick and stalling root pacing forever.
                truncated = bool(getattr(self._client, "_inventory_truncated", False))
                scoped = self._scope_inventory(sessions)
                self._record_full_scope_tree(scoped)
                limit = int(self.config.max_sessions)
                total = len(sessions)
                scoped_count = len(scoped)
                degraded = bool(truncated or scoped_count > limit)
                ingested = scoped[:limit] if scoped_count > limit else scoped
                self._inventory_status = {
                    "degraded": degraded,
                    "reason": "inventory_over_budget" if degraded else None,
                    "inventoryTotal": total,
                    "scopedCount": scoped_count,
                    "ingestedCount": len(ingested),
                    "limit": limit,
                    "truncated": truncated,
                    "atMs": at_ms,
                }
                if degraded:
                    self.stats["inventory_over_budget"] += 1
                    self._maybe_emit_inventory_alert(at_ms)

        try:
            status = self._client.status()
        except Exception as exc:  # noqa: BLE001
            raise SourceUnavailable("session status: %s" % exc) from exc
        try:
            permissions = self._client.pending_permissions()
        except Exception as exc:  # noqa: BLE001
            raise SourceUnavailable("awaiting source /permission: %s" % exc) from exc
        try:
            questions = self._client.pending_questions()
        except Exception as exc:  # noqa: BLE001
            raise SourceUnavailable("awaiting source /question: %s" % exc) from exc

        if inventory_fetched:
            self.ingest_inventory(ingested, at_ms, allow_missing_root=degraded)
        self.ingest_status(status)
        awaiting: Dict[str, Set[str]] = {}
        for request in permissions:
            sid = request.get("sessionID")
            if isinstance(sid, str):
                awaiting.setdefault(sid, set()).add("permission")
        for request in questions:
            sid = request.get("sessionID")
            if isinstance(sid, str):
                awaiting.setdefault(sid, set()).add("question")
        self.ingest_awaiting(awaiting)
        self.stats["refreshes"] += 1
        if self._inventory_error:
            raise SourceUnavailable(self._inventory_error)

    def _inventory_snapshot(self) -> Dict[str, Any]:
        if not self._inventory_status:
            return {"degraded": False, "reason": None}
        return dict(self._inventory_status)

    def _record_full_scope_tree(
        self, scoped: Sequence[Mapping[str, Any]]
    ) -> None:
        """Remember the full scoped parent tree before any bounded truncation."""
        ids: Set[str] = set()
        for info in scoped:
            sid = info.get("id") if isinstance(info, Mapping) else None
            if isinstance(sid, str) and sid:
                ids.add(sid)
        children: Dict[str, List[str]] = {}
        for info in scoped:
            if not isinstance(info, Mapping):
                continue
            sid = info.get("id")
            parent = info.get("parentID")
            if (
                isinstance(sid, str)
                and sid
                and isinstance(parent, str)
                and parent in ids
            ):
                children.setdefault(parent, []).append(sid)
        self._full_inventory_ids = ids
        self._full_inventory_children = children

    def _subtree_fully_readable(self, session_id: str) -> bool:
        """True if *this* target subtree is entirely within the observed registry.

        Truncated pagination means the full tree is unknown, so no subtree can be
        certified readable then. Otherwise a subtree is safe iff every member
        (computed from the full scoped tree) is currently in the bounded registry.
        """
        if self._inventory_status.get("truncated"):
            return False
        if not self._full_inventory_ids:
            return False
        seen: Set[str] = set()
        stack: List[str] = [session_id]
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            stack.extend(self._full_inventory_children.get(current, []))
        return seen.issubset(set(self.registry))

    def _maybe_emit_inventory_alert(self, at_ms: int) -> None:
        interval = max(int(self.config.tick_ms) * 60, 60_000)
        if self._last_inventory_alert_ms and at_ms - self._last_inventory_alert_ms < interval:
            return
        self._last_inventory_alert_ms = at_ms
        self.emit(
            {
                "kind": "inventory_over_budget",
                "action": "degrade",
                "reason": "inventory_over_budget",
                "inventory": self._inventory_snapshot(),
                "note": (
                    "observation continues on readable scope; termination decisions "
                    "are fail-closed (no silent 18h stall)"
                ),
            }
        )

    def _persist_heartbeat(self, payload: Mapping[str, Any]) -> bool:
        attempts = 3
        for index in range(attempts):
            if atomic_write_json(self.config.heartbeat_path, payload):
                if self._heartbeat_fail_streak:
                    self.stats["heartbeat_write_recovered"] += 1
                    self.log(
                        "[INFO] heartbeat write recovered after %d failed attempt(s)"
                        % self._heartbeat_fail_streak
                    )
                self._heartbeat_fail_streak = 0
                return True
            if index < attempts - 1:
                time.sleep(0.05)
        self._heartbeat_fail_streak += 1
        self.stats["heartbeat_write_failures"] += 1
        self.log(
            "[WARN] heartbeat write failed (consecutive=%d, path=%s)"
            % (self._heartbeat_fail_streak, self.config.heartbeat_path)
        )
        if self._heartbeat_fail_streak == 1 or self._heartbeat_fail_streak % 10 == 0:
            self.emit(
                {
                    "kind": "heartbeat_write_failed",
                    "action": "retry_exhausted",
                    "path": self.config.heartbeat_path,
                    "consecutive": self._heartbeat_fail_streak,
                    "note": (
                        "external freshness checks may see a stale heartbeat; "
                        "supervisor should respawn if persistent"
                    ),
                }
            )
        return False

    # -- SSE 事件 ---------------------------------------------------------

    def apply_events(self, at_ms: int) -> None:
        applied = 0
        while applied < self.config.max_events_per_tick:
            try:
                event = self._event_queue.get_nowait()
            except queue.Empty:
                break
            applied += 1
            observation = classify_event(event)
            if not observation.session_id:
                self.stats["events_without_session"] += 1
                continue
            session_id = observation.session_id
            entry = self.registry.get(session_id)
            if entry is None:
                # 事件面先于 inventory 看到新会话：先播种，下一轮 inventory 补 parent。
                if len(self.registry) >= self.config.max_sessions:
                    self.stats["events_dropped_registry_full"] += 1
                    continue
                entry = SessionEntry(
                    session_id=session_id,
                    seeded_at_ms=at_ms,
                    last_activity_ms=at_ms,
                    last_activity_type="event-seed",
                    last_source="event-seed",
                    window_ms=self.config.window_ms,
                )
                self.registry[session_id] = entry
            # question 挂起状态：从事件流自建，视同 awaiting human（D）。
            if observation.event_type in QUESTION_ASKED_EVENT_TYPES:
                entry.question_pending = True
            elif observation.event_type in QUESTION_SETTLED_EVENT_TYPES:
                entry.question_pending = False
            elif observation.event_type == "session.status":
                if _session_status_is_terminal(event):
                    entry.question_pending = False
            if observation.activity:
                entry.last_activity_ms = at_ms
                entry.last_activity_type = observation.event_type
                entry.last_source = observation.reason
                self.stats["activity_events"] += 1
                self._reindex()
            if observation.part_type == "tool":
                status = (observation.tool_state or "").lower()
                if status == "running":
                    entry.in_flight_part = True
                elif status in {"completed", "error"}:
                    entry.in_flight_part = False
        if applied:
            self.stats["events_applied"] += applied

    # -- per-task hangWindow（N7 审计） ----------------------------------

    def _resolve_window(self, entry: SessionEntry, at_ms: int) -> bool:
        """从父 task part 读取 hangWindow。返回 True = 已解析（含确认无覆盖）。"""
        if not entry.parent_id:
            entry.window_ms = self.config.window_ms
            entry.window_source = "default-root"
            entry.window_resolved = True
            return True
        cached = self._window_cache.get(entry.session_id)
        if cached and at_ms - cached[2] < max(self.config.tick_ms * 4, 30_000):
            cached_window = _valid_window_ms(cached[0], self._window_floor())
            if cached_window is None:
                # 越界缓存（篡改/损坏）拒绝使用并清除（G8/R-F09），保持未解析 fail-closed
                self._window_cache.pop(entry.session_id, None)
                self.stats["invalid_window_rejected"] += 1
                entry.window_resolved = False
                return False
            entry.window_ms, entry.window_source = cached_window, cached[1]
            entry.window_resolved = True
            return True
        if self._client is None:
            return False
        try:
            messages = self._client.messages(entry.parent_id)
        except (
            KernelUnavailable,
            KernelHTTPError,
            SourceUnavailable,
            OSError,
            http.client.HTTPException,
        ) as exc:
            self.stats["window_resolve_errors"] += 1
            self.log("window resolve failed for %s: %s" % (entry.session_id, exc))
            self._emit_window_resolve_degraded(entry, at_ms, exc)
            return False

        found: Optional[int] = None
        source = "default-no-task-part"
        scanned_parts = 0
        for message in messages[-self.config.max_messages_scan :]:
            for part in reversed(_get_list(message.get("parts"))):
                scanned_parts += 1
                if scanned_parts > self.config.max_parts_scan:
                    break
                if not isinstance(part, Mapping):
                    continue
                if str(part.get("type") or "") != "tool":
                    continue
                if str(part.get("tool") or "") != "task":
                    continue
                state = _get_dict(part.get("state"))
                metadata = _get_dict(state.get("metadata"))
                input_data = _get_dict(state.get("input"))
                part_metadata = _get_dict(part.get("metadata"))
                bound = (
                    metadata.get("sessionId")
                    or metadata.get("sessionID")
                    or part_metadata.get("sessionId")
                )
                if bound != entry.session_id:
                    continue
                for candidate in (
                    input_data.get("hangWindow"),
                    metadata.get("hangWindowMs"),
                    part_metadata.get("hangWindowMs"),
                ):
                    value = _int_or_none(candidate)
                    if value is None:
                        continue
                    if MIN_HANG_WINDOW_MS <= value <= MAX_HANG_WINDOW_MS:
                        found = value
                        source = "task-part"
                    else:
                        source = "task-part-invalid"
                    break
                break
            if scanned_parts > self.config.max_parts_scan:
                break

        window = found if found is not None else self.config.window_ms
        entry.window_ms = window
        entry.window_source = source
        entry.window_resolved = True
        self._window_cache[entry.session_id] = (window, source, at_ms)
        if found is not None:
            tree_root = self._root_id(entry.session_id)
            self.emit(
                {
                    "kind": "n7_audit",
                    "sessionId": entry.session_id,
                    "treeRootId": tree_root,
                    "hang_window_ms": found,
                    "hangWindowMs": found,
                    "source": source,
                    "auditNote": "per-task hangWindow read from parent task part (N7 self-fill audited)",
                }
            )
        elif source == "task-part-invalid":
            self.emit(
                {
                    "kind": "n7_audit",
                    "sessionId": entry.session_id,
                    "treeRootId": self._root_id(entry.session_id),
                    "hang_window_ms": self.config.window_ms,
                    "source": source,
                    "auditNote": "invalid hangWindow rejected; default window applied",
                }
            )
        return True

    def _emit_window_resolve_degraded(
        self, entry: SessionEntry, at_ms: int, exc: BaseException
    ) -> None:
        interval = max(int(self.config.tick_ms) * 60, 60_000)
        last = self._window_resolve_alert_ms.get(entry.session_id, 0)
        if last and at_ms - last < interval:
            return
        self._window_resolve_alert_ms[entry.session_id] = at_ms
        self.emit(
            {
                "kind": "window_resolve_degraded",
                "sessionId": entry.session_id,
                "parentSessionId": entry.parent_id,
                "reason": "window_resolve_failed: %s: %s" % (type(exc).__name__, exc),
                "note": "fail-closed: hangWindow unresolved; session remains non-arbitrable",
            }
        )

    def resolve_windows(self, at_ms: int) -> None:
        remaining = self.config.max_window_resolves_per_tick
        for entry in list(self.registry.values()):
            if remaining <= 0:
                break
            if entry.window_resolved:
                continue
            if not entry.busy:
                continue
            if self._resolve_window(entry, at_ms):
                remaining -= 1

    # -- 树与判据 ---------------------------------------------------------

    def _root_id(self, session_id: str) -> str:
        current = session_id
        seen: Set[str] = set()
        while current in self.registry and current not in seen:
            seen.add(current)
            parent = self.registry[current].parent_id
            if not parent or parent not in self.registry:
                return current
            current = parent
        return session_id

    def _is_root(self, entry: SessionEntry) -> bool:
        return not entry.parent_id or entry.parent_id not in self.registry

    def _ancestors(self, session_id: str) -> List[str]:
        out: List[str] = []
        current = self.registry.get(session_id)
        seen: Set[str] = set()
        while current and current.parent_id and current.parent_id in self.registry:
            if current.parent_id in seen:
                break
            seen.add(current.parent_id)
            out.append(current.parent_id)
            current = self.registry.get(current.parent_id)
        return out

    def _tree_last_activity(self, session_id: str, cache: Dict[str, int]) -> int:
        if session_id in cache:
            return cache[session_id]
        entry = self.registry.get(session_id)
        if entry is None:
            return 0
        cache[session_id] = entry.last_activity_ms
        value = entry.last_activity_ms
        for child in self._children.get(session_id, []):
            value = max(value, self._tree_last_activity(child, cache))
        cache[session_id] = value
        return value

    def _entry_awaiting(self, entry: SessionEntry) -> bool:
        """事件流自建的 question 挂起同样视同「等待人类」。"""
        return entry.awaiting or entry.question_pending

    def _descendants_safe(self, session_id: str) -> Tuple[bool, str]:
        for descendant in self._subtree_ids(session_id):
            if descendant == session_id:
                continue
            child = self.registry.get(descendant)
            if child is None:
                return False, "unknown descendant %s" % descendant
            if child.cycle:
                return False, "delegation cycle at %s" % descendant
            if child.busy:
                return False, "descendant %s still busy" % descendant
            if self._entry_awaiting(child):
                return False, "descendant %s awaiting human" % descendant
        return True, ""

    def _awaiting_in_subtree(self, session_id: str) -> bool:
        for descendant in self._subtree_ids(session_id):
            entry = self.registry.get(descendant)
            if entry and self._entry_awaiting(entry):
                return True
        return False

    def _verify_tree_complete(self, session_id: str) -> Tuple[bool, str]:
        """终止前用 `/session/:id/children` 复核树完整性（B0 D7：树源不可达/未知后代 ⇒ fail-closed）。"""
        if not self.config.verify_children:
            return True, "disabled"
        if self._client is None:
            return False, "client unavailable"
        stack = [session_id]
        checked: Set[str] = set()
        while stack:
            if len(checked) >= self.config.max_tree_verify_sessions:
                return False, "tree verification bounded at %d sessions" % self.config.max_tree_verify_sessions
            current = stack.pop()
            if current in checked:
                continue
            checked.add(current)
            try:
                children = self._client.children(current)
            except (KernelUnavailable, KernelHTTPError, SourceUnavailable) as exc:
                return False, "children source unreachable (%s): %s" % (current, exc)
            for child in children:
                child_id = child.get("id")
                if not isinstance(child_id, str) or not child_id:
                    return False, "children source returned invalid child for %s" % current
                if child_id not in self.registry:
                    return False, "unknown descendant %s (not in inventory)" % child_id
                stack.append(child_id)
        return True, "complete (%d sessions)" % len(checked)

    def _sanitize_entry_window(self, entry: SessionEntry) -> None:
        """Reject out-of-range persisted window (G8/R-F09): fail-closed re-resolve."""
        if _valid_window_ms(entry.window_ms, self._window_floor()) is not None:
            return
        self.stats["invalid_window_rejected"] += 1
        fallback = _valid_window_ms(self.config.window_ms, 1) or DEFAULT_WINDOW_MS
        entry.window_ms = fallback
        entry.window_source = "default-invalid-rejected"
        entry.window_resolved = False
        self.log(
            "invalid persisted window rejected for %s; reset to default %s"
            % (entry.session_id, fallback)
        )

    def _root_strict_restart_fast_path(
        self,
        entry: SessionEntry,
        at_ms: int,
        tree_cache: Dict[str, int],
        snap: Optional[Mapping[str, Any]] = None,
    ) -> bool:
        """GAP-06：重启后仅当 inventory 完整 + stream ready + treeSilence 已超
        rootStrict 才跳过重新 warm-up；任一安全门缺失即返回 False（继续等待）。"""
        if not getattr(self.config, "root_strict_restart_fast_path", True):
            return False
        if not self._is_root(entry):
            return False
        inventory = self._inventory_status or {}
        if int(inventory.get("atMs") or 0) <= 0:
            return False
        if inventory.get("degraded") or inventory.get("truncated"):
            return False
        if self._scope_ids and entry.session_id not in self._scope_ids:
            return False
        if self.config.stream_mode and self.config.require_stream:
            if snap is None:
                snap = self.stream_state.snapshot()
            if not snap.get("connected"):
                return False
            ready = int(
                snap.get("readyFrontierMs") or snap.get("readyAtMs") or 0
            )
            if ready <= 0:
                return False
        tree_last = self._tree_last_activity(entry.session_id, tree_cache)
        strict_ms = self.config.root_strict_windows * entry.window_ms
        return (at_ms - tree_last) >= strict_ms

    def _candidate(
        self, entry: SessionEntry, at_ms: int, tree_cache: Dict[str, int]
    ) -> Tuple[bool, str]:
        self._sanitize_entry_window(entry)
        if entry.cycle:
            return False, "delegation cycle"
        if not entry.busy:
            return False, "idle"
        if self._entry_awaiting(entry):
            return False, "awaiting human"
        if self._awaiting_in_subtree(entry.session_id):
            return False, "descendant awaiting human"
        if not entry.window_resolved:
            return False, "hangWindow unresolved"
        if entry.seeded_at_ms <= 0:
            return False, "not seeded"
        fast_path = self._root_strict_restart_fast_path(
            entry, at_ms, tree_cache
        )
        if self.config.stream_mode and self.config.require_stream:
            snap = self.stream_state.snapshot()
            # Not connected (within connect grace) => do not arbitrate; the
            # guard is not blind yet, but it also must not act on a missing
            # event frontier. Once reconnected, normal evaluation resumes.
            if not snap.get("connected"):
                return False, "stream disconnected (connect grace)"
            ready = int(
                snap.get("readyFrontierMs")
                or snap.get("readyAtMs")
                or 0
            )
            if ready <= 0:
                return False, "stream not ready"
            if not fast_path and at_ms - max(entry.seeded_at_ms, ready) < entry.window_ms:
                return False, "stream frontier warm-up"
        if not fast_path and at_ms - entry.seeded_at_ms < entry.window_ms:
            return False, "warm-up"
        anchor = max(entry.last_activity_ms, entry.grace_until_ms)
        if at_ms - anchor < entry.window_ms:
            return False, "session window"
        tree_last = self._tree_last_activity(entry.session_id, tree_cache)
        if at_ms - tree_last < entry.window_ms:
            return False, "tree activity"
        safe, reason = self._descendants_safe(entry.session_id)
        if not safe:
            return False, reason
        grant_deadline = _hang_grant_deadline_ms(entry.session_id, now_ms=at_ms)
        if grant_deadline is not None and at_ms < grant_deadline:
            return False, "hang grant active until %d" % grant_deadline
        return True, "arbitrable"

    def evaluate(self, at_ms: int) -> Decision:
        tree_cache: Dict[str, int] = {}
        candidates: List[Tuple[int, int, str, SessionEntry]] = []
        alerts: List[Dict[str, Any]] = []
        diagnostics: Dict[str, str] = {}

        for session_id, entry in self.registry.items():
            ok, reason = self._candidate(entry, at_ms, tree_cache)
            if ok:
                candidates.append(
                    (
                        -int(entry.depth),
                        int(entry.last_activity_ms),
                        session_id,
                        entry,
                    )
                )
            elif entry.busy:
                diagnostics[session_id] = reason

        # 长期活跃子树：只对树根告警，不杀（§1.3 / A-13）
        for session_id, entry in self.registry.items():
            if not self._is_root(entry):
                continue
            if not entry.busy:
                continue
            if at_ms - entry.seeded_at_ms < self.config.long_active_alert_ms:
                continue
            tree_last = self._tree_last_activity(session_id, tree_cache)
            if at_ms - tree_last > entry.window_ms:
                continue  # 已静止：交给仲裁
            if at_ms - entry.last_long_active_alert_ms < self.config.long_active_alert_repeat_ms:
                continue
            entry.last_long_active_alert_ms = at_ms
            alerts.append(
                {
                    "kind": "long_active_subtree",
                    "sessionId": session_id,
                    "rootSessionId": session_id,
                    "action": "alert",
                    "treeLastActivityMs": tree_last,
                    "treeSilenceMs": at_ms - tree_last,
                    "windowMs": entry.window_ms,
                    "note": "tree has continuous activity; tree-level exemption keeps it alive (alert only)",
                }
            )

        if not candidates:
            return Decision(
                kind="none",
                reason="no eligible candidate",
                alerts=tuple(alerts),
                details={"diagnostics": diagnostics},
            )

        candidates.sort()
        _, _, target_id, target = candidates[0]
        root_id = self._root_id(target_id)
        silence_ms = max(0, at_ms - target.last_activity_ms)
        tree_silence_ms = max(0, at_ms - self._tree_last_activity(target_id, tree_cache))
        candidate_ids = tuple(item[2] for item in candidates)

        if self._is_root(target):
            if not self.config.stream_mode:
                # B0 §1.1：活动流不可达 ⇒ undecidable，不得终止根会话。
                # no-stream 下 in_flight_part 永远未知（B3 事故根因）。
                return Decision(
                    kind="alert_root_pending",
                    target=target_id,
                    reason="root_termination_requires_stream (fail-closed)",
                    silence_ms=silence_ms,
                    tree_silence_ms=tree_silence_ms,
                    candidates=candidate_ids,
                    alerts=tuple(alerts),
                    details={"rootId": root_id, "streamMode": False},
                )
            if self.config.root_mode == "never":
                return Decision(
                    kind="alert_root_pending",
                    target=target_id,
                    reason="root_candidate_but_root_mode=never",
                    silence_ms=silence_ms,
                    tree_silence_ms=tree_silence_ms,
                    candidates=candidate_ids,
                    alerts=tuple(alerts),
                    details={"rootId": root_id},
                )
            strict_ms = self.config.root_strict_windows * target.window_ms
            if tree_silence_ms < strict_ms or target.in_flight_part:
                return Decision(
                    kind="alert_root_pending",
                    target=target_id,
                    reason="root_strict_not_met: treeSilence=%dms < %dms%s"
                    % (tree_silence_ms, strict_ms, " or in-flight part" if target.in_flight_part else ""),
                    silence_ms=silence_ms,
                    tree_silence_ms=tree_silence_ms,
                    candidates=candidate_ids,
                    alerts=tuple(alerts),
                    details={"rootId": root_id, "rootStrictMs": strict_ms},
                )
            if self._root_attempts[target_id] >= self.config.max_root_attempts:
                return Decision(
                    kind="escalate_root",
                    target=target_id,
                    reason="root_restart_attempts_exhausted (%d)" % self._root_attempts[target_id],
                    silence_ms=silence_ms,
                    tree_silence_ms=tree_silence_ms,
                    candidates=candidate_ids,
                    alerts=tuple(alerts),
                    details={"rootId": root_id, "attempts": self._root_attempts[target_id]},
                )

        details: Dict[str, Any] = {
            "rootId": root_id,
            "silenceMs": silence_ms,
            "treeSilenceMs": tree_silence_ms,
            "windowMs": target.window_ms,
            "windowSource": target.window_source,
            "depth": target.depth,
        }
        if self._is_root(target):
            details["rootStrictMs"] = self.config.root_strict_windows * target.window_ms
            details["rootStrictMet"] = True
            details["rootAttempts"] = self._root_attempts[target_id]
        return Decision(
            kind="terminate",
            target=target_id,
            reason="deepest eligible silent subtree",
            silence_ms=silence_ms,
            tree_silence_ms=tree_silence_ms,
            candidates=candidate_ids,
            alerts=tuple(alerts),
            details=details,
        )

    # -- 终止动作 ---------------------------------------------------------

    def _confirm_idle(self, session_id: str, started_ms: int) -> Tuple[bool, str]:
        if self._client is None:
            return False, "client unavailable"
        deadline = self.now() + self.config.confirm_ms
        last_error = ""
        # Confirm can take up to confirm_ms; keep heartbeat fresh with the real
        # state so an external freshness check does not mistake a long confirm
        # for a dead guard.
        self._write_heartbeat(
            self.now(),
            "terminating",
            {
                "phase": "confirm",
                "confirmSessionId": session_id,
                "confirmStartedMs": started_ms,
            },
        )
        while True:
            try:
                status = self._client.status()
            except (KernelUnavailable, KernelHTTPError, SourceUnavailable) as exc:
                return False, "status unreachable during confirm: %s" % exc
            raw = status.get(session_id)
            status_type = raw if isinstance(raw, str) else str(_get_dict(raw).get("type") or "idle")
            if status_type == "idle":
                self._write_heartbeat(
                    self.now(),
                    "terminating",
                    {
                        "phase": "confirmed",
                        "confirmSessionId": session_id,
                        "confirmStartedMs": started_ms,
                    },
                )
                return True, "idle"
            remaining = deadline - self.now()
            if remaining <= 0:
                last_error = "still %s after %dms" % (status_type, self.config.confirm_ms)
                return False, last_error
            self._write_heartbeat(
                self.now(),
                "terminating",
                {
                    "phase": "confirm_wait",
                    "confirmSessionId": session_id,
                    "confirmStartedMs": started_ms,
                    "lastStatus": status_type,
                },
            )
            self.clock.sleep(min(0.5, remaining / 1000.0))

    def _verify_parent_notification(
        self, entry: SessionEntry, receipt_reason: Mapping[str, Any]
    ) -> Tuple[bool, str]:
        if not entry.parent_id or self._client is None:
            return False, "no parent"
        try:
            messages = self._client.messages(entry.parent_id)
        except (KernelUnavailable, KernelHTTPError, SourceUnavailable) as exc:
            return False, "parent messages unreachable: %s" % exc
        for message in messages[-self.config.max_messages_scan :]:
            for part in _get_list(message.get("parts")):
                if not isinstance(part, Mapping):
                    continue
                if str(part.get("type") or "") != "tool":
                    continue
                state = _get_dict(part.get("state"))
                metadata = _get_dict(state.get("metadata"))
                cancel = _get_dict(metadata.get("cancelReason"))
                if cancel.get("sessionId") != entry.session_id:
                    continue
                reason = str(cancel.get("reason") or "")
                source = str(cancel.get("source") or "")
                if reason == "hung" or source == "arbiter":
                    return True, "parent task part carries structured F34 cancelReason"
                return (
                    False,
                    "parent task part carries non-F34 cancelReason (reason=%s source=%s)"
                    % (reason or "?", source or "?"),
                )
        return False, "cancelReason not observed in parent task part yet"

    def _arbitration_payload(
        self,
        entry: SessionEntry,
        at_ms: int,
        *,
        status: str,
        action: str,
        silence_ms: int,
        result: Optional[Mapping[str, Any]] = None,
        cancel_reason: Optional[Mapping[str, Any]] = None,
        error: Optional[str] = None,
    ) -> Dict[str, Any]:
        root_id = self._root_id(entry.session_id)
        self._revision += 1
        payload: Dict[str, Any] = {
            "kind": "arbitration",
            "type": "subagent.arbitration",
            "v": 1,
            "eventId": "f34d_" + uuid.uuid4().hex,
            "revision": self._revision,
            "atMs": at_ms,
            "at": _iso_now(at_ms),
            "sessionId": entry.session_id,
            "rootSessionId": root_id,
            "parentSessionId": entry.parent_id,
            "owner": {
                "projectId": entry.project_id or "",
                "agent": entry.agent,
                "treeRootId": root_id,
            },
            "status": status,
            "windowMs": entry.window_ms,
            "windowSource": entry.window_source,
            "silenceMs": silence_ms,
            "lastActivityAt": iso_from_ms(entry.last_activity_ms),
            "lastActivityType": entry.last_activity_type,
            "lastSource": entry.last_source,
            "action": action,
            "mode": "subtree",
            "depth": entry.depth,
            "guidance": GUIDANCE_SILENT_LONG_TOOL,
        }
        if result is not None:
            payload["result"] = dict(result)
        if cancel_reason is not None:
            payload["cancelReason"] = dict(cancel_reason)
        if error:
            payload["error"] = error
        return payload

    def _terminal_frame_id(self, receipt: Optional[Mapping[str, Any]]) -> str:
        """frameId from kernel accept receipt, else a generated guard id.

        Accept receipts commonly carry ``terminal_ref`` (possibly nested under
        the adapter's raw response). A 202 accept has no terminal yet, so the
        guard generates ``f34d_<uuid>`` and keeps it consistent across the
        arbitration event and parent notification.
        """
        docs: List[Mapping[str, Any]] = []
        if isinstance(receipt, Mapping):
            docs.append(receipt)
            raw = receipt.get("raw")
            if isinstance(raw, Mapping):
                docs.append(raw)
        for doc in docs:
            for key in ("terminal_id", "interrupt_id"):
                value = doc.get(key)
                if isinstance(value, str) and value:
                    return value
            ref = doc.get("terminal_ref")
            if isinstance(ref, str) and ref:
                return ref
            if isinstance(ref, Mapping):
                for key in ("terminal_id", "terminal_event_id", "frameId"):
                    value = ref.get(key)
                    if isinstance(value, str) and value:
                        return value
        return "f34d_" + uuid.uuid4().hex

    def _synthesize_cancel_reason(
        self,
        entry: SessionEntry,
        decision: Decision,
        receipt: Optional[Mapping[str, Any]],
    ) -> Dict[str, Any]:
        """Structured F34 cancelReason for the kernel-terminate path.

        Same shape as the main_action path (source=arbiter + guard terminal
        projection) so downstream consumers see one contract.
        """
        return {
            "reason": "hung",
            "sessionId": entry.session_id,
            "silenceMs": int(decision.silence_ms),
            "owner": {
                "projectId": entry.project_id or "",
                "agent": entry.agent,
                "treeRootId": self._root_id(entry.session_id),
            },
            "source": "arbiter",
            "terminal": {
                "frameId": self._terminal_frame_id(receipt),
                "targetSessionId": entry.session_id,
                "parentSessionId": entry.parent_id,
                "actor": "guard",
                "state": "failed",
                "cause": "arbitrated",
                "confirmedAt": _iso_now(self.now()),
            },
        }

    def _independent_death_evidence(self) -> Optional[str]:
        """独立死亡证据（四轴/模块17 §四第4级）：仅外部显式提供；默认 None。"""
        provider = self._death_evidence_provider
        if provider is None:
            return None
        try:
            reason = provider()
        except Exception:  # noqa: BLE001 —— 证据提供异常 = 无证据（保守）
            reason = None
        return str(reason) if reason else None

    def _refuse_terminate_without_death_evidence(
        self, entry: SessionEntry, decision: Decision, at_ms: int
    ) -> Dict[str, Any]:
        """无独立死亡证据：显式拒绝 terminate + 升级/等待人类（observable，不静默）。"""
        self.stats["terminate_suppressed"] += 1
        result = {
            "attempted": False,
            "confirmed": False,
            "state": "terminate_refused_no_independent_death_evidence",
            "reason": "no_independent_death_evidence",
            "awaitingHumanDecision": True,
            "humanDecisionState": "awaiting_human_arbitration",
            "humanAction": "manual_handling",
            "terminateInvoked": False,
            "terminalWritten": False,
            "deadEvidence": None,
            "suppressed": True,
            "silenceMs": int(decision.silence_ms),
            "atMs": int(at_ms),
        }
        self.emit(
            {
                "kind": "terminate_suppressed",
                "eventId": "f34d_" + uuid.uuid4().hex,
                "sessionId": entry.session_id,
                "rootSessionId": self._root_id(entry.session_id),
                "action": "escalate_human",
                "protocol": "EC-6",
                "level": "L2",
                "signalType": "terminate_suppressed_no_death_evidence",
                "reason": decision.reason,
                "deadDecisionReason": decision.reason,
                "silenceMs": int(decision.silence_ms),
                "treeSilenceMs": int(decision.tree_silence_ms),
                "awaitingHumanDecision": True,
                "humanDecisionState": "awaiting_human_arbitration",
                "deadEvidence": None,
                "terminateInvoked": False,
                "terminalWritten": False,
                "suppressed": True,
                "note": (
                    "no independent death evidence -> terminate refused; "
                    "observe/escalate and await human arbitration (never kill live work)"
                ),
                "atMs": int(at_ms),
            }
        )
        self._write_heartbeat(
            at_ms,
            "abnormal",
            {
                "awaitingHumanDecision": True,
                "humanDecisionState": "awaiting_human_arbitration",
                "decision": {
                    "kind": "terminate_suppressed",
                    "target": entry.session_id,
                    "reason": "no_independent_death_evidence",
                },
            },
        )
        return result

    def terminate_session(self, entry: SessionEntry, decision: Decision, at_ms: int) -> Dict[str, Any]:
        # G-1 A / 模块17 统一不杀：只有独立死亡证据才允许 terminate；
        # 无证据（默认）显式拒绝 + 升级等待人类（旧 rootStrict/transport 终止退役）。
        death_reason = self._independent_death_evidence()
        if not death_reason:
            return self._refuse_terminate_without_death_evidence(
                entry, decision, at_ms
            )
        self.stats["terminate_attempts"] += 1
        self.emit(
            self._arbitration_payload(
                entry,
                at_ms,
                status="arbitrating",
                action="terminate",
                silence_ms=decision.silence_ms,
            )
        )
        if self.config.dry_run:
            self.emit(
                self._arbitration_payload(
                    entry,
                    at_ms,
                    status="arbitrating",
                    action="terminate",
                    silence_ms=decision.silence_ms,
                    result={"attempted": False, "confirmed": False, "state": "dry_run"},
                )
            )
            return {"attempted": False, "confirmed": False, "state": "dry_run"}

        if self._client is None:
            raise TerminateFailed("kernel client unavailable")

        attempts = 0
        last_error: Optional[str] = None
        receipt: Optional[Dict[str, Any]] = None
        confirmed = False
        confirm_detail = "not attempted"
        # Terminate call + confirm can span several ticks; keep heartbeat fresh.
        self._write_heartbeat(
            self.now(),
            "terminating",
            {"phase": "terminate", "sessionId": entry.session_id},
        )
        while attempts < 2:
            attempts += 1
            self._write_heartbeat(
                self.now(),
                "terminating",
                {
                    "phase": "terminate_call",
                    "sessionId": entry.session_id,
                    "attempt": attempts,
                },
            )
            try:
                receipt = self._client.terminate(entry.session_id, decision.silence_ms)
            except (KernelUnavailable, KernelHTTPError, TerminateFailed, SourceUnavailable) as exc:
                last_error = str(exc)
                self.stats["terminate_failures"] += 1
                self.emit(
                    self._arbitration_payload(
                        entry,
                        self.now(),
                        status="arbitrating",
                        action="terminate",
                        silence_ms=decision.silence_ms,
                        result={
                            "attempted": True,
                            "confirmed": False,
                            "state": "terminate_call_failed",
                            "attempt": attempts,
                            "escalated": False,
                        },
                        error=last_error,
                    )
                )
                break
            confirmed, confirm_detail = self._confirm_idle(entry.session_id, self.now())
            if confirmed:
                break

        if not confirmed:
            # 降级：不自称成功；如实记录失败/未确认。
            result = {
                "attempted": bool(receipt is not None or last_error is not None),
                "confirmed": False,
                "state": "unconfirmed",
                "attempts": attempts,
                "confirmDetail": confirm_detail,
                "escalated": True,
            }
            self.emit(
                self._arbitration_payload(
                    entry,
                    self.now(),
                    status="suspected",
                    action="escalate",
                    silence_ms=decision.silence_ms,
                    result=result,
                    cancel_reason=_get_dict(receipt.get("cancelReason")) if receipt else None,
                    error=last_error,
                )
            )
            self.stats["terminate_unconfirmed"] += 1
            return result

        cancel_reason = _get_dict(receipt.get("cancelReason")) if receipt else {}
        if not cancel_reason:
            # Kernel terminate accepts durably and returns no cancelReason; the
            # guard is the arbiter, so synthesize the same structured shape as
            # the main_action path (source=arbiter + guard terminal projection).
            cancel_reason = self._synthesize_cancel_reason(entry, decision, receipt)
        entry.terminated_at_ms = self.now()
        self._remember_terminated(entry.session_id)
        # 一次性 grace 过渡窗：仅对直接父，且仅一次（B0 §3.2）
        if entry.parent_id and entry.parent_id in self.registry:
            parent = self.registry[entry.parent_id]
            parent.grace_until_ms = max(parent.grace_until_ms, self.now() + self.config.grace_ms)
        delivered, delivered_reason = (False, "disabled")
        if self.config.verify_parent_notification:
            delivered, delivered_reason = self._verify_parent_notification(entry, cancel_reason)

        result = {
            "attempted": True,
            "confirmed": True,
            "state": "idle",
            "attempts": attempts,
            "confirmDetail": confirm_detail,
            "confirmWindowMs": self.config.confirm_ms,
            "deliveredToParent": delivered,
            "deliveryDetail": delivered_reason,
            "terminationCause": "suspected_hang",
            "terminatedBy": "f34d_hang_guard",
            "abortSentAt": _iso_now(at_ms),
        }
        self.emit(
            self._arbitration_payload(
                entry,
                self.now(),
                status="terminated",
                action="notify_parent" if entry.parent_id else "terminate",
                silence_ms=decision.silence_ms,
                result=result,
                cancel_reason=cancel_reason,
            )
        )
        if entry.parent_id:
            self.emit(
                {
                    "kind": "parent_notification",
                    "sessionId": entry.session_id,
                    "parentSessionId": entry.parent_id,
                    "action": "notify_parent",
                    "delivered": delivered,
                    "deliveryDetail": delivered_reason,
                    "cancelReason": cancel_reason,
                    "suspected": "hung",
                    "silenceMs": decision.silence_ms,
                }
            )
        if self._is_root(entry):
            self._root_attempts[entry.session_id] += 1
            self.emit(
                {
                    "kind": "root_arbitration",
                    "sessionId": entry.session_id,
                    "rootSessionId": entry.session_id,
                    "attempt": self._root_attempts[entry.session_id],
                    "maxAttempts": self.config.max_root_attempts,
                    "strictWindows": self.config.root_strict_windows,
                    "treeSilenceMs": decision.tree_silence_ms,
                    "terminated": True,
                    "repacing": "unsupported_in_f34d",
                    "note": "F34-D has kernel HTTP only; root auto-repacing belongs to F34-E/f36",
                }
            )
        self.stats["terminate_confirmed"] += 1
        return result

    # -- tick / run -------------------------------------------------------

    def _resource_stop_reason(self) -> Optional[str]:
        try:
            rss = self.rss_probe()
        except Exception:
            rss = None
        try:
            avail = self.avail_probe()
        except Exception:
            avail = None
        if rss is not None and rss > self.config.rss_limit_mb:
            return "rss %dMB > %dMB" % (rss, self.config.rss_limit_mb)
        if avail is not None and avail < self.config.min_avail_mb:
            return "avail %dMB < %dMB" % (avail, self.config.min_avail_mb)
        return None

    def _write_heartbeat(self, at_ms: int, state: str, extra: Optional[Mapping[str, Any]] = None) -> None:
        self._seq += 1
        payload: Dict[str, Any] = {
            "schemaVersion": SCHEMA_VERSION,
            "kind": "f34d_hang_guard_heartbeat",
            "pid": os.getpid(),
            "asOfMs": at_ms,
            "asOf": _iso_now(at_ms),
            "seq": self._seq,
            "state": state,
            "tickMs": self.config.tick_ms,
            "staleFactor": self.config.stale_factor,
            "windowMs": self.config.window_ms,
            "graceMs": self.config.grace_ms,
            "kernelBaseUrl": self._endpoint.base_url if self._endpoint else None,
            "kernelSource": self._endpoint.source if self._endpoint else None,
            "leaseId": self._endpoint.lease_id if self._endpoint else None,
            "sessions": len(self.registry),
            "stream": self.stream_state.snapshot(),
            "stats": dict(self.stats),
            "lastTickMs": self._last_tick_ms,
            "inventory": self._inventory_snapshot(),
        }
        if extra:
            payload.update(dict(extra))
        self._persist_heartbeat(payload)

    def _allow_degrade_event(self, kind: str, key: str, at_ms: int) -> Tuple[bool, int]:
        """Burst+interval throttle for sustained degrade events (G5/R-F05).

        First DEGRADE_EVENT_BURST occurrences of a key are emitted at full fidelity;
        further identical occurrences are counted (stats) and emitted at most once
        per interval with ``suppressedSinceLast``. Heartbeat/stats always update.
        """
        state = self._degrade_emit_state.get(kind)
        if state is None or state.get("key") != key:
            self._degrade_emit_state[kind] = {
                "key": key,
                "emitted": 1,
                "lastMs": int(at_ms),
                "suppressed": 0,
            }
            return True, 0
        emitted = int(state.get("emitted", 0))
        if emitted < DEGRADE_EVENT_BURST:
            state["emitted"] = emitted + 1
            state["lastMs"] = int(at_ms)
            return True, int(state.get("suppressed", 0))
        interval = max(int(self.config.tick_ms) * 60, 60_000)
        if int(at_ms) - int(state.get("lastMs", 0)) >= interval:
            suppressed = int(state.get("suppressed", 0))
            # 周期聚合后的下一次仍保持限频（不再补发第二条 burst）
            state["emitted"] = DEGRADE_EVENT_BURST
            state["lastMs"] = int(at_ms)
            state["suppressed"] = 0
            return True, suppressed
        state["suppressed"] = int(state.get("suppressed", 0)) + 1
        return False, int(state["suppressed"])

    def _emit_undecidable(self, at_ms: int, reason: str) -> None:
        self.stats["undecidable"] += 1
        allowed, suppressed = self._allow_degrade_event("undecidable", reason, at_ms)
        if not allowed:
            self.stats["undecidable_events_suppressed"] += 1
            return
        payload: Dict[str, Any] = {
            "kind": "undecidable",
            "action": "none",
            "reason": reason,
            "atMs": at_ms,
            "note": "fail-closed: no termination decision is made",
        }
        if suppressed:
            payload["suppressedSinceLast"] = suppressed
            payload["aggregated"] = True
        self.emit(payload)

    def tick(self, at_ms: Optional[int] = None) -> Decision:
        decision = self._tick_inner(at_ms)
        self._persist_state()
        return decision

    def _tick_inner(self, at_ms: Optional[int] = None) -> Decision:
        at_ms = self.now() if at_ms is None else int(at_ms)
        self._last_tick_ms = at_ms
        self.stats["ticks"] += 1

        stop_reason = self._resource_stop_reason()
        if stop_reason:
            self._stop_requested = True
            self._stop_reason = "resource_guard:" + stop_reason
            self.emit(
                {
                    "kind": "resource_guard_stop",
                    "action": "stop",
                    "reason": stop_reason,
                    "rssLimitMb": self.config.rss_limit_mb,
                    "minAvailMb": self.config.min_avail_mb,
                }
            )
            self._write_heartbeat(at_ms, "stopped", {"stopReason": self._stop_reason})
            return Decision(kind="undecidable", reason=self._stop_reason)

        endpoint = self._resolve_endpoint()
        if endpoint is None:
            decision = Decision(kind="undecidable", reason="kernel endpoint unresolved (fail-closed)")
            self._emit_undecidable(at_ms, decision.reason)
            self._write_heartbeat(at_ms, "undecidable")
            return decision

        if self.config.stream_mode and self._stream is None:
            self._start_stream()

        if self.config.stream_mode:
            self.apply_events(at_ms)
            blind = self._stream_blind(at_ms)
            if blind:
                decision = Decision(kind="undecidable", reason="blind: " + blind)
                if at_ms - self._last_blind_emit_ms >= self.config.stale_factor * self.config.tick_ms:
                    self._last_blind_emit_ms = at_ms
                    self._emit_undecidable(at_ms, decision.reason)
                self._write_heartbeat(at_ms, "blind", {"blindReason": blind})
                return decision

        try:
            self.refresh_sources(at_ms)
        except SourceUnavailable as exc:
            decision = Decision(kind="undecidable", reason="source unavailable: %s" % exc)
            self._emit_undecidable(at_ms, decision.reason)
            self._write_heartbeat(at_ms, "undecidable")
            return decision

        self.resolve_windows(at_ms)
        decision = self.evaluate(at_ms)
        for alert in decision.alerts:
            self.emit(dict(alert))

        if (
            self._inventory_status.get("degraded")
            and decision.kind == "terminate"
            and not self._subtree_fully_readable(decision.target)
        ):
            # Incomplete inventory => fail-closed only for targets whose subtree is
            # not fully readable. Readable subtrees still terminate (and pace), so
            # root pacing remains usable within the readable scope.
            self.stats["inventory_degraded_terminations_suppressed"] += 1
            interval = max(int(self.config.tick_ms) * 60, 60_000)
            if (
                not self._last_suppress_alert_ms
                or at_ms - self._last_suppress_alert_ms >= interval
            ):
                self._last_suppress_alert_ms = at_ms
                self.emit(
                    {
                        "kind": "inventory_over_budget",
                        "action": "suppress_terminate",
                        "reason": "inventory_over_budget_fail_closed",
                        "target": decision.target,
                        "inventory": self._inventory_snapshot(),
                        "note": "termination suppressed: inventory incomplete; no kill performed",
                    }
                )
            self._write_heartbeat(
                at_ms,
                "degraded",
                {
                    "decision": {
                        "kind": "terminate_suppressed",
                        "target": decision.target,
                        "reason": "inventory_over_budget",
                    }
                },
            )
            return Decision(
                kind="undecidable",
                target=decision.target,
                reason="inventory_over_budget: termination suppressed (fail-closed)",
                alerts=decision.alerts,
                details={"inventory": self._inventory_snapshot()},
            )

        if decision.kind == "terminate" and decision.target:
            entry = self.registry.get(decision.target)
            if entry is not None:
                complete, detail = self._verify_tree_complete(entry.session_id)
                if not complete:
                    self._emit_undecidable(
                        at_ms,
                        "tree verification failed for %s: %s" % (entry.session_id, detail),
                    )
                    self._write_heartbeat(at_ms, "undecidable", {"treeVerifyDetail": detail})
                    return Decision(
                        kind="undecidable",
                        target=entry.session_id,
                        reason="tree verification failed: " + detail,
                    )
                try:
                    self.terminate_session(entry, decision, at_ms)
                except Exception as exc:  # noqa: BLE001 - 看护进程不得因单次动作崩溃
                    self.emit(
                        {
                            "kind": "arbitration",
                            "type": "subagent.arbitration",
                            "sessionId": entry.session_id,
                            "status": "terminated",
                            "action": "escalate",
                            "result": {"attempted": True, "confirmed": False, "state": "internal_error"},
                            "error": str(exc),
                        }
                    )
                    self.stats["internal_errors"] += 1
                    self.log("terminate internal error: %s" % exc)
        elif decision.kind in {"alert_root_pending", "escalate_root"}:
            self.emit(
                {
                    "kind": "root_escalation" if decision.kind == "escalate_root" else "root_strict_pending",
                    "sessionId": decision.target,
                    "rootSessionId": decision.target,
                    "action": "escalate" if decision.kind == "escalate_root" else "alert",
                    "reason": decision.reason,
                    "silenceMs": decision.silence_ms,
                    "treeSilenceMs": decision.tree_silence_ms,
                    "details": decision.details,
                    "note": "human notification is the only available escalation for F34-D root policy",
                }
            )

        state = "running" if decision.kind == "none" else decision.kind
        self._write_heartbeat(
            at_ms,
            state,
            {
                "decision": {
                    "kind": decision.kind,
                    "target": decision.target,
                    "reason": decision.reason,
                }
            },
        )
        return decision

    def run(self) -> int:
        self._started_at_ms = self.now()
        self._stop_event.clear()
        self._stop_requested = False
        self._stop_reason = None
        if not self._acquire_pidfile():
            self.log("another f34 hang guard is already running (pidfile=%s)" % self.config.pidfile_path)
            return 3
        iterations = 0
        try:
            self.emit(
                {
                    "kind": "started",
                    "windowMs": self.config.window_ms,
                    "tickMs": self.config.tick_ms,
                    "graceMs": self.config.grace_ms,
                    "confirmMs": self.config.confirm_ms,
                    "rootMode": self.config.root_mode,
                    "scopeDirectory": self.config.scope_directory,
                    "streamMode": self.config.stream_mode,
                    "config": self.config.to_dict(),
                }
            )
            endpoint = self._resolve_endpoint()
            if endpoint is None:
                self._emit_undecidable(self.now(), "kernel endpoint unresolved at startup")
            if self.config.stream_mode:
                self._start_stream()
            while not self._stop_requested:
                if self.config.deadline_s and (self.now() - self._started_at_ms) >= self.config.deadline_s * 1000:
                    self._stop_reason = "deadline_s=%s" % self.config.deadline_s
                    break
                if self.config.max_iterations and iterations >= self.config.max_iterations:
                    self._stop_reason = "max_iterations=%d" % self.config.max_iterations
                    break
                try:
                    self.tick()
                except KeyboardInterrupt:
                    raise
                except Exception as exc:  # noqa: BLE001 —— 单 tick 可恢复错误不崩进程
                    self.stats["tick_errors"] += 1
                    error_key = "%s: %s" % (type(exc).__name__, exc)
                    allowed, suppressed = self._allow_degrade_event(
                        "tick_error", error_key, self.now()
                    )
                    if allowed:
                        self.log("tick error: %s: %s" % (type(exc).__name__, exc))
                        payload: Dict[str, Any] = {
                            "kind": "tick_error",
                            "errorType": type(exc).__name__,
                            "error": str(exc),
                            "note": "recoverable tick error swallowed; guard continues",
                        }
                        if suppressed:
                            payload["suppressedSinceLast"] = suppressed
                            payload["aggregated"] = True
                        self.emit(payload)
                    else:
                        self.stats["tick_error_events_suppressed"] += 1
                    try:
                        self._write_heartbeat(
                            self.now(),
                            "degraded",
                            {
                                "lastTickError": "%s: %s" % (type(exc).__name__, exc)
                            },
                        )
                    except Exception:
                        pass
                iterations += 1
                if self._stop_requested:
                    break
                self.clock.sleep(self.config.tick_ms / 1000.0)
        except KeyboardInterrupt:
            self._stop_reason = "keyboard_interrupt"
        finally:
            try:
                self._persist_state()
            except Exception:
                pass
            self._stop_stream()
            self._write_heartbeat(self.now(), "stopped", {"stopReason": self._stop_reason})
            self.emit(
                {
                    "kind": "stopped",
                    "reason": self._stop_reason,
                    "iterations": iterations,
                    "stats": dict(self.stats),
                }
            )
            self._release_pidfile()
        if self._stop_reason and self._stop_reason.startswith("resource_guard:"):
            return 5
        return 0

    # -- pidfile / freshness ---------------------------------------------

    def _pidfile_owner_is_live_guard(self, record: Mapping[str, Any]) -> bool:
        """True only if the recorded PID is a *live, fresh* guard we own.

        A bare ``pid_alive`` is unsafe: PIDs get reused by unrelated processes
        (e.g. Weixin), which would block startup forever. We require the live
        PID to match a fresh heartbeat owned by that same PID. If the heartbeat
        belongs to a different PID (stale leftover from a prior run) the
        pidfile's own recency is the tie-breaker: a recently started pidfile
        still owns the slot (startup race before its first heartbeat), while an
        old pidfile means PID reuse and allows takeover (G1/R-F02).
        """
        pid = _int_or_none(record.get("pid"))
        if pid is None or not pid_alive(pid):
            return False
        started = _int_or_none(record.get("startedAtMs"))
        recent_owner = (
            started is not None
            and (self.now() - started) <= max(int(self.config.tick_ms) * 4, 5_000)
        )
        # Cross-check pidfile identity against our heartbeat path: only a pidfile
        # written by this guard kind/instance may claim the recent-owner window
        # (legacy/foreign minimal pidfiles still fall back to heartbeat matching).
        recorded_hb = record.get("heartbeatPath")
        identity_matches = (
            isinstance(recorded_hb, str)
            and bool(recorded_hb.strip())
            and _norm_path(recorded_hb) == _norm_path(self.config.heartbeat_path)
        )
        heartbeat = read_json(self.config.heartbeat_path)
        if heartbeat:
            hb_pid = _int_or_none(heartbeat.get("pid"))
            as_of = _int_or_none(heartbeat.get("asOfMs"))
            if hb_pid == pid and as_of is not None:
                limit = int(self.config.tick_ms) * int(self.config.stale_factor)
                return (self.now() - as_of) <= limit
            # Different PID heartbeat (or malformed same-pid heartbeat):
            # only a recently started own-identity pidfile may claim the live-owner window.
            return recent_owner and identity_matches
        return recent_owner

    def _acquire_pidfile(self) -> bool:
        existing = read_json(self.config.pidfile_path)
        if existing and self._pidfile_owner_is_live_guard(existing):
            return False
        atomic_write_json(
            self.config.pidfile_path,
            {
                "schemaVersion": SCHEMA_VERSION,
                "kind": "f34d_hang_guard_pidfile",
                "pid": os.getpid(),
                "startedAtMs": self.now(),
                "startedAt": _iso_now(self.now()),
                "eventsPath": self.config.events_path,
                "heartbeatPath": self.config.heartbeat_path,
            },
        )
        self._restore_state()
        return True

    def _release_pidfile(self) -> None:
        existing = read_json(self.config.pidfile_path)
        if existing and _int_or_none(existing.get("pid")) == os.getpid():
            try:
                os.remove(self.config.pidfile_path)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# freshness 协议（外部守护可调用）
# ---------------------------------------------------------------------------


def check_freshness(
    heartbeat_path: str,
    *,
    tick_ms: int = DEFAULT_TICK_MS,
    stale_factor: int = DEFAULT_STALE_FACTOR,
    at_ms: Optional[int] = None,
    pid: Optional[int] = None,
) -> Dict[str, Any]:
    at_ms = now_ms() if at_ms is None else int(at_ms)
    heartbeat = read_json(heartbeat_path)
    if not heartbeat:
        return {
            "state": "blind",
            "reason": "heartbeat missing/unreadable",
            "heartbeatPath": heartbeat_path,
            "atMs": at_ms,
        }
    as_of = _int_or_none(heartbeat.get("asOfMs"))
    age = at_ms - as_of if as_of is not None else None
    limit = int(tick_ms) * int(stale_factor)
    alive = pid_alive(pid if pid is not None else heartbeat.get("pid"))
    if as_of is None:
        state = "blind"
        reason = "heartbeat asOfMs missing"
    elif age is None or age > limit:
        state = "blind"
        reason = "now-asOf=%sms > %dx%sms (detector self-death / blindness)" % (age, stale_factor, tick_ms)
    elif not alive:
        state = "blind"
        reason = "heartbeat pid is not alive"
    elif str(heartbeat.get("state") or "") in {"stopped"}:
        state = "blind"
        reason = "detector reported stopped"
    else:
        state = "fresh"
        reason = "now-asOf=%sms <= %sms" % (age, limit)
    return {
        "state": state,
        "reason": reason,
        "heartbeatPath": heartbeat_path,
        "atMs": at_ms,
        "asOfMs": as_of,
        "ageMs": age,
        "limitMs": limit,
        "pidAlive": alive,
        "heartbeat": heartbeat,
        "policy": "blind must never be reported as 'no anomaly' (B0 §5.2)",
    }


# ---------------------------------------------------------------------------
# 资源探针
# ---------------------------------------------------------------------------


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def system_avail_mb() -> Optional[int]:
    if os.name != "nt":
        try:
            with open("/proc/meminfo", "r", encoding="utf-8") as handle:
                for line in handle:
                    if line.startswith("MemAvailable:"):
                        return int(line.split()[1]) // 1024
        except OSError:
            return None
        return None
    try:
        status = _MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return int(status.ullAvailPhys // (1024 * 1024))
    except Exception:
        return None


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def current_rss_mb(pid: Optional[int] = None) -> Optional[int]:
    pid = os.getpid() if pid is None else int(pid)
    if os.name != "nt":
        try:
            with open("/proc/%d/status" % pid, "r", encoding="utf-8") as handle:
                for line in handle:
                    if line.startswith("VmRSS:"):
                        return int(line.split()[1]) // 1024
        except OSError:
            return None
        return None
    try:
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        kernel32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return None
        try:
            counters = _PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
            if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                return None
            return int(counters.WorkingSetSize // (1024 * 1024))
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="F34-D external hang guard for delegated subagent sessions (dry-run capable)."
    )
    parser.add_argument("--lease", default=DEFAULT_LEASE_PATH)
    parser.add_argument("--events", default=DEFAULT_EVENTS_PATH)
    parser.add_argument("--heartbeat", default=DEFAULT_HEARTBEAT_PATH)
    parser.add_argument("--pidfile", default=DEFAULT_PIDFILE_PATH)
    parser.add_argument("--log", default=DEFAULT_LOG_PATH)
    parser.add_argument("--event-path", default="/api/event")
    parser.add_argument("--subagent-limits", default=None,
                        help="subagent_limits 契约路径（缺省读 public/config_template）")
    parser.add_argument("--window-ms", type=int, default=DEFAULT_WINDOW_MS)
    parser.add_argument("--tick-ms", type=int, default=DEFAULT_TICK_MS)
    # None = 未显式指定 → 从 subagent_limits.timeouts 读取（f34 G-5）。
    parser.add_argument("--grace-ms", type=int, default=None)
    parser.add_argument("--confirm-ms", type=int, default=None)
    parser.add_argument("--stale-factor", type=int, default=DEFAULT_STALE_FACTOR)
    parser.add_argument("--request-timeout", type=float, default=2.0)
    parser.add_argument("--sse-read-timeout", type=float, default=DEFAULT_SSE_READ_TIMEOUT_S)
    parser.add_argument("--canonical-port", type=int, default=CANONICAL_PORT)
    parser.add_argument(
        "--kernel-protocol",
        choices=["auto", "opencode", "prokaryon"],
        default="auto",
        help="kernel HTTP contract: auto-detect (default) / opencode-compat / prokaryon",
    )
    parser.add_argument("--root-mode", choices=["strict", "never"], default="strict")
    parser.add_argument("--root-strict-windows", type=int, default=3)
    parser.add_argument("--max-root-attempts", type=int, default=DEFAULT_MAX_ROOT_ATTEMPTS)
    parser.add_argument(
        "--no-root-strict-restart-fast-path",
        dest="root_strict_restart_fast_path",
        action="store_false",
        default=True,
        help="disable GAP-06 restart fast path (root strict skips re-warm-up only when inventory complete + stream ready)",
    )
    parser.add_argument("--long-active-alert-ms", type=int, default=1_800_000)
    parser.add_argument("--scope-directory", default=WORKSPACE_ROOT)
    parser.add_argument("--scope-project-id", default=None)
    parser.add_argument("--root-session-id", default=None)
    parser.add_argument("--max-sessions", type=int, default=4096)
    parser.add_argument("--max-iterations", type=int, default=0)
    parser.add_argument("--deadline-s", type=float, default=0.0)
    parser.add_argument("--max-window-resolves-per-tick", type=int, default=20)
    parser.add_argument(
        "--state",
        default=None,
        help="guard cross-tick state file (default: <events dir>/guard_state.json)",
    )
    parser.add_argument(
        "--inventory-refresh-ms",
        type=int,
        default=DEFAULT_INVENTORY_REFRESH_MS,
        help="full /session inventory refresh interval (status still every tick)",
    )
    parser.add_argument(
        "--max-response-bytes",
        type=int,
        default=DEFAULT_MAX_RESPONSE_BYTES,
        help="hard cap for any single kernel HTTP response body",
    )
    parser.add_argument(
        "--incomplete-read-retries",
        type=int,
        default=DEFAULT_INCOMPLETE_READ_RETRIES,
        help="bounded GET retries on IncompleteRead (messages never retried)",
    )
    parser.add_argument("--rss-limit-mb", type=int, default=1_024)
    parser.add_argument("--min-avail-mb", type=int, default=DEFAULT_MIN_AVAIL_MB)
    parser.add_argument("--no-stream", action="store_true", help="disable SSE (diagnostics only)")
    parser.add_argument("--allow-missing-stream", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--once", action="store_true", help="single bounded tick (then exit)")
    parser.add_argument("--warmup-ms", type=int, default=2_000, help="SSE warm-up before --once tick")
    parser.add_argument("--check-freshness", action="store_true")
    parser.add_argument("--json", action="store_true", help="machine-readable output for --check-freshness")
    return parser


def _resolve_timeout_ms(
    cli_value: Optional[int], key: str, contract_values: Dict[str, int]
) -> int:
    if cli_value is not None:
        return _validate_timeout_ms(key, cli_value)
    return _validate_timeout_ms(key, contract_values[key])


def config_from_args(args: argparse.Namespace) -> Config:
    contract_values = None
    if args.grace_ms is None or args.confirm_ms is None:
        contract_values = load_subagent_timeout_defaults(
            getattr(args, "subagent_limits", None)
        )
    grace_ms = _resolve_timeout_ms(args.grace_ms, "graceMs", contract_values or {})
    confirm_ms = _resolve_timeout_ms(args.confirm_ms, "confirmMs", contract_values or {})
    return Config(
        lease_path=args.lease,
        event_path=args.event_path,
        events_path=args.events,
        heartbeat_path=args.heartbeat,
        pidfile_path=args.pidfile,
        log_path=args.log,
        subagent_limits_path=getattr(args, "subagent_limits", None),
        window_ms=args.window_ms,
        tick_ms=args.tick_ms,
        grace_ms=grace_ms,
        confirm_ms=confirm_ms,
        stale_factor=args.stale_factor,
        request_timeout_s=args.request_timeout,
        sse_read_timeout_s=args.sse_read_timeout,
        canonical_port=args.canonical_port,
        kernel_protocol=getattr(args, "kernel_protocol", "auto"),
        root_mode=args.root_mode,
        root_strict_windows=args.root_strict_windows,
        max_root_attempts=args.max_root_attempts,
        root_strict_restart_fast_path=bool(
            getattr(args, "root_strict_restart_fast_path", True)
        ),
        long_active_alert_ms=args.long_active_alert_ms,
        long_active_alert_repeat_ms=max(args.long_active_alert_ms // 2, args.window_ms),
        scope_directory=args.scope_directory or None,
        scope_project_id=args.scope_project_id,
        root_session_id=args.root_session_id,
        max_sessions=args.max_sessions,
        max_iterations=args.max_iterations,
        deadline_s=args.deadline_s,
        max_window_resolves_per_tick=args.max_window_resolves_per_tick,
        rss_limit_mb=args.rss_limit_mb,
        min_avail_mb=args.min_avail_mb,
        stream_mode=not args.no_stream,
        require_stream=not args.allow_missing_stream,
        dry_run=args.dry_run,
        state_path=(
            getattr(args, "state", None)
            or os.environ.get("EUREKA_F34_GUARD_STATE_PATH")
            or os.environ.get("EUREKA_F34_STATE_PATH")
            or None
        ),
        inventory_refresh_ms=getattr(
            args, "inventory_refresh_ms", DEFAULT_INVENTORY_REFRESH_MS
        ),
        max_response_bytes=getattr(
            args, "max_response_bytes", DEFAULT_MAX_RESPONSE_BYTES
        ),
        incomplete_read_retries=getattr(
            args, "incomplete_read_retries", DEFAULT_INCOMPLETE_READ_RETRIES
        ),
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    config = config_from_args(args)

    if args.check_freshness:
        result = check_freshness(
            config.heartbeat_path, tick_ms=config.tick_ms, stale_factor=config.stale_factor
        )
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("%s: %s" % (result["state"], result["reason"]))
        return 0 if result["state"] == "fresh" else 2

    guard = HangGuard(config)
    if args.once:
        guard._started_at_ms = guard.now()
        if not guard._acquire_pidfile():
            print("another f34 hang guard is already running (pidfile=%s)" % config.pidfile_path)
            return 3
        endpoint = guard._resolve_endpoint()
        if endpoint and config.stream_mode:
            guard._start_stream()
        if config.stream_mode and args.warmup_ms > 0:
            guard.clock.sleep(args.warmup_ms / 1000.0)
        try:
            guard.tick()
        finally:
            guard._stop_stream()
            guard._write_heartbeat(guard.now(), "stopped", {"stopReason": "once"})
            guard._release_pidfile()
        return 0
    return guard.run()


if __name__ == "__main__":
    sys.exit(main())
