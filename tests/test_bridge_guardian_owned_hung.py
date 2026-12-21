# -*- coding: utf-8 -*-
"""桥守护「owned-but-hung（活而失联）」覆盖：红先证 + GREEN 通道 A 套件。

隔离声明：不启动真实桥/守护进程、不触碰真实端口与现场栈；全部 fake proc + 假时钟。
覆盖：
- SharedBridgeSupervisor：owned-hung（health 连续 miss + 端口仍监听 + owned pid 匹配）
  → 精确 terminate 恰一次 + 清 stale sidecar + `_restart_once(reason='owned_hung')` 恰一次；
- SharedBridgeSupervisor：外来占口（无 owned / sidecar pid 不匹配）→ 保守 skipped_occupied，永不杀；
- SharedBridgeSupervisor：单次 miss（< miss_threshold）→ 不动作（P3 slow≠dead），健康后清零；
- BridgeGuardian：周期健康探测（可注入 now/sleep）连续 miss 且进程存活 → owned-hung
  走既有退避 respawn；单次 miss 不动作；
- u0_bridge_standalone.resolve_kernel_endpoint：prokaryon strict 显式 base 在核暂未健康时保留。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MODULES = os.path.join(_ROOT, "modules")
_ADAPTER = os.path.join(_MODULES, "模块0_核适配层")
for _p in (_ROOT, _MODULES, _ADAPTER):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bridge_guardian as bg  # noqa: E402


class FakeClock:
    def __init__(self):
        self.now = 1_000_000.0
        self.sleeps = []

    def time(self):
        return self.now

    def sleep(self, d):
        self.sleeps.append(d)
        self.now += d


class FakeLock:
    def __init__(self):
        self.busy = False
        self.acquired = 0
        self.released = 0

    def acquire(self):
        if self.busy:
            return False
        self.acquired += 1
        return True

    def release(self):
        self.released += 1


class FakeProc:
    """可控进程替身：alive 用 poll() 呈现；terminate 记录次数并置死。"""

    def __init__(self, pid):
        self.pid = pid
        self.alive = True
        self.terminate_calls = 0

    def poll(self):
        return None if self.alive else 0

    def terminate(self):
        self.terminate_calls += 1
        self.alive = False

    def kill(self):
        self.terminate()

    def wait(self, timeout=None):
        time.sleep(0.001)
        if not self.alive:
            return 0
        raise subprocess.TimeoutExpired("fake-bridge", timeout)


def write_sidecar(path, pid, port=59999, ready=True):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"ready": ready, "pid": pid, "bridgePort": port,
                   "kernelBaseUrl": "http://127.0.0.1:23336"}, fh)


def read_events(path):
    evs = []
    if not os.path.exists(path):
        return evs
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                evs.append(json.loads(line))
    return evs


def wait_event(events_path, name, timeout=5.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        for ev in read_events(events_path):
            if ev.get("event") == name:
                return ev
        time.sleep(0.02)
    raise AssertionError(f"{timeout}s 内未见事件 {name}; got={[e.get('event') for e in read_events(events_path)]}")


# ---------------------------------------------------------------------------
# SharedBridgeSupervisor
# ---------------------------------------------------------------------------
def _make_supervisor(tmp, *, state, spawn_counter, lock=None, sidecar_path=None):
    def spawn_fn():
        spawn_counter[0] += 1
        pid = 2000 + spawn_counter[0]
        proc = FakeProc(pid)
        state["pid"] = pid
        state["healthy"] = True
        state["listening"] = True
        if sidecar_path:
            write_sidecar(sidecar_path, pid, port=59999)
        return proc

    clock = FakeClock()
    return bg.SharedBridgeSupervisor(
        bridge_port=59999,
        spawn_fn=spawn_fn,
        sidecar_path=sidecar_path or os.path.join(tmp, "bridge_instance.json"),
        events_path=os.path.join(tmp, "events.log"),
        health_fn=lambda: ({"pid": state["pid"]} if state["healthy"] else None),
        port_listening_fn=lambda: state["listening"],
        lock=lock if lock is not None else FakeLock(),
        sleep_fn=clock.sleep, now_fn=clock.time,
        poll_interval_s=1.0,
    )


def test_supervisor_health_miss_alive_owned_observes_no_kill_then_exit_restarts():
    with tempfile.TemporaryDirectory() as d:
        sc = os.path.join(d, "bridge_instance.json")
        write_sidecar(sc, 1001, port=59999)
        state = {"healthy": False, "listening": True, "pid": 1001}
        cnt = [0]
        sup = _make_supervisor(d, state=state, spawn_counter=cnt, sidecar_path=sc)
        owned = FakeProc(1001)
        sup._owned_bridge = owned

        assert sup.poll_once() == "probe_miss"
        assert owned.terminate_calls == 0, "单次 miss 不得杀 owned 桥（slow≠dead）"
        assert cnt[0] == 0

        assert sup.poll_once() == "owned_unhealthy_observed"
        assert owned.terminate_calls == 0, "health miss 达阈值且进程存活不得 terminate"
        assert cnt[0] == 0, "health miss 不得重启"
        assert sup.owned_hung_count == 0
        evs = read_events(sup.events_path)
        obs = [e for e in evs if e["event"] == "owned_unhealthy_observed"]
        assert len(obs) == 1 and obs[0]["pid"] == 1001
        assert obs[0].get("awaitingHumanDecision") is True

        # 独立死亡证据：owned 进程真实退出 + 端口未监听 → 重启一次（不再 terminate）
        owned.alive = False
        state["listening"] = False
        assert sup.poll_once() == "restarted"
        assert owned.terminate_calls == 0
        assert cnt[0] == 1
        assert sup.owned_hung_count == 1
        evs = read_events(sup.events_path)
        assert any(e["event"] == "owned_death_detected" for e in evs)
        assert any(e["event"] == "respawn" for e in evs)
        with open(sc, encoding="utf-8") as fh:
            new_sc = json.load(fh)
        assert new_sc["pid"] == 2001


def test_supervisor_foreign_occupied_never_killed():
    with tempfile.TemporaryDirectory() as d:
        sc = os.path.join(d, "bridge_instance.json")
        write_sidecar(sc, 9999, port=59999)
        state = {"healthy": False, "listening": True, "pid": None}
        cnt = [0]
        sup = _make_supervisor(d, state=state, spawn_counter=cnt, sidecar_path=sc)
        # 非 owned（attach/外来）→ 无 _owned_bridge
        assert sup.poll_once() == "probe_miss"
        assert sup.poll_once() == "skipped_occupied"
        assert cnt[0] == 0, "外来占口不得起第二桥"
        assert sup.owned_hung_count == 0
        evs = read_events(sup.events_path)
        occ = [e for e in evs if e["event"] == "detect_occupied_no_health"]
        assert occ and occ[-1].get("owned") is False
        assert not any(e["event"] == "owned_hung_detected" for e in evs)


def test_supervisor_owned_pid_mismatch_never_killed():
    with tempfile.TemporaryDirectory() as d:
        sc = os.path.join(d, "bridge_instance.json")
        write_sidecar(sc, 9999, port=59999)  # sidecar 声称另一个 pid
        state = {"healthy": False, "listening": True, "pid": None}
        cnt = [0]
        sup = _make_supervisor(d, state=state, spawn_counter=cnt, sidecar_path=sc)
        owned = FakeProc(1001)
        sup._owned_bridge = owned

        assert sup.poll_once() == "probe_miss"
        assert sup.poll_once() == "skipped_occupied"
        assert owned.terminate_calls == 0, "sidecar.pid 不匹配（严格身份不成立）不得杀"
        assert cnt[0] == 0
        evs = read_events(sup.events_path)
        occ = [e for e in evs if e["event"] == "detect_occupied_no_health"]
        assert occ and occ[-1].get("reason") == "owned_pid_mismatch"
        assert sup.owned_hung_count == 0


def test_supervisor_single_miss_resets_and_no_action():
    with tempfile.TemporaryDirectory() as d:
        sc = os.path.join(d, "bridge_instance.json")
        write_sidecar(sc, 1001, port=59999)
        state = {"healthy": True, "listening": True, "pid": 1001}
        cnt = [0]
        sup = _make_supervisor(d, state=state, spawn_counter=cnt, sidecar_path=sc)
        owned = FakeProc(1001)
        sup._owned_bridge = owned

        assert sup.poll_once() == "healthy"
        state["healthy"] = False
        assert sup.poll_once() == "probe_miss"
        assert owned.terminate_calls == 0 and cnt[0] == 0
        state["healthy"] = True
        assert sup.poll_once() == "healthy"
        assert sup._consec_miss == 0
        state["healthy"] = False
        assert sup.poll_once() == "probe_miss", "健康后 miss 计数必须清零（非累计）"
        assert owned.terminate_calls == 0 and cnt[0] == 0


# ---------------------------------------------------------------------------
# BridgeGuardian 周期健康探测
# ---------------------------------------------------------------------------
def test_bridge_guardian_probe_health_once_threshold_and_reset():
    with tempfile.TemporaryDirectory() as d:
        clock = FakeClock()
        state = {"healthy": False, "pid": 3001}
        proc = FakeProc(3001)
        g = bg.BridgeGuardian(
            proc,
            spawn_fn=lambda: FakeProc(3002),
            health_fn=lambda: ({"pid": state["pid"]} if state["healthy"] else None),
            events_path=os.path.join(d, "events.log"),
            stderr_path=os.path.join(d, "stderr.log"),
            bridge_log_path=os.path.join(d, "bridge.log"),
            sleep_fn=clock.sleep, now_fn=clock.time,
            health_poll_interval_s=1.0, miss_threshold=2,
        )
        assert g.probe_health_once(proc) is False, "第 1 次 miss 未达阈值（不得判死）"
        state["healthy"] = True
        assert g.probe_health_once(proc) is False, "健康应清零"
        state["healthy"] = False
        assert g.probe_health_once(proc) is False, "清零后又是第 1 次 miss"
        assert g.probe_health_once(proc) is True, "连续 2 次 miss + 进程存活 → owned-hung"


def test_bridge_guardian_owned_hung_respawns_via_backoff():
    with tempfile.TemporaryDirectory() as d:
        clock = FakeClock()
        ev_path = os.path.join(d, "events.log")
        state = {"healthy": False, "pid": 3001}
        proc1 = FakeProc(3001)
        spawned = []

        def spawn_fn():
            p = FakeProc(3002)
            spawned.append(p)
            state["pid"] = 3002
            state["healthy"] = True
            return p

        health_calls = []
        terminate_seen = []

        def health_fn():
            health_calls.append(1)
            return {"data": {"pid": state["pid"], "startedAt": 123}} if state["healthy"] else None

        g = bg.BridgeGuardian(
            proc1, spawn_fn=spawn_fn, health_fn=health_fn,
            events_path=ev_path,
            stderr_path=os.path.join(d, "stderr.log"),
            bridge_log_path=os.path.join(d, "bridge.log"),
            sleep_fn=clock.sleep, now_fn=clock.time,
            base_backoff_s=0.01, max_backoff_s=30.0,
            health_poll_interval_s=1.0, miss_threshold=2,
        )
        t = threading.Thread(target=g.run, daemon=True)
        t.start()
        wait_event(ev_path, "owned_unhealthy_observed", timeout=5.0)
        assert proc1.alive is True
        assert proc1.terminate_calls == 0, "health miss 不得终止存活 owned 桥"
        assert spawned == [], "health miss 不得重启"
        assert g.owned_hung_count == 0
        assert len(health_calls) >= 2, "需连续 miss_threshold 次探测才升级观察"
        evs = read_events(ev_path)
        assert any(e["event"] == "owned_unhealthy_observed" for e in evs)

        # 独立死亡证据：进程真实退出 → 既有 respawn 路径重启恰一次
        proc1.alive = False
        wait_event(ev_path, "respawn_ok", timeout=5.0)
        assert len(spawned) == 1
        assert proc1.terminate_calls == 0

        g.request_stop()
        spawned[0].alive = False
        t.join(timeout=5.0)
        assert not t.is_alive(), "stopping 后守护线程必须退出"


# ---------------------------------------------------------------------------
# u0_bridge_standalone strict 显式 base 保留
# ---------------------------------------------------------------------------
def test_standalone_strict_keeps_explicit_base_even_before_kernel_healthy(monkeypatch):
    import 模块0_核适配层.u0_bridge_standalone as standalone
    import 模块0_核适配层.u0_kernel_adapter as kernel_adapter

    monkeypatch.setattr(kernel_adapter, "kernel_backend", lambda: "prokaryon")
    monkeypatch.setattr(kernel_adapter, "_sync_base_health_ok", lambda _base: False)
    base, source = standalone.resolve_kernel_endpoint("http://127.0.0.1:23336")
    assert base == "http://127.0.0.1:23336" and source == "explicit", \
        "只读场景：strict 显式 base 不应因核暂未健康被剥成 absent（lazy chatbox 桥先起、核后起）"
    base2, source2 = standalone.resolve_kernel_endpoint(None)
    assert base2 is None and source2 == "absent"
