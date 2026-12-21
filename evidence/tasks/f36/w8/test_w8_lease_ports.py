# -*- coding: utf-8 -*-
"""f36 · B2 · W8（D15 端口消费面）—— 通道 A 机械化测试（Python 侧）。

覆盖：
1. `start_dev.resolve_live_shared_kernel_port`：lease 单源 → canonical 单次 → absent；
   不读 runtime_ports、不扫描区间；静态判据（O-1 正则 + 三 token 零命中 + 改前命中 1）。
2. `u0_kernel_adapter`：lease 优先 / canonical 单次 / absent；
   `candidate_kernel_ports()` 不再枚举区间；runtime_ports 篡改不传导。
3. `u0_bridge_standalone.resolve_kernel_endpoint`：显式活口 → lease → absent。

纪律：全部使用 fake lease / 临时端口 / monkeypatch 健康探测；
**不启动真实核/桥、不触碰真实 4096/8770 进程、不绑定真实端口**。
"""
from __future__ import annotations

import json
import os
import re
import socket
import sys
import tempfile
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
if os.path.join(_ROOT, "test_reports") not in sys.path:
    sys.path.insert(0, os.path.join(_ROOT, "test_reports"))
if os.path.join(_ROOT, "modules") not in sys.path:
    sys.path.insert(0, os.path.join(_ROOT, "modules"))

import start_dev  # noqa: E402
from 模块0_核适配层 import u0_bridge_standalone as standalone  # noqa: E402
from 模块0_核适配层 import u0_kernel_adapter as adapter  # noqa: E402


def _free_port() -> int:
    """取一个当前空闲的临时端口（bind 0 后立即释放；不启动监听）。"""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])
    finally:
        s.close()


def _lease_payload(port: int, **overrides) -> dict:
    payload = {
        "schemaVersion": "1.0.0",
        "kind": "kernel_lease",
        "leaseSchemaRev": "1.0.0",
        "leaseId": "lease-w8-test",
        "guardPid": os.getpid(),
        "pid": os.getpid(),
        "kernelPid": os.getpid(),
        "canonicalPort": 4096,
        "actualPort": port,
        "state": "ready",
        "adopted": False,
        "fallback": {"used": port != 4096, "reason": None, "from": None},
    }
    payload.update(overrides)
    return payload


class _LeaseFixture(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="f36-w8-")
        self.lease_path = os.path.join(self.tmp.name, "kernel_instance.json")
        self._saved_env = {
            k: os.environ.get(k)
            for k in (
                "EUREKA_KERNEL_LEASE_PATH",
                "EUREKA_SELF_ITERATION",
                "EUREKA_RUNTIME_PORTS_FILE",
                "EUREKA_KERNEL_BASE_URL",
                "EUREKA_KERNEL_PORT",
            )
        }
        for k in self._saved_env:
            os.environ.pop(k, None)

    def tearDown(self) -> None:
        for k, v in self._saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def write_lease(self, payload: dict) -> str:
        with open(self.lease_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
        os.environ["EUREKA_KERNEL_LEASE_PATH"] = self.lease_path
        return self.lease_path


class StartDevSingleSourceTests(_LeaseFixture):
    def test_lease_priority_ignores_tampered_runtime_ports(self) -> None:
        port = _free_port()
        self.write_lease(_lease_payload(port))
        # 篡改投影：runtime_ports 写 4097（D15 起不得作为寻址依据）。
        # **不写真实 test_reports/runtime_ports.json**——用临时文件 + env 覆盖，避免污染基线。
        rp = os.path.join(self.tmp.name, "runtime_ports.json")
        with open(rp, "w", encoding="utf-8") as fh:
            json.dump({"ports": {"kernel": 4097}}, fh)
        os.environ["EUREKA_RUNTIME_PORTS_FILE"] = rp
        with mock.patch.object(start_dev, "_pid_alive", return_value=True), \
                mock.patch.object(start_dev, "_kernel_port_alive", side_effect=lambda p, timeout_s=3.5: p == port):
            resolved, source = start_dev.resolve_live_shared_kernel_port()
        self.assertEqual((resolved, source), (port, "lease"))

    def test_lease_missing_falls_back_to_canonical_once(self) -> None:
        with mock.patch.object(start_dev, "_kernel_port_alive", side_effect=lambda p, timeout_s=3.5: p == 4096):
            resolved, source = start_dev.resolve_live_shared_kernel_port()
        self.assertEqual((resolved, source), (4096, "canonical"))

    def test_both_unavailable_is_absent_not_guessed(self) -> None:
        with mock.patch.object(start_dev, "_kernel_port_alive", return_value=False):
            resolved, source = start_dev.resolve_live_shared_kernel_port()
        self.assertEqual((resolved, source), (None, "absent"))

    def test_stale_lease_pid_does_not_win(self) -> None:
        port = _free_port()
        self.write_lease(_lease_payload(port, state="degraded"))
        with mock.patch.object(start_dev, "_pid_alive", return_value=True), \
                mock.patch.object(start_dev, "_kernel_port_alive", side_effect=lambda p, timeout_s=3.5: p == 4096):
            resolved, source = start_dev.resolve_live_shared_kernel_port()
        self.assertEqual((resolved, source), (4096, "canonical"))

    def test_static_judgement_zero_forbidden_tokens(self) -> None:
        """O-1：区间枚举正则 + 三 token 零命中（大小写不敏感）。"""
        path = os.path.join(_ROOT, "start_dev.py")
        with open(path, "r", encoding="utf-8") as fh:
            text = fh.read()
        self.assertIsNone(re.search(r"range\(\s*base\s*,\s*base\s*\+\s*scan_limit", text, re.IGNORECASE))
        lowered = text.lower()
        for token in ("scan_limit", "base_fallback", "source=scan"):
            self.assertNotIn(token, lowered)

    def test_static_judgement_red_first_presnap_hits_one(self) -> None:
        """红先证：改前片段必须命中 1（证明判据非恒真）。"""
        excerpt = os.path.join(os.path.dirname(os.path.abspath(__file__)), "start_dev_presnap_excerpt.txt")
        with open(excerpt, "r", encoding="utf-8") as fh:
            text = fh.read()
        hits = re.findall(r"range\(\s*base\s*,\s*base\s*\+\s*scan_limit", text, re.IGNORECASE)
        self.assertEqual(len(hits), 1)

    # ---- A-10e 动态：build_instance_env 注入面（lease / canonical / absent） ----

    _BASE_PORTS = {"vite": 5173, "cdp": 9333, "api": 23333, "kernel": 4096, "bridge": 8770}

    def _build_env_with(self, resolved, source):
        with mock.patch.object(start_dev, "resolve_bridge_mode", return_value="shared"), \
                mock.patch.object(start_dev, "resolve_live_shared_kernel_port", return_value=(resolved, source)), \
                mock.patch.object(start_dev._rp, "offset", return_value=0), \
                mock.patch.object(start_dev._rp, "instance_tag", return_value="dev-default"), \
                mock.patch.object(start_dev._rp, "base", side_effect=self._BASE_PORTS.__getitem__), \
                mock.patch.object(start_dev._rp, "base_no_offset", side_effect=self._BASE_PORTS.__getitem__):
            return start_dev.build_instance_env(False)

    def test_build_instance_env_injects_lease(self) -> None:
        port = _free_port()
        env, _ports, _tag, _offset, _rp = self._build_env_with(port, "lease")
        self.assertEqual(env["EUREKA_KERNEL_PORT"], str(port))
        self.assertEqual(env["EUREKA_KERNEL_BASE_URL"], f"http://127.0.0.1:{port}")
        self.assertEqual(env["EUREKA_KERNEL_PORT_SOURCE"], "lease")

    def test_build_instance_env_injects_canonical(self) -> None:
        env, _ports, _tag, _offset, _rp = self._build_env_with(4096, "canonical")
        self.assertEqual(env["EUREKA_KERNEL_PORT"], "4096")
        self.assertEqual(env["EUREKA_KERNEL_BASE_URL"], "http://127.0.0.1:4096")
        self.assertEqual(env["EUREKA_KERNEL_PORT_SOURCE"], "canonical")

    def test_build_instance_env_absent_does_not_inject(self) -> None:
        os.environ["EUREKA_KERNEL_PORT"] = "9999"
        os.environ["EUREKA_KERNEL_BASE_URL"] = "http://127.0.0.1:9999"
        env, _ports, _tag, _offset, _rp = self._build_env_with(None, "absent")
        self.assertNotIn("EUREKA_KERNEL_PORT", env)
        self.assertNotIn("EUREKA_KERNEL_BASE_URL", env)
        self.assertEqual(env["EUREKA_KERNEL_PORT_SOURCE"], "absent")


class AdapterSingleSourceTests(_LeaseFixture):
    def test_lease_priority(self) -> None:
        port = _free_port()
        self.write_lease(_lease_payload(port))
        with mock.patch.object(adapter, "_pid_alive", return_value=True), \
                mock.patch.object(adapter, "_sync_health_ok", side_effect=lambda p, timeout_s=1.5: p == port):
            self.assertEqual(adapter.resolve_shared_kernel_endpoint(), (port, "lease"))
            self.assertEqual(adapter.lease_kernel_port(), port)

    def test_lease_missing_canonical_once(self) -> None:
        with mock.patch.object(adapter, "_sync_health_ok", side_effect=lambda p, timeout_s=1.5: p == 4096):
            self.assertEqual(adapter.resolve_shared_kernel_endpoint(), (4096, "canonical"))

    def test_both_unavailable_absent(self) -> None:
        with mock.patch.object(adapter, "_sync_health_ok", return_value=False):
            self.assertEqual(adapter.resolve_shared_kernel_endpoint(), (None, "absent"))

    def test_candidate_ports_no_interval_enumeration(self) -> None:
        port = _free_port()
        self.write_lease(_lease_payload(port))
        with mock.patch.object(adapter, "_pid_alive", return_value=True):
            self.assertEqual(adapter.candidate_kernel_ports(), [port, 4096])

    def test_tampered_runtime_ports_not_used_for_shared(self) -> None:
        port = _free_port()
        self.write_lease(_lease_payload(port))
        rp = os.path.join(self.tmp.name, "runtime_ports_tampered.json")
        with open(rp, "w", encoding="utf-8") as fh:
            json.dump({"ports": {"kernel": 4097}}, fh)
        os.environ["EUREKA_RUNTIME_PORTS_FILE"] = rp
        with mock.patch.object(adapter, "_pid_alive", return_value=True):
            self.assertEqual(adapter._runtime_kernel_port(), port)  # lease 优先，非 4097
        os.environ.pop("EUREKA_RUNTIME_PORTS_FILE", None)
        os.remove(self.lease_path)
        os.environ["EUREKA_KERNEL_LEASE_PATH"] = self.lease_path
        with mock.patch.object(adapter, "_pid_alive", return_value=True):
            self.assertIsNone(adapter._runtime_kernel_port())  # shared 无 lease ⇒ None（不读投影）


class BridgeStandaloneResolverTests(_LeaseFixture):
    def test_explicit_healthy_wins(self) -> None:
        port = _free_port()
        base = f"http://127.0.0.1:{port}"
        with mock.patch.object(adapter, "_sync_health_ok", side_effect=lambda p, timeout_s=1.5: p == port):
            self.assertEqual(standalone.resolve_kernel_endpoint(base), (base, "explicit"))

    def test_lease_when_no_explicit(self) -> None:
        port = _free_port()
        with mock.patch.object(adapter, "resolve_shared_kernel_endpoint", return_value=(port, "lease")):
            self.assertEqual(standalone.resolve_kernel_endpoint(None), (f"http://127.0.0.1:{port}", "lease"))

    def test_absent_returns_none(self) -> None:
        with mock.patch.object(adapter, "resolve_shared_kernel_endpoint", return_value=(None, "absent")), \
                mock.patch.object(adapter, "_sync_health_ok", return_value=False):
            self.assertEqual(standalone.resolve_kernel_endpoint(None), (None, "absent"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
