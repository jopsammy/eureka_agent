# -*- coding: utf-8 -*-
"""f36 W3/D15 通道 A 测试：shared 实例核口活真相源解析（start_dev）。

历史：本文件原钉定 F21 Wave3 F2 的四优先级链（env > runtime_ports > scan > base）——
**该链已由 f36 D15 作废**（旧口径原文保真：「shared 模式 spawn 时核口解析 = env（活）>
dev-default runtime_ports.json（活）> 谱扫描族（活）> 谱 base 兜底（显式 WARN，不伪造活状态）」）。

现行契约（D15 唯一规则）：
- lease（kind=kernel_lease ∧ state=ready ∧ pid 活 ∧ healthz 200）→ actualPort，source=lease；
- lease 缺失/失效 → canonical 4096 单次探测 → source=canonical；
- 两者皆不可用 → (None, "absent")（不注入、不扫描、不读 runtime_ports 旧值）。

运行方式：`python tests/test_start_dev_live_kernel_port.py`（项目根）。
"""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import start_dev  # noqa: E402


class ResolveLiveSharedKernelPortTests(unittest.TestCase):
    """resolve_live_shared_kernel_port：D15 lease → canonical 单次 → absent。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.lease_path = os.path.join(self._tmp.name, "kernel_instance.json")
        self._saved_env = {
            k: os.environ.get(k)
            for k in (
                "EUREKA_KERNEL_LEASE_PATH",
                "EUREKA_KERNEL_PORT",
                "EUREKA_RUNTIME_PORTS_FILE",
            )
        }
        for k in self._saved_env:
            os.environ.pop(k, None)
        os.environ["EUREKA_KERNEL_LEASE_PATH"] = self.lease_path

    def tearDown(self):
        for k, v in self._saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self._tmp.cleanup()

    def _write_lease(self, port, **overrides):
        payload = {
            "kind": "kernel_lease",
            "state": "ready",
            "pid": 4242,
            "actualPort": port,
            "canonicalPort": 4096,
        }
        payload.update(overrides)
        with open(self.lease_path, "w", encoding="utf-8") as f:
            json.dump(payload, f)

    def _resolve(self, alive_set, pid_alive=True):
        warns = []
        with mock.patch.object(start_dev, "_kernel_port_alive",
                               side_effect=lambda port, timeout_s=3.5: port in alive_set), \
                mock.patch.object(start_dev, "_pid_alive", return_value=pid_alive), \
                mock.patch.object(start_dev, "port_owner", return_value=None):
            port, source = start_dev.resolve_live_shared_kernel_port(
                log_fn=lambda msg, level='INFO': warns.append((level, msg)))
        return port, source, warns

    def test_lease_authority_when_valid(self):
        """lease ready + pid 活 + healthz 200 → lease.actualPort（source=lease）。"""
        self._write_lease(4097)
        port, source, _ = self._resolve({4097})
        self.assertEqual((port, source), (4097, "lease"))

    def test_lease_missing_falls_back_to_canonical_once(self):
        """lease 缺席 → canonical 4096 单次探测（source=canonical）。"""
        port, source, _ = self._resolve({4096})
        self.assertEqual((port, source), (4096, "canonical"))

    def test_stale_lease_does_not_win(self):
        """lease state 非 ready / pid 死 → 不采用，回退 canonical。"""
        self._write_lease(4097, state="degraded")
        port, source, _ = self._resolve({4096})
        self.assertEqual((port, source), (4096, "canonical"))

    def test_all_dead_is_absent_not_guessed(self):
        """lease 与 canonical 均不可用 → (None, absent) + 显式 WARN（不兜底）。"""
        port, source, warns = self._resolve(set())
        self.assertEqual((port, source), (None, "absent"))
        self.assertTrue(any(level == "WARN" for level, _ in warns), "absent 必须显式 WARN")

    def test_runtime_ports_projection_never_authoritative(self):
        """runtime_ports 篡改（4097）不得影响：lease 缺失 + canonical 死 → absent。"""
        rp = os.path.join(self._tmp.name, "runtime_ports.json")
        with open(rp, "w", encoding="utf-8") as f:
            json.dump({"ports": {"kernel": 4097}}, f)
        os.environ["EUREKA_RUNTIME_PORTS_FILE"] = rp
        port, source, _ = self._resolve(set())
        self.assertEqual((port, source), (None, "absent"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
