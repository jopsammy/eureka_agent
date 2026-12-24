# -*- coding: utf-8 -*-
"""f37 W5-02 B7 worker 看护套件（通道 A；红先证两跑制；无可见窗；无界循环禁令）。

被测：`modules/模块0_核适配层/u0_bridge_standalone.py` 的 B7 看护段
（`classify_b7_status` / `B7GuardState` / `tick_b7_guard` / `build_b7_worker_env` /
`make_b7_spawn_fn` / `stop_flow` 的 B7 收尾）。契约：`test_reports/f37/w5/guard.md`。

钉住的判据：
- G1 只看 status/CPU/队列（`b7/status.json` 缺失/损坏/pid 死/lag 高/队列积压/failed）。
- G2 **只重启 worker**：目标 = status.pid 或 guard 记录 `b7WorkerPid`；**桥 PID 命中即拒绝**。
- G3 阈值与退避：miss 门槛（显式 failed 立即）、指数退避、窗口重启预算（超限只告警）。
- G4 无可见窗：`b7_spawn_creation_flags()` 含 0x08000000（Windows），子进程实拉验证。
- G5 无界循环禁令：`tick_b7_guard` 内无 `while`/`sleep`（静态钉住）。
- G6 收尾：`stop_flow` 按记录精确停 B7 worker（不树杀、不碰桥）。
- 自检：进程类断言用真实 PID（活 → 精确杀 → 真死）；文件类断言目标路径存在且命中 >0。

运行：python -m pytest modules/模块0_核适配层/test_u0_b7_guard_logic.py -q
"""

import inspect
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_bridge_standalone as standalone  # noqa: E402

_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def _status(**overrides) -> dict:
    payload = {
        "state": "running",
        "lagMs": 100,
        "queueDepth": 0,
        "coalesced": 0,
        "annotationsEmitted": 0,
        "persistentInconsistencies": 12,
        "supportedCount": 0,
        "watermark": {"last_seq": 10107, "committed_bytes": 8123456},
        "integrity": "ok",
        "pid": 4242,
        "startedAt": "2026-10-29T10:00:00+00:00",
    }
    payload.update(overrides)
    return payload


def _spawn_sleeper(seconds: float = 60.0):
    """真实无窗子进程（worker/桥替身）；调用方负责精确清理。"""
    return subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(%.3f)" % seconds],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=_CREATE_NO_WINDOW)


def _wait_dead_pid(pid: int, timeout_s: float = 15.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if not standalone.pid_alive(pid):
            return True
        time.sleep(0.1)
    return not standalone.pid_alive(pid)


class _Tmp(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="w5_guard_")
        self.b7_dir = os.path.join(self.tmp, "b7")
        os.makedirs(self.b7_dir, exist_ok=True)
        self.status_path = os.path.join(self.b7_dir, "status.json")
        self.guard_path = os.path.join(self.tmp, "guard.json")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_status(self, payload: dict) -> None:
        with open(self.status_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)

    def _write_guard(self, **fields) -> None:
        standalone.write_guard_record(self.guard_path, fields)


class TestG1Classify(_Tmp):
    def test_g1_healthy(self) -> None:
        self._write_status(_status())
        result = standalone.classify_b7_status(
            standalone.read_b7_status(self.status_path), expected=True,
            pid_alive_fn=lambda p: True, bridge_pid=9999, self_pid=os.getpid())
        self.assertEqual(result["action"], "none")
        self.assertFalse(result["needs_restart"])
        self.assertFalse(result["stale"])
        self.assertEqual(result["workerPid"], 4242)

    def test_g1_status_absent_without_evidence_is_idle(self) -> None:
        result = standalone.classify_b7_status(None, expected=False)
        self.assertEqual(result["action"], "none")
        self.assertIn("status_absent", result["reasons"])
        self.assertFalse(result["stale"])
        # RED：把「从未启动」误判为 stale/重启必须被反驳
        with self.assertRaises(AssertionError):
            self.assertTrue(result["stale"])
        with self.assertRaises(AssertionError):
            self.assertTrue(result["needs_restart"])

    def test_g1_status_absent_with_evidence_restarts(self) -> None:
        result = standalone.classify_b7_status(None, expected=True)
        self.assertTrue(result["needs_restart"])
        self.assertTrue(result["stale"])
        self.assertIn("status_missing", result["reasons"])

    def test_g1_corrupt_status_is_invalid(self) -> None:
        result = standalone.classify_b7_status(None, expected=True, status_present=True)
        self.assertIn("status_invalid", result["reasons"])
        self.assertTrue(result["needs_restart"])

    def test_g1_pid_dead(self) -> None:
        result = standalone.classify_b7_status(
            _status(), expected=True, pid_alive_fn=lambda p: False)
        self.assertIn("pid_dead", result["reasons"])
        self.assertTrue(result["stale"])
        self.assertTrue(result["needs_restart"])

    def test_g1_state_failed_is_immediate(self) -> None:
        result = standalone.classify_b7_status(
            _status(state="failed"), expected=True, pid_alive_fn=lambda p: True)
        self.assertTrue(result["immediate"])
        self.assertEqual(result["action"], "restart")

    def test_g1_degraded_alert_without_restart(self) -> None:
        result = standalone.classify_b7_status(
            _status(state="degraded"), expected=True, pid_alive_fn=lambda p: True)
        self.assertEqual(result["action"], "alert")
        self.assertFalse(result["needs_restart"])
        self.assertFalse(result["stale"])
        # RED：把 degraded 当 stale 必须失败
        with self.assertRaises(AssertionError):
            self.assertTrue(result["stale"])

    def test_g1_lag_and_queue_thresholds(self) -> None:
        high_lag = standalone.classify_b7_status(
            _status(lagMs=standalone.DEFAULT_B7_LAG_THRESHOLD_MS + 1),
            expected=True, pid_alive_fn=lambda p: True)
        self.assertIn("lag_high", high_lag["reasons"])
        self.assertTrue(high_lag["needs_restart"])
        high_queue = standalone.classify_b7_status(
            _status(queueDepth=2), expected=True, pid_alive_fn=lambda p: True)
        self.assertIn("queue_over", high_queue["reasons"])
        self.assertTrue(high_queue["needs_restart"])
        # RED：把阈值判据写成恒假（lag 高却期望不重启）必须失败
        with self.assertRaises(AssertionError):
            self.assertFalse(high_lag["needs_restart"])

    def test_g1_bridge_pid_is_protected(self) -> None:
        result = standalone.classify_b7_status(
            _status(pid=9999), expected=True, pid_alive_fn=lambda p: True,
            bridge_pid=9999, self_pid=os.getpid())
        self.assertTrue(result["unsafePid"])
        self.assertEqual(result["action"], "alert")
        self.assertFalse(result["needs_restart"])
        self.assertIn("unsafe_pid_bridge_or_guard", result["reasons"])


class TestG2G3Tick(_Tmp):
    def test_g2_restarts_only_worker_exact_pid(self) -> None:
        self._write_status(_status(pid=4242, state="failed"))
        self._write_guard(pid=111, bridgePort=8770,
                          sidecarPath=os.path.join(self.tmp, "sidecar.json"))
        calls = []
        spawns = []
        state = standalone.B7GuardState()
        report = standalone.tick_b7_guard(
            b7_dir=self.b7_dir, guard_path=self.guard_path, state=state,
            pid_alive_fn=lambda p: p in {4242},
            stop_pid_fn=lambda p: calls.append(p) or True,
            wait_dead_fn=lambda p: True,
            spawn_fn=lambda: spawns.append(1) or 5000,
            bridge_pid=9999, self_pid=os.getpid(), now_s=100.0, miss_threshold=1)
        self.assertEqual(report["action"], "restart")
        self.assertEqual(calls, [4242], "G2：只停 worker 精确 PID")
        self.assertNotIn(9999, calls, "G2：绝不杀桥")
        self.assertEqual(spawns, [1], "G2：恰好一次拉起")
        self.assertEqual(report["newPid"], 5000)
        record = standalone.read_guard_record(self.guard_path)
        self.assertEqual(record["b7WorkerPid"], 5000)
        self.assertEqual(record["b7Restarts"], 1)
        # 自检：记录文件真实存在且字段命中
        self.assertTrue(os.path.isfile(self.guard_path))
        self.assertIn("b7WorkerPid", record)

    def test_g2_refuses_bridge_pid(self) -> None:
        self._write_status(_status(pid=9999))
        calls = []
        spawns = []
        report = standalone.tick_b7_guard(
            b7_dir=self.b7_dir, guard_path=self.guard_path, state=standalone.B7GuardState(),
            pid_alive_fn=lambda p: True,
            stop_pid_fn=lambda p: calls.append(p) or True,
            spawn_fn=lambda: spawns.append(1) or 5000,
            bridge_pid=9999, self_pid=os.getpid(), now_s=100.0, miss_threshold=1)
        self.assertEqual(report["action"], "alert")
        self.assertEqual(calls, [], "G2：桥 PID 不得被停")
        self.assertEqual(spawns, [], "G2：桥 PID 场景不得拉起 worker")
        # RED：把「拒绝动作」断言成 restart 必须失败
        with self.assertRaises(AssertionError):
            self.assertEqual(report["action"], "restart")

    def test_g3_miss_threshold(self) -> None:
        self._write_status(_status(pid=4242))
        state = standalone.B7GuardState()
        calls = []
        spawns = []
        kwargs = dict(
            b7_dir=self.b7_dir, guard_path=self.guard_path, state=state,
            pid_alive_fn=lambda p: False,
            stop_pid_fn=lambda p: calls.append(p) or True,
            wait_dead_fn=lambda p: True,
            spawn_fn=lambda: spawns.append(1) or 5000,
            bridge_pid=9999, miss_threshold=2)
        first = standalone.tick_b7_guard(now_s=100.0, **kwargs)
        self.assertEqual(first["action"], "wait", "G3：首拍未达门槛 → 等待")
        self.assertEqual(first["misses"], 1)
        second = standalone.tick_b7_guard(now_s=101.0, **kwargs)
        self.assertEqual(second["action"], "restart", "G3：第二拍达门槛 → 重启")
        self.assertEqual(len(spawns), 1)

    def test_g3_exponential_backoff(self) -> None:
        state = standalone.B7GuardState()
        state.record_attempt(100.0, backoff_s=5.0, backoff_max_s=300.0)
        self.assertAlmostEqual(state.next_restart_at, 105.0)
        state.record_attempt(105.0, backoff_s=5.0, backoff_max_s=300.0)
        self.assertAlmostEqual(state.next_restart_at, 115.0)
        state.record_attempt(115.0, backoff_s=5.0, backoff_max_s=30.0)
        self.assertAlmostEqual(state.next_restart_at, 135.0, msg="G3：封顶生效")
        # RED：把「退避未到点仍重启」断言为不重启之外的动作必须失败
        with self.assertRaises(AssertionError):
            self.assertAlmostEqual(state.next_restart_at, 115.0)

    def test_g3_backoff_blocks_second_restart(self) -> None:
        self._write_status(_status(pid=4242))
        state = standalone.B7GuardState()
        spawns = []
        kwargs = dict(
            b7_dir=self.b7_dir, guard_path=self.guard_path, state=state,
            pid_alive_fn=lambda p: False,
            stop_pid_fn=lambda p: True, wait_dead_fn=lambda p: True,
            spawn_fn=lambda: spawns.append(1) or 5000,
            bridge_pid=9999, miss_threshold=1, backoff_s=5.0)
        first = standalone.tick_b7_guard(now_s=100.0, **kwargs)
        self.assertEqual(first["action"], "restart")
        second = standalone.tick_b7_guard(now_s=101.0, **kwargs)
        self.assertEqual(second["action"], "wait")
        self.assertGreater(second["backoffRemainingS"], 0)
        self.assertEqual(len(spawns), 1, "G3：退避期内不得再次拉起")
        # RED：把退避期动作期望为 restart 必须失败
        with self.assertRaises(AssertionError):
            self.assertEqual(second["action"], "restart")

    def test_g3_restart_budget_exhausted_alerts(self) -> None:
        self._write_status(_status(pid=4242))
        state = standalone.B7GuardState()
        spawns = []
        report = standalone.tick_b7_guard(
            b7_dir=self.b7_dir, guard_path=self.guard_path, state=state,
            pid_alive_fn=lambda p: False,
            stop_pid_fn=lambda p: True, wait_dead_fn=lambda p: True,
            spawn_fn=lambda: spawns.append(1) or 5000,
            bridge_pid=9999, miss_threshold=1, now_s=100.0, budget=1)
        self.assertEqual(report["action"], "restart")
        state.next_restart_at = 0.0
        second = standalone.tick_b7_guard(
            b7_dir=self.b7_dir, guard_path=self.guard_path, state=state,
            pid_alive_fn=lambda p: False,
            stop_pid_fn=lambda p: True, wait_dead_fn=lambda p: True,
            spawn_fn=lambda: spawns.append(1) or 5001,
            bridge_pid=9999, miss_threshold=1, now_s=200.0, budget=1)
        self.assertEqual(second["action"], "alert")
        self.assertIn("restart_budget_exhausted", second["reasons"])
        self.assertEqual(len(spawns), 1, "G3：预算耗尽不得再拉起")

    def test_g3_cpu_thresholds(self) -> None:
        self._write_status(_status())
        runaway = standalone.tick_b7_guard(
            b7_dir=self.b7_dir, guard_path=self.guard_path, state=standalone.B7GuardState(),
            pid_alive_fn=lambda p: True, cpu_fn=lambda p: 95.0,
            stop_pid_fn=lambda p: True, wait_dead_fn=lambda p: True,
            spawn_fn=lambda: 5000, bridge_pid=9999, miss_threshold=1, now_s=100.0)
        self.assertEqual(runaway["action"], "restart")
        self.assertIn("cpu_runaway", runaway["reasons"])
        high = standalone.tick_b7_guard(
            b7_dir=self.b7_dir, guard_path=self.guard_path, state=standalone.B7GuardState(),
            pid_alive_fn=lambda p: True, cpu_fn=lambda p: 60.0,
            spawn_fn=lambda: 5000, bridge_pid=9999, miss_threshold=1, now_s=100.0)
        self.assertEqual(high["action"], "alert")
        self.assertIn("cpu_high", high["reasons"])
        self.assertIsNone(high["newPid"], "G3：CPU 高但未达重启阈值不得拉起")

    def test_g3_spawn_unavailable_alerts_without_fake_pid(self) -> None:
        self._write_status(_status(pid=4242))
        report = standalone.tick_b7_guard(
            b7_dir=self.b7_dir, guard_path=self.guard_path, state=standalone.B7GuardState(),
            pid_alive_fn=lambda p: False, stop_pid_fn=lambda p: True,
            wait_dead_fn=lambda p: True, spawn_fn=lambda: None,
            bridge_pid=9999, miss_threshold=1, now_s=100.0)
        self.assertEqual(report["action"], "alert")
        self.assertIn("spawn_unavailable", report["reasons"])
        self.assertIsNone(report["newPid"], "G3：拉起失败不得伪造 PID")


class TestG4G5FlagsAndBounded(_Tmp):
    def test_g4_spawn_flags_no_window(self) -> None:
        flags = standalone.b7_spawn_creation_flags()
        if os.name == "nt":
            self.assertTrue(flags & _CREATE_NO_WINDOW, "G4：必须含 CREATE_NO_WINDOW")
            self.assertTrue(flags & standalone._BELOW_NORMAL_PRIORITY_CLASS,
                            "G4：必须低于正常优先级")
        else:  # pragma: no cover
            self.assertEqual(flags, 0)

    def test_g4_real_spawn_has_no_window_and_is_stoppable(self) -> None:
        spawn = standalone.make_b7_spawn_fn(
            b7_dir=self.b7_dir,
            log_dir=os.path.join(self.tmp, "logs"),
            cmd=[sys.executable, "-c", "import time; time.sleep(30)"])
        pid = spawn()
        self.assertIsInstance(pid, int, "G4：真实拉起应返回 PID")
        self.assertGreater(pid, 0)
        try:
            self.assertTrue(standalone.pid_alive(pid), "自检：worker 应真实存活")
            self.assertTrue(standalone.stop_pid(pid), "G4：应精确终止自有 PID")
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and standalone.pid_alive(pid):
                time.sleep(0.1)
            self.assertFalse(standalone.pid_alive(pid), "自检：目标 PID 应真死")
        finally:
            if standalone.pid_alive(pid):
                standalone.stop_pid(pid)
        self.assertTrue(os.path.isdir(os.path.join(self.tmp, "logs")),
                        "G4：B7 独立日志目录应存在")

    def test_g4_cpu_sampler_is_bounded_and_optional(self) -> None:
        started = time.monotonic()
        value = standalone.sample_process_cpu_pct(os.getpid(), interval_s=0.05)
        elapsed = time.monotonic() - started
        self.assertLess(elapsed, 2.0, "G4：CPU 采样必须有界（单次 ≤2s）")
        self.assertTrue(value is None or (isinstance(value, float) and value >= 0.0),
                        "G4：采样值须为 None 或 >=0 的 float")
        self.assertIsNone(standalone.sample_process_cpu_pct(-1), "G4：非法 pid → None")
        # RED：把「未知」当成 100% 重启依据必须失败
        self.assertIsNone(standalone.sample_process_cpu_pct("not-a-pid"))

    def test_g2_real_worker_pid_restart_keeps_bridge_alive(self) -> None:
        """真实 PID：只停 worker，桥替身必须存活；新 worker PID 被记录。"""
        worker = _spawn_sleeper()
        bridge_proc = _spawn_sleeper()
        replacement = _spawn_sleeper()
        self._write_status(_status(state="failed", pid=worker.pid))
        try:
            self.assertTrue(standalone.pid_alive(worker.pid), "自检：worker 真活")
            self.assertTrue(standalone.pid_alive(bridge_proc.pid), "自检：桥替身真活")
            state = standalone.B7GuardState()
            report = standalone.tick_b7_guard(
                b7_dir=self.b7_dir, guard_path=self.guard_path, state=state,
                pid_alive_fn=standalone.pid_alive,
                stop_pid_fn=standalone.stop_pid,
                wait_dead_fn=lambda p: _wait_dead_pid(int(p), 10.0),
                spawn_fn=lambda: replacement.pid,
                bridge_pid=bridge_proc.pid, self_pid=os.getpid(),
                miss_threshold=1, now_s=100.0)
            self.assertEqual(report["action"], "restart")
            self.assertEqual(report["stoppedPid"], worker.pid,
                             "G2：只停真实 worker PID")
            self.assertTrue(_wait_dead_pid(worker.pid), "G2：worker 应真死")
            self.assertTrue(standalone.pid_alive(bridge_proc.pid),
                            "G2：桥替身不得被停")
            self.assertNotIn(bridge_proc.pid, [report["stoppedPid"]])
            self.assertEqual(report["newPid"], replacement.pid)
            self.assertTrue(standalone.pid_alive(replacement.pid), "G2：新 worker 存活")
        finally:
            for proc in (worker, bridge_proc, replacement):
                if proc.poll() is None:
                    standalone.stop_pid(proc.pid)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:  # pragma: no cover
                    standalone.stop_pid(proc.pid)

    def test_g2_guard_spawn_injects_parent_pid(self) -> None:
        """W5 guard 拉起的 worker 必须带 EUREKA_B7_PARENT_PID（防孤儿）。"""
        out_path = os.path.join(self.tmp, "parent_pid.txt")
        code = (
            "import os;open(%r,'w',encoding='utf-8')"
            ".write(os.environ.get('EUREKA_B7_PARENT_PID',''))" % out_path
        )
        spawn = standalone.make_b7_spawn_fn(
            b7_dir=self.b7_dir, log_dir=os.path.join(self.tmp, "logs"),
            cmd=[sys.executable, "-c", code])
        pid = spawn()
        self.assertIsInstance(pid, int)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline and not os.path.isfile(out_path):
            time.sleep(0.05)
        self.assertTrue(os.path.isfile(out_path), "自检：子进程应写出 env")
        with open(out_path, "r", encoding="utf-8") as fh:
            parent_value = fh.read().strip()
        self.assertEqual(parent_value, str(os.getpid()),
                         "G2：parent pid 必须是 guard 自身")
        # RED：把 parent pid 期望成 0 必须失败
        with self.assertRaises(AssertionError):
            self.assertEqual(parent_value, "0")

    def test_g5_tick_is_bounded(self) -> None:
        source = inspect.getsource(standalone.tick_b7_guard)
        self.assertNotIn("while ", source, "G5：tick 内禁止循环")
        self.assertNotIn("time.sleep", source, "G5：tick 内禁止阻塞睡眠")
        self.assertNotIn("time.sleep", inspect.getsource(standalone.classify_b7_status))

    def test_g5_default_spawn_fails_closed_without_worker_module(self) -> None:
        source = inspect.getsource(standalone.make_b7_spawn_fn)
        self.assertIn("b7_worker.py", source)
        self.assertIn("return None", source,
                      "G5：默认 worker 模块缺席必须 fail-closed（不拉假进程）")


class TestG6StopFlowB7(_Tmp):
    def test_g6_stop_flow_stops_recorded_worker_only(self) -> None:
        self._write_guard(pid=111, bridgePort=8770,
                          sidecarPath=os.path.join(self.tmp, "sidecar.json"),
                          b7WorkerPid=333)
        standalone.write_guard_record(os.path.join(self.tmp, "sidecar.json"),
                                      {"ready": True, "pid": 222, "bridgePort": 8770})
        calls = []
        report = standalone.stop_flow(
            self.guard_path,
            pid_alive_fn=lambda p: p in {111, 222, 333},
            stop_pid_fn=lambda p: calls.append(p) or True,
            wait_dead_fn=lambda p: True)
        self.assertEqual(calls, [111, 222, 333], "G6：顺序 = guard → 桥 → B7 worker")
        self.assertTrue(report["b7WorkerKilled"])
        self.assertIsNone(standalone.read_guard_record(self.guard_path))
        # RED：把「B7 worker 也被停」断言为未停必须失败
        with self.assertRaises(AssertionError):
            self.assertFalse(report["b7WorkerKilled"])

    def test_g6_stop_flow_protects_bridge_pid(self) -> None:
        self._write_guard(pid=111, bridgePort=8770,
                          sidecarPath=os.path.join(self.tmp, "sidecar.json"),
                          b7WorkerPid=222)
        standalone.write_guard_record(os.path.join(self.tmp, "sidecar.json"),
                                      {"ready": True, "pid": 222, "bridgePort": 8770})
        calls = []
        report = standalone.stop_flow(
            self.guard_path,
            pid_alive_fn=lambda p: True,
            stop_pid_fn=lambda p: calls.append(p) or True,
            wait_dead_fn=lambda p: True)
        self.assertEqual(calls, [111, 222], "G6：桥 PID 作为 B7 记录时不得二次杀/额外杀")
        self.assertFalse(report["b7WorkerKilled"])


class TestG7Resolution(unittest.TestCase):
    def test_g7_resolve_dir_and_switch(self) -> None:
        explicit = os.path.join(tempfile.gettempdir(), "b7-explicit")
        self.assertEqual(standalone.resolve_b7_dir(explicit, env={}),
                         os.path.abspath(explicit))
        self.assertEqual(standalone.resolve_b7_dir(None, env={"EUREKA_B7_DIR": explicit}),
                         os.path.abspath(explicit))
        self.assertEqual(standalone.resolve_b7_dir(None, env={}),
                         standalone.DEFAULT_B7_DIR)
        # 默认关闭（P0 安全默认）；显式/env 才开启
        self.assertFalse(standalone.b7_guard_is_enabled(None, env={}))
        self.assertTrue(standalone.b7_guard_is_enabled(None, env={"EUREKA_B7_GUARD": "1"}))
        self.assertTrue(standalone.b7_guard_is_enabled(True, env={"EUREKA_B7_GUARD": "0"}))
        self.assertFalse(standalone.b7_guard_is_enabled(False, env={"EUREKA_B7_GUARD": "1"}))
        # RED：把默认（关闭）断言为开启必须失败
        with self.assertRaises(AssertionError):
            self.assertTrue(standalone.b7_guard_is_enabled(None, env={}))

    def test_g7_build_env_strips_instance_family(self) -> None:
        base = {
            "EUREKA_SPECTRUM_OFFSET": "100",
            "EUREKA_BRIDGE_PORT": "8888",
            "EUREKA_LEDGER_PATH": "C:/x/events.jsonl",
            "EUREKA_B7_DIR": "C:/stale",
            "PATH": "C:/Windows",
        }
        env = standalone.build_b7_worker_env(base, self._dir(), extra={"PRIORITY": "low"})
        for key in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_BRIDGE_PORT", "EUREKA_LEDGER_PATH"):
            self.assertNotIn(key, env, "G7：实例族键应剔除: %s" % key)
        self.assertEqual(env["EUREKA_B7_DIR"], self._dir())
        self.assertEqual(env["PYTHONPATH"], standalone._MODULES_DIR)
        self.assertEqual(env["PRIORITY"], "low")

    def _dir(self) -> str:
        return os.path.abspath(os.path.join(tempfile.gettempdir(), "b7-dir"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
