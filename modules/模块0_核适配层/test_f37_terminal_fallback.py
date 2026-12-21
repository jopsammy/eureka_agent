# -*- coding: utf-8 -*-
"""F37 W7 叶B：D2 回合终态兜底 kick + D4 tick 代际对账（消费 / worker 面）。

运行（模块目录下）：
    python -m pytest test_f37_terminal_fallback.py -q

范围（变更档 20261029_模块0_F37事件活性与健康判定修复.md §二 2.2 / 2.4 / §三 叶B）：
- D2：`feed_kernel_event` 在 `session.next.step.ended` 之外，新增
  `session.status(data.status==idle)` 与 assistant `message.updated(time.completed:int)`
  两条终态兜底 kick；三者共用同一 TickBuffer（latest-wins / 200ms 节流）。
- D4a：`b7_protocol.TickBuffer.reset()`（generation/pending/coalesced 归零 + 节流复位）。
- D4b：`u0_governance_consumer.b7_reset_tick_generation()`（buffer 不存在则 no-op）。
- D4c：`b7_worker` 读到 `tick.ts < state.started_at` 的代际遗留 tick → 跳过且**不抬升**
  `last_generation`（WARN 每个 tick 仅一次）。

纪律（AGENTS §4.13 / §4.16）：临时 `EUREKA_B7_DIR` 隔离；无真实长 sleep / 无界等待；
无真实回合；不触碰共享桥 8770 / 共享核 / 共享 worker。
"""

from __future__ import annotations

import logging
import os
import sys

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.b7_protocol as proto  # noqa: E402
import 模块0_核适配层.b7_worker as worker  # noqa: E402
import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402

_TERMINAL_WARN_KEYWORDS = ("代际遗留", "stale")


# ---------------------------------------------------------------------------
# 基础设施
# ---------------------------------------------------------------------------


class _MemoryLedger:
    """内存 U1 治理事件日志（鸭子类型：replay/append）。"""

    def __init__(self) -> None:
        self.events: list = []

    def replay(self, checkpoint_ref: str) -> list:
        return [e for e in self.events if e.get("checkpoint_ref") == checkpoint_ref]

    def append(self, event: dict) -> None:
        self.events.append(event)


def _status_event(status: str, ev_id: str) -> dict:
    """核 SSE `session.status` 形状（见 test_reports/f37/w7/shared/sse_compare.json）。"""
    return {
        "id": ev_id,
        "type": "session.status",
        "data": {"sessionID": "ses_mock", "status": status},
    }


def _message_updated(ev_id: str, *, role: str = "assistant", completed=None,
                     finish=None) -> dict:
    info = {"id": "msg_mock_1", "role": role, "sessionID": "ses_mock", "time": {"created": 1}}
    if completed is not None:
        info["time"]["completed"] = completed
    if finish is not None:
        info["finish"] = finish
    return {
        "id": ev_id,
        "type": "message.updated",
        "data": {"sessionID": "ses_mock", "info": info},
    }


def _step_ended(ev_id: str) -> dict:
    return {
        "id": ev_id,
        "type": "session.next.step.ended",
        "data": {"sessionID": "ses_mock"},
    }


@pytest.fixture()
def gov_env(tmp_path, monkeypatch):
    """临时 B7 目录 + 隔离治理状态（不落真实 data/b7、不拉 Homura）。"""
    b7_dir = tmp_path / "b7"
    anchors_dir = tmp_path / "anchors"
    os.makedirs(str(b7_dir), exist_ok=True)
    os.makedirs(str(anchors_dir), exist_ok=True)
    monkeypatch.setenv("EUREKA_B7_DIR", str(b7_dir))
    monkeypatch.delenv("EUREKA_B7_ENGINE", raising=False)

    ledger = _MemoryLedger()
    gov.b7_reset()
    gov.configure(stage_id="S2", anchors_dir=str(anchors_dir), homura_mode="direct")
    gov._STATE["ledger"] = ledger
    gov._PENDING_ANCHORS.clear()
    gov._AWAIT_OWNERSHIP_BACKFILL.clear()
    gov._SEEN_EVENT_IDS.clear()
    gov._STATE["ready"] = False
    assert gov._ensure_ready(), "治理消费者应接线成功"
    gov.b7_arm_runtime()

    ctx = {
        "b7_dir": str(b7_dir),
        "anchors_dir": str(anchors_dir),
        "ledger": ledger,
    }
    yield ctx

    gov.b7_disarm_runtime()
    gov.b7_reset()
    gov._STATE["ledger"] = None
    gov._STATE["ready"] = False
    gov._PENDING_ANCHORS.clear()
    gov._AWAIT_OWNERSHIP_BACKFILL.clear()
    gov._SEEN_EVENT_IDS.clear()


def _flushed_tick(b7_dir: str):
    """强制落盘并读回 tick（flusher 可能已抢先写过同内容，两者皆可）。"""
    gov.b7_force_flush()
    return proto.read_tick(b7_dir)


# ---------------------------------------------------------------------------
# D2：消费侧终态兜底 kick
# ---------------------------------------------------------------------------


def test_idle_status_kicks_session_idle_without_anchor_settle(gov_env, monkeypatch):
    """D2-1：`session.status(status=idle)` → kick session.idle。

    组长集成收窄（2026-10-29）：idle 是**会话级**信号（子会话结束也会发），不得照搬
    step.ended 的全局锚点结算，否则会主回合中途提前兜底拉起 Homura → 只 kick 不结算。
    """
    settle_calls = []
    monkeypatch.setattr(
        gov, "_settle_pending_anchors", lambda: settle_calls.append(len(settle_calls) + 1)
    )

    gov.feed_kernel_event(_status_event("idle", "evt_idle_1"))

    tick = _flushed_tick(gov_env["b7_dir"])
    assert settle_calls == [], "idle 是会话级信号，不得触发全局锚点结算"
    assert tick is not None, "idle 必须落一份 tick（核终态兜底）"
    assert tick.reason == "session.idle", "tick.reason 应为 session.idle，实际 %r" % tick.reason
    assert tick.generation == 1


def test_busy_status_does_not_kick(gov_env, monkeypatch):
    """D2-1 反侧：`session.status(status=busy)` 不是终态，不得 kick。"""
    settle_calls = []
    monkeypatch.setattr(gov, "_settle_pending_anchors", lambda: settle_calls.append(1))

    gov.feed_kernel_event(_status_event("busy", "evt_busy_1"))

    assert settle_calls == [], "busy 不得触发回合结算"
    assert gov.b7_tick_stats()["generation"] == 0, "busy 不得产生 tick"
    assert proto.read_tick(gov_env["b7_dir"]) is None


def test_assistant_message_completed_kicks(gov_env):
    """D2-2：assistant `message.updated(time.completed:int)` → kick message.completed。"""
    gov.feed_kernel_event(
        _message_updated("evt_completed_1", role="assistant", completed=1793274325482)
    )

    tick = _flushed_tick(gov_env["b7_dir"])
    assert tick is not None, "assistant 完成消息必须落 tick"
    assert tick.reason == "message.completed", (
        "tick.reason 应为 message.completed，实际 %r" % tick.reason
    )


@pytest.mark.parametrize(
    "case",
    [
        ("user_role", {"role": "user", "completed": 1793274325482}),
        ("no_completed", {"role": "assistant", "completed": None}),
        ("bool_completed", {"role": "assistant", "completed": True}),
    ],
)
def test_non_terminal_message_updated_no_kick(gov_env, case):
    """D2-2 反侧：非 assistant / 无 time.completed / bool（非 int）→ 不得 kick。"""
    name, kwargs = case
    gov.feed_kernel_event(_message_updated("evt_neg_" + name, **kwargs))

    assert gov.b7_tick_stats()["generation"] == 0, "非终态消息不得产生 tick（%s）" % name
    assert proto.read_tick(gov_env["b7_dir"]) is None


def test_three_terminal_paths_share_one_buffer(gov_env):
    """D2-3：step.ended / session.idle / message.completed 共用同一 TickBuffer（不新增通道）。"""
    assert gov._B7_STATE["buffer"] is None, "fixture 起始 buffer 应为空（惰性创建）"

    gov.feed_kernel_event(_step_ended("evt_share_1"))
    first = gov._B7_STATE["buffer"]
    gov.feed_kernel_event(_status_event("idle", "evt_share_2"))
    gov.feed_kernel_event(
        _message_updated("evt_share_3", role="assistant", completed=1793274325482)
    )

    after = gov._B7_STATE["buffer"]
    stats = gov.b7_tick_stats()
    assert first is not None and after is first, "三条终态路径必须共用同一 TickBuffer 单例（不新增通道）"
    assert stats["generation"] == 3, "三条终态路径应序列进入同一 buffer，实际 generation=%r" % (
        stats["generation"],
    )
    # 落盘断言走 force flush（避免与 daemon flusher 的 200ms 节流窗口赛跑）。
    assert _flushed_tick(gov_env["b7_dir"]) is not None, "同一 buffer 的 latest tick 应可落盘"


def test_kick_failure_does_not_break_feed(gov_env, monkeypatch):
    """D2-4：kick 内部异常不得穿透 feed_kernel_event（不阻断 SSE 转发）。"""

    def _boom(_reason):
        raise RuntimeError("kick boom")

    monkeypatch.setattr(gov, "b7_kick", _boom)
    gov.feed_kernel_event(_status_event("idle", "evt_boom_1"))
    gov.feed_kernel_event(
        _message_updated("evt_boom_2", role="assistant", completed=1793274325482)
    )
    # 到此处未抛即通过（异常已被消费侧吞掉并 WARN）


def test_legacy_idle_uses_reconcile_all(gov_env, monkeypatch):
    """D2-5：legacy 引擎沿用既有 reconcile_all 分支语义（不产生 tick）。"""
    monkeypatch.setenv("EUREKA_B7_ENGINE", "legacy")
    submitted = []

    class _FakeExecutor:
        def submit(self, fn, *args, **kwargs):
            submitted.append(getattr(fn, "__name__", str(fn)))

    monkeypatch.setattr(gov, "_RECONCILE_EXECUTOR", _FakeExecutor())

    gov.feed_kernel_event(_status_event("idle", "evt_legacy_1"))

    assert submitted == ["reconcile_all"], "legacy 应提交 reconcile_all，实际 %r" % (submitted,)
    assert proto.read_tick(gov_env["b7_dir"]) is None, "legacy 不得写 B7 tick"


# ---------------------------------------------------------------------------
# D4a / D4b：TickBuffer.reset + b7_reset_tick_generation
# ---------------------------------------------------------------------------


def test_tickbuffer_reset_zeroes_state_and_clears_throttle(tmp_path):
    """D4a：reset 持锁归零 generation/pending/coalesced，并复位节流窗口。"""
    ensure_dir = str(tmp_path / "b7")
    proto.ensure_b7_dir(ensure_dir)
    clock = {"t": 1000.0}
    buf = proto.TickBuffer(proto.Throttle(window_ms=200, clock=lambda: clock["t"]))

    assert buf.record("step.ended") == 1
    assert buf.flush(ensure_dir) is not None
    assert buf.record("session.idle") == 2
    assert buf.flush(ensure_dir) is None, "同一时刻应被 200ms 节流（前置自检）"

    assert hasattr(buf, "reset"), "TickBuffer 必须提供 reset()（D4a）"
    assert buf.reset() is None, "reset() 应返回 None"
    assert buf.generation == 0, "reset 后 generation 归零，实际 %r" % buf.generation
    assert buf.coalesced == 0
    assert buf.pending is False

    assert buf.record("message.completed") == 1, "reset 后 generation 应从 0 重新计数"
    assert buf.flush(ensure_dir) is not None, "reset 必须复位节流（否则仍被旧窗口挡住）"


def test_b7_reset_tick_generation_noop_without_buffer(gov_env):
    """D4b 反侧：buffer 未创建时 no-op（不得因此创建 buffer / 不得武装）。"""
    gov.b7_reset()
    assert gov._B7_STATE["buffer"] is None

    assert hasattr(gov, "b7_reset_tick_generation"), "契约函数名固定：b7_reset_tick_generation"
    assert gov.b7_reset_tick_generation() is None
    assert gov._B7_STATE["buffer"] is None, "no-op 分支不得惰性创建 buffer"
    assert gov.b7_is_armed() is False, "no-op 分支不得改变武装位"


def test_b7_reset_tick_generation_resets_existing_buffer(gov_env):
    """D4b：已有 buffer → 归零；不得解武装、不得停 flusher。"""
    gov.b7_kick("step.ended")
    gov.b7_kick("session.idle")
    assert gov.b7_tick_stats()["generation"] == 2
    flusher = gov._B7_STATE["flusher"]

    assert gov.b7_reset_tick_generation() is None
    stats = gov.b7_tick_stats()
    assert stats["generation"] == 0, "reset 后 generation 应为 0，实际 %r" % stats["generation"]
    assert stats["pending"] is False
    assert gov._B7_STATE["buffer"] is not None, "reset 不得丢弃 buffer 单例"
    assert gov.b7_is_armed() is True, "reset 不得解武装"
    assert gov._B7_STATE["flusher"] is flusher and flusher.is_alive(), "reset 不得停 flusher"


# ---------------------------------------------------------------------------
# D4c：worker 代际遗留 tick 跳过（不抬 last_generation）
# ---------------------------------------------------------------------------


def _seed_worker_dirs(tmp_path):
    b7 = str(tmp_path / "b7")
    ledger = str(tmp_path / "events.jsonl")
    anchors = str(tmp_path / "anchors")
    os.makedirs(anchors, exist_ok=True)
    with open(ledger, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("")
    proto.ensure_b7_dir(b7)
    return b7, ledger, anchors


def test_worker_stale_generation_tick_skipped_without_bumping_last_generation(tmp_path, caplog):
    """D4c：旧进程代际遗留 tick（ts < started_at）跳过；随后更小 generation 的真实 tick 仍执行。"""
    b7, ledger, anchors = _seed_worker_dirs(tmp_path)
    cfg = worker.WorkerConfig(b7_path=b7, ledger=ledger, anchors=anchors)

    stale = proto.Tick(generation=109, reason="step.ended", ts="2020-01-01T00:00:00+00:00")
    proto.write_tick(b7, stale)
    state = worker.RuntimeState(started_at="2026-01-01T00:00:00+00:00")

    with caplog.at_level(logging.WARNING):
        rc = worker.run_once(cfg, state)
    assert rc == worker.EXIT_OK
    assert state.last_generation == 0, (
        "遗留 tick 不得抬升 last_generation，实际 %r（否则新 generation=1 被吞）"
        % state.last_generation
    )
    assert state.trips == 0, "遗留 tick 不得触发 trip，实际 %r" % state.trips

    stale_warns = [
        rec for rec in caplog.records
        if rec.levelno >= logging.WARNING
        and any(k in rec.getMessage() for k in _TERMINAL_WARN_KEYWORDS)
    ]
    assert len(stale_warns) == 1, "每个遗留 tick 恰 WARN 一次，实际 %r 条" % len(stale_warns)

    caplog.clear()
    state2 = worker.RuntimeState(started_at="2026-01-01T00:00:00+00:00")
    with caplog.at_level(logging.WARNING):
        worker.run_once(cfg, state2)
    stale_warns2 = [
        rec for rec in caplog.records
        if rec.levelno >= logging.WARNING
        and any(k in rec.getMessage() for k in _TERMINAL_WARN_KEYWORDS)
    ]
    assert len(stale_warns2) == 1, "同一遗留 tick 在新 state 上仍只 WARN 一次"
    assert state2.last_generation == 0

    real = proto.Tick(generation=1, reason="step.ended", ts=proto.utc_now_iso())
    proto.write_tick(b7, real)
    rc2 = worker.run_once(cfg, state2)
    assert rc2 == worker.EXIT_OK
    assert state2.last_generation == 1, (
        "代际遗留跳过后，generation=1 的真实 tick 必须被处理，实际 last_generation=%r"
        % state2.last_generation
    )
    assert state2.trips == 1, "真实 tick 应执行一趟 trip，实际 %r" % state2.trips


def test_worker_current_generation_tick_still_runs(tmp_path):
    """D4c 反侧：正常回合（tick.ts >= started_at）行为不变。"""
    b7, ledger, anchors = _seed_worker_dirs(tmp_path)
    cfg = worker.WorkerConfig(b7_path=b7, ledger=ledger, anchors=anchors)

    proto.write_tick(b7, proto.Tick(generation=7, reason="step.ended", ts=proto.utc_now_iso()))
    state = worker.RuntimeState(started_at="2026-01-01T00:00:00+00:00")

    assert worker.run_once(cfg, state) == worker.EXIT_OK
    assert state.last_generation == 7, "同代际 tick 必须照常处理，实际 %r" % state.last_generation
    assert state.trips == 1


def test_worker_tick_written_just_before_start_is_not_stale(tmp_path):
    """D4c 启动容差：`--once` 同步单趟「先写 tick 再起进程」不得被判代际遗留。

    标定见 `b7_worker._TICK_PREVIOUS_GENERATION_GRACE_S`（冷启动 <1s，容差 5s）。
    """
    b7, ledger, anchors = _seed_worker_dirs(tmp_path)
    cfg = worker.WorkerConfig(b7_path=b7, ledger=ledger, anchors=anchors)

    # tick 先落盘（约 1s 前），worker 随即启动：同代际真实 tick。
    tick_ts = proto.utc_now_iso()
    proto.write_tick(b7, proto.Tick(generation=3, reason="step.ended", ts=tick_ts))
    import datetime as _dt

    started = _dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(seconds=1)
    state = worker.RuntimeState(started_at=started.isoformat(timespec="milliseconds").replace("+00:00", "Z"))

    assert worker.run_once(cfg, state) == worker.EXIT_OK
    assert state.last_generation == 3, (
        "启动容差内的同代际 tick 必须照常处理，实际 last_generation=%r" % state.last_generation
    )
    assert state.trips == 1


# ---------------------------------------------------------------------------
# 缺陷 B1（阻断，2026-10-29 独立复核）：message.updated(completed) 是每步完成
# processor.ts:688 每个 process() cleanup 写 time.completed；只有最终 step 的
# finish=stop 才是回合完成；tool-calls/unknown 必须继续等待。
# ---------------------------------------------------------------------------


def test_b1_consumer_assistant_completed_requires_non_tool_finish():
    info_tc = {"role": "assistant", "finish": "tool-calls",
               "time": {"completed": 1793274326000}}
    assert gov._assistant_message_completed({"info": info_tc}) is False, \
        "finish=tool-calls 是中间 step，不得视为回合完成"

    info_unknown = {"role": "assistant", "finish": "unknown",
                    "time": {"completed": 1793274326000}}
    assert gov._assistant_message_completed({"info": info_unknown}) is False

    info_stop = {"role": "assistant", "finish": "stop",
                 "time": {"completed": 1793274326000}}
    assert gov._assistant_message_completed({"info": info_stop}) is True

    info_no_finish = {"role": "assistant", "time": {"completed": 1793274326000}}
    assert gov._assistant_message_completed({"info": info_no_finish}) is True, \
        "无法取 finish 时保留旧判据（completed int）"


def test_b1_consumer_multistep_does_not_kick_until_final_stop(gov_env):
    """事件级：中间 step completed(tool-calls) 不得 kick；最终 stop 才 kick。"""
    gov.feed_kernel_event(_message_updated(
        "evt_b1_tc", role="assistant", completed=1793274326000, finish="tool-calls"))
    assert gov.b7_tick_stats()["generation"] == 0, "tool-calls 中间 step 不得 kick"
    assert proto.read_tick(gov_env["b7_dir"]) is None

    gov.feed_kernel_event(_message_updated(
        "evt_b1_stop", role="assistant", completed=1793274329000, finish="stop"))
    tick = _flushed_tick(gov_env["b7_dir"])
    assert tick is not None and tick.reason == "message.completed"
