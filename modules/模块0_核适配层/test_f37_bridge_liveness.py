# -*- coding: utf-8 -*-
"""f37 W7 桥面活性与健康判定套件（叶 A；D1 / D2 桥侧 / D3 / D4 桥侧；红先证两跑制）。

契约（唯一依据）：`.trae/documents/20261029_模块0_F37事件活性与健康判定修复.md`
  §2.1 D1 桥↔核 SSE 帧活性看门（busy 进 active / 终态出 active / >N 静默 break）
  §2.2 D2 桥侧有界完成轮询（仅兜底；terminal_seen 守卫；120s 硬墙；env 开关）
  §2.3 D3 healthz.b7 pid/mtime 陈旧判定（只改 state，保留实际字段，HTTP 恒 200）
  §2.4 D4 换代前归档遗留 tick + 重置桥侧 tick 代际
  §2.5 窗口常量标定（N=30s / stale=8s / poll 1s / deadline 120s）

纪律（§四 4.13）：
- 先红后绿：本文件先于实现落盘并跑 RED（证据 `test_reports/f37/w7/fix/leafA_red.json`），
  实现后同文件跑 GREEN（`leafA_green.json`）。
- 有界：窗口常量在用例内降到 0.1–0.5s；禁止真实长 sleep / 无界等待；单条命令 ≤120s。
- 器械自检：每案断言「观测动作确实发生」（帧计数 / 日志命中 / 文件存在 / 归档文件内容）。
- 不触共享面：不连 8770 / 共享核 / worker，不跑真实回合（全部假 handle / 临时目录）。

运行：
    python -m pytest test_f37_bridge_liveness.py -q
"""

import asyncio
import http.client
import json
import logging
import os
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.b7_protocol as proto  # noqa: E402
import 模块0_核适配层.b7_worker as worker  # noqa: E402
import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as u0_kernel  # noqa: E402

_ISO = "2026-10-29T10:00:00+00:00"

# ---------------------------------------------------------------------------
# 夹具：隔离 b7 目录 / 日志目录（不碰生产 data/b7）
# ---------------------------------------------------------------------------


@pytest.fixture()
def b7_env(monkeypatch, tmp_path):
    b7dir = os.path.join(str(tmp_path), "b7")
    os.makedirs(b7dir, exist_ok=True)
    monkeypatch.setenv("EUREKA_B7_DIR", b7dir)
    monkeypatch.setenv("EUREKA_B7_LOG_DIR", os.path.join(str(tmp_path), "logs"))
    monkeypatch.setenv("EUREKA_B7_ENGINE", "ldr")
    monkeypatch.setenv("EUREKA_B7_WORKER_HOST", "off")
    monkeypatch.delenv("EUREKA_B7_GUARD", raising=False)
    return b7dir


@contextmanager
def _capture_bridge_log():
    """捕获 `u0.bridge` logger 记录（结构化日志判据用；退出即摘除）。"""
    records = []

    class _H(logging.Handler):
        def emit(self, record):  # noqa: D401
            records.append(record)

    handler = _H(level=logging.DEBUG)
    old_level = bridge.logger.level
    bridge.logger.addHandler(handler)
    bridge.logger.setLevel(logging.DEBUG)
    try:
        yield records
    finally:
        bridge.logger.removeHandler(handler)
        bridge.logger.setLevel(old_level)


def _stall_records(records):
    out = []
    for record in records:
        message = record.getMessage()
        if "kernel_frame_stall" not in message:
            continue
        payload = message.split("kernel_frame_stall", 1)[1].strip()
        out.append(json.loads(payload) if payload else {})
    return out


# ---------------------------------------------------------------------------
# D1 器械：假 handle（脚本化帧 + 停流）+ 假 handler（无真实 socket）
# ---------------------------------------------------------------------------


class _ScriptedHandle:
    """脚本化核事件流：先吐 events，再按 tail 模拟「停流 / 静默后 EOF」。"""

    def __init__(self, events, tail="stall", tail_s=0.0):
        self.events = list(events)
        self.tail = tail
        self.tail_s = tail_s
        self.cancel_observed = False
        self.closed = False

    def aiter(self):
        events = list(self.events)
        tail = self.tail
        tail_s = self.tail_s
        holder = self

        async def _gen():
            try:
                for event in events:
                    yield event
                if tail == "stall":
                    await asyncio.Event().wait()  # 上游客体停流：永不返回
                elif tail == "sleep_eof":
                    await asyncio.sleep(tail_s)
            except asyncio.CancelledError:
                holder.cancel_observed = True
                raise

        return _gen()

    async def aclose(self):
        self.closed = True


class _FakeWFile:
    def __init__(self):
        self.frames = []
        self._lock = threading.Lock()

    def write(self, data):
        with self._lock:
            self.frames.append(data)

    def flush(self):
        pass


class _FakeHandler:
    """`_stream_events` 依赖成员的最小替身（真实方法直接借用，无 socket）。"""

    _stream_events = bridge._BridgeHandler._stream_events
    _sse_heartbeat = bridge._BridgeHandler._sse_heartbeat

    def __init__(self, client_closed=False):
        self.wfile = _FakeWFile()
        self.connection = None
        self.server = None
        self.client_closed = client_closed

    def _client_closed(self):
        return self.client_closed

    def _client_closed_cached(self):
        return self.client_closed


def _status(sid, state):
    return {"type": "session.status", "data": {"sessionID": sid, "status": state}}


def _step_ended(sid):
    return {"type": "session.next.step.ended", "data": {"sessionID": sid}}


def _assistant_completed(sid, completed=1793274329000):
    return {
        "type": "message.updated",
        "data": {
            "sessionID": sid,
            "info": {
                "id": "msg_x",
                "role": "assistant",
                "time": {"created": 1793274325000, "completed": completed},
            },
        },
    }


def _run_stream(handler, handle, sid, timeout_s):
    """有界驱动 `_stream_events`：超时返回哨兵（不得无界等待）。"""

    async def _scenario():
        task = asyncio.create_task(handler._stream_events(handle, sid))
        try:
            reason, frames = await asyncio.wait_for(task, timeout_s)
        except asyncio.TimeoutError:
            forwarded = sum(1 for frame in handler.wfile.frames
                            if frame.startswith(b"data: "))
            return ("__no_termination__", forwarded, handle.cancel_observed)
        return (reason, frames, handle.cancel_observed)

    return asyncio.run(_scenario())


def _patch_stream_isolation(monkeypatch):
    """切断治理消费 / task 合成（本套件只测 SSE 流终止语义）。"""
    monkeypatch.setattr(bridge, "_dispatch_governance_event", lambda event: None)
    monkeypatch.setattr(
        bridge, "_task_synthesizer", SimpleNamespace(consume=lambda event: []))


# ---------------------------------------------------------------------------
# D1：帧活性看门
# ---------------------------------------------------------------------------


def test_d1_frame_stall_breaks_stream_and_logs_structured_evidence(monkeypatch):
    """busy 进 active → 停流 > N → 结构化日志 + 返回 kernel_frame_stall + 取消 pending。"""
    _patch_stream_isolation(monkeypatch)
    monkeypatch.setattr(bridge, "SSE_CLIENT_CHECK_INTERVAL_MS", 100)
    monkeypatch.setattr(bridge, "B7_SSE_FRAME_STALL_S", 0.2)

    handler = _FakeHandler()
    handle = _ScriptedHandle([_status("ses-stall", "busy")], tail="stall")
    with _capture_bridge_log() as records:
        reason, frames, cancelled = _run_stream(handler, handle, "ses-stall", 1.5)

    # 器械自检：帧确实到达（busy 帧已入 wfile）
    assert frames == 1, "观测动作未发生：busy 帧未转发（frames=%r）" % (frames,)
    assert b"session.status" in b"".join(handler.wfile.frames)

    assert reason == "kernel_frame_stall", "活跃回合停流必须触发帧活性看门（实际=%r）" % (reason,)
    assert cancelled is True, "pending_event 必须被取消（泄漏的挂起协程）"

    stalls = _stall_records(records)
    assert len(stalls) == 1, "必须恰好写一条 kernel_frame_stall 结构化日志"
    payload = stalls[0]
    assert payload.get("sessionID") == "ses-stall"
    assert payload.get("silentS", 0) > 0.2, "静默秒数必须超过阈值（实测 %r）" % (payload.get("silentS"),)
    assert payload.get("activeTurns") == 1, "活跃回合数必须可诊断"


def test_d1_idle_silence_never_stalls_or_reconnects(monkeypatch):
    """无 active 回合：静默只走心跳，不得触发 stall（空闲不得周期重连/刷日志）。"""
    _patch_stream_isolation(monkeypatch)
    monkeypatch.setattr(bridge, "SSE_CLIENT_CHECK_INTERVAL_MS", 100)
    monkeypatch.setattr(bridge, "B7_SSE_FRAME_STALL_S", 0.2)

    handler = _FakeHandler()
    # idle 帧后静默 0.5s（> 5 个检查周期、> 2 倍阈值）再 EOF
    handle = _ScriptedHandle([_status("ses-idle", "idle")], tail="sleep_eof", tail_s=0.5)
    with _capture_bridge_log() as records:
        reason, frames, _ = _run_stream(handler, handle, "ses-idle", 3.0)

    assert frames == 1, "器械自检：idle 帧必须到达（frames=%r）" % (frames,)
    assert reason == "kernel_eof", "空闲静默后正常 EOF（不得由看门打断，实际=%r）" % (reason,)
    assert not _stall_records(records), "无 active 回合时不得记录/触发帧停流"


def test_d1_stall_detection_disabled_when_constant_non_positive(monkeypatch):
    """`EUREKA_B7_SSE_FRAME_STALL_S <= 0` = 关闭（回退旧行为：静默只心跳）。"""
    _patch_stream_isolation(monkeypatch)
    monkeypatch.setattr(bridge, "SSE_CLIENT_CHECK_INTERVAL_MS", 100)
    monkeypatch.setattr(bridge, "B7_SSE_FRAME_STALL_S", 0.0)

    handler = _FakeHandler()
    handle = _ScriptedHandle([_status("ses-off", "busy")], tail="stall")
    with _capture_bridge_log() as records:
        reason, frames, _ = _run_stream(handler, handle, "ses-off", 0.8)

    assert frames == 1
    assert reason == "__no_termination__", "关闭开关后不得因停流打断（实际=%r）" % (reason,)
    assert not _stall_records(records)


def test_d1_turn_registry_enters_on_busy_and_exits_on_all_terminal_forms(monkeypatch):
    """真实终态只有 status=idle / assistant time.completed；step.ended 不是回合终态。

    缺陷 X1（2026-10-29 主线程走查）：eureka 回合内 thinking step 先发 `step.ended`，
    之后仍有最终 step。若把它当 terminal，会提前清 active（D1 看门退出）并置
    prompt 轮询 terminalSeen（D2 不再兜底）⇒ 最终终态丢失时 B7 仍可能不 kick。
    故 step.ended 只刷新 last_frame；它仍由消费侧 `_b7_turn_boundary` 做每步对账。
    """
    monkeypatch.setattr(bridge, "B7_SSE_FRAME_STALL_S", 30.0)
    track = bridge._sse_track_turn

    # 形态一：session.next.step.ended —— 非终态，必须保留 active 且不回传 terminal
    active = {}
    track(active, _status("s1", "busy"), 100.0)
    assert "s1" in active, "busy 必须进入 active"
    assert track(active, _step_ended("s1"), 100.5) is None, \
        "step.ended 不是最终终态，不得回传 terminal"
    assert "s1" in active, "step.ended 不得清除 active（D1 看门必须继续）"
    assert active["s1"]["last_frame"] == 100.5, "step.ended 只刷新 last_frame"

    # 形态二：status=idle 才是终态
    active = {}
    track(active, _status("s2", "busy"), 100.0)
    track(active, _step_ended("s2"), 100.2)
    assert track(active, _status("s2", "idle"), 100.5) == "s2"
    assert "s2" not in active, "status=idle 必须清除 active"

    # 形态三：assistant message.updated(time.completed) **不是回合终态**（B1）
    # 每个 step 的 process() cleanup 都会写 time.completed；completed 后仍可能有 busy
    # 与后续 step（现场 sse_ses_*.log:561→563→567→569）。
    active = {}
    track(active, _status("s3", "busy"), 100.0)
    assert track(active, _assistant_completed("s3"), 100.5) is None, \
        "message.updated(completed) 是每步完成，不得回传回合 terminal"
    assert "s3" in active, "message.updated(completed) 不得清除 active"
    assert track(active, _status("s3", "idle"), 101.0) == "s3"
    assert "s3" not in active, "只有 status=idle 才清除 active"

    # 非终态帧必须刷新 last_frame（活跃期帧间隔是看门底噪）
    active = {}
    track(active, _status("s4", "busy"), 100.0)
    track(active, {"type": "message.part.updated", "data": {"sessionID": "s4"}}, 101.25)
    assert active["s4"]["last_frame"] == 101.25, "任意同会话帧必须刷新 last_frame"

    # 无 completed 的 assistant 帧不得误判终态
    active = {}
    track(active, _status("s5", "busy"), 100.0)
    assert track(active, {"type": "message.updated",
                          "data": {"sessionID": "s5",
                                   "info": {"role": "assistant", "time": {"created": 1}}}},
                 100.5) is None
    assert "s5" in active, "无 time.completed 的 assistant 帧不构成终态"

    # 终态信号与 active 存在性解耦：快回合先终态（busy 未观测）也必须回传 sid 供 D2 标记
    active = {}
    assert track(active, _status("s6", "idle"), 100.0) == "s6", \
        "未观测 busy 的 idle 终态仍必须回传 sid（否则 D2 会重复 kick）"
    assert active == {}


# ---------------------------------------------------------------------------
# D2：桥侧有界完成轮询（兜底，不替代事件路径）
# ---------------------------------------------------------------------------


def _cleanup_prompt_turn(sid):
    bridge._b7_forget_prompt_turn(sid)


def test_d2_poll_skips_kick_when_sse_already_saw_terminal(b7_env):
    """SSE 终态先到（terminal_seen=True）→ 兜底轮询不 kick（防重复触发）。"""
    sid = "ses-d2-terminal-seen"
    kicks = []
    bridge._b7_register_prompt_turn(sid)
    try:
        bridge._b7_mark_prompt_turn_terminal(sid)
        stats = bridge._b7_prompt_poll_loop(
            sid, interval_s=0.01, deadline_s=5.0,
            probe=lambda session_id: True,
            sleep_fn=lambda seconds: None,
            kick=kicks.append,
        )
        assert stats["outcome"] == "terminal_event"
        assert stats["kicked"] is False
        assert stats["polls"] == 0, "终态已见时不得发起核轮询（实际 %r 次）" % (stats["polls"],)
        assert kicks == [], "终态已由事件路径 kick，兜底不得重复"
    finally:
        _cleanup_prompt_turn(sid)


def test_d2_poll_kicks_b7_when_kernel_reports_completion(b7_env):
    """核侧已完成且 SSE 没给终态 → 以 `prompt.poll.completed` 兜底 kick 一次。"""
    sid = "ses-d2-kick"
    kicks = []
    seen = []
    bridge._b7_register_prompt_turn(sid)
    try:
        def probe(session_id):
            seen.append(session_id)
            return True

        stats = bridge._b7_prompt_poll_loop(
            sid, interval_s=0.01, deadline_s=5.0, probe=probe,
            sleep_fn=lambda seconds: None, kick=kicks.append)
        assert seen == [sid], "轮询必须只针对已登记会话（自检：观测动作发生）"
        assert stats["outcome"] == "kicked"
        assert stats["kicked"] is True
        assert kicks == ["prompt.poll.completed"], "kick reason 必须可归因（实际 %r）" % (kicks,)
    finally:
        _cleanup_prompt_turn(sid)


def test_d2_poll_is_bounded_by_deadline(b7_env):
    """核始终未报完成 → deadline 到点停止，不 kick、不无界轮询。"""
    sid = "ses-d2-deadline"
    kicks = []
    bridge._b7_register_prompt_turn(sid)
    try:
        started = time.monotonic()
        stats = bridge._b7_prompt_poll_loop(
            sid, interval_s=0.01, deadline_s=0.06,
            probe=lambda session_id: False,
            sleep_fn=lambda seconds: time.sleep(0.01),
            kick=kicks.append,
        )
        elapsed = time.monotonic() - started
        assert stats["outcome"] == "deadline"
        assert stats["kicked"] is False
        assert kicks == []
        assert elapsed < 2.0, "deadline 必须内建（实际耗时 %.3fs）" % elapsed
        assert 1 <= stats["polls"] <= 10, "轮询次数须有界（实际 %r）" % (stats["polls"],)
    finally:
        _cleanup_prompt_turn(sid)


def test_d2_poll_swallows_probe_exception_and_keeps_polling(b7_env):
    """核读投影异常不得打断回合：吞掉记日志后继续轮询。"""
    sid = "ses-d2-exc"
    kicks = []
    calls = {"n": 0}
    bridge._b7_register_prompt_turn(sid)

    def probe(session_id):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("kernel read boom")
        return True

    try:
        with _capture_bridge_log() as records:
            stats = bridge._b7_prompt_poll_loop(
                sid, interval_s=0.01, deadline_s=5.0, probe=probe,
                sleep_fn=lambda seconds: None, kick=kicks.append)
        assert calls["n"] >= 2, "异常后必须继续轮询（实际 %r 次）" % (calls["n"],)
        assert stats["outcome"] == "kicked"
        assert kicks == ["prompt.poll.completed"]
        warnings = [r for r in records if r.levelno >= logging.WARNING
                    and "prompt" in r.getMessage()]
        assert warnings, "异常必须留痕（不得静默吞掉）"
    finally:
        _cleanup_prompt_turn(sid)


def test_d2_poll_switch_off_by_env(b7_env, monkeypatch):
    """`EUREKA_B7_PROMPT_POLL=0` 关闭兜底轮询（不登记、不起线程）。"""
    monkeypatch.setattr(bridge, "B7_PROMPT_POLL_ENABLED", False)
    sid = "ses-d2-off"
    assert bridge._b7_start_prompt_poll(sid) is None, "关闭开关不得起线程"
    assert sid not in bridge._ACTIVE_PROMPT_TURNS, "关闭开关不得登记活跃回合"


def test_d2_send_prompt_registers_turn_after_kernel_200(b7_env, monkeypatch):
    """prompt 核 200 后必登记活跃回合并起有界轮询（真实 HTTP 回路）。"""
    sid = "ses-d2-http"
    started = []

    async def _fake_send_prompt(session_id, text, agent=None):
        return {"info": {"id": "msg_fake", "role": "user"}, "parts": []}

    monkeypatch.setattr(bridge, "send_prompt", _fake_send_prompt)
    monkeypatch.setattr(bridge, "_b7_start_prompt_poll",
                        lambda session_id, turn=None: started.append((session_id, turn)))

    server = bridge.create_bridge_server("127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        try:
            body = json.dumps({"prompt": {"text": "hello"}}).encode("utf-8")
            conn.request("POST", "/api/session/%s/prompt" % sid, body=body,
                         headers={"Content-Type": "application/json"})
            response = conn.getresponse()
            response.read()
            status = response.status
        finally:
            conn.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    try:
        assert status == 200, "核受理必须回 200（实际 %r）" % (status,)
        assert sid in bridge._ACTIVE_PROMPT_TURNS, "核 200 后必须登记活跃回合"
        entry = bridge._ACTIVE_PROMPT_TURNS[sid]
        assert entry.get("terminalSeen") is False
        assert isinstance(entry.get("startedAt"), float)
        assert started and started[0][0] == sid, "必须为已登记会话起有界轮询线程"
        assert started[0][1] == entry.get("turn"), "轮询线程必须携带登记时生成的 turn token"
    finally:
        _cleanup_prompt_turn(sid)


# ---------------------------------------------------------------------------
# D3：healthz.b7 陈旧判定（pid 存活 / status.json mtime）
# ---------------------------------------------------------------------------


def _dead_pid() -> int:
    """取一个确定已死的 pid（短命子进程退出后其 pid 不再存活）。"""
    proc = subprocess.Popen([sys.executable, "-c", "pass"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=0x08000000 if os.name == "nt" else 0)
    proc.wait(timeout=30)
    pid = proc.pid
    deadline = time.monotonic() + 5.0
    while proto.pid_alive(pid) and time.monotonic() < deadline:
        time.sleep(0.02)
    assert not proto.pid_alive(pid), "器械自检：夹具 pid 必须已死（%r）" % (pid,)
    return pid


def _write_status(status_path, **overrides):
    payload = {
        "state": "running",
        "lagMs": 321,
        "queueDepth": 1,
        "coalesced": 7,
        "annotationsEmitted": 3,
        "persistentInconsistencies": 12,
        "supportedCount": 0,
        "watermark": {"last_seq": 42, "committed_bytes": 1024},
        "integrity": "ok",
        "pid": os.getpid(),
        "startedAt": _ISO,
    }
    payload.update(overrides)
    os.makedirs(os.path.dirname(status_path), exist_ok=True)
    with open(status_path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False)
    return payload


def test_d3_live_worker_with_fresh_status_stays_running(b7_env):
    """存活 pid + 新鲜 mtime → 不降级（正常在跑的 worker 不得被误报 failed）。"""
    status_path = os.path.join(b7_env, proto.STATUS_FILENAME)
    _write_status(status_path)
    block = bridge.b7_healthz_block()
    assert block["state"] == "running", "存活 worker 必须保持 running（实际 %r）" % (block["state"],)
    assert block["pid"] == os.getpid()


def test_d3_dead_pid_downgrades_state_but_preserves_fields(b7_env):
    """pid 已死 → 仅 state=failed，保留实际 pid / lagMs / integrity（可诊断）。"""
    status_path = os.path.join(b7_env, proto.STATUS_FILENAME)
    dead = _dead_pid()
    _write_status(status_path, pid=dead)
    with _capture_bridge_log() as records:
        block = bridge.b7_healthz_block()
    assert block["state"] == "failed", "死 pid 的 status.json 不得投影为 running"
    assert block["pid"] == dead, "必须保留实际 pid（诊断面），不得改写为 0"
    assert block["lagMs"] == 321, "必须保留实际 lagMs"
    assert block["integrity"] == "ok", "仅改 state；integrity 保留实际值"
    assert set(block) == set(bridge._B7_BLOCK_FIELDS) | {"outboxDepth", "outboxError"}, \
        "不得新增线上字段"
    warnings = [r for r in records if r.levelno >= logging.WARNING
                and "pid_dead" in r.getMessage()]
    assert len(warnings) == 1, "必须 warning 一次原因（pid_dead，实际 %r 条）" % (len(warnings),)


def test_d3_stale_status_mtime_downgrades_state_but_preserves_pid(b7_env):
    """status.json mtime 超 8s 阈值 → state=failed，pid 保留实际值。"""
    status_path = os.path.join(b7_env, proto.STATUS_FILENAME)
    _write_status(status_path)
    old = time.time() - 60.0
    os.utime(status_path, (old, old))
    with _capture_bridge_log() as records:
        block = bridge.b7_healthz_block()
    assert bridge.B7_STATUS_STALE_S == 8.0, "常量必须为 max(5×1s, 8s)=8.0（实际 %r）" % (
        bridge.B7_STATUS_STALE_S,)
    assert block["state"] == "failed", "心跳停摆的 status.json 不得投影为 running"
    assert block["pid"] == os.getpid(), "必须保留实际 pid"
    assert block["lagMs"] == 321
    warnings = [r for r in records if r.levelno >= logging.WARNING
                and "status_stale" in r.getMessage()]
    assert len(warnings) == 1, "必须 warning 一次原因（status_stale，实际 %r 条）" % (len(warnings),)


def test_d3_stale_http_stays_200_and_wire_shape_unchanged(b7_env):
    """陈旧判定只影响 state：HTTP 恒 200，线上块字段集合不变。"""
    status_path = os.path.join(b7_env, proto.STATUS_FILENAME)
    _write_status(status_path, pid=_dead_pid())

    server = bridge.create_bridge_server("127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        try:
            conn.request("GET", "/healthz")
            response = conn.getresponse()
            status = response.status
            payload = json.loads(response.read().decode("utf-8"))
        finally:
            conn.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    block = payload["data"]["b7"]
    assert status == 200, "healthz 不得因 B7 陈旧升级 5xx（实际 %r）" % (status,)
    assert block["state"] == "failed"
    assert set(block) == set(bridge._B7_BLOCK_FIELDS) | {"outboxDepth", "outboxError"}
    assert block["pid"] != 0, "字段保留（不得退回固定 failed 块形状）"


# ---------------------------------------------------------------------------
# D4：换届归档遗留 tick
# ---------------------------------------------------------------------------


def _tick_path(b7dir):
    return proto.protocol_path(b7dir, proto.TICK_FILENAME)


def _write_tick(b7dir, generation=109):
    path = _tick_path(b7dir)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"generation": generation, "reason": "step.ended", "ts": _ISO}, handle)
    return path


def test_d4_archive_stale_tick_preserves_evidence(b7_env):
    """遗留 tick.json → 原子改名归档（内容保真），原文件消失。"""
    path = _write_tick(b7_env, 109)
    archived = bridge._b7_archive_stale_tick()
    assert archived and os.path.isfile(archived), "归档文件必须存在（实际 %r）" % (archived,)
    assert not os.path.exists(path), "原 tick.json 必须消失（否则新 worker 仍读旧代际）"
    assert os.path.basename(archived).startswith("tick.stale."), "归档命名须可识别"
    with open(archived, "r", encoding="utf-8") as handle:
        doc = json.load(handle)
    assert doc["generation"] == 109, "归档必须保真（证据可回溯）"
    # 无遗留 tick 再调用 → 幂等 None
    assert bridge._b7_archive_stale_tick() is None


def test_d4_archive_without_tick_is_noop(b7_env):
    assert not os.path.exists(_tick_path(b7_env))
    assert bridge._b7_archive_stale_tick() is None


def test_d4_spawn_archives_and_resets_before_worker_spawn(b7_env, monkeypatch):
    """`_b7_spawn_worker_locked` 必须在拉起 worker 之前完成归档 + 代际重置。"""
    path = _write_tick(b7_env, 109)
    order = []

    class _GovStub:
        def b7_reset_tick_generation(self):
            order.append("reset")

    class _LogHandle:
        def close(self):
            pass

    def _fake_spawn(command=None):
        order.append("spawn")
        assert not os.path.exists(path), "拉起 worker 前遗留 tick 必须已归档"
        assert any(name.startswith("tick.stale.") for name in os.listdir(b7_env)), \
            "拉起前必须已留档"
        return SimpleNamespace(pid=4242), _LogHandle()

    monkeypatch.setattr(bridge, "_gov_consumer", _GovStub())
    monkeypatch.setattr(bridge, "_b7_spawn_worker", _fake_spawn)

    saved_state = dict(bridge._B7_HOST_STATE)
    try:
        bridge._B7_HOST_STATE.update({"running": True, "proc": None, "pid": 0,
                                      "logHandle": None, "spawned": 0})
        pid = bridge._b7_spawn_worker_locked(time.monotonic())
        assert pid == 4242
        assert order == ["reset", "spawn"], "顺序必须为 reset→spawn（实际 %r）" % (order,)
    finally:
        bridge._B7_HOST_STATE.clear()
        bridge._B7_HOST_STATE.update(saved_state)


def test_d4_reset_tick_generation_contract_via_gov(b7_env, monkeypatch):
    """归档 + 代际重置后：首个真实 tick 的 generation=1，且新 worker 判定为「新」。

    跨叶契约（变更档 §2.4）：桥在 spawn 前调用 `b7_reset_tick_generation()`（叶 B 提供，
    本叶用 `getattr` 容错）。叶 B 已落地的环境下本用例走**真实契约函数**验证：
    桥侧历史代际（如 5）被清零 → 下一 tick = generation 1 → `_tick_is_new` 为真。
    未落地环境 `pytest.skip`（不伪造绿）。
    """
    path = _write_tick(b7_env, 109)
    bridge._b7_archive_stale_tick()
    assert not os.path.exists(path)

    reset_contract = getattr(gov, "b7_reset_tick_generation", None)
    if reset_contract is None:
        pytest.skip("叶 B 契约 b7_reset_tick_generation 未落地：桥侧代际重置当前不可判定")

    gov.b7_reset()  # 测试隔离：清模块级单例（不写盘）
    try:
        gov.b7_arm_runtime()
        for _ in range(5):  # 模拟「上一进程代际」留下的桥侧计数
            gov.b7_kick("legacy")
        assert gov.b7_tick_stats()["generation"] == 5, "器械自检：代际须先被抬高"

        reset_contract()  # 契约：桥侧代际归零
        assert gov.b7_tick_stats()["generation"] == 0, "契约函数必须清零桥侧 generation"

        generation = gov.b7_kick("step.ended")
        assert generation == 1, "代际重置后首个 tick 必须为 1（实际 %r）" % (generation,)
        assert gov.b7_force_flush() is not None
        tick = proto.read_tick(b7_env)
        assert tick is not None and tick.generation == 1, "落盘 tick 必须为 generation=1"

        state = worker.RuntimeState(started_at=_ISO)
        assert state.last_generation == 0
        assert worker._tick_is_new(state, tick) is True, "generation 1 > last_generation 0 必被处理"
        # 反事实：旧代际 tick 会把 last_generation 抬到 109，后续 1..n 全被吞
        stale = proto.Tick(generation=109, reason="step.ended", ts=_ISO)
        assert worker._tick_is_new(state, stale) is True
        state.last_generation = 109
        assert worker._tick_is_new(state, tick) is False, \
            "未归档旧 tick 时新 tick 被判旧（现场缺陷 D4 的机理，证明判据有区分力）"
    finally:
        gov.b7_reset()

# ---------------------------------------------------------------------------
# D2 组长集成补强（2026-10-29）：本回合投影判定（防上一回合 completed 假命中）
# ---------------------------------------------------------------------------


def _install_projection(monkeypatch, messages, busy):
    async def _fake_messages(_sid):
        return messages

    async def _fake_busy(_sid):
        return busy

    monkeypatch.setattr(bridge, "fetch_session_messages", _fake_messages)
    monkeypatch.setattr(bridge, "fetch_session_busy", _fake_busy)


def test_d2_projection_ignores_previous_turn_completed(b7_env, monkeypatch):
    """历史上一回合的 completed assistant 不得被判成本回合完成（防假 kick）。"""
    sid = "ses-prev"
    bridge._b7_register_prompt_turn(sid)
    try:
        now_ms = int(time.time() * 1000)
        _install_projection(monkeypatch, [
            {"type": "user", "time": {"created": now_ms - 60_000}},
            {"type": "assistant", "time": {"created": now_ms - 59_000, "completed": now_ms - 58_000}},
        ], busy=False)
        assert bridge._b7_prompt_completed(sid) is False, \
            "上一回合 completed 不得误判本回合完成"
    finally:
        bridge._b7_forget_prompt_turn(sid)


def test_d2_projection_accepts_current_turn_completed(b7_env, monkeypatch):
    """本回合 user 锚点之后的 assistant completed 必须判完成。"""
    sid = "ses-curr"
    bridge._b7_register_prompt_turn(sid)
    try:
        now_ms = int(time.time() * 1000)
        _install_projection(monkeypatch, [
            {"type": "user", "time": {"created": now_ms - 300}},
            {"type": "assistant", "time": {"created": now_ms - 200, "completed": now_ms - 100}},
        ], busy=False)
        assert bridge._b7_prompt_completed(sid) is True
    finally:
        bridge._b7_forget_prompt_turn(sid)


def test_d2_busy_true_never_completes_and_busy_false_needs_latest_assistant(b7_env, monkeypatch):
    """B1 后：busy=True 一律不完成；busy=False 还需**最新 assistant** 已完成。

    旧断言「见过 busy 后 idle 即完成」正是 B1 的假闭合口径（completed 是每步完成），
    按缺陷修复必然连带改判：busy 只用于置 `sawBusy` 观测，不单独构成完成。
    """
    sid = "ses-race"
    turn = bridge._b7_register_prompt_turn(sid)
    try:
        _install_projection(monkeypatch, [], busy=True)
        assert bridge._b7_prompt_completed(sid, turn) is False
        assert bridge.b7_prompt_turn_snapshot()[sid]["sawBusy"] is True

        _install_projection(monkeypatch, [], busy=False)
        assert bridge._b7_prompt_completed(sid, turn) is False, \
            "busy=False 但没有本回合 assistant 完成 → 不得判完成"

        now = int(time.time() * 1000)
        _install_projection(monkeypatch, [
            _projected_message("msg_u", "user", now - 900),
            _projected_message("msg_a", "assistant", now - 800, completed=now - 700),
        ], busy=False)
        assert bridge._b7_prompt_completed(sid, turn) is True, \
            "busy=False + 最新 assistant completed 才判完成"
    finally:
        bridge._b7_forget_prompt_turn(sid, turn)


# ---------------------------------------------------------------------------
# 缺陷 X1（P0，2026-10-29 主线程走查）：step.ended 不是最终终态
# ---------------------------------------------------------------------------


def test_x1_step_ended_does_not_mark_prompt_terminal_and_poll_still_kicks(b7_env, monkeypatch):
    """先 step.ended 后无 idle/completed：active 仍在、prompt 轮询仍会 kick。

    复刻 `_stream_events` 的调用序列：只有 `_sse_track_turn` 回传 terminal 时才
    `_b7_mark_prompt_turn_terminal`。step.ended 不回传 ⇒ terminalSeen 必须仍为 False，
    D2 兜底轮询必须继续并在核侧完成时 kick。
    """
    sid = "ses-x1"
    turn = bridge._b7_register_prompt_turn(sid)
    kicks = []
    try:
        active = {}
        assert bridge._sse_track_turn(active, _status(sid, "busy"), 100.0) is None
        # step.ended（thinking step 结束）不应终止回合
        terminal = bridge._sse_track_turn(active, _step_ended(sid), 100.5)
        if terminal is not None:
            bridge._b7_mark_prompt_turn_terminal(sid, turn)
        assert sid in active, "step.ended 后 active 必须仍在（D1 看门继续）"
        assert bridge.b7_prompt_turn_snapshot()[sid]["terminalSeen"] is False, \
            "step.ended 不得把 prompt 轮询标记为已见终态"
        assert bridge.b7_prompt_turn_snapshot()[sid]["turn"] == turn

        stats = bridge._b7_prompt_poll_loop(
            sid, turn=turn,
            interval_s=0.0, deadline_s=5.0,
            probe=lambda _sid: True,
            sleep_fn=lambda _s: False,
            kick=lambda reason: kicks.append(reason),
        )
        assert stats["outcome"] == "kicked", "step.ended 后 D2 兜底仍须 kick（实际 %r）" % (stats,)
        assert kicks == ["prompt.poll.completed"]
    finally:
        bridge._b7_forget_prompt_turn(sid, turn)


# ---------------------------------------------------------------------------
# 缺陷 X2（P1，2026-10-29 主线程走查）：旧轮询线程不得注销新回合
# ---------------------------------------------------------------------------


def test_x2_register_returns_monotonic_turn_token():
    sid = "ses-x2-token"
    try:
        t1 = bridge._b7_register_prompt_turn(sid)
        t2 = bridge._b7_register_prompt_turn(sid)
        assert isinstance(t1, int) and isinstance(t2, int)
        assert t2 > t1, "每次登记必须生成单调 turn token（t1=%r t2=%r）" % (t1, t2)
        assert bridge.b7_prompt_turn_snapshot()[sid]["turn"] == t2
    finally:
        bridge._b7_forget_prompt_turn(sid)


def test_x2_forget_with_stale_token_keeps_new_turn():
    sid = "ses-x2-forget"
    t1 = bridge._b7_register_prompt_turn(sid)
    t2 = bridge._b7_register_prompt_turn(sid)
    try:
        bridge._b7_forget_prompt_turn(sid, t1)
        snap = bridge.b7_prompt_turn_snapshot()
        assert sid in snap, "旧 token 的 forget 不得删除新回合登记"
        assert snap[sid]["turn"] == t2
        bridge._b7_forget_prompt_turn(sid, t2)
        assert sid not in bridge.b7_prompt_turn_snapshot(), "同 token 才允许注销"
    finally:
        bridge._b7_forget_prompt_turn(sid)


def test_x2_old_poll_worker_does_not_unregister_new_turn(b7_env):
    """旧轮询线程收束（superseded）后，新回合登记必须仍在。"""
    sid = "ses-x2-worker"
    t1 = bridge._b7_register_prompt_turn(sid)
    t2 = bridge._b7_register_prompt_turn(sid)
    try:
        bridge._b7_prompt_poll_worker(sid, t1)
        snap = bridge.b7_prompt_turn_snapshot()
        assert sid in snap, "旧线程 finally 不得注销新回合"
        assert snap[sid]["turn"] == t2
    finally:
        bridge._b7_forget_prompt_turn(sid)


def test_x2_terminal_mark_with_stale_token_does_not_touch_new_turn():
    sid = "ses-x2-terminal"
    t1 = bridge._b7_register_prompt_turn(sid)
    t2 = bridge._b7_register_prompt_turn(sid)
    try:
        bridge._b7_mark_prompt_turn_terminal(sid, t1)
        assert bridge.b7_prompt_turn_snapshot()[sid]["terminalSeen"] is False, \
            "旧 token 的 terminal 标记不得误伤新回合"
        bridge._b7_mark_prompt_turn_terminal(sid, t2)
        assert bridge.b7_prompt_turn_snapshot()[sid]["terminalSeen"] is True
    finally:
        bridge._b7_forget_prompt_turn(sid)


def test_x2_completed_with_stale_token_is_superseded_without_touching_new(b7_env, monkeypatch):
    sid = "ses-x2-completed"
    t1 = bridge._b7_register_prompt_turn(sid)
    t2 = bridge._b7_register_prompt_turn(sid)
    try:
        _install_projection(monkeypatch, [], busy=True)
        assert bridge._b7_prompt_completed(sid, t1) is True, \
            "被覆盖的旧回合应判 superseded（收束），而非完成新回合"
        snap = bridge.b7_prompt_turn_snapshot()[sid]
        assert snap["turn"] == t2
        assert snap["sawBusy"] is False, "旧 token 不得修改新回合的 sawBusy"
    finally:
        bridge._b7_forget_prompt_turn(sid)


# ---------------------------------------------------------------------------
# 缺陷 B1（阻断，2026-10-29 独立复核）：message.updated(time.completed) 是每步完成
# 证据：processor.ts:688 每 process() cleanup 写 completed；prompt.ts:1199-1216 每步新
# assistant；现场 sse_ses_*.log:561→563→567→569（completed 后仍有 busy→idle）。
# ---------------------------------------------------------------------------


def _projected_message(msg_id, mtype, created, *, completed=None, finish=None,
                       content=None):
    """**真实** `fetch_session_messages` 投影形状：顶层 `{id,type,time,content,model}`。

    来源 `u0_kernel_adapter.py:933 _project_message`（不含 finish；finish 仅用于
    add-only 兼容用例）。time.completed 为毫秒 int。
    """
    message = {
        "id": msg_id,
        "type": mtype,
        "time": {"created": created},
        "content": [] if content is None else content,
        "model": {"providerID": "Cherry-deepseek", "modelID": "deepseek-flash"},
    }
    if completed is not None:
        message["time"]["completed"] = completed
    if finish is not None:
        message["finish"] = finish
    return message


def test_b1_real_projection_shape_is_pinned():
    """钉真实投影形状（防止用简化假形状通过 B1 用例）。"""
    message = _projected_message("msg_a", "assistant", 1793274325000,
                                 completed=1793274326000)
    assert set(message) == {"id", "type", "time", "content", "model"}, \
        "真实投影形状必须为 {id,type,time,content,model}"
    assert isinstance(message["time"]["completed"], int)


def test_b1_multistep_mid_step_never_terminal(b7_env, monkeypatch):
    """step1 completed(tool-calls) + step2 open + busy=True → 不完成、active 仍在。"""
    sid = "ses-b1-multi"
    turn = bridge._b7_register_prompt_turn(sid)
    try:
        now = int(time.time() * 1000)
        _install_projection(monkeypatch, [
            _projected_message("msg_u", "user", now - 900),
            _projected_message("msg_s1", "assistant", now - 800,
                               completed=now - 700,
                               finish="tool-calls",
                               content=[{"type": "tool", "name": "bash"}]),
            _projected_message("msg_s2", "assistant", now - 600,
                               content=[{"type": "text", "text": "working"}]),
        ], busy=True)
        assert bridge._b7_prompt_completed(sid, turn) is False, \
            "mid-step completed + busy=True 不得判回合完成"

        active = {}
        assert bridge._sse_track_turn(active, _status(sid, "busy"), 100.0) is None
        assert bridge._sse_track_turn(active, _assistant_completed(sid), 100.5) is None, \
            "message.updated(completed) 不得回传回合 terminal"
        assert sid in active, "mid-step completed 后 active 必须仍在"
        assert bridge.b7_prompt_turn_snapshot()[sid]["terminalSeen"] is False
    finally:
        bridge._b7_forget_prompt_turn(sid, turn)


def test_b1_latest_assistant_incomplete_is_not_complete(b7_env, monkeypatch):
    """必须取本回合**最新** assistant：step1 completed、step2 open、busy=False → False。"""
    sid = "ses-b1-latest"
    turn = bridge._b7_register_prompt_turn(sid)
    try:
        now = int(time.time() * 1000)
        _install_projection(monkeypatch, [
            _projected_message("msg_u", "user", now - 900),
            _projected_message("msg_s1", "assistant", now - 800, completed=now - 700),
            _projected_message("msg_s2", "assistant", now - 600),
        ], busy=False)
        assert bridge._b7_prompt_completed(sid, turn) is False, \
            "any(completed) 是 B1 假闭合；必须 latest assistant 已完成"
    finally:
        bridge._b7_forget_prompt_turn(sid, turn)


def test_b1_busy_true_never_completes_even_if_latest_completed(b7_env, monkeypatch):
    sid = "ses-b1-busy"
    turn = bridge._b7_register_prompt_turn(sid)
    try:
        now = int(time.time() * 1000)
        _install_projection(monkeypatch, [
            _projected_message("msg_u", "user", now - 900),
            _projected_message("msg_a", "assistant", now - 800, completed=now - 700),
        ], busy=True)
        assert bridge._b7_prompt_completed(sid, turn) is False, \
            "busy=True 一律不得判回合完成（即使 latest assistant 已 completed）"
        assert bridge.b7_prompt_turn_snapshot()[sid]["sawBusy"] is True
    finally:
        bridge._b7_forget_prompt_turn(sid, turn)


def test_b1_final_stop_and_idle_completes(b7_env, monkeypatch):
    sid = "ses-b1-final"
    turn = bridge._b7_register_prompt_turn(sid)
    try:
        now = int(time.time() * 1000)
        _install_projection(monkeypatch, [
            _projected_message("msg_u", "user", now - 900),
            _projected_message("msg_s1", "assistant", now - 800,
                               completed=now - 750, finish="tool-calls"),
            _projected_message("msg_s2", "assistant", now - 600,
                               completed=now - 500, finish="stop"),
        ], busy=False)
        assert bridge._b7_prompt_completed(sid, turn) is True, \
            "latest assistant completed + busy=False 才是回合完成"
    finally:
        bridge._b7_forget_prompt_turn(sid, turn)


# ---------------------------------------------------------------------------
# B1.2：必须用**真实 `_project_message`** 产出的投影（不得测试镜像实现）
# ---------------------------------------------------------------------------


def _real_projection(info: dict, parts=None) -> dict:
    """真实 `u0_kernel_adapter._project_message({info,parts})` 产出（非手写投影）。"""
    projected = u0_kernel._project_message({"info": info, "parts": [] if parts is None else parts})
    assert isinstance(projected, dict), "真实投影不得返回 None（fixture 非法）"
    return projected


def test_b1_real_project_message_carries_finish_add_only():
    """`_project_message` 必须 add-only 投影 `info.finish`（B1.2）。"""
    with_finish = _real_projection({
        "id": "msg_a", "role": "assistant", "finish": "tool-calls",
        "time": {"created": 1793274325000, "completed": 1793274326000},
    }, parts=[{"type": "text", "text": "done", "id": "prt_1", "messageID": "msg_a"}])
    assert with_finish.get("finish") == "tool-calls", \
        "真实投影必须携带 info.finish（否则桥侧 finish 分支恒为 None）"
    # 既有字段不因 add-only 丢失
    for key in ("id", "type", "time", "content"):
        assert key in with_finish

    without_finish = _real_projection({
        "id": "msg_u", "role": "user", "time": {"created": 1793274324000},
    })
    assert "finish" not in without_finish, "缺失 finish 不得伪造"


def test_b1_real_projection_multistep_tool_calls_not_complete(b7_env, monkeypatch):
    """真实投影：step1 finish=tool-calls completed + step2 open + busy=True → False。"""
    sid = "ses-b12-multi"
    turn = bridge._b7_register_prompt_turn(sid)
    try:
        now = int(time.time() * 1000)
        projected = [
            _real_projection({"id": "msg_u", "role": "user",
                              "time": {"created": now - 900}}),
            _real_projection({"id": "msg_s1", "role": "assistant", "finish": "tool-calls",
                              "time": {"created": now - 800, "completed": now - 700}}),
            _real_projection({"id": "msg_s2", "role": "assistant", "finish": None,
                              "time": {"created": now - 600}}),
        ]
        assert projected[1].get("finish") == "tool-calls", "器械自检：真实投影必须带 finish"
        _install_projection(monkeypatch, projected, busy=True)
        assert bridge._b7_prompt_completed(sid, turn) is False
    finally:
        bridge._b7_forget_prompt_turn(sid, turn)


def test_b1_real_projection_tool_calls_idle_is_not_complete(b7_env, monkeypatch):
    """反例：真实投影 latest finish=tool-calls + busy=False（中间 step 短暂 idle）→ False。"""
    sid = "ses-b12-idle"
    turn = bridge._b7_register_prompt_turn(sid)
    try:
        now = int(time.time() * 1000)
        projected = [
            _real_projection({"id": "msg_u", "role": "user",
                              "time": {"created": now - 900}}),
            _real_projection({"id": "msg_s1", "role": "assistant", "finish": "tool-calls",
                              "time": {"created": now - 800, "completed": now - 700}}),
        ]
        _install_projection(monkeypatch, projected, busy=False)
        assert bridge._b7_prompt_completed(sid, turn) is False, \
            "真实 finish=tool-calls 即使 busy=False 也不得判回合完成（防中间 step 假 kick）"
    finally:
        bridge._b7_forget_prompt_turn(sid, turn)


def test_b1_real_projection_stop_idle_completes(b7_env, monkeypatch):
    sid = "ses-b12-stop"
    turn = bridge._b7_register_prompt_turn(sid)
    try:
        now = int(time.time() * 1000)
        projected = [
            _real_projection({"id": "msg_u", "role": "user",
                              "time": {"created": now - 900}}),
            _real_projection({"id": "msg_s", "role": "assistant", "finish": "stop",
                              "time": {"created": now - 800, "completed": now - 700}}),
        ]
        _install_projection(monkeypatch, projected, busy=False)
        assert bridge._b7_prompt_completed(sid, turn) is True
    finally:
        bridge._b7_forget_prompt_turn(sid, turn)


def test_b1_real_projection_without_finish_keeps_legacy_fallback(b7_env, monkeypatch):
    """旧投影无 finish：completed + busy=False 的退化判据必须保留。"""
    sid = "ses-b12-legacy"
    turn = bridge._b7_register_prompt_turn(sid)
    try:
        now = int(time.time() * 1000)
        projected = [
            _real_projection({"id": "msg_u", "role": "user",
                              "time": {"created": now - 900}}),
            _real_projection({"id": "msg_a", "role": "assistant",
                              "time": {"created": now - 800, "completed": now - 700}}),
        ]
        assert "finish" not in projected[1]
        _install_projection(monkeypatch, projected, busy=False)
        assert bridge._b7_prompt_completed(sid, turn) is True, \
            "无 finish 时保留最新 assistant completed + busy=False 的兼容判据"
    finally:
        bridge._b7_forget_prompt_turn(sid, turn)


# ---------------------------------------------------------------------------
# W2（警示）：terminalSeen 不得早于治理队列成功入队
# ---------------------------------------------------------------------------


def test_w2_terminal_mark_requires_enqueue_success(b7_env, monkeypatch):
    monkeypatch.setattr(bridge, "SSE_CLIENT_CHECK_INTERVAL_MS", 50)
    monkeypatch.setattr(bridge, "B7_SSE_FRAME_STALL_S", 30.0)

    for enqueued in (False, True):
        sid = "ses-w2-%s" % enqueued
        turn = bridge._b7_register_prompt_turn(sid)
        try:
            monkeypatch.setattr(bridge, "_dispatch_governance_event",
                                lambda event, ok=enqueued: ok)
            handler = _FakeHandler()
            handle = _ScriptedHandle(
                [_status(sid, "busy"), _status(sid, "idle")],
                tail="sleep_eof", tail_s=0.1)
            reason, frames, _ = _run_stream(handler, handle, sid, 2.0)
            assert reason == "kernel_eof", "器械自检：idle 后正常 EOF（实际 %r）" % (reason,)
            assert frames == 2, "器械自检：busy/idle 两帧必须都已转发（实际 %r）" % (frames,)
            assert bridge.b7_prompt_turn_snapshot()[sid]["terminalSeen"] is enqueued, \
                "仅治理队列成功入队后才可置 terminalSeen"
        finally:
            bridge._b7_forget_prompt_turn(sid, turn)


def test_w2_dispatch_returns_bool_and_false_on_full(monkeypatch):
    import queue as _queue

    class _FullQueue:
        def put_nowait(self, event):
            raise _queue.Full

    class _OkQueue:
        def put_nowait(self, event):
            return None

    monkeypatch.setattr(bridge, "_ensure_governance_consumer", lambda: _FullQueue())
    assert bridge._dispatch_governance_event({"type": "session.status"}) is False
    monkeypatch.setattr(bridge, "_ensure_governance_consumer", lambda: _OkQueue())
    assert bridge._dispatch_governance_event({"type": "session.status"}) is True


# ---------------------------------------------------------------------------
# W4（警示）：pending_event.cancel() 后必须有界 await 收束
# ---------------------------------------------------------------------------


def test_w4_cancel_pending_task_is_reaped():
    async def _scenario():
        task = asyncio.create_task(asyncio.Event().wait())
        await bridge._cancel_pending_task(task)
        return task.done()

    assert asyncio.run(_scenario()) is True, "取消后 pending task 必须 done（无句柄泄漏）"


def test_w4_stall_path_awaits_cancel(monkeypatch):
    _patch_stream_isolation(monkeypatch)
    monkeypatch.setattr(bridge, "SSE_CLIENT_CHECK_INTERVAL_MS", 100)
    monkeypatch.setattr(bridge, "B7_SSE_FRAME_STALL_S", 0.2)

    calls = []
    real = bridge._cancel_pending_task

    async def _recording(task):
        calls.append(task)
        await real(task)

    monkeypatch.setattr(bridge, "_cancel_pending_task", _recording)

    handler = _FakeHandler()
    handle = _ScriptedHandle([_status("ses-w4", "busy")], tail="stall")
    reason, frames, cancelled = _run_stream(handler, handle, "ses-w4", 1.5)

    assert reason == "kernel_frame_stall"
    assert calls and calls[0].done() is True, "stall 路径必须 await 取消后的 pending task"
    assert cancelled is True, "器械自检：上游生成器确实收到 CancelledError"

# ---------------------------------------------------------------------------
# F701-a：可观测心跳 —— 长 task 等待（暂无领域帧）不误判 kernel_frame_stall
# ---------------------------------------------------------------------------


def test_sse_stream_alive_uses_kernel_stream_activity():
    now = 1000.0

    class Fresh:
        last_stream_activity_monotonic = 995.0

    class Stale:
        last_stream_activity_monotonic = 960.0

    class NoAttr:
        pass

    assert bridge._sse_stream_alive(Fresh(), now, 30.0) is True
    assert bridge._sse_stream_alive(Stale(), now, 30.0) is False
    assert bridge._sse_stream_alive(NoAttr(), now, 30.0) is False


def test_iter_sse_raw_surfaces_comment_heartbeat_via_on_line():
    lines = [": hb", "", 'data: {"type":"x"}', ""]

    class FakeResponse:
        async def aiter_lines(self):
            for ln in lines:
                yield ln

    async def _run():
        ticks, events = [], []
        async for ev in u0_kernel._iter_sse_raw(FakeResponse(), on_line=ticks.append):
            events.append(ev)
        return ticks, events

    ticks, events = asyncio.run(_run())
    assert ": hb" in ticks
    assert events and events[0].get("type") == "x"


def test_event_stream_handle_updates_activity_on_heartbeat():
    lines = [": hb", "", 'data: {"type":"y"}', ""]

    class FakeResponse:
        async def aiter_lines(self):
            for ln in lines:
                yield ln

    async def _run():
        handle = u0_kernel.EventStreamHandle(response=FakeResponse())
        assert handle.last_stream_activity_monotonic == 0.0
        seen = []
        async for ev in handle.aiter_raw():
            seen.append(ev)
        return handle, seen

    handle, seen = asyncio.run(_run())
    assert handle.last_stream_activity_monotonic > 0.0
    assert seen and seen[0].get("type") == "y"
