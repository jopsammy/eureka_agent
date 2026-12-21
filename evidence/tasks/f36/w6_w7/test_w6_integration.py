"""f36 · W6 集成（消费面复核）—— hermetic 通道 A 补测。

动机（2026-10-24）：W8 的 `test_w8_lease_ports.py` 中两条「lease 缺失」用例未把
lease 路径钉到临时文件，而是直接读 W2 默认落点；本机已有活 guard 租约
（`modules/模块0_核适配层/data/logs/kernel_instance.json`，state=ready）⇒
用例前提被环境污染，出现器械假红。**不得为跑测删除/改名活租约（共享面）**，
因此本文件用 `mock.patch` 把 lease 路径钉到临时目录，复算同一语义。

本文件只做只读验证：不启动/不杀核与桥，不绑定 4096/8770，不写共享面。
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MODULE_DIR = os.path.join(ROOT, "modules", "模块0_核适配层")
for p in (ROOT, os.path.join(ROOT, "modules")):
    if p not in sys.path:
        sys.path.insert(0, p)

import start_dev  # noqa: E402
from 模块0_核适配层 import u0_kernel_adapter as adapter  # noqa: E402

CANONICAL = 4096


def _missing_lease_path(tmp: str) -> str:
    path = os.path.join(tmp, "__no_such_lease__.json")
    try:
        os.remove(path)
    except OSError:
        pass
    return path


class StartDevHermeticTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="f36-w6-")
        self.lease_path = _missing_lease_path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_lease_missing_falls_back_to_canonical_once(self) -> None:
        with mock.patch.object(start_dev, "_kernel_lease_path", return_value=self.lease_path), \
                mock.patch.object(start_dev, "_kernel_port_alive", side_effect=lambda p, timeout_s=3.5: p == CANONICAL):
            self.assertEqual(start_dev.resolve_live_shared_kernel_port(), (CANONICAL, "canonical"))

    def test_both_unavailable_is_absent(self) -> None:
        with mock.patch.object(start_dev, "_kernel_lease_path", return_value=self.lease_path), \
                mock.patch.object(start_dev, "_kernel_port_alive", return_value=False):
            self.assertEqual(start_dev.resolve_live_shared_kernel_port(), (None, "absent"))

    def test_lease_ready_wins_over_tampered_projection(self) -> None:
        lease_file = os.path.join(self.tmp.name, "kernel_instance.json")
        payload = {
            "kind": "kernel_lease",
            "state": "ready",
            "pid": 424242,
            "actualPort": 4097,
            "canonicalPort": CANONICAL,
        }
        with open(lease_file, "w", encoding="utf-8") as fh:
            json.dump(payload, fh)
        with mock.patch.object(start_dev, "_kernel_lease_path", return_value=lease_file), \
                mock.patch.object(start_dev, "_pid_alive", return_value=True), \
                mock.patch.object(start_dev, "_kernel_port_alive", side_effect=lambda p, timeout_s=3.5: p == 4097), \
                mock.patch.object(start_dev, "port_owner", return_value=424242):
            self.assertEqual(start_dev.resolve_live_shared_kernel_port(), (4097, "lease"))

    def test_static_judgement_zero_scan_tokens(self) -> None:
        text = open(os.path.join(ROOT, "start_dev.py"), encoding="utf-8").read()
        self.assertIsNone(re.search(r"range\(\s*base\s*,\s*base\s*\+\s*scan_limit", text, re.IGNORECASE))
        lowered = text.lower()
        for token in ("scan_limit", "base_fallback", "source=scan"):
            self.assertNotIn(token, lowered)

    def test_source_domain_observation(self) -> None:
        text = open(os.path.join(ROOT, "start_dev.py"), encoding="utf-8").read()
        self.assertIn("EUREKA_KERNEL_PORT_SOURCE", text)
        for value in ("lease", "canonical", "absent"):
            self.assertIn(value, text)


class AdapterHermeticTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="f36-w6-")
        self.lease_path = _missing_lease_path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_lease_missing_canonical_once(self) -> None:
        with mock.patch.object(adapter, "kernel_lease_path", return_value=self.lease_path), \
                mock.patch.object(adapter, "_sync_health_ok", side_effect=lambda p, timeout_s=1.5: p == CANONICAL):
            self.assertEqual(adapter.resolve_shared_kernel_endpoint(), (CANONICAL, "canonical"))

    def test_both_unavailable_absent(self) -> None:
        with mock.patch.object(adapter, "kernel_lease_path", return_value=self.lease_path), \
                mock.patch.object(adapter, "_sync_health_ok", return_value=False):
            self.assertEqual(adapter.resolve_shared_kernel_endpoint(), (None, "absent"))

    def test_shared_candidates_never_enumerate_interval(self) -> None:
        with mock.patch.object(adapter, "kernel_lease_path", return_value=self.lease_path), \
                mock.patch.dict(os.environ, {"EUREKA_SELF_ITERATION": ""}):
            os.environ.pop("EUREKA_SELF_ITERATION", None)
            self.assertEqual(adapter.candidate_kernel_ports(), [CANONICAL])


if __name__ == "__main__":
    unittest.main(verbosity=2)
