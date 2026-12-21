# -*- coding: utf-8 -*-
"""桥守护 no-kill 红先证：health miss 仅观察/升级，不再杀自有桥；仅独立死亡证据才重启。

覆盖：
- SharedBridgeSupervisor：owned 存活 + health miss 达阈值 + 端口仍监听 → 不 terminate、不重启、
  发 `owned_unhealthy_observed` 事件、返回 `owned_unhealthy_observed`；
- SharedBridgeSupervisor：owned 进程退出（独立死亡证据）+ 端口未监听 → 重启恰一次（terminate=0）；
- SharedBridgeSupervisor：外来占口保持 `skipped_occupied` 永不杀；
- BridgeGuardian：周期健康探测 miss 达阈值且进程存活 → 不 terminate/不 respawn，发观察事件；
  进程随后真实退出 → 走既有退避 respawn。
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

    def acquire(self):
        if self.busy:
            return False
        self.busy = True
        return True

    def release(self):
        self.busy = False


class FakeProc:
    def __init__(self, pid):
        self.pid = pid
        self.alive = True
        self.terminate_calls = 0
        self.kill_calls = 0

    def poll(self):
        return None if self.alive else 0

    def terminate(self):
        self.terminate_calls += 1
        self.alive = False

    def kill(self):
        self.kill_calls += 1
        self.alive = False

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
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def wait_event(events_path, name, timeout=5.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        for ev in read_events(events_path):
            if ev.get("event") == name:
                return ev
        time.sleep(0.02)
    raise AssertionError(
        f"{timeout}s 内未见事件 {name}; got={[e.get('event') for e in read_events(events_path)]}")


def _make_supervisor(tmp, *, state, spawn_counter, sidecar_path=None):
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
        lock=FakeLock(),
        sleep_fn=clock.sleep, now_fn=clock.time,
        poll_interval_s=1.0,
    )


def test_supervisor_health_miss_alive_owned_never_kills_escalates():
    with tempfile.TemporaryDirectory() as d:
        sc = os.path.join(d, "bridge_instance.json")
        write_sidecar(sc, 1001, port=59999)
        state = {"healthy": False, "listening": True, "pid": 1001}
        cnt = [0]
        sup = _make_supervisor(d, state=state, spawn_counter=cnt, sidecar_path=sc)
        owned = FakeProc(1001)
        sup._owned_bridge = owned

        assert sup.poll_once() == "probe_miss"
        assert owned.terminate_calls == 0
        outcome = sup.poll_once()
        assert outcome == "owned_unhealthy_observed", outcome
        assert owned.terminate_calls == 0, "health miss 不得杀存活 owned 桥"
        assert owned.kill_calls == 0
        assert cnt[0] == 0, "health miss 不得触发重启"
        assert sup.owned_hung_count == 0
        evs = read_events(sup.events_path)
        obs = [e for e in evs if e["event"] == "owned_unhealthy_observed"]
        assert obs and obs[-1].get("awaitingHumanDecision") is True, evs
        assert not any(e["event"] == "respawn" for e in evs)


def test_supervisor_owned_process_exit_restarts_without_terminate():
    with tempfile.TemporaryDirectory() as d:
        sc = os.path.join(d, "bridge_instance.json")
        write_sidecar(sc, 1001, port=59999)
        state = {"healthy": False, "listening": False, "pid": 1001}
        cnt = [0]
        sup = _make_supervisor(d, state=state, spawn_counter=cnt, sidecar_path=sc)
        owned = FakeProc(1001)
        owned.alive = False  # 独立死亡证据：进程已退出
        sup._owned_bridge = owned

        outcome = sup.poll_once()
        assert outcome == "restarted", outcome
        assert cnt[0] == 1
        assert owned.terminate_calls == 0, "进程已死的重启路径不需要也不会再杀"
        assert sup.owned_hung_count == 1


def test_supervisor_foreign_occupied_still_skipped_never_killed():
    with tempfile.TemporaryDirectory() as d:
        sc = os.path.join(d, "bridge_instance.json")
        write_sidecar(sc, 9999, port=59999)
        state = {"healthy": False, "listening": True, "pid": None}
        cnt = [0]
        sup = _make_supervisor(d, state=state, spawn_counter=cnt, sidecar_path=sc)
        assert sup.poll_once() == "probe_miss"
        assert sup.poll_once() == "skipped_occupied"
        assert cnt[0] == 0
        assert sup.owned_hung_count == 0


def test_bridge_guardian_health_miss_alive_never_kills_then_exit_respawns():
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

        g = bg.BridgeGuardian(
            proc1, spawn_fn=spawn_fn,
            health_fn=lambda: ({"data": {"pid": state["pid"]}} if state["healthy"] else None),
            events_path=ev_path,
            stderr_path=os.path.join(d, "stderr.log"),
            bridge_log_path=os.path.join(d, "bridge.log"),
            sleep_fn=clock.sleep, now_fn=clock.time,
            base_backoff_s=0.01, max_backoff_s=30.0,
            health_poll_interval_s=0.1, miss_threshold=2,
            poll_interval_s=0.05,
        )
        t = threading.Thread(target=g.run, daemon=True)
        t.start()
        wait_event(ev_path, "owned_unhealthy_observed", timeout=5.0)
        assert proc1.alive is True
        assert proc1.terminate_calls == 0, "health miss 不得终止存活自有桥"
        assert spawned == [], "health miss 不得重启"
        assert g.owned_hung_count == 0

        # 独立死亡证据：进程真实退出 → 走既有退避 respawn。
        proc1.alive = False
        wait_event(ev_path, "respawn_ok", timeout=5.0)
        assert len(spawned) == 1
        assert proc1.terminate_calls == 0

        g.request_stop()
        spawned[0].alive = False
        t.join(timeout=5.0)
        assert not t.is_alive()
