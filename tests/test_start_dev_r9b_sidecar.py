# -*- coding: utf-8 -*-
"""F21 R9 弹窗批残余 b 通道 A 测试：attach 后 runtime_ports bridge 字段刷新。

对应变更档：20261007_模块0_实例侧车attach刷新修复.md。
红先证：test_reports/f21/r9/sidecar/{red,green}.json（同判据探针两跑制，改前 J3 红）。

契约钉定对象（消费方契约，非实现细节）：
- runtime_ports_<tag>.json 的 `ports.bridge` = sidecar 实际口镜像
  （portSpectrum.buildRuntimePorts 同义；blackbox 经 runtime_ports.discover_bridge 消费）；
- 合并写：只动 `ports.bridge` / `asOf` 两键，其余键（instanceTag/pid/mode/
  appVersion/spectrumOffset/ports.{vite,cdp,api,kernel}）原样保留。
"""

import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import start_dev  # noqa: E402


STALE_RP = {
    "instanceTag": "dev-100",
    "pid": 22384,
    "asOf": "2026-10-07T10:06:24.894Z",
    "mode": "dev",
    "appVersion": "41.2.1",
    "spectrumOffset": 100,
    "ports": {"vite": 5273, "cdp": 9433, "api": 23433, "kernel": 4097, "bridge": 8771},
}


def _read(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


class RefreshRuntimePortsBridgeTests(unittest.TestCase):
    """refresh_runtime_ports_bridge：合并写契约 + 非法输入失败关闭。"""

    def test_merge_write_only_bridge_and_asof(self):
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "runtime_ports_dev-100.json")
            with open(rp, "w", encoding="utf-8") as f:
                json.dump(STALE_RP, f, ensure_ascii=False, indent=2)
            start_dev.refresh_runtime_ports_bridge(rp, 8770)
            with open(rp, encoding="utf-8") as f:
                after = json.load(f)
            self.assertEqual(after["ports"]["bridge"], 8770)
            self.assertNotEqual(after["asOf"], STALE_RP["asOf"])
            # 其余键原样保留（消费方契约）
            for key in ("instanceTag", "pid", "mode", "appVersion", "spectrumOffset"):
                self.assertEqual(after[key], STALE_RP[key], f"{key} 不得被合并写破坏")
            for key in ("vite", "cdp", "api", "kernel"):
                self.assertEqual(after["ports"][key], STALE_RP["ports"][key],
                                 f"ports.{key} 不得被合并写破坏")

    def test_missing_file_creates_minimal(self):
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "runtime_ports_dev-new.json")
            start_dev.refresh_runtime_ports_bridge(rp, 8770)
            self.assertTrue(os.path.exists(rp))
            with open(rp, encoding="utf-8") as f:
                after = json.load(f)
            self.assertEqual(after["ports"]["bridge"], 8770)
            self.assertIn("asOf", after)

    def test_invalid_port_fails_closed_no_write(self):
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "runtime_ports_dev-100.json")
            with open(rp, "w", encoding="utf-8") as f:
                json.dump(STALE_RP, f)
            warns = []
            # log_fn 契约 = start_dev.log(msg, level) 双参形态
            start_dev.refresh_runtime_ports_bridge(
                rp, None, log_fn=lambda msg, level='INFO': warns.append((level, msg)))
            with open(rp, encoding="utf-8") as f:
                after = json.load(f)
            self.assertEqual(after, STALE_RP, "非法口必须失败关闭：文件不得被写")
            self.assertTrue(any("WARN" in w for w in warns), "失败须 WARN 显式（不静默）")

    def test_corrupt_existing_file_degrades_to_minimal(self):
        """已损坏（半写/非 JSON）的 runtime_ports → 退化为最小新写（不炸、不阻断启动）。"""
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "runtime_ports_x.json")
            with open(rp, "w", encoding="utf-8") as f:
                f.write('{"broken": ')
            start_dev.refresh_runtime_ports_bridge(rp, 8770)
            with open(rp, encoding="utf-8") as f:
                after = json.load(f)
            self.assertEqual(after["ports"]["bridge"], 8770)


class MainWiringTests(unittest.TestCase):
    """main attach 分支接线断言（与 test_start_dev_r95.py 同风格源码断言）。"""

    def test_attach_branch_refreshes_diagnostics(self):
        src = _read(os.path.join(ROOT, "start_dev.py"))
        seg = src.split("if attach_bridge is not None:", 1)[1].split(
            "elif supervisor is not None:", 1)[0]
        self.assertIn("supervisor.attach()", seg, "attach 分支必须经 supervisor.attach()")
        self.assertIn("refresh_runtime_ports_bridge(", seg,
                      "attach 分支必须刷新 runtime_ports（R9-b：stale 诊断件 = 消费方失明）")
        self.assertIn("read_bridge_sidecar(sidecar_path)", seg,
                      "live 口须取自刷新后的 sidecar（真相源），而非仅合成 dict")

    def test_guardian_attach_adopts_sidecar(self):
        src = _read(os.path.join(ROOT, "bridge_guardian.py"))
        seg = src.split("def attach(self):", 1)[1].split("def _start_thread", 1)[0]
        self.assertIn("_adopt_correct_sidecar(body, reason='attach')", seg,
                      "attach() 必须收养修正 sidecar（R9-b；与 _restart_once 收养路径对齐）")


if __name__ == "__main__":
    unittest.main(verbosity=2)
