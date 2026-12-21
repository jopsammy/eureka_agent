# -*- coding: utf-8 -*-
"""通信健康面（P1）foundation 红先证：慢/不可观测 ≠ 死，四态机可机判。

判据（对应 P1 交付物 3，证明「慢≠死」可机判）：
- [红/绿] 模拟慢通道（rtt 超阈 / 写阻塞超阈）→ state == "slow"，**非 dead**。
- [红/绿] 模拟不可观测通道（无采样 / 采样过期 / 采样超时不报 / 窗口零成功）→
          state == "unknown"，**非 dead**。
- [绿] 仅独立死亡证据 → dead：显式死亡登记，或「连续 N 次连接拒绝且对端进程确不存在」。
- [绿] 「连续 N 次拒绝但对端仍存活」→ **非 dead**（不到 unknowns 变 dead 的边界）。
- [绿] healthy 判据、success_rate 窗口、写阻塞判据。
- [绿] schema 字段齐备（消费方契约形状）+ healthz_block add-only 形状。

红先证方式（popper-sword-coding 变因对照 / 手法 #7 + 可控时钟 #4）：
  反事实实现 = 事故缺陷模式（slow/unknown → dead）；正确实现 = 四态分离。
  同一断言下 pre-fix RED / post-fix GREEN 对照，证明判据非恒真。

窗口常量标定依据：见 comm_health.py 阈值段（R18 性能基线，2026-12-10）。

变更档：.trae/documents/20261212_模块0_通信健康面_foundation.md
写面：仅本测试文件；纯逻辑，无真实进程/端口/核/桥依赖；可控时钟（注入 now_ms）。
时间墙：模块级 watchdog 110s（§4.16 代码级）。
"""
from __future__ import annotations

import os
import sys
import threading
import time
from typing import Optional

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.comm_health as ch  # noqa: E402

WALL_S = 110.0
_STARTED = time.monotonic()
_WATCHDOG: Optional[threading.Timer] = None

REQUIRED_FIELDS = {
    "channel_id",
    "peer",
    "rtt_ms",
    "success_rate",
    "write_block_ms",
    "last_ok_ms",
    "state",
    "reason",
    "sampled_at_ms",
    "threshold_version",
}

NOW = 1_000_000


def setup_module() -> None:
    global _WATCHDOG
    _WATCHDOG = threading.Timer(WALL_S, lambda: os._exit(3))
    _WATCHDOG.daemon = True
    _WATCHDOG.start()


def teardown_module() -> None:
    global _WATCHDOG
    if _WATCHDOG is not None:
        _WATCHDOG.cancel()
        _WATCHDOG = None


def _fresh() -> "ch.Registry":
    r = ch.Registry()
    return r


# ---------------------------------------------------------------- slow ≠ dead


def test_slow_rtt_is_slow_not_dead():
    """慢通道（rtt 超阈但可通）→ slow，绝不 dead。"""
    r = _fresh()
    r.register_channel("c", peer="peer-x")
    r.report_rtt("c", ch.SLOW_RTT_MS + 1000.0, ok=True, at_ms=NOW)
    snap = r.snapshot(now_ms=NOW + 10)["c"]
    assert snap["state"] == "slow", snap
    assert snap["state"] != "dead"


def test_write_block_slow_not_dead():
    """写阻塞超阈（P2 根：写阻塞）→ slow，绝不 dead。"""
    r = _fresh()
    r.register_channel("c")
    r.report_rtt("c", 10.0, ok=True,
                 write_block_ms=ch.SLOW_WRITE_BLOCK_MS + 500.0, at_ms=NOW)
    snap = r.snapshot(now_ms=NOW + 10)["c"]
    assert snap["state"] == "slow", snap
    assert snap["state"] != "dead"


# ------------------------------------------------------ unobservable ≠ dead


def test_no_sample_is_unknown_not_dead():
    """从未采样（采样器未接 / 尚未上报）→ unknown，绝不 dead。"""
    r = _fresh()
    r.register_channel("c")
    snap = r.snapshot(now_ms=NOW)["c"]
    assert snap["state"] == "unknown", snap
    assert snap["state"] != "dead"


def test_unobservable_timeout_is_unknown_not_dead():
    """采样超时/不可测（rtt=None）→ unknown，绝不 dead。"""
    r = _fresh()
    r.register_channel("c")
    r.report_unobservable("c", "probe_timeout", at_ms=NOW)
    snap = r.snapshot(now_ms=NOW + 10)["c"]
    assert snap["state"] == "unknown", snap
    assert snap["state"] != "dead"


def test_stale_after_ok_is_unknown_not_dead():
    """上一次采样成功，但过期无新采样 → unknown（非死）。"""
    r = _fresh()
    r.register_channel("c")
    r.report_rtt("c", 10.0, ok=True, at_ms=NOW)
    assert r.snapshot(now_ms=NOW + 10)["c"]["state"] == "healthy"
    stale_now = NOW + ch.UNKNOWN_AFTER_MS + 1000
    snap = r.snapshot(now_ms=stale_now)["c"]
    assert snap["state"] == "unknown", snap
    assert snap["state"] != "dead"


def test_zero_success_without_death_evidence_is_unknown_not_dead():
    """窗口内零成功（可达性失败）但无死亡证据 → unknown，绝不 dead。"""
    r = _fresh()
    r.register_channel("c")
    r.report("c", ok=False, at_ms=NOW)
    r.report("c", ok=False, at_ms=NOW + 100)
    snap = r.snapshot(now_ms=NOW + 200)["c"]
    assert snap["state"] == "unknown", snap
    assert snap["state"] != "dead"


# ------------------------------------------------------------- dead（独立证据）


def test_death_evidence_is_dead():
    """显式独立死亡证据（进程退出）→ dead。"""
    r = _fresh()
    r.register_channel("c")
    r.report_death("c", "peer_process_exited", at_ms=NOW)
    snap = r.snapshot(now_ms=NOW + 10)["c"]
    assert snap["state"] == "dead", snap


def test_refusals_with_peer_absent_is_dead():
    """连续 N 次连接拒绝且对端进程确认不存在 → dead。"""
    r = _fresh()
    r.register_channel("c")
    for i in range(ch.DEAD_REFUSAL_THRESHOLD):
        r.report("c", ok=False, refusal=True, at_ms=NOW + i)
    r.report_peer_alive("c", False, at_ms=NOW + 50)
    snap = r.snapshot(now_ms=NOW + 100)["c"]
    assert snap["state"] == "dead", snap


def test_refusals_with_peer_alive_is_not_dead():
    """连续 N 次拒绝但对端仍存活 → 非 dead（unknown）。"""
    r = _fresh()
    r.register_channel("c")
    for i in range(ch.DEAD_REFUSAL_THRESHOLD):
        r.report("c", ok=False, refusal=True, at_ms=NOW + i)
    r.report_peer_alive("c", True, at_ms=NOW + 50)
    snap = r.snapshot(now_ms=NOW + 100)["c"]
    assert snap["state"] != "dead", snap
    assert snap["state"] == "unknown", snap


def test_refusals_below_threshold_not_dead():
    """拒绝次数未达阈（即使对端不在）→ 非 dead。"""
    r = _fresh()
    r.register_channel("c")
    for i in range(ch.DEAD_REFUSAL_THRESHOLD - 1):
        r.report("c", ok=False, refusal=True, at_ms=NOW + i)
    r.report_peer_alive("c", False, at_ms=NOW + 50)
    snap = r.snapshot(now_ms=NOW + 100)["c"]
    assert snap["state"] != "dead", snap


# ----------------------------------------------------------------- healthy


def test_healthy_channel():
    r = _fresh()
    r.register_channel("c")
    r.report_rtt("c", 20.0, ok=True, at_ms=NOW)
    snap = r.snapshot(now_ms=NOW + 10)["c"]
    assert snap["state"] == "healthy", snap
    assert snap["rtt_ms"] == 20.0


def test_success_rate_window_and_slow():
    """窗口内成功率 0.7 (<0.8) → success_rate≈0.7 且 slow。"""
    r = _fresh()
    r.register_channel("c")
    for i in range(7):
        r.report("c", ok=True, rtt_ms=10.0, at_ms=NOW + i)
    for i in range(3):
        r.report("c", ok=False, at_ms=NOW + 10 + i)
    snap = r.snapshot(now_ms=NOW + 20)["c"]
    assert snap["success_rate"] is not None
    assert abs(snap["success_rate"] - 0.7) < 1e-6, snap
    assert snap["state"] == "slow", snap


def test_success_rate_none_when_no_samples_in_window():
    """窗口内无样本 → success_rate None。"""
    r = _fresh()
    r.register_channel("c")
    r.report_rtt("c", 10.0, ok=True, at_ms=NOW)
    far = NOW + ch.UNKNOWN_AFTER_MS + ch.RATE_WINDOW_MS + 1000
    snap = r.snapshot(now_ms=far)["c"]
    assert snap["success_rate"] is None, snap


# ------------------------------------------------- sampler 接入协议与桩


def test_sampler_ok_reports_healthy():
    r = _fresh()
    r.register_channel("c")
    r.register_sampler("c", lambda: ch.SampleResult(ok=True, rtt_ms=15.0))
    r.collect_once(now_ms=NOW)
    snap = r.snapshot(now_ms=NOW + 5)["c"]
    assert snap["state"] == "healthy", snap


def test_sampler_exception_is_unknown_not_dead():
    """采样器抛超时 → collect 记不可观测 → unknown，绝不 dead。"""
    r = _fresh()
    r.register_channel("c")

    def _boom():
        raise TimeoutError("probe timeout")

    r.register_sampler("c", _boom)
    r.collect_once(now_ms=NOW)
    snap = r.snapshot(now_ms=NOW + 5)["c"]
    assert snap["state"] == "unknown", snap
    assert snap["state"] != "dead"


def test_stub_samplers_collect_is_unknown_not_dead():
    """五个 canonical 通道桩采样器：collect 后全 unknown，绝不 dead。"""
    r = _fresh()
    ch.install_stub_samplers(r)
    r.collect_once(now_ms=NOW)
    snap = r.snapshot(now_ms=NOW + 5)
    assert len(snap) == len(ch.CANONICAL_CHANNELS)
    for cid, rec in snap.items():
        assert rec["state"] == "unknown", (cid, rec)
        assert rec["state"] != "dead", (cid, rec)


# ----------------------------------------------------------- schema / healthz


def test_schema_fields_complete():
    r = _fresh()
    r.register_channel("c", peer="peer-x")
    r.report_rtt("c", 10.0, ok=True, at_ms=NOW)
    snap = r.snapshot(now_ms=NOW + 10)["c"]
    assert REQUIRED_FIELDS <= set(snap), snap
    assert snap["threshold_version"] == ch.THRESHOLD_VERSION
    assert snap["channel_id"] == "c"
    assert snap["peer"] == "peer-x"


def test_healthz_block_shape():
    r = _fresh()
    r.register_channel("c")
    r.report_rtt("c", 10.0, ok=True, at_ms=NOW)
    block = r.healthz_block(now_ms=NOW + 10)
    assert block["threshold_version"] == ch.THRESHOLD_VERSION
    assert block["asOfMs"] == NOW + 10
    assert "channels" in block and "c" in block["channels"]
    assert block["channels"]["c"]["state"] == "healthy"


def test_thresholds_are_positive_and_versioned():
    assert ch.THRESHOLD_VERSION
    assert ch.SLOW_RTT_MS > 0
    assert ch.SLOW_WRITE_BLOCK_MS > 0
    assert ch.RATE_WINDOW_MS > 0
    assert 0 < ch.HEALTHY_SUCCESS_RATE <= 1
    assert ch.UNKNOWN_AFTER_MS > 0
    assert ch.DEAD_REFUSAL_THRESHOLD >= 1
    # 校准关系自洽：unknown 窗口应大于采样间期，否则正常节奏会误判 unknown
    assert ch.UNKNOWN_AFTER_MS > ch.DEFAULT_SAMPLE_INTERVAL_MS
