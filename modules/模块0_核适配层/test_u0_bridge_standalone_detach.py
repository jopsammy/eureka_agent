# -*- coding: utf-8 -*-
"""W2（guardian_land / A′）独立桥看护 detached launcher 套件（通道 A）。

变更档：`.trae/documents/20261120_模块0_新核新桥看护机制落地.md` §2.2 W2
基线契约：`test_reports/guardian_land/_baseline_contract.md` §4.1
判据来源：`test_reports/guardian_audit/G2_report.md` §2.4 F-4/F-6/F-8、§3 P0-2

钉住的判据（**全部注入式，禁止真实 spawn / 真实端口**）：
- L1 导出：`u0_bridge_standalone.launch_detached` 必须存在且可导入（W2 红先证 GREEN 面）。
- L2 单实例门：活 guard（pidfile + pid alive + cmdline 含 u0_bridge_standalone）
  ⇒ `already_running`，不启第二个；**陈旧 pidfile 先删**；pid 复用（cmdline 不匹配）
  按陈旧处理。
- L3 短锁：锁被占 ⇒ `launch_in_progress`（不 spawn）；锁异常 ⇒ `lock_error:*`（不抛）。
- L4 argv/env：`--port/--guard-path/--sidecar/--log-dir/--stderr/--events` 正确；
  `env_extra` 以 `--env K=V` 透传；未显式 events 时**不下发 `--events`**（回归 F-8 默认落点）。
- L5 env 消毒：剔 `INSTANCE_ENV_KEYS`；**保留** `EUREKA_KERNEL_BACKEND` /
  `EUREKA_KERNEL_BASE_URL`；强制 `PYTHONPATH=<modules>` / `PYTHONUTF8=1`。
- L6 Popen kwargs：detached flags（含 CREATE_NO_WINDOW）/ stdin=DEVNULL /
  stdout/stderr 追加打开 / close_fds / cwd=工程根。
- L7 guard pidfile 出生证：`pid` + `createTime`（ISO）+ `createTimeMs`（int）；
  取不到 ⇒ null（不抛）；`eventsPath` add-only。
- L8 事件默认落点：`resolve_events_path(None) == DEFAULT_EVENTS_PATH`
  （`bridge_standalone_events.log`，修正 F-8）；`status_report` add-only 呈现。
- L9 spawn 失败显式 `spawn_error:*`（不抛）+ 锁必释放。
- L10 有界就绪：`wait_ready_s>0` 时 pidfile 命中且 alive ⇒ `ready`。

运行：`python -m pytest modules/模块0_核适配层/test_u0_bridge_standalone_detach.py -q`
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from unittest import mock

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_bridge_standalone as standalone  # noqa: E402
from 模块0_核适配层.u0_bridge_standalone import launch_detached  # noqa: E402


class _FakeLock:
    def __init__(self, ok: bool = True) -> None:
        self.ok = ok
        self.acquire_calls = 0
        self.release_calls = 0

    def acquire(self) -> bool:
        self.acquire_calls += 1
        return self.ok

    def release(self) -> None:
        self.release_calls += 1


class _FakeProc:
    def __init__(self, pid: int = 4242) -> None:
        self.pid = pid


class _Recorder:
    """记录 Popen 调用（命令 + kwargs 快照）；绝不真实 spawn。"""

    def __init__(self, proc_pid: int = 4242, on_spawn=None) -> None:
        self.calls = []
        self.proc_pid = proc_pid
        self.on_spawn = on_spawn

    def factory(self, command, **kwargs):
        self.calls.append({
            "command": list(command),
            "kwargs": kwargs,
            "stdout_mode": getattr(kwargs.get("stdout"), "mode", None),
            "stderr_mode": getattr(kwargs.get("stderr"), "mode", None),
            "env": dict(kwargs.get("env") or {}),
        })
        if self.on_spawn is not None:
            self.on_spawn(self.proc_pid)
        return _FakeProc(self.proc_pid)


class TestL1Export(unittest.TestCase):
    def test_launch_detached_imported_and_callable(self) -> None:
        """W2 红先证 GREEN 面：改前 ImportError，改后可导入。"""
        self.assertTrue(callable(launch_detached))
        self.assertIs(launch_detached, standalone.launch_detached)


class _TempCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="w2_detach_")
        self.guard_path = os.path.join(self.tmp, "guard.json")
        self.sidecar_path = os.path.join(self.tmp, "sidecar.json")
        self.log_dir = os.path.join(self.tmp, "logs")
        self.stderr_path = os.path.join(self.tmp, "stderr.log")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _launch(self, recorder: _Recorder, **overrides):
        kwargs = {
            "port": 8123,
            "guard_path": self.guard_path,
            "sidecar_path": self.sidecar_path,
            "log_dir": self.log_dir,
            "stderr_path": self.stderr_path,
            "popen_factory": recorder.factory,
            "lock_factory": lambda path: _FakeLock(True),
            "pid_alive_fn": lambda pid: False,
        }
        kwargs.update(overrides)
        return launch_detached(**kwargs)


class TestL2SingleInstanceGate(_TempCase):
    def test_live_guard_already_running(self) -> None:
        standalone.write_guard_record(self.guard_path, {
            "schemaVersion": "1.0.0", "kind": "bridge_standalone_guard",
            "pid": 555, "bridgePort": 8123, "sidecarPath": self.sidecar_path,
        })
        recorder = _Recorder()
        with mock.patch.object(standalone, "_looks_like_guard", return_value=True):
            result = self._launch(recorder, pid_alive_fn=lambda pid: pid == 555)
        self.assertFalse(result["launched"])
        self.assertEqual(result["reason"], "already_running")
        self.assertEqual(result["guardPid"], 555)
        self.assertEqual(result["guardPath"], self.guard_path)
        self.assertEqual(recorder.calls, [], "L2：已有活 guard 不得 spawn 第二个")
        self.assertIsNotNone(standalone.read_guard_record(self.guard_path),
                             "L2：拒绝路径不得删除活 guard 的 pidfile")

    def test_stale_pidfile_removed_then_launch(self) -> None:
        standalone.write_guard_record(self.guard_path, {
            "schemaVersion": "1.0.0", "kind": "bridge_standalone_guard",
            "pid": 999999, "bridgePort": 8123, "sidecarPath": self.sidecar_path,
        })
        recorder = _Recorder(proc_pid=4242)
        result = self._launch(recorder)  # pid_alive_fn 全 False ⇒ 陈旧
        self.assertTrue(result["launched"])
        self.assertEqual(result["reason"], "spawned_detached")
        self.assertEqual(result["guardPid"], 4242)
        self.assertEqual(len(recorder.calls), 1, "L2：陈旧 pidfile 清理后应拉起")

    def test_pid_reuse_not_guard_is_stale(self) -> None:
        standalone.write_guard_record(self.guard_path, {
            "pid": 777, "bridgePort": 8123, "sidecarPath": self.sidecar_path,
        })
        recorder = _Recorder()
        with mock.patch.object(standalone, "_looks_like_guard", return_value=False):
            result = self._launch(recorder, pid_alive_fn=lambda pid: pid == 777)
        self.assertTrue(result["launched"], "L2：pid 复用（非 guard）应按陈旧处理")
        self.assertEqual(len(recorder.calls), 1)


class TestL3LauncherLock(_TempCase):
    def test_lock_held_returns_launch_in_progress(self) -> None:
        lock = _FakeLock(ok=False)
        recorder = _Recorder()
        result = self._launch(recorder, lock_factory=lambda path: lock)
        self.assertFalse(result["launched"])
        self.assertEqual(result["reason"], "launch_in_progress")
        self.assertEqual(lock.acquire_calls, 1)
        self.assertEqual(recorder.calls, [], "L3：锁被占不得 spawn")

    def test_lock_error_is_explicit_not_raised(self) -> None:
        def _boom(path):
            raise RuntimeError("lock-broken")

        recorder = _Recorder()
        result = self._launch(recorder, lock_factory=_boom)
        self.assertFalse(result["launched"])
        self.assertTrue(result["reason"].startswith("lock_error:"), result["reason"])
        self.assertEqual(recorder.calls, [])


class TestL4CommandAndEnv(_TempCase):
    def test_argv_and_env_extra_passthrough(self) -> None:
        recorder = _Recorder()
        events_path = os.path.join(self.tmp, "events.log")
        result = self._launch(
            recorder,
            events_path=events_path,
            env_extra={"FOO": "bar", "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:23336"},
        )
        command = result["command"]
        self.assertEqual(command[:3],
                         [sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone"])
        joined = list(zip(command, command[1:]))
        self.assertIn(("--port", "8123"), joined)
        self.assertIn(("--guard-path", self.guard_path), joined)
        self.assertIn(("--sidecar", self.sidecar_path), joined)
        self.assertIn(("--log-dir", self.log_dir), joined)
        self.assertIn(("--stderr", self.stderr_path), joined)
        self.assertIn(("--events", events_path), joined)
        self.assertIn(("--env", "FOO=bar"), joined)
        self.assertIn(("--env", "EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336"), joined)

    def test_no_events_flag_when_not_explicit(self) -> None:
        recorder = _Recorder()
        result = self._launch(recorder)
        self.assertNotIn("--events", result["command"],
                         "L4：未显式 events 不下发 --events（由 guard 用 DEFAULT_EVENTS_PATH）")

    def test_launcher_env_sanitized_preserving_kernel_target(self) -> None:
        polluted = {
            "EUREKA_SPECTRUM_OFFSET": "78",
            "EUREKA_INSTANCE_TAG": "dev-78",
            "EUREKA_SELF_ITERATION": "1",
            "EUREKA_BRIDGE_PORT": "8771",
            "EUREKA_BRIDGE_SIDECAR_PATH": "C:/x/s.json",
            "EUREKA_KERNEL_PORT": "23337",
            "EUREKA_LEDGER_PATH": "C:/x/events.jsonl",
            "EUREKA_KERNEL_BACKEND": "prokaryon",
            "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:23336",
            "PATH": "C:/Windows",
        }
        recorder = _Recorder()
        with mock.patch.dict(os.environ, polluted, clear=False):
            self._launch(recorder)
        env = recorder.calls[0]["env"]
        for key in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG",
                    "EUREKA_SELF_ITERATION", "EUREKA_BRIDGE_PORT",
                    "EUREKA_BRIDGE_SIDECAR_PATH", "EUREKA_KERNEL_PORT",
                    "EUREKA_LEDGER_PATH"):
            self.assertNotIn(key, env, "L5：实例偏移族键应被剔除: %s" % key)
        self.assertEqual(env.get("EUREKA_KERNEL_BACKEND"), "prokaryon",
                         "L5：核后端必须保留（桥自身解析）")
        self.assertEqual(env.get("EUREKA_KERNEL_BASE_URL"), "http://127.0.0.1:23336",
                         "L5：核目标必须保留（桥自身解析）")
        self.assertEqual(env.get("PYTHONPATH"), standalone._MODULES_DIR,
                         "L5：PYTHONPATH 强制 modules 包根")
        self.assertEqual(env.get("PYTHONUTF8"), "1", "L5：强制 UTF-8 模式")
        self.assertEqual(env.get("PATH"), "C:/Windows", "L5：无关键原样保留")


class TestL5LedgerReinject(_TempCase):
    """D1（2026-11-28）红断言：full 隔离账本剥后必须经 --env 回注到桥子进程。"""

    def test_full_isolation_reinjects_ledger_via_env_flag(self) -> None:
        polluted = {
            "EUREKA_ISOLATION": "full",
            "EUREKA_SELF_ITERATION": "",
            "EUREKA_SPECTRUM_OFFSET": "150",
            "EUREKA_INSTANCE_TAG": "dev-150",
            "EUREKA_SUBMISSION_LEDGER_PATH": "D:/inst/dev-150/submission_events.jsonl",
            "EUREKA_LEDGER_PATH": "D:/inst/dev-150/events.jsonl",
            "EUREKA_KERNEL_BACKEND": "opencode",
        }
        recorder = _Recorder()
        with mock.patch.dict(os.environ, polluted, clear=False):
            result = self._launch(recorder)
        env = recorder.calls[0]["env"]
        self.assertNotIn("EUREKA_SUBMISSION_LEDGER_PATH", env,
                         "L5：实例族账本仍不进 guard 进程 env")
        joined = list(zip(result["command"], result["command"][1:]))
        self.assertIn(
            ("--env", "EUREKA_SUBMISSION_LEDGER_PATH=D:/inst/dev-150/submission_events.jsonl"),
            joined, "D1 红断言：full 隔离账本必须经 --env 回注给桥子进程")
        self.assertIn(("--env", "EUREKA_LEDGER_PATH=D:/inst/dev-150/events.jsonl"), joined)
        self.assertIn(("--env", "EUREKA_INSTANCE_TAG=dev-150"), joined)

    def test_shared_bridge_does_not_reinject_instance_ledger(self) -> None:
        polluted = {
            "EUREKA_ISOLATION": "",
            "EUREKA_SELF_ITERATION": "",
            "EUREKA_SUBMISSION_LEDGER_PATH": "D:/inst/dev-150/submission_events.jsonl",
            "EUREKA_LEDGER_PATH": "D:/inst/dev-150/events.jsonl",
        }
        recorder = _Recorder()
        with mock.patch.dict(os.environ, polluted, clear=False):
            result = self._launch(recorder)
        joined = list(zip(result["command"], result["command"][1:]))
        self.assertNotIn(
            ("--env", "EUREKA_SUBMISSION_LEDGER_PATH=D:/inst/dev-150/submission_events.jsonl"),
            joined, "D1：共享桥不得回注某实例账本（共享作用域=全局）")


class TestL5PopenKwargs(_TempCase):
    def test_detached_no_window_devnull_append(self) -> None:
        recorder = _Recorder()
        result = self._launch(recorder)
        self.assertTrue(result["launched"])
        call = recorder.calls[0]
        kwargs = call["kwargs"]
        self.assertIs(kwargs["stdin"], subprocess.DEVNULL, "L6：stdin 必须 DEVNULL")
        self.assertEqual(kwargs["creationflags"], standalone.DETACHED_FLAGS)
        if os.name == "nt":
            for bit_name, bit in (("DETACHED_PROCESS", 0x00000008),
                                  ("CREATE_NEW_PROCESS_GROUP", 0x00000200),
                                  ("CREATE_NO_WINDOW", 0x08000000)):
                self.assertTrue(kwargs["creationflags"] & bit,
                                "L6：creationflags 缺 %s" % bit_name)
        self.assertTrue(kwargs["close_fds"], "L6：close_fds=True")
        self.assertEqual(kwargs["cwd"], standalone._ROOT, "L6：cwd=工程根")
        self.assertEqual(call["stdout_mode"], "a", "L6：guard stdout 追加")
        self.assertEqual(call["stderr_mode"], "a", "L6：guard stderr 追加")
        self.assertTrue(os.path.isfile(result["guardStdout"]), "L6：stdout 落点真实创建")
        self.assertTrue(os.path.isfile(result["guardStderr"]), "L6：stderr 落点真实创建")


class TestL6GuardPayload(_TempCase):
    def test_payload_has_pid_and_create_time(self) -> None:
        payload = standalone.build_guard_payload(
            8123, "C:/t/sidecar.json", events_path="C:/t/events.log",
            create_time_fn=lambda pid: 1700000000.5)
        self.assertEqual(payload["pid"], os.getpid(), "L7：pid = 本进程")
        self.assertEqual(payload["createTimeMs"], 1700000000500,
                         "L7：createTimeMs = 创建时刻毫秒")
        self.assertIsInstance(payload["createTime"], str)
        parsed = datetime.fromisoformat(payload["createTime"])
        self.assertAlmostEqual(parsed.timestamp(), 1700000000.5, places=3,
                               msg="L7：createTime = 创建时刻 ISO")
        self.assertEqual(payload["eventsPath"], "C:/t/events.log",
                         "L7：eventsPath add-only")

    def test_payload_create_time_unavailable_is_null(self) -> None:
        payload = standalone.build_guard_payload(
            8123, "C:/t/sidecar.json", create_time_fn=lambda pid: None)
        self.assertIsNone(payload["createTime"], "L7：取不到出生证 ⇒ null（不抛）")
        self.assertIsNone(payload["createTimeMs"])

    def test_payload_default_create_time_never_raises(self) -> None:
        payload = standalone.build_guard_payload(8123, "C:/t/sidecar.json")
        self.assertIn("createTime", payload)
        self.assertIn("createTimeMs", payload)
        self.assertTrue(payload["createTimeMs"] is None
                        or isinstance(payload["createTimeMs"], int))

    def test_launch_writes_guard_record_has_create_time(self) -> None:
        ticks = iter([0.0, 0.1, 0.2, 0.3, 0.4])

        def _write(pid):
            payload = standalone.build_guard_payload(
                8123, self.sidecar_path,
                create_time_fn=lambda _pid: 1700000000.5)
            payload["pid"] = pid
            standalone.write_guard_record(self.guard_path, payload)

        recorder = _Recorder(proc_pid=9191, on_spawn=_write)
        result = self._launch(
            recorder, wait_ready_s=1.0,
            pid_alive_fn=lambda pid: pid == 9191,
            now_fn=lambda: next(ticks, 99.0), sleep_fn=lambda s: None)
        self.assertEqual(result["reason"], "ready", "L10：pidfile 命中且 alive ⇒ ready")
        record = standalone.read_guard_record(self.guard_path)
        self.assertEqual(record["createTimeMs"], 1700000000500)


class TestL7EventsDefault(_TempCase):
    def test_default_events_path_is_standalone_log(self) -> None:
        self.assertEqual(standalone.resolve_events_path(None),
                         standalone.DEFAULT_EVENTS_PATH)
        self.assertTrue(standalone.DEFAULT_EVENTS_PATH.endswith(
            "bridge_standalone_events.log"), "L8：修正 F-8 默认落点")
        self.assertEqual(standalone.resolve_events_path("C:/explicit.log"),
                         "C:/explicit.log")

    def test_status_report_add_only_events_path(self) -> None:
        standalone.write_guard_record(self.guard_path, {
            "pid": 111, "bridgePort": 8123, "sidecarPath": self.sidecar_path,
            "eventsPath": standalone.DEFAULT_EVENTS_PATH,
            "createTime": "2026-11-21T00:00:00+08:00",
            "createTimeMs": 1763654400000,
        })
        report = standalone.status_report(self.guard_path, pid_alive_fn=lambda p: True)
        self.assertEqual(report["eventsPath"], standalone.DEFAULT_EVENTS_PATH)
        self.assertEqual(report["guard"]["createTimeMs"], 1763654400000)


class TestL8FailureExplicit(_TempCase):
    def test_spawn_error_not_raised_and_lock_released(self) -> None:
        lock = _FakeLock(True)

        def _boom(command, **kwargs):
            raise OSError("spawn-denied")

        result = self._launch(_Recorder(), popen_factory=_boom,
                              lock_factory=lambda path: lock)
        self.assertFalse(result["launched"])
        self.assertTrue(result["reason"].startswith("spawn_error:"), result["reason"])
        self.assertIsNone(result["guardPid"])
        self.assertEqual(lock.release_calls, 1, "L9：失败路径锁必须释放")


if __name__ == "__main__":
    unittest.main(verbosity=2)
