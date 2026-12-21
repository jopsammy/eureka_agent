# -*- coding: utf-8 -*-
"""F21 R9-2β 通道 A 测试：R9-5 拉起黑框 + P1 桥就绪屏障（GREEN 侧断言集）。

对应变更档：20261007_模块0_R9拉起黑框与桥就绪屏障.md（G1~G4）。
红先证：对 presnap 运行同一断言集须 FAIL（RED 输出存 test_reports/f21/r9/fix/）。
"""

import os
import re
import sys
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import start_dev  # noqa: E402
import bridge_guardian  # noqa: E402


def _read(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


class NoWindowTests(unittest.TestCase):
    """G1/G2/G3：start_dev 与桥 spawn 全链无窗。"""

    def test_dev_popen_has_no_window_flag(self):
        src = _read(os.path.join(ROOT, "start_dev.py"))
        seg = src.split("dev = subprocess.Popen(", 1)[1].split("threading.Thread(target=tee", 1)[0]
        self.assertIn("creationflags=_NO_WINDOW", seg, "dev Popen 必须带无窗旗标（R9-5 黑框）")

    def test_all_subprocess_calls_audited(self):
        # 逐「调用行」审计：匹配 subprocess.Popen(/run( 的行起取 9 行窗口（含续行），
        # 须含 _NO_WINDOW。（按 "subprocess." 切分会把 subprocess.PIPE 等常量误当切点。）
        for name in ("start_dev.py", "bridge_guardian.py"):
            src = _read(os.path.join(ROOT, name))
            lines = src.splitlines()
            hits = 0
            for i, ln in enumerate(lines):
                if re.search(r"subprocess\.(Popen|run)\(", ln):
                    hits += 1
                    window = "\n".join(lines[i : i + 9])
                    self.assertIn(
                        "_NO_WINDOW",
                        window,
                        "%s:%d subprocess 调用缺无窗旗标：%s" % (name, i + 1, window[:120]),
                    )
            self.assertGreater(hits, 0, "%s 应至少审计一处 subprocess 调用" % name)

    def test_bridge_spawn_fn_no_window(self):
        src = _read(os.path.join(ROOT, "bridge_guardian.py"))
        # F3 起 spawn() 本体拆为 _rotating_spawn/_legacy_spawn（运行期按需轮转），
        # 无窗旗标随 Popen 落入两个实现函数——断言覆盖被拆出的实现，语义不弱化：
        # ① spawn() 只做分派且两条分支都在；② 每个实现函数的 Popen 必须带 _NO_WINDOW。
        seg = src.split("def spawn():", 1)[1].split("return spawn", 1)[0]
        self.assertIn("_rotating_spawn()", seg, "spawn 必须分派到轮转实现")
        self.assertIn("_legacy_spawn()", seg, "spawn 必须保留兼容实现分派")
        legacy = src.split("def _legacy_spawn():", 1)[1].split("def _rotating_spawn():", 1)[0]
        rotating = src.split("def _rotating_spawn():", 1)[1].split("def spawn():", 1)[0]
        for name, body in (("_legacy_spawn", legacy), ("_rotating_spawn", rotating)):
            self.assertIn("subprocess.Popen(", body, "%s 必须实际 Popen" % name)
            self.assertIn("creationflags=_NO_WINDOW", body,
                          "%s 的 Popen 必须带无窗旗标" % name)


class BridgeReadinessBarrierTests(unittest.TestCase):
    """G4：桥就绪屏障——失败有界重试、成功即过、超时显式 False。"""

    def test_barrier_returns_true_when_healthy(self):
        prev = start_dev.bridge_health_ok
        start_dev.bridge_health_ok = lambda port, timeout_s=3: True
        try:
            self.assertTrue(start_dev.wait_bridge_health_barrier(8770, timeout_s=1, interval_s=0.05))
        finally:
            start_dev.bridge_health_ok = prev

    def test_barrier_bounded_retry_then_false(self):
        calls = []

        def always_sick(port, timeout_s=3):
            calls.append(port)
            return False

        prev = start_dev.bridge_health_ok
        start_dev.bridge_health_ok = always_sick
        try:
            t0 = time.time()
            ok = start_dev.wait_bridge_health_barrier(8770, timeout_s=0.5, interval_s=0.1)
            elapsed = time.time() - t0
        finally:
            start_dev.bridge_health_ok = prev
        self.assertFalse(ok, "持续不健康 → 屏障 False（调用方 ERROR 显式标注）")
        self.assertGreaterEqual(len(calls), 3, "有界重试：0.5s/0.1s 至少 3 次复查")
        self.assertLess(elapsed, 5, "屏障必须有界（不得无限轮询）")

    def test_barrier_recovers_after_transient_failure(self):
        state = {"n": 0}

        def flappy(port, timeout_s=3):
            state["n"] += 1
            return state["n"] >= 3  # 前两次不健康，第三次恢复

        prev = start_dev.bridge_health_ok
        start_dev.bridge_health_ok = flappy
        try:
            self.assertTrue(start_dev.wait_bridge_health_barrier(8770, timeout_s=5, interval_s=0.05))
        finally:
            start_dev.bridge_health_ok = prev

    def test_main_wires_barrier_after_health_check(self):
        src = _read(os.path.join(ROOT, "start_dev.py"))
        self.assertIn("wait_bridge_health_barrier(actual_bridge_port)", src,
                      "main 桥健康检查失败路径必须经过屏障")


if __name__ == "__main__":
    unittest.main(verbosity=2)
