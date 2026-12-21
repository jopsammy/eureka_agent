# -*- coding: utf-8 -*-
"""f36 · B2 · W3（启动链 attach-only）—— 通道 A 机械化测试（Python 侧）。

覆盖：
1. `start_dev.build_instance_env`：非 SI（baseline / offset）**不注入** per-instance
   `EUREKA_KERNEL_CONFIG_PATH`（D8=A：统一共享 config）；SI 保持既有 per-instance 路径。
2. `start_dev.probe_kernel_guard`：guard pidfile 缺失/新鲜/stale/blind/pid 死亡（只读）。
3. `start_dev.evaluate_kernel_startup`：无 guard 不缺省失败（D11=A WARN 继续）；
   `--require-kernel` fail-loud；不拉起核。
4. 红先证（两跑制·静态）：改前快照命中旧行为（baseline spawn / per-instance config），
   改后当前文件命中 0（判据非恒真）。

纪律：全部使用临时文件 / monkeypatch；**不启动/停止真实核、桥或 guard，不触碰真实 4096/8770**。
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import time
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
if os.path.join(_ROOT, "test_reports") not in sys.path:
    sys.path.insert(0, os.path.join(_ROOT, "test_reports"))

import start_dev  # noqa: E402

_W3_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_PORTS = {"vite": 5173, "cdp": 9333, "api": 23333, "kernel": 4096, "bridge": 8770}

_ENV_KEYS = (
    "EUREKA_KERNEL_LEASE_PATH",
    "EUREKA_KERNEL_STANDALONE_GUARD_PATH",
    "EUREKA_KERNEL_CONFIG_PATH",
    "EUREKA_SELF_ITERATION",
    "EUREKA_RUNTIME_PORTS_FILE",
    "EUREKA_KERNEL_PORT",
    "EUREKA_KERNEL_BASE_URL",
)


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


class _EnvFixture(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="f36-w3-")
        self._saved_env = {k: os.environ.get(k) for k in _ENV_KEYS}
        for k in _ENV_KEYS:
            os.environ.pop(k, None)

    def tearDown(self) -> None:
        for k, v in self._saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()


class StartDevConfigPathTests(_EnvFixture):
    """D8=A：非 SI 不注入 per-instance config；SI 保持集中隔离。"""

    def _build(self, self_iteration: bool, offset: int, tag: str):
        with mock.patch.object(start_dev, "resolve_bridge_mode", return_value="shared"), \
                mock.patch.object(start_dev, "resolve_live_shared_kernel_port", return_value=(None, "absent")), \
                mock.patch.object(start_dev._rp, "offset", return_value=offset), \
                mock.patch.object(start_dev._rp, "instance_tag", return_value=tag), \
                mock.patch.object(start_dev._rp, "base", side_effect=_BASE_PORTS.__getitem__), \
                mock.patch.object(start_dev._rp, "base_no_offset", side_effect=_BASE_PORTS.__getitem__), \
                mock.patch.object(start_dev, "ROOT", self.tmp.name), \
                mock.patch.object(start_dev, "MODULES_DIR", os.path.join(self.tmp.name, "modules")):
            return start_dev.build_instance_env(self_iteration)

    def test_non_si_baseline_does_not_inject_per_instance_config(self) -> None:
        os.environ["EUREKA_KERNEL_CONFIG_PATH"] = "D:/stale/per-instance/opencode.json"
        env, *_ = self._build(False, 0, "dev-default")
        self.assertNotIn("EUREKA_KERNEL_CONFIG_PATH", env)

    def test_non_si_offset_does_not_inject_per_instance_config(self) -> None:
        os.environ["EUREKA_KERNEL_CONFIG_PATH"] = "D:/stale/per-instance/opencode.json"
        env, *_ = self._build(False, 100, "dev-100")
        self.assertNotIn("EUREKA_KERNEL_CONFIG_PATH", env)

    def test_self_iteration_keeps_per_instance_config(self) -> None:
        env, *_ = self._build(True, 20000, "dev-20000")
        expected = os.path.join(
            self.tmp.name, ".eureka-self-iteration", "dev-20000",
            "opencode-config", "opencode", "opencode.json")
        self.assertEqual(env.get("EUREKA_KERNEL_CONFIG_PATH"), expected)


class GuardProbeTests(_EnvFixture):
    def setUp(self) -> None:
        super().setUp()
        self.guard_path = os.path.join(self.tmp.name, "kernel_standalone_guard.json")
        os.environ["EUREKA_KERNEL_STANDALONE_GUARD_PATH"] = self.guard_path

    def _write(self, **overrides) -> None:
        record = {
            "kind": "kernel_standalone_guard",
            "pid": os.getpid(),
            "heartbeatAtMs": int(time.time() * 1000),
            "pollIntervalMs": 5000,
        }
        record.update(overrides)
        with open(self.guard_path, "w", encoding="utf-8") as fh:
            json.dump(record, fh)

    def test_missing_guard_is_blind_not_fabricated(self) -> None:
        state = start_dev.probe_kernel_guard()
        self.assertFalse(state["present"])
        self.assertFalse(state["alive"])
        self.assertEqual(state["freshness"], "blind")

    def test_fresh_guard(self) -> None:
        self._write()
        state = start_dev.probe_kernel_guard()
        self.assertTrue(state["present"])
        self.assertTrue(state["alive"])
        self.assertEqual(state["freshness"], "fresh")

    def test_stale_guard(self) -> None:
        self._write(heartbeatAtMs=int(time.time() * 1000) - 12_000)  # 2.4 * poll
        self.assertEqual(start_dev.probe_kernel_guard()["freshness"], "stale_warn")

    def test_blind_guard(self) -> None:
        self._write(heartbeatAtMs=int(time.time() * 1000) - 16_000)  # 3.2 * poll
        self.assertEqual(start_dev.probe_kernel_guard()["freshness"], "blind")

    def test_dead_guard_pid_is_blind(self) -> None:
        self._write(pid=999_999_999)
        state = start_dev.probe_kernel_guard()
        self.assertTrue(state["present"])
        self.assertFalse(state["alive"])
        self.assertEqual(state["freshness"], "blind")


class KernelStartupEvaluationTests(unittest.TestCase):
    FRESH = {"present": True, "alive": True, "freshness": "fresh", "pid": 123}
    ABSENT = {"present": False, "alive": False, "freshness": "blind", "pid": None}

    def _eval(self, port, guard, require=False, healthy=False):
        logs: list[tuple[str, str]] = []
        with mock.patch.object(start_dev, "_kernel_port_alive", return_value=healthy):
            ok = start_dev.evaluate_kernel_startup(
                port, guard, require_kernel=require,
                log_fn=lambda msg, level="INFO": logs.append((msg, level)))
        return ok, logs

    def test_guard_fresh_kernel_healthy_info(self) -> None:
        ok, logs = self._eval(4096, self.FRESH, healthy=True)
        self.assertTrue(ok)
        self.assertTrue(any("独立 kernel guard 托管" in m for m, _ in logs))

    def test_no_guard_kernel_healthy_warns_but_continues(self) -> None:
        ok, logs = self._eval(4096, self.ABSENT, healthy=True)
        self.assertTrue(ok)
        self.assertTrue(any("看护失明" in m and lvl == "WARN" for m, lvl in logs))

    def test_no_guard_kernel_unhealthy_warns_but_continues_by_default(self) -> None:
        ok, logs = self._eval(4096, self.ABSENT, require=False, healthy=False)
        self.assertTrue(ok)
        self.assertTrue(any("kernel guardian" in m and lvl == "WARN" for m, lvl in logs))

    def test_require_kernel_fails_loud_when_unhealthy(self) -> None:
        ok, logs = self._eval(4096, self.ABSENT, require=True, healthy=False)
        self.assertFalse(ok)
        self.assertTrue(any("--require-kernel" in m and lvl == "ERROR" for m, lvl in logs))

    def test_require_kernel_fails_loud_when_absent(self) -> None:
        ok, _logs = self._eval(None, self.ABSENT, require=True)
        self.assertFalse(ok)
        self.assertTrue(self._eval(None, self.ABSENT, require=False)[0])


class AttachOnlyRedFirstSnapshotTests(unittest.TestCase):
    """红先证（静态两跑制）：改前快照命中旧行为，当前文件命中 0。"""

    def test_ts_baseline_spawn_old_hit_one_current_zero(self) -> None:
        pattern = re.compile(
            r"logger\.info\('opencode serve not running, starting it'\)\s*\n\s*await this\.spawnKernel\(\)")
        old = _read(os.path.join(_W3_DIR, "pre_change_OpenCodeKernelManager.ts"))
        cur = _read(os.path.join(_ROOT, "cherry-studio-v1.9", "src", "main", "services", "OpenCodeKernelManager.ts"))
        self.assertEqual(len(pattern.findall(old)), 1)
        self.assertEqual(len(pattern.findall(cur)), 0)

    def test_ts_old_shared_offset_guard_hit_current_zero(self) -> None:
        old = _read(os.path.join(_W3_DIR, "pre_change_OpenCodeKernelManager.ts"))
        cur = _read(os.path.join(_ROOT, "cherry-studio-v1.9", "src", "main", "services", "OpenCodeKernelManager.ts"))
        self.assertGreaterEqual(old.count("isSharedOffsetInstance"), 1)
        self.assertEqual(cur.count("isSharedOffsetInstance"), 0)
        self.assertIn("ensureAttachedSharedKernel", cur)

    def test_start_dev_per_instance_config_old_hit_one_current_zero(self) -> None:
        needle = "env['EUREKA_KERNEL_CONFIG_PATH'] = os.path.join(base_dir, 'opencode.json')"
        old = _read(os.path.join(_W3_DIR, "pre_change_start_dev.py"))
        cur = _read(os.path.join(_ROOT, "start_dev.py"))
        self.assertEqual(old.count(needle), 1)
        self.assertEqual(cur.count(needle), 0)
        self.assertIn("env.pop('EUREKA_KERNEL_CONFIG_PATH', None)", cur)

    def test_start_dev_has_no_kernel_spawn_and_has_require_flag(self) -> None:
        cur = _read(os.path.join(_ROOT, "start_dev.py"))
        # 不托管核：无 kernel serve spawn 命令。
        self.assertNotIn("'serve', '--port'", cur)
        self.assertIn("--require-kernel", cur)
        self.assertIn("def probe_kernel_guard", cur)
        self.assertIn("def evaluate_kernel_startup", cur)


if __name__ == "__main__":
    unittest.main(verbosity=2)
