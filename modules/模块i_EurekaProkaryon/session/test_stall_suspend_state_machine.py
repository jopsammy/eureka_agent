# -*- coding: utf-8 -*-
"""批③ 呆反呆不呆：活动墙 + suspend 扣除 + liveness 状态机（红先证）。

对端 = 确定性机制（`execution.py::_start_safety_watchdog` 的 V1/V2 预算扣除、
`_suspend_begin/_suspend_end` suspend 状态机、`liveness_state` 投影）。无真实 provider /
无网络 / 单案 ≤30s（conftest 代码级墙）。本文件只写测试，不改产品代码。

冻结接口（批③产品侧按此实现）：
  A. `SessionState` 新增 activity_epoch / suspend_* / task_wait_accum_s / liveness_state。
  D. `ExecutionService._suspend_begin/_suspend_end(sess, kind)` + `is_resident(sid)`。
  F. `ExecConfig.safety_progress_timeout_s` 默认 1200.0 → 300.0（待标定）；
     看护线程 V1/V2 扣除 question_wait + task_wait + suspend 累计/活动段；
     suspend 中置 liveness_state="suspended" 且不判 STALL；无 suspend 超墙置 "stalled"。

红先证（当前产品仍是 1200 / 无 epoch / 未扣 task_wait）：
  - 默认值不符、AttributeError（缺 _suspend_begin/_suspend_end）、未扣 task_wait 误触发、
    未置 liveness=stalled —— 均为「功能缺口」而非测试自身错误。

批量③冻结字段以 setattr 注入（dataclass 无 slots，实现后仍兼容；产品未实现前构造 kwargs
会 TypeError，故用 setattr 以便真正跑到看护线程、暴露「未扣 task_wait」这一目标缺口）。
"""

from __future__ import annotations

import os
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import execution as ex  # noqa: E402
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService, SessionState  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


# ---------------------------------------------------------------- helpers
def _make_service(env: dict | None = None):
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=2, max_shards=2), manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    base = {"EUREKA_AEP_CONTROL": "1", "EUREKA_INSTANCE_ID": "inst-test"}
    if env:
        base.update(env)
    cfg = ExecConfig.from_env(env=base)
    service = ExecutionService(port=event_port, pool=pool, controller=controller, config=cfg)
    return service, event_port, pool


def _make_sess(*, sid: str = "ses_stall", msg: str = "msg-1",
               turn_age_s: float = 0.0, progress_age_s: float = 0.0) -> SessionState:
    """构造 busy 会话；批③扩展字段用 setattr 注入（产品未实现前也安全可读）。"""
    now = time.monotonic()
    sess = SessionState(
        session_id=sid, agent="eureka", model={"provider": "p", "model_id": "m"},
        metadata={}, created_at_ms=0, state="busy",
        turn_started_mono=now - turn_age_s,
        last_progress_mono=now - progress_age_s,
        active_message_id=msg,
    )
    # 批③冻结扩展字段（A）：实现后这些字段本就在 dataclass，setattr 仍兼容。
    sess.activity_epoch = 0
    sess.suspend_kind = None
    sess.suspend_started_mono = 0.0
    sess.suspend_depth = 0
    sess.suspend_accum_s = 0.0
    sess.task_wait_accum_s = 0.0
    sess.liveness_state = "active"
    return sess


_BASE_OFF = {
    "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0",
    "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0",
    "EUREKA_SAFETY_RSS_LIMIT_MB": "0",
    "EUREKA_SAFETY_AVAIL_FLOOR_MB": "0",
    "EUREKA_SAFETY_CHECK_INTERVAL_S": "0.05",
}


def _start_and_stop(service, sess, *, sleep_s: float):
    stop = service._start_safety_watchdog(sess, sess.active_message_id)
    try:
        time.sleep(sleep_s)
    finally:
        if stop is not None:
            stop.set()
    return stop


# ============================================================ 1. 默认阈值下调
def test_v1_default_is_300() -> None:
    """V1 默认从 1200 下调为 300（待标定）；显式断言 !=1200 防恒真。"""
    cfg = ExecConfig.from_env(env={})
    assert cfg.safety_progress_timeout_s == 300.0
    assert cfg.safety_progress_timeout_s != 1200.0


# ============================================ 2. V1 扣除已累计 task_wait
def test_task_suspend_accum_deducts_v1() -> None:
    """~10s 无进展全部来自 task 等待(SU-01) → 扣除后 active≈0，短睡内不得触发。

    注：任务书原文「task_wait=10 / 睡 ~0.25」在「扣除后 active==elapsed」语义下 0.25>0.2
    会误触发（调度抖动亦放大风险）；此处取 task_wait_accum_s=11（仍≈10s），使扣除后
    active≈-0.75，与 V1=0.2 留出稳定余量，同时仍清晰证明「未扣 task_wait 则 10s>>0.2
    立即触发」的缺口（RED），不牺牲修复后的绿。
    """
    service, _, _ = _make_service({**_BASE_OFF, "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0.2"})
    sess = _make_sess(turn_age_s=10.0, progress_age_s=10.0)
    sess.task_wait_accum_s = 11.0
    _start_and_stop(service, sess, sleep_s=0.25)
    assert sess.cancel_event.is_set() is False, "task_wait 未扣除 → 10s 无进展立即误触发（RED）"
    assert sess.safety_valve is None
    assert sess.liveness_state != "stalled"


# ============================================ 3. V2 扣除已累计 task_wait
def test_v2_deducts_task_suspend() -> None:
    """turn 墙钟 2s + task_wait 5s → 扣除后远未到 V2=0.2，不得触发 WALL_CLOCK。"""
    service, _, _ = _make_service({
        **_BASE_OFF,
        "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0",
        "EUREKA_SAFETY_RUN_WALL_CLOCK_S": "0.2",
    })
    sess = _make_sess(turn_age_s=2.0, progress_age_s=0.0)
    sess.task_wait_accum_s = 5.0
    _start_and_stop(service, sess, sleep_s=0.25)
    assert sess.cancel_event.is_set() is False, "task_wait 未从 V2 墙钟扣除（RED）"
    assert sess.safety_valve != ex.SAFETY_VALVE_WALL_CLOCK
    assert sess.safety_valve is None


# ============================================ 4. suspend 中报 suspended 不判 STALL
def test_suspended_state_reported() -> None:
    """进入 SU-01 suspend 后：liveness=suspended，且 V1=0.05 短睡内不得触发 no_progress。"""
    service, _, _ = _make_service({**_BASE_OFF, "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0.05"})
    sess = _make_sess(progress_age_s=0.0)
    service._suspend_begin(sess, "SU-01")  # 产品未实现 → AttributeError（RED）
    try:
        _start_and_stop(service, sess, sleep_s=0.2)
        assert sess.cancel_event.is_set() is False, "suspend 期间不得被 V1 误杀"
        assert sess.safety_valve is None
        assert sess.liveness_state == "suspended"
    finally:
        service._suspend_end(sess, "SU-01")


# ============================================ 5. 无 suspend 超墙 → stalled 触发
def test_active_over_wall_trips_stalled() -> None:
    """无 suspend 且 V1=0.05、1s 无进展 → 触发 NO_PROGRESS 并置 liveness=stalled。"""
    service, _, _ = _make_service({**_BASE_OFF, "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0.05"})
    sess = _make_sess(progress_age_s=1.0)
    stop = service._start_safety_watchdog(sess, sess.active_message_id)
    try:
        assert sess.cancel_event.wait(2.0), "active 超墙必须触发"
    finally:
        if stop is not None:
            stop.set()
    assert sess.safety_valve == ex.SAFETY_VALVE_NO_PROGRESS
    assert sess.liveness_state == "stalled"


# ============================================ 6. suspend_end 累计到 task_wait
def test_suspend_end_accumulates_task_wait() -> None:
    """SU-01 suspend 0.15s 后结算 → task_wait_accum_s≥0.1，清空 kind/depth。"""
    service, _, _ = _make_service()
    sess = _make_sess()
    service._suspend_begin(sess, "SU-01")  # RED：产品未实现 → AttributeError
    time.sleep(0.15)
    service._suspend_end(sess, "SU-01")
    assert sess.task_wait_accum_s >= 0.1
    assert sess.suspend_kind is None
    assert sess.suspend_depth == 0


# ============================================ +1. 既有 question 扣除守卫（预期绿）
def test_question_wait_still_deducted() -> None:
    """保护既有 question 等待扣除（本组预期绿：当前代码已扣 question_wait）。"""
    service, _, _ = _make_service({**_BASE_OFF, "EUREKA_SAFETY_PROGRESS_TIMEOUT_S": "0.05"})
    sess = _make_sess(progress_age_s=0.0)
    sess.question_waiting_depth = 1
    sess.question_wait_started_mono = time.monotonic()
    _start_and_stop(service, sess, sleep_s=0.2)
    assert sess.cancel_event.is_set() is False, "question 等待期间不得被 V1 误杀"
    assert sess.safety_valve is None


# ============================================ +2. question/task 不套 SU-04（防双扣）
def test_question_and_task_not_wrapped_in_su04(monkeypatch) -> None:
    """独立核对发现的真实缺陷回归：question/task 不得被 SU-04 二次记账。

    question 已有 `question_wait_*`、task 已有 SU-01；若再套 SU-04，同一等待区间会
    同时进 question_wait 与 suspend_accum（多扣 → 安全阀过宽，重复提问可掩盖真 stall）。
    本测试钉：`_dispatch_tool_guarded` 只对 bash 等外部 IO 触发 SU-04 begin/end。
    """
    service, _, _ = _make_service()
    sess = _make_sess()
    events: list[tuple[str, str]] = []
    monkeypatch.setattr(service, "_suspend_begin",
                        lambda s, k: events.append(("begin", k)))
    monkeypatch.setattr(service, "_suspend_end",
                        lambda s, k: events.append(("end", k)))
    monkeypatch.setattr(ex, "dispatch_tool", lambda *a, **kw: {"ok": True, "content": {}})

    service._dispatch_tool_guarded(
        sess, "m", "am", {"tool_call_id": "c-q", "name": "question", "arguments": {}})
    service._dispatch_tool_guarded(
        sess, "m", "am", {"tool_call_id": "c-t", "name": "task", "arguments": {}})
    service._dispatch_tool_guarded(
        sess, "m", "am", {"tool_call_id": "c-b", "name": "bash", "arguments": {}})

    assert events == [("begin", ex.SUSPEND_KIND_EXTERNAL_IO),
                      ("end", ex.SUSPEND_KIND_EXTERNAL_IO)], events
