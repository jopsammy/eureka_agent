# -*- coding: utf-8 -*-
"""通信健康面（CommHealth）——每通道独立健康信号 + 旁路采样 + 四态状态机。

P1 / Wave A foundation（2026-12-12）。上位设计与拓扑见
`.trae/documents/20261212_模块0_通信鲁棒性_四点修复设计与拓扑.md` §二 P1；
本档变更记录见 `.trae/documents/20261212_模块0_通信健康面_foundation.md`。

问题背景（四次事故的同一系统性缺陷）
----------------------------------
核没崩，但各平面间通信在「活但慢 / 不可观测」时被当作「死」：观测通道与被观测
通道重合（用核 HTTP 观测核 HTTP 是否健康），导致核变慢时 F34 起搏 / cherry 看护 /
守护全瞎。本模块把「通信健康」立为一等公民：每个进程间通道（cherry↔桥、桥↔核、
F34↔核、SSE、守护↔核）拥有**独立**健康信号，由**旁路采样**（消费者侧或独立探针
侧）产生，供 P3（slow=unknown 止血）与 P4（恢复与观测解耦）消费。

核心纪律（承重，不得违反）
------------------------
1. **旁路采样**：健康信号由各侧采样器 push 上报，注册表只做缓存聚合。
   `healthz_block()` 是**纯缓存读**——绝不触发同步探测（否则重蹈「观测=故障通道」）。
2. **慢/不可观测 ≠ 死**：`slow` / `unknown` 绝不因沉默或超时而升级为 `dead`。
   `dead` 只认**独立死亡证据**（显式进程退出登记，或连续 N 次连接拒绝且对端进程
   确认不存在）。
3. **阈值单点**：全部阈值 + `threshold_version` 集中在本文件，env `EUREKA_COMM_HEALTH_*`
   可覆盖，其它文件不得就地写常量。

健康信号 schema（每通道一条；契约化另开 Geos/s0601，见未闭合项）
--------------------------------------------------------------
``{channel_id, peer, rtt_ms, success_rate, write_block_ms, last_ok_ms,
   state∈{healthy,slow,unknown,dead}, reason, sampled_at_ms, threshold_version}``
另附透明字段 `window_ms` / `sample_count`。

采样接入协议
-----------
- 消费者/探针侧 `register_sampler(channel_id, sampler)` 登记采样器
  （``sampler() -> SampleResult``，须自带超时、非阻塞）。
- 由消费方**自己的节奏线程**调用 `collect_once()`——**严禁 healthz / 读面调用**。
- 也可直接 push：`report(...)` / `report_rtt(...)` / `report_unobservable(...)` /
  `report_death(...)` / `report_peer_alive(...)`。

本模块**只依赖标准库**，不 import 任何桥/适配层/其它模块内部实现（跨模块边界豁免）。
"""

from __future__ import annotations

import os
import sys
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Deque, Dict, List, Optional, Tuple

# 模块17 公开契约消费（transport 映射/校验；经 anyaforger_public 公开入口）。
_M17_MODULE_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "模块17_anyaforger-system")
)
if _M17_MODULE_DIR not in sys.path:
    sys.path.insert(0, _M17_MODULE_DIR)
try:
    from anyaforger_public import (  # type: ignore[import-not-found]
        AnyAForgerProvider,
        create_provider,
        map_transport_health,
    )
    _M17_IMPORT_ERROR: Optional[str] = None
except Exception as _anya_import_exc:  # pragma: no cover - 安全退化
    AnyAForgerProvider = object  # type: ignore[misc,assignment]
    create_provider = None
    map_transport_health = None
    _M17_IMPORT_ERROR = f"{type(_anya_import_exc).__name__}: {_anya_import_exc}"

__all__ = [
    # 阈值常量
    "THRESHOLD_VERSION",
    "SLOW_RTT_MS",
    "SLOW_WRITE_BLOCK_MS",
    "RATE_WINDOW_MS",
    "HEALTHY_SUCCESS_RATE",
    "UNKNOWN_AFTER_MS",
    "DEAD_REFUSAL_THRESHOLD",
    "DEFAULT_SAMPLE_INTERVAL_MS",
    # 通道
    "CANONICAL_CHANNELS",
    "CANONICAL_CHANNEL_IDS",
    # TransportHealth 轴（§二 2.1 冻结映射）
    "TRANSPORT_HEALTH_VALUES",
    "TRANSPORT_HEALTH_MAP",
    "map_comm_state_to_transport",
    "transport_health_view",
    # 数据类型
    "SampleResult",
    "Registry",
    # canonical 通道与桩
    "make_sampler_stub",
    "is_stub_sampler",
    "install_stub_samplers",
    "wire_samplers",
    "unwired_channels",
    "collect_interval_ms",
    # 全局注册表 + 便捷函数
    "get_registry",
    "reset",
    "register_channel",
    "register_sampler",
    "report",
    "report_rtt",
    "report_unobservable",
    "report_death",
    "report_peer_alive",
    "collect_once",
    "snapshot",
    "healthz_block",
]


# =========================================================================
# 一、阈值单点（threshold_version + 常量集中）
# =========================================================================
#
# 标定依据（popper-sword-coding「窗口常量标定纪律」：N = 底噪来源 × 安全系数）：
#
# 性能底噪来源 = AGENTS.md §六 R18 性能基线（2026-12-10，n=21）：
#   核 HTTP root 往返 p50 811.4ms / p95 976.0ms；child p50 209.8ms / p95 2049.1ms；
#   旧核同新桥 root p50 993.5ms / p95 1144.8ms。
#   历史事故：核 /session/status 单次曾排队 1.3–13.4s（桥槽位饥饿）。
#
# SLOW_RTT_MS = 3000：
#   正常 p95（root 976ms / child 2049ms）之上仍留 ~1.5× 余量；即「rtt 持续 >3s」
#   才判 slow，常规波动不会误报。低于 8s status 硬超时（BRIDGE_SESSION_STATUS_TIMEOUT_S）
#   ——slow 是「可通但慢」的中间态，须早于判死/超时点出现。
# SLOW_WRITE_BLOCK_MS = 1000：
#   P2 根因是 `_send_json` 无写超时导致写阻塞；本地 loopback 写阻塞 >1s 即病理性
#   停滞信号（正常本地写 ms 级）。
# HEALTHY_SUCCESS_RATE = 0.8：窗口成功率 >=80% 视为健康；0<sr<0.8 为 slow。
# UNKNOWN_AFTER_MS = 5000 = DEFAULT_SAMPLE_INTERVAL_MS(1000) × 5：
#   以 ~1s 采样节奏计，连续 5 个周期无任何上报 → 不可观测（unknown，非死）。
# DEAD_REFUSAL_THRESHOLD = 3：连续 3 次连接拒绝 **且** 对端进程确认不存在 → dead
#   （单次拒绝属瞬时，须连续且配合进程缺席这一独立证据）。
# RATE_WINDOW_MS = 10000：success_rate 统计窗口（10s，覆盖 10 个采样周期）。
#
# env 覆盖：统一前缀 EUREKA_COMM_HEALTH_；非法值回退缺省（不 raise）。
THRESHOLD_VERSION: str = "comm-health/1"


def _env_float(default: float, *names: str) -> float:
    for name in names:
        raw = os.environ.get(name)
        if raw is None:
            continue
        try:
            return float(raw)
        except ValueError:
            return default
    return default


def _env_int(default: int, *names: str) -> int:
    for name in names:
        raw = os.environ.get(name)
        if raw is None:
            continue
        try:
            return int(raw)
        except ValueError:
            return default
    return default


SLOW_RTT_MS: float = _env_float(3000.0, "EUREKA_COMM_HEALTH_SLOW_RTT_MS")
SLOW_WRITE_BLOCK_MS: float = _env_float(1000.0, "EUREKA_COMM_HEALTH_SLOW_WRITE_BLOCK_MS")
RATE_WINDOW_MS: int = _env_int(10000, "EUREKA_COMM_HEALTH_RATE_WINDOW_MS")
HEALTHY_SUCCESS_RATE: float = _env_float(0.8, "EUREKA_COMM_HEALTH_HEALTHY_SUCCESS_RATE")
DEFAULT_SAMPLE_INTERVAL_MS: int = _env_int(1000, "EUREKA_COMM_HEALTH_SAMPLE_INTERVAL_MS")
UNKNOWN_AFTER_MS: int = _env_int(
    5 * DEFAULT_SAMPLE_INTERVAL_MS, "EUREKA_COMM_HEALTH_UNKNOWN_AFTER_MS"
)
DEAD_REFUSAL_THRESHOLD: int = _env_int(3, "EUREKA_COMM_HEALTH_DEAD_REFUSAL_THRESHOLD")

_STATE_HEALTHY = "healthy"
_STATE_SLOW = "slow"
_STATE_UNKNOWN = "unknown"
_STATE_DEAD = "dead"

_VALID_STATES = frozenset({_STATE_HEALTHY, _STATE_SLOW, _STATE_UNKNOWN, _STATE_DEAD})

_M17_PROVIDER_LOCK = threading.RLock()
_M17_TRANSPORT_PROVIDER: Optional[AnyAForgerProvider] = None
_M17_PROVIDER_SOURCE = "uninitialized"


def init_transport_provider(
    provider: Optional[AnyAForgerProvider] = None,
) -> Optional[AnyAForgerProvider]:
    """构造/注入模块17 provider（公开工厂 create_provider；不可用则安全退化）。"""
    global _M17_TRANSPORT_PROVIDER, _M17_PROVIDER_SOURCE
    with _M17_PROVIDER_LOCK:
        if provider is not None:
            _M17_TRANSPORT_PROVIDER = provider
            _M17_PROVIDER_SOURCE = "injected"
            return provider
        if create_provider is None:
            _M17_TRANSPORT_PROVIDER = None
            _M17_PROVIDER_SOURCE = "import_unavailable"
            return None
        try:
            _M17_TRANSPORT_PROVIDER = create_provider(
                {"transport_channel": "bridge_to_kernel"}
            )
            _M17_PROVIDER_SOURCE = "create_provider"
        except Exception as exc:  # noqa: BLE001
            _M17_TRANSPORT_PROVIDER = None
            _M17_PROVIDER_SOURCE = f"create_provider_failed:{type(exc).__name__}"
        return _M17_TRANSPORT_PROVIDER


def get_transport_provider() -> Optional[AnyAForgerProvider]:
    provider = _M17_TRANSPORT_PROVIDER
    if provider is not None:
        return provider
    return init_transport_provider()


init_transport_provider()


# =========================================================================
# 二、canonical 五通道
# =========================================================================
# P1 目标通道（design doc §二 P1）：每通道一条独立健康信号。
# (channel_id, peer 描述)。P3/P4 按 channel_id 读对应健康信号。
CANONICAL_CHANNELS: Tuple[Tuple[str, str], ...] = (
    ("cherry_to_bridge", "cherry-renderer<->u0-bridge"),
    ("bridge_to_kernel", "u0-bridge<->prokaryon-kernel"),
    ("f34_to_kernel", "f34-guard<->prokaryon-kernel"),
    ("sse", "bridge-sse<->kernel-event-stream"),
    ("guardian_to_kernel", "kernel-guardian<->prokaryon-kernel"),
)

CANONICAL_CHANNEL_IDS: Tuple[str, ...] = tuple(cid for cid, _ in CANONICAL_CHANNELS)


# =========================================================================
# 二·五、TransportHealth 轴（模块17 §二 2.1 冻结枚举 + 确定性映射）
# =========================================================================
# 上位设计：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`
#   §二 2.1 轴 A（TransportHealth 每通道冻结枚举）、§八 #0、§九 INV-3。
#
# 双轴正交（承重）：TransportHealth（通道可观测性）与 SessionLifecycle（run 生命周期）
#   是**两个不同对象**；传输事件只能影响本轴，永不写 SessionLifecycle 终态（INV-3）。
#
# 确定性映射（冻结，§二 2.1）：
#   healthy → normal                （可达且及时）
#   slow    → reconnecting          （可达但降级 / 瞬态失败有界重试中，主动恢复）
#   unknown → abnormal              （不可观测 / 采样过期，**无独立死亡证据**）
#   dead    → disconnected_confirmed（仅独立死亡证据）
#
# 不变式：
#   A1 `unknown≠dead`：unknown 只映射 abnormal，**永不**直接映射 disconnected_confirmed；
#      升级到 disconnected_confirmed 只能经 comm 四态机里的**独立死亡证据**（dead）。
#   INV-3 transport-never-terminal：TransportHealth 值域与生命周期终态值域互斥。
TRANSPORT_HEALTH_NORMAL = "normal"
TRANSPORT_HEALTH_RECONNECTING = "reconnecting"
TRANSPORT_HEALTH_ABNORMAL = "abnormal"
TRANSPORT_HEALTH_DISCONNECTED_CONFIRMED = "disconnected_confirmed"

TRANSPORT_HEALTH_VALUES = frozenset({
    TRANSPORT_HEALTH_NORMAL,
    TRANSPORT_HEALTH_RECONNECTING,
    TRANSPORT_HEALTH_ABNORMAL,
    TRANSPORT_HEALTH_DISCONNECTED_CONFIRMED,
})

TRANSPORT_HEALTH_MAP: Dict[str, str] = {
    _STATE_HEALTHY: TRANSPORT_HEALTH_NORMAL,
    _STATE_SLOW: TRANSPORT_HEALTH_RECONNECTING,
    _STATE_UNKNOWN: TRANSPORT_HEALTH_ABNORMAL,
    _STATE_DEAD: TRANSPORT_HEALTH_DISCONNECTED_CONFIRMED,
}

# --- A3：映射必须覆盖全部 comm 四态，且一态一值（确定性、无歧义）---
assert set(TRANSPORT_HEALTH_MAP) == set(_VALID_STATES), (
    "A3: TransportHealth 映射必须覆盖全部 comm 四态"
)
assert set(TRANSPORT_HEALTH_MAP.values()) == set(TRANSPORT_HEALTH_VALUES), (
    "映射值域须恰好等于 TransportHealth 四值"
)
# --- A1：unknown ≠ dead —— 不可观测绝不映射为确认断开 ---
assert TRANSPORT_HEALTH_MAP[_STATE_UNKNOWN] == TRANSPORT_HEALTH_ABNORMAL
assert TRANSPORT_HEALTH_MAP[_STATE_UNKNOWN] != TRANSPORT_HEALTH_DISCONNECTED_CONFIRMED
# --- INV-3：传输值域与生命周期终态互斥（传输永不写终态）---
assert not (TRANSPORT_HEALTH_VALUES & {"completed", "failed", "interrupted"}), (
    "INV-3: TransportHealth 不得含生命周期终态值"
)


def map_comm_state_to_transport(state: str) -> str:
    """comm 四态 → TransportHealth 四值**确定性映射**（§二 2.1 冻结）。

    A1 承重：``unknown`` → ``abnormal``，**绝不** → ``disconnected_confirmed``。
    未知输入（越域）保守归 ``abnormal``——宁可少判死，不可误判死。
    """
    mapped = TRANSPORT_HEALTH_MAP.get(state)
    if mapped is None:
        # 越域输入：保守归 abnormal（可观测性不足），永不归 disconnected_confirmed。
        return TRANSPORT_HEALTH_ABNORMAL
    assert mapped != TRANSPORT_HEALTH_DISCONNECTED_CONFIRMED or state == _STATE_DEAD, (
        "A1: 只有 comm dead 才能映射 disconnected_confirmed"
    )
    return mapped


# =========================================================================
# 三、数据类型
# =========================================================================


@dataclass
class SampleResult:
    """一次旁路采样的结果（sampler 返回；须自带超时、非阻塞）。

    - ``ok``：本次交换是否成功（成功计入 success_rate 正例）。
    - ``rtt_ms``：往返时延（ms）；``None`` = 无法测量（→ unknown，不判死）。
    - ``write_block_ms``：本次写阻塞耗时（ms）；超阈 → slow。
    - ``refusal``：是否为连接被拒（计入 refusal_streak；配合 peer 缺席可判 dead）。
    - ``peer_alive``：对端进程存活证据（True/False/None=未知）；单独不判死，
      须与 refusal_streak 组合。
    - ``error``：诊断字符串（可选）。
    """

    ok: bool
    rtt_ms: Optional[float] = None
    write_block_ms: Optional[float] = None
    refusal: bool = False
    peer_alive: Optional[bool] = None
    error: Optional[str] = None


@dataclass
class _SampleRecord:
    ts_ms: int
    ok: bool
    rtt_ms: Optional[float]


@dataclass
class _ChannelRecord:
    channel_id: str
    peer: str = ""
    samples: Deque[_SampleRecord] = field(default_factory=lambda: deque(maxlen=1024))
    last_report_ms: Optional[int] = None
    last_ok_ms: Optional[int] = None
    last_rtt_ms: Optional[float] = None
    last_write_block_ms: Optional[float] = None
    last_unobservable_ms: Optional[int] = None
    last_unobservable_reason: Optional[str] = None
    refusal_streak: int = 0
    peer_alive: Optional[bool] = None
    death_evidence: Optional[str] = None


# =========================================================================
# 四、状态机（核心：慢/不可观测 ≠ 死）
# =========================================================================


def _success_rate(rec: _ChannelRecord, now_ms: int) -> Optional[float]:
    """RATE_WINDOW_MS 窗口内成功比例 [0,1]；窗口内无样本 → None。"""
    cutoff = now_ms - RATE_WINDOW_MS
    window = [s for s in rec.samples if s.ts_ms >= cutoff]
    if not window:
        return None
    ok = sum(1 for s in window if s.ok)
    return ok / float(len(window))


def _compute_state(rec: _ChannelRecord, now_ms: int) -> Tuple[str, str]:
    """四态判定入口（返回 ``(state, reason)``）。

    判定优先级（承重，慢/不可观测 ≠ 死）：
      1. dead —— **仅独立死亡证据**：显式死亡登记，或连续 N 次连接拒绝**且**对端
         进程确认不存在（``peer_alive is False``）。沉默/超时不产生 dead。
      2. unknown —— 无采样 / 采样过期 / 最近一次尝试不可测 / 窗口内零成功但无死亡证据。
      3. slow —— 可达但 rtt 超阈 / 写阻塞超阈 / 成功率低于健康阈。
      4. healthy —— 上述皆否。
    """
    # --- 1. 独立死亡证据（唯一判死入口） ---
    if rec.death_evidence:
        return _STATE_DEAD, f"death_evidence:{rec.death_evidence}"
    if rec.peer_alive is False and rec.refusal_streak >= DEAD_REFUSAL_THRESHOLD:
        return _STATE_DEAD, f"peer_absent_after_{rec.refusal_streak}_refusals"

    # --- 2. unknown：可观测性不足，但无死亡证据 ---
    last = rec.last_report_ms
    if last is None:
        return _STATE_UNKNOWN, "no_sample_yet"
    if now_ms - last > UNKNOWN_AFTER_MS:
        return _STATE_UNKNOWN, f"stale:{now_ms - last}ms>{UNKNOWN_AFTER_MS}ms"
    if rec.last_unobservable_ms is not None and (
        rec.last_ok_ms is None or rec.last_unobservable_ms >= rec.last_ok_ms
    ):
        return _STATE_UNKNOWN, rec.last_unobservable_reason or "unobservable"
    sr = _success_rate(rec, now_ms)
    if sr is not None and sr <= 0.0:
        # 窗口内尝试全部失败但无对端缺席/死亡证据 → 无法确认死活 → unknown（非死）
        return _STATE_UNKNOWN, "no_success_in_window"

    # --- 3. slow：可达但降级 ---
    slow_reasons: List[str] = []
    if rec.last_rtt_ms is not None and rec.last_rtt_ms > SLOW_RTT_MS:
        slow_reasons.append(f"rtt={rec.last_rtt_ms:.0f}ms>{SLOW_RTT_MS:.0f}ms")
    if (
        rec.last_write_block_ms is not None
        and rec.last_write_block_ms > SLOW_WRITE_BLOCK_MS
    ):
        slow_reasons.append(
            f"write_block={rec.last_write_block_ms:.0f}ms>{SLOW_WRITE_BLOCK_MS:.0f}ms"
        )
    if sr is not None and sr < HEALTHY_SUCCESS_RATE:
        slow_reasons.append(f"success_rate={sr:.2f}<{HEALTHY_SUCCESS_RATE}")
    if slow_reasons:
        return _STATE_SLOW, ";".join(slow_reasons)

    # --- 4. healthy ---
    return _STATE_HEALTHY, "ok"


# =========================================================================
# 五、注册表（线程安全）
# =========================================================================


class Registry:
    """通道健康注册表：注册通道 / 采样上报 / 快照 / healthz 读面。

    线程安全：全部读写经 ``RLock``；``collect_once`` 调用采样器时**不持锁**
    （采样器可能耗时，旁路纪律：观测不阻塞注册表）。
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._channels: Dict[str, _ChannelRecord] = {}
        self._samplers: Dict[str, Callable[[], SampleResult]] = {}
        # 采样器调用计数：仅由 collect_once 递增；供 A2（healthz 纯缓存读）机判取证。
        self._sampler_invocations = 0

    # -- 通道注册 ---------------------------------------------------------
    def register_channel(self, channel_id: str, peer: str = "") -> None:
        with self._lock:
            rec = self._channels.get(channel_id)
            if rec is None:
                self._channels[channel_id] = _ChannelRecord(channel_id, peer)
            elif peer:
                rec.peer = peer

    def register_sampler(
        self, channel_id: str, sampler: Callable[[], SampleResult]
    ) -> None:
        with self._lock:
            self._ensure(channel_id)
            self._samplers[channel_id] = sampler

    # -- 采样上报 ---------------------------------------------------------
    def report(
        self,
        channel_id: str,
        *,
        ok: bool,
        rtt_ms: Optional[float] = None,
        write_block_ms: Optional[float] = None,
        refusal: bool = False,
        at_ms: Optional[int] = None,
    ) -> None:
        at = _ts(at_ms)
        with self._lock:
            rec = self._ensure(channel_id)
            rec.samples.append(_SampleRecord(at, bool(ok), rtt_ms))
            rec.last_report_ms = at
            if write_block_ms is not None:
                rec.last_write_block_ms = float(write_block_ms)
            if ok:
                rec.last_ok_ms = at
                rec.refusal_streak = 0
                if rtt_ms is not None:
                    rec.last_rtt_ms = float(rtt_ms)
            else:
                if refusal:
                    rec.refusal_streak += 1
                if rtt_ms is not None:
                    rec.last_rtt_ms = float(rtt_ms)

    def report_rtt(
        self,
        channel_id: str,
        rtt_ms: Optional[float],
        *,
        ok: bool = True,
        write_block_ms: Optional[float] = None,
        at_ms: Optional[int] = None,
    ) -> None:
        self.report(
            channel_id, ok=ok, rtt_ms=rtt_ms,
            write_block_ms=write_block_ms, at_ms=at_ms,
        )

    def report_unobservable(
        self, channel_id: str, reason: str, at_ms: Optional[int] = None
    ) -> None:
        """采样不可测（超时 / 采样器异常 / 无返回）——记不可观测，绝不判死。"""
        at = _ts(at_ms)
        with self._lock:
            rec = self._ensure(channel_id)
            rec.samples.append(_SampleRecord(at, False, None))
            rec.last_report_ms = at
            rec.last_unobservable_ms = at
            rec.last_unobservable_reason = reason

    def report_death(
        self, channel_id: str, reason: str, at_ms: Optional[int] = None
    ) -> None:
        """登记独立死亡证据（进程退出等）——唯一显式判死入口之一。"""
        at = _ts(at_ms)
        with self._lock:
            rec = self._ensure(channel_id)
            rec.death_evidence = reason
            rec.last_report_ms = at

    def report_peer_alive(
        self, channel_id: str, alive: bool, at_ms: Optional[int] = None
    ) -> None:
        """登记对端进程存活证据（alive=False 与拒绝连击组合可判 dead）。"""
        at = _ts(at_ms)
        with self._lock:
            rec = self._ensure(channel_id)
            rec.peer_alive = bool(alive)
            rec.last_report_ms = at

    def report_revive(self, channel_id: str) -> None:
        """清除死亡证据（恢复后重新判定）。"""
        with self._lock:
            rec = self._ensure(channel_id)
            rec.death_evidence = None
            rec.peer_alive = None

    # -- 采样驱动（消费方节奏线程调用，healthz 禁用） ----------------------
    def collect_once(self, now_ms: Optional[int] = None) -> None:
        now = _ts(now_ms)
        with self._lock:
            items = list(self._samplers.items())
        # 不持锁调用采样器（旁路：观测本身不阻塞注册表）
        for channel_id, sampler in items:
            # 计数在锁内递增：healthz_block 持锁读前后差值可无竞态地证明「未触发探测」。
            with self._lock:
                self._sampler_invocations += 1
            try:
                res = sampler()
            except Exception as exc:  # noqa: BLE001 —— 采样异常→不可观测
                self.report_unobservable(
                    channel_id, f"sampler_error:{type(exc).__name__}", at_ms=now
                )
                continue
            if res is None:
                self.report_unobservable(
                    channel_id, "sampler_returned_none", at_ms=now
                )
            elif not isinstance(res, SampleResult):
                self.report_unobservable(
                    channel_id, "sampler_bad_result", at_ms=now
                )
            else:
                self._apply_sample(channel_id, res, at=now)

    def _apply_sample(self, channel_id: str, res: SampleResult, *, at: int) -> None:
        if res.ok:
            self.report(
                channel_id, ok=True, rtt_ms=res.rtt_ms,
                write_block_ms=res.write_block_ms, at_ms=at,
            )
        elif res.refusal:
            self.report(
                channel_id, ok=False, rtt_ms=res.rtt_ms,
                write_block_ms=res.write_block_ms, refusal=True, at_ms=at,
            )
        elif res.rtt_ms is None:
            self.report_unobservable(
                channel_id, res.error or "sampler_unmeasurable", at_ms=at
            )
        else:
            self.report(
                channel_id, ok=False, rtt_ms=res.rtt_ms,
                write_block_ms=res.write_block_ms, at_ms=at,
            )
        if res.peer_alive is not None:
            self.report_peer_alive(channel_id, res.peer_alive, at_ms=at)

    # -- 读面 -------------------------------------------------------------
    def snapshot(self, now_ms: Optional[int] = None) -> Dict[str, dict]:
        """每通道健康信号快照（纯缓存读，绝不触发探测）。"""
        now = _ts(now_ms)
        with self._lock:
            out: Dict[str, dict] = {}
            for cid, rec in self._channels.items():
                state, reason = _compute_state(rec, now)
                sr = _success_rate(rec, now)
                window_n = sum(
                    1 for s in rec.samples if s.ts_ms >= now - RATE_WINDOW_MS
                )
                out[cid] = {
                    "channel_id": cid,
                    "peer": rec.peer,
                    "rtt_ms": rec.last_rtt_ms,
                    "success_rate": (round(sr, 4) if sr is not None else None),
                    "write_block_ms": rec.last_write_block_ms,
                    "last_ok_ms": rec.last_ok_ms,
                    "state": state,
                    "reason": reason,
                    "sampled_at_ms": rec.last_report_ms,
                    "threshold_version": THRESHOLD_VERSION,
                    "window_ms": RATE_WINDOW_MS,
                    "sample_count": window_n,
                }
            return out

    def healthz_block(self, now_ms: Optional[int] = None) -> dict:
        """`/healthz.comm` add-only 读面块（桥/守护只读缓存）。

        返回 ``{threshold_version, asOfMs, channels:{channel_id: 信号}}``。
        消费方（桥 `_handle_healthz`）一行接入：
        ``payload["comm"] = comm_health.healthz_block()``——
        见变更档「P3/P4 接入点清单」（本 foundation 不直接改桥）。

        A2 只读缓存（承重）：本方法**只读缓存**（只走 ``snapshot``），**绝不触发同步探测**。
        下方断言以锁内的采样器调用计数差值机判：任何在本方法内部触发 ``collect_once`` /
        采样器的实现都会让差值 > 0 并触发 ``AssertionError``（观测通道不得与被观测通道重合）。
        """
        now = _ts(now_ms)
        with self._lock:
            before = self._sampler_invocations
            snap = self.snapshot(now_ms=now)
            block = {
                "threshold_version": THRESHOLD_VERSION,
                "asOfMs": now,
                "channels": snap,
                "transport_health": self.transport_health_axis(
                    now_ms=now, channel_id="bridge_to_kernel"
                ),
            }
            assert self._sampler_invocations == before, (
                "A2 违反：healthz_block 触发了采样器——健康读面必须是纯缓存读"
            )
            return block

    def transport_health_axis(
        self,
        now_ms: Optional[int] = None,
        *,
        channel_id: str = "bridge_to_kernel",
    ) -> dict:
        """经模块17公开 `map_transport_health` 做 A 轴映射/校验（纯缓存读）。"""
        snap = self.snapshot(now_ms=now_ms)
        mapped = {
            cid: map_comm_state_to_transport(rec.get("state", _STATE_UNKNOWN))
            for cid, rec in snap.items()
        }
        raw_view = {cid: {"state": state} for cid, state in mapped.items()}
        provider = get_transport_provider()
        if provider is not None:
            axis = provider.map_transport_health(raw_view, channel_id=channel_id)
        elif map_transport_health is not None:
            axis = map_transport_health(raw_view, channel_id=channel_id)
        else:
            axis = {
                "channel_id": channel_id or "unknown",
                "state": "abnormal",
                "reason": "module17_unavailable",
                "channels": {},
            }
        if not isinstance(axis, dict):
            axis = {
                "channel_id": channel_id or "unknown",
                "state": "abnormal",
                "reason": "module17_invalid_axis",
                "channels": {},
            }
        result = dict(axis)
        channels = dict(result.get("channels") or {})
        for cid, state in mapped.items():
            channels.setdefault(cid, state)
        result["channels"] = channels
        result.setdefault("channel_id", channel_id or "unknown")
        result.setdefault("state", channels.get(result["channel_id"], "abnormal"))
        result.setdefault("reason", None)
        return result

    def transport_health_map(self, now_ms: Optional[int] = None) -> Dict[str, str]:
        """每通道 TransportHealth 四值（模块17公开映射/校验；纯缓存读）。

        返回 ``{channel_id: normal|reconnecting|abnormal|disconnected_confirmed}``。
        供 #9 state_envelope / UI 双轴显示消费；映射确定性由
        ``map_comm_state_to_transport`` + 模块17 ``map_transport_health`` 双校验保证。
        """
        return dict(self.transport_health_axis(now_ms=now_ms)["channels"])

    # -- 采样接线（P3/P4 消费方向导；真实采样器由各侧注入） -----------------
    def sampler_invocations(self) -> int:
        """累计采样器调用次数（测试/取证用；healthz 读面不应改变它）。"""
        with self._lock:
            return self._sampler_invocations

    def channel_ids(self) -> List[str]:
        with self._lock:
            return list(self._channels.keys())

    def has_wired_sampler(self, channel_id: str) -> bool:
        """该通道是否已接入**真实**采样器（非桩）。"""
        with self._lock:
            sampler = self._samplers.get(channel_id)
        return sampler is not None and not is_stub_sampler(sampler)

    def unwired_channels(self) -> List[str]:
        """尚未接入真实采样器的 canonical 通道（初始化/自检用）。"""
        return [cid for cid in CANONICAL_CHANNEL_IDS if not self.has_wired_sampler(cid)]

    # -- 内部 -------------------------------------------------------------
    def _ensure(self, channel_id: str) -> _ChannelRecord:
        rec = self._channels.get(channel_id)
        if rec is None:
            rec = _ChannelRecord(channel_id)
            self._channels[channel_id] = rec
        return rec

    def reset(self) -> None:
        with self._lock:
            self._channels.clear()
            self._samplers.clear()
            self._sampler_invocations = 0


# =========================================================================
# 六、sampler 桩（P3/P4 接点；本 foundation 不接真实端点）
# =========================================================================


def make_sampler_stub(channel_id: str) -> Callable[[], SampleResult]:
    """构造某通道的采样器桩。

    TODO(P3/P4)：接真实旁路采样器——例如：
      - ``cherry_to_bridge``：cherry 侧采样桥 `/healthz` 往返（自带超时）；
      - ``bridge_to_kernel``：桥侧采样核 `/session/status` 往返；
      - ``f34_to_kernel`` / ``guardian_to_kernel``：F34/守护侧**独立探针**采样；
      - ``sse``：订阅侧采样事件流首帧/心跳往返。
    采样器须自带超时、非阻塞，返回 ``SampleResult``；抛异常会被 ``collect_once``
    记不可观测（→ unknown，绝不死）。

    桩带 ``_comm_health_stub=True`` 标记，供 ``is_stub_sampler`` / ``unwired_channels``
    区分「未接线」与「已接真实采样器」。
    """

    def _stub() -> SampleResult:
        raise NotImplementedError(
            f"comm_health sampler stub not wired for {channel_id!r} (TODO P3/P4)"
        )

    _stub._comm_health_stub = True  # type: ignore[attr-defined]
    return _stub


def is_stub_sampler(sampler: Callable[[], SampleResult]) -> bool:
    """采样器是否为未接线的桩（而非真实旁路采样器）。"""
    return bool(getattr(sampler, "_comm_health_stub", False))


def wire_samplers(
    samplers: Dict[str, Callable[[], SampleResult]],
    registry: Optional["Registry"] = None,
) -> None:
    """把**真实旁路采样器**接到 canonical 五通道（P3/P4 侧启动时调用）。

    这是「接线点」：各侧（cherry/bridge/f34/guardian/sse）在自身节奏线程里注册
    ``sampler() -> SampleResult``，再由**消费方**节奏调 ``collect_once()``。
    校验 channel_id 属 canonical 集合（防散落自定义通道）；其余通道保持 unknown，绝不 dead。
    """
    reg = registry if registry is not None else get_registry()
    peers = dict(CANONICAL_CHANNELS)
    for channel_id, sampler in samplers.items():
        if channel_id not in peers:
            raise ValueError(
                f"unknown comm_health channel {channel_id!r}; canonical={CANONICAL_CHANNEL_IDS}"
            )
        if not callable(sampler):
            raise TypeError(f"sampler for {channel_id!r} must be callable")
        reg.register_channel(channel_id, peer=peers[channel_id])
        reg.register_sampler(channel_id, sampler)


def unwired_channels(registry: Optional["Registry"] = None) -> List[str]:
    """尚未接入真实采样器的 canonical 通道（默认注册表）。"""
    reg = registry if registry is not None else get_registry()
    return reg.unwired_channels()


def collect_interval_ms() -> int:
    """消费方 collect_once 的推荐节奏（ms）——即采样间期基准。"""
    return DEFAULT_SAMPLE_INTERVAL_MS


def install_stub_samplers(registry: Optional["Registry"] = None) -> None:
    """登记五个 canonical 通道 + 其采样器桩（初始全 unknown，绝不 dead）。"""
    reg = registry if registry is not None else get_registry()
    for channel_id, peer in CANONICAL_CHANNELS:
        reg.register_channel(channel_id, peer=peer)
        reg.register_sampler(channel_id, make_sampler_stub(channel_id))


# =========================================================================
# 七、全局注册表 + 便捷函数（桥/守护/各侧直接调用的读面）
# =========================================================================

_DEFAULT_REGISTRY = Registry()


def get_registry() -> Registry:
    return _DEFAULT_REGISTRY


def reset() -> None:
    _DEFAULT_REGISTRY.reset()


def register_channel(channel_id: str, peer: str = "") -> None:
    _DEFAULT_REGISTRY.register_channel(channel_id, peer)


def register_sampler(channel_id: str, sampler: Callable[[], SampleResult]) -> None:
    _DEFAULT_REGISTRY.register_sampler(channel_id, sampler)


def report(channel_id: str, **kwargs) -> None:
    _DEFAULT_REGISTRY.report(channel_id, **kwargs)


def report_rtt(channel_id: str, rtt_ms: Optional[float], **kwargs) -> None:
    _DEFAULT_REGISTRY.report_rtt(channel_id, rtt_ms, **kwargs)


def report_unobservable(
    channel_id: str, reason: str, at_ms: Optional[int] = None
) -> None:
    _DEFAULT_REGISTRY.report_unobservable(channel_id, reason, at_ms=at_ms)


def report_death(channel_id: str, reason: str, at_ms: Optional[int] = None) -> None:
    _DEFAULT_REGISTRY.report_death(channel_id, reason, at_ms=at_ms)


def report_peer_alive(
    channel_id: str, alive: bool, at_ms: Optional[int] = None
) -> None:
    _DEFAULT_REGISTRY.report_peer_alive(channel_id, alive, at_ms=at_ms)


def collect_once(now_ms: Optional[int] = None) -> None:
    _DEFAULT_REGISTRY.collect_once(now_ms=now_ms)


def snapshot(now_ms: Optional[int] = None) -> Dict[str, dict]:
    return _DEFAULT_REGISTRY.snapshot(now_ms=now_ms)


def healthz_block(now_ms: Optional[int] = None) -> dict:
    return _DEFAULT_REGISTRY.healthz_block(now_ms=now_ms)


def transport_health_view(now_ms: Optional[int] = None) -> Dict[str, str]:
    """默认注册表每通道 TransportHealth 四值（§二 2.1 确定性映射；纯缓存读）。"""
    return _DEFAULT_REGISTRY.transport_health_map(now_ms=now_ms)


# =========================================================================
# 八、内部时间工具
# =========================================================================


def _ts(at_ms: Optional[int]) -> int:
    """注入时间（测试可控时钟）或当前 epoch 毫秒。"""
    if at_ms is not None:
        return int(at_ms)
    return int(time.time() * 1000)
