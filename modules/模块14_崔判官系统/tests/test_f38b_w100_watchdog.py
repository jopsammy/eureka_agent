# -*- coding: utf-8 -*-
"""W100 — CUI producer 有界看护（watchdog）红先证 + 回归。

红先证口径（红先证 = 反事实必抛 + 正向必过）：
每个 ``test_redfirst_pair_*`` 方法内都同时执行
  (1) RED：把一个**反事实控件**喂给同一判据断言，必须抛 ``AssertionError``；
  (2) GREEN：把**真实看护**的行为喂给同一断言，必须通过。
只有两者同时成立，该 pair 才算通过。

判据（本文件钉死）：
- 退出后必须重启（不重启 = 红）；
- 1h 内重启 ≤5 次，超限必须停止重试（无限重试 = 红）；
- 退避序列 1/2/4/8s 递增、稳定后归零；
- 重启前必须收割孤儿（reap 被调用）；
- 状态文件必须含 restart_count / last_exit_reason / next_restart_in_s，
  且 producer 回写状态不得覆盖看护字段；
- 真实子进程被强杀后 ≤8s 内重启且继续产出（进程级）。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

_MODULE_DIR = Path(__file__).resolve().parents[1]      # modules/模块14_...
_MODULES_DIR = _MODULE_DIR.parent                      # modules
for _p in (str(_MODULE_DIR), str(_MODULES_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from 模块0_核适配层.u0_cui_producer_watchdog import (  # noqa: E402
    ProducerWatchdog,
)
from 模块0_核适配层 import u0_cui_producer as u0p  # noqa: E402

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


# ---------------------------------------------------------------- test doubles
class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.t = float(start)

    def __call__(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += float(seconds)


class FakeProc:
    _next_pid = 4000

    def __init__(self) -> None:
        FakeProc._next_pid += 1
        self.pid = FakeProc._next_pid
        self.rc = None

    def poll(self):
        return self.rc

    def die(self, rc: int = 1) -> None:
        self.rc = rc


class Harness:
    """收集看护的副作用（spawn / terminate / reap / alert），可复用。"""

    def __init__(self, status_path: str = "", backoff=(1.0, 2.0, 4.0, 8.0),
                 max_restarts: int = 5) -> None:
        self.clock = FakeClock()
        self.status_path = status_path
        self.spawned = []
        self.terminated = []
        self.reaped = []
        self.alerts = []
        self.wd = ProducerWatchdog(
            spawn_fn=self._spawn,
            terminate_fn=self.terminated.append,
            reap_fn=self.reaped.append,
            status_path=status_path,
            alert_fn=lambda kind, fields: self.alerts.append((kind, dict(fields))),
            backoff_s=tuple(backoff),
            max_restarts=max_restarts,
            window_s=3600.0,
            stable_reset_s=60.0,
            poll_s=0.01,
            clock=self.clock,
            sleep=lambda _s: None,
        )

    def _spawn(self):
        proc = FakeProc()
        self.spawned.append(proc)
        return proc

    def status(self) -> dict:
        if not self.status_path or not os.path.exists(self.status_path):
            return {}
        with open(self.status_path, encoding="utf-8") as handle:
            return json.load(handle)

    def kill_and_run_to_restart(self):
        """当前 proc 死亡 → 排程 → 越过退避 → 重启。返回 (delay, tick_action)。"""
        proc = self.wd.current_proc()
        proc.die(1)
        self.wd.tick()                 # death（reap + 记录退出原因）
        scheduled = self.wd.tick()     # scheduled
        delay = scheduled.get("delay_s")
        self.clock.advance(delay)
        restarted = self.wd.tick()     # restarted
        return delay, restarted


# ---------------------------------------------------------------- assertions
def _assert_restarted(restart_count: int, minimum: int = 1) -> None:
    assert restart_count >= minimum, "RED: producer exited but was not restarted"


def _assert_bounded(spawn_count: int, limit: int) -> None:
    assert spawn_count <= limit, (
        "RED: restart budget exceeded but watchdog kept retrying "
        "(%d spawns > %d)" % (spawn_count, limit)
    )


def _assert_backoff_sequence(delays, expected) -> None:
    assert list(delays) == list(expected), (
        "RED: backoff sequence %r != expected %r" % (list(delays), list(expected))
    )


def _assert_reaped(reaped_pids, pid) -> None:
    assert pid in reaped_pids, "RED: exiting producer was not reaped (orphan risk)"


def _assert_status_fields(payload: dict) -> None:
    for key in ("restart_count", "last_exit_reason", "next_restart_in_s"):
        assert key in payload, "RED: f1_status.json missing watchdog key %r" % key


# ---------------------------------------------------------------- scenarios
def scenario_restart(status_path: str = "") -> dict:
    h = Harness(status_path=status_path)
    first = FakeProc()
    h.wd.start(first)
    delay, restarted = h.kill_and_run_to_restart()
    return {
        "restart_count": h.wd.restart_count,
        "spawn_count": len(h.spawned),
        "delay": delay,
        "action": restarted.get("action"),
        "reaped": list(h.reaped),
        "first_pid": first.pid,
        "status": h.status(),
    }


def scenario_stop_after_budget(status_path: str = "", limit: int = 5) -> dict:
    h = Harness(status_path=status_path, max_restarts=limit)
    h.wd.start(FakeProc())
    for _ in range(limit):
        h.kill_and_run_to_restart()
    spawn_before = len(h.spawned)
    # one more exit: must become exhausted and must NOT spawn again
    h.wd.current_proc().die(1)
    h.wd.tick()                    # death
    action = h.wd.tick()           # should be exhausted
    return {
        "spawn_count": len(h.spawned),
        "spawn_before_extra": spawn_before,
        "exhausted": h.wd.exhausted,
        "action": action.get("action"),
        "alerts": [k for k, _ in h.alerts],
        "status": h.status(),
    }


def scenario_backoff(steps: int = 5) -> dict:
    h = Harness(backoff=(1.0, 2.0, 4.0, 8.0), max_restarts=20)
    h.wd.start(FakeProc())
    delays = []
    for _ in range(steps):
        delay, _ = h.kill_and_run_to_restart()
        delays.append(delay)
    # stable run resets the consecutive-failure counter → next delay back to 1s
    h.clock.advance(61.0)
    h.wd.tick()                    # alive (stable reset)
    delay_after_stable, _ = h.kill_and_run_to_restart()
    return {"delays": delays, "delay_after_stable": delay_after_stable}


class _StubProducer:
    def status_payload(self) -> dict:
        return {"v": "eureka.cui.f1.status/1", "arm": "S0", "published_count": 0}


# ---------------------------------------------------------------- red-first pairs
class RedFirstPairs(unittest.TestCase):
    def test_redfirst_pair_exit_must_restart(self):
        # RED: 反事实控件（退出后不重启）喂同一断言 → 必须抛
        with self.assertRaises(AssertionError):
            _assert_restarted(0)
        # GREEN: 真实看护
        got = scenario_restart()
        _assert_restarted(got["restart_count"])
        self.assertEqual(got["action"], "restarted")
        self.assertGreaterEqual(got["spawn_count"], 1)

    def test_redfirst_pair_budget_must_stop(self):
        # RED: 反事实控件（上限 5 却 spawn 了 6 次）→ 必须抛
        with self.assertRaises(AssertionError):
            _assert_bounded(6, 5)
        # GREEN: 真实看护在第 5 次后耗尽、不再 spawn
        got = scenario_stop_after_budget(limit=5)
        _assert_bounded(got["spawn_count"], 5)
        self.assertTrue(got["exhausted"])
        self.assertEqual(got["action"], "exhausted")
        self.assertEqual(got["spawn_count"], got["spawn_before_extra"])
        self.assertIn("f1_producer_restart_exhausted", got["alerts"])

    def test_redfirst_pair_backoff_sequence(self):
        # RED: 常数 1s 退避（不递增）→ 必须抛
        with self.assertRaises(AssertionError):
            _assert_backoff_sequence([1.0, 1.0, 1.0, 1.0, 1.0], [1.0, 2.0, 4.0, 8.0, 8.0])
        # GREEN: 真实看护 1/2/4/8/8 且稳定后归零
        got = scenario_backoff(steps=5)
        _assert_backoff_sequence(got["delays"], [1.0, 2.0, 4.0, 8.0, 8.0])
        self.assertEqual(got["delay_after_stable"], 1.0)

    def test_redfirst_pair_reap_before_restart(self):
        # RED: 未收割孤儿 → 必须抛
        with self.assertRaises(AssertionError):
            _assert_reaped([], 1234)
        # GREEN: 真实看护在重启前 reap 了退出的 producer pid
        got = scenario_restart()
        _assert_reaped(got["reaped"], got["first_pid"])

    def test_redfirst_pair_status_fields(self):
        # RED: 反事实控件（缺字段的旧状态）→ 必须抛
        with self.assertRaises(AssertionError):
            _assert_status_fields({"v": "eureka.cui.f1.status/1", "arm": "S0"})
        # GREEN: 真实看护写入三个字段
        with tempfile.TemporaryDirectory(prefix="w100_status_") as td:
            path = os.path.join(td, "f1_status.json")
            scenario_restart(status_path=path)
            payload = json.load(open(path, encoding="utf-8"))
            _assert_status_fields(payload)
            self.assertGreaterEqual(payload["restart_count"], 1)
            self.assertTrue(str(payload.get("last_exit_reason", "")).startswith("exit_code="))

    def test_redfirst_pair_producer_write_preserves_watchdog_fields(self):
        # RED: 朴素覆盖写（直接 dump producer payload）→ 看护字段丢失 → 必须抛
        with tempfile.TemporaryDirectory(prefix="w100_status2_") as td:
            path = os.path.join(td, "f1_status.json")
            scenario_restart(status_path=path)
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(_StubProducer().status_payload(), handle)  # naive clobber
            with self.assertRaises(AssertionError):
                _assert_status_fields(json.load(open(path, encoding="utf-8")))
            # GREEN: 真实 _write_status 保留看护字段
            scenario_restart(status_path=path)
            u0p._write_status(path, _StubProducer())
            _assert_status_fields(json.load(open(path, encoding="utf-8")))


class MechanismTests(unittest.TestCase):
    def test_connect_timeout_is_bounded(self):
        # producer 的 connect 超时被夹到 [1, 30]s：桥假死不得挂到 idle_timeout。
        self.assertEqual(u0p._bounded_connect_timeout(86400), 30.0)
        self.assertEqual(u0p._bounded_connect_timeout(0.1), 1.0)
        self.assertEqual(u0p._bounded_connect_timeout(10), 10.0)


_FAKE_PRODUCER = r'''
import sys, time
path = sys.argv[1]
i = 0
with open(path, "a", encoding="utf-8") as fh:
    while True:
        i += 1
        fh.write("%d\n" % i)
        fh.flush()
        time.sleep(0.2)
'''


def _read_step(path: str) -> int:
    try:
        with open(path, encoding="utf-8") as handle:
            return sum(1 for line in handle if line.strip())
    except OSError:
        return 0


def _wait_for(predicate, timeout_s: float, interval_s: float = 0.1) -> bool:
    deadline = time.monotonic() + float(timeout_s)
    while time.monotonic() < deadline:
        try:
            if predicate():
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(interval_s)
    return False


class RealProcessIntegration(unittest.TestCase):
    """进程级：强杀真实子进程 → 看护 ≤8s 内重启且继续产出。"""

    def test_hard_kill_restarts_within_8s(self):
        td = tempfile.mkdtemp(prefix="w100_proc_")
        script = os.path.join(td, "fake_producer.py")
        steps = os.path.join(td, "steps.txt")
        status = os.path.join(td, "f1_status.json")
        with open(script, "w", encoding="utf-8") as handle:
            handle.write(_FAKE_PRODUCER)

        def spawn():
            return subprocess.Popen(
                [sys.executable, script, steps],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=_NO_WINDOW)

        wd = ProducerWatchdog(
            spawn_fn=spawn,
            terminate_fn=lambda pid: None,
            status_path=status,
            backoff_s=(1.0, 2.0, 4.0, 8.0),
            max_restarts=5,
            poll_s=0.1,
        )
        first = spawn()
        wd.start_thread(first)
        try:
            self.assertTrue(_wait_for(lambda: _read_step(steps) >= 2, 5.0),
                            "fake producer did not start producing")
            before = _read_step(steps)
            first_pid = first.pid
            first.kill()  # hard kill (no /T) — simulates the producer dying
            started = time.monotonic()
            ok = _wait_for(
                lambda: (wd.current_proc() is not None
                         and wd.current_proc().pid != first_pid
                         and wd.current_proc().poll() is None
                         and _read_step(steps) > before),
                8.0)
            elapsed = time.monotonic() - started
            print("W100 real-process restart elapsed_s=%.3f" % elapsed)
            self.assertTrue(ok, "watchdog did not restart within 8s")
            self.assertLessEqual(elapsed, 8.0)
            self.assertGreaterEqual(wd.restart_count, 1)
            payload = json.load(open(status, encoding="utf-8"))
            self.assertGreaterEqual(payload.get("restart_count", 0), 1)
        finally:
            wd.stop(join_timeout=2.0)
            cur = wd.current_proc()
            if cur is not None:
                try:
                    cur.kill()
                except Exception:  # noqa: BLE001
                    pass


if __name__ == "__main__":
    unittest.main(verbosity=2)
