# -*- coding: utf-8 -*-
"""桥 stderr 日志降噪：红先证 + 绿侧断言（2026-12-10）。

缺陷（改前）：`main()` 用 `logging.basicConfig(level=INFO, format=...)` 但**未指定 stream**，
默认向 root 挂 `StreamHandler(sys.stderr)`，级别 = NOTSET(0) 继承 root INFO ⇒ 每一条
`logger.info` 同时写 `bridge.log`（期望）与 stderr（放大：被 Cherry 当 warn 捕获，
累计约 28 万行）。同一 INFO 已由 `_AsyncLogWriter` 落 `bridge.log`，故 stderr 的 INFO
副本纯属放大、非证据。

修复：新增 `configure_bridge_logging(...)`——root StreamHandler（控制台/stderr）降为
`WARNING`，`_AsyncLogWriter`（文件）仍收 INFO/DEBUG；**不丢证据**（bridge.log 保留全部）。

红先证（两跑制）：
- RED：`configure_bridge_logging` 尚不存在 ⇒ 本文件 `test_configure...` 以 AttributeError 红
  （能力缺失 = 当前行为仍在把 INFO 写 stderr）。
- GREEN：实现后 INFO 不落 stderr、WARNING 落 stderr、INFO/WARNING 均落 bridge.log。
"""

import logging
import os
import sys
import tempfile
import time
import unittest

# 以包方式导入（同 test_u0_bridge_overload 约定）：注入 modules/ 到 sys.path。
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_DIR)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

from 模块0_核适配层 import u0_http_bridge as bridge  # noqa: E402


class _FakeStderr:
    """最小可写 stream（供 logging.StreamHandler 包装；不依赖真实 stderr）。"""

    def __init__(self) -> None:
        self.parts = []

    def write(self, text: str) -> int:
        self.parts.append(text)
        return len(text)

    def flush(self) -> None:
        return None

    def getvalue(self) -> str:
        return "".join(self.parts)


def _wait_contains(path: str, needle: str, timeout_s: float = 3.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                if needle in handle.read():
                    return True
        except OSError:
            pass
        time.sleep(0.05)
    return False


class BridgeStderrDenoiseTests(unittest.TestCase):
    def setUp(self) -> None:
        self._root = logging.getLogger()
        self._saved_handlers = list(self._root.handlers)
        self._saved_level = self._root.level
        # 清空 root handler：让 basicConfig 真正安装 StreamHandler（模拟冷启动 main()）。
        self._root.handlers = []

    def tearDown(self) -> None:
        for handler in list(self._root.handlers):
            try:
                handler.close()
            except Exception:  # noqa: BLE001
                pass
        self._root.handlers = self._saved_handlers
        self._root.setLevel(self._saved_level)

    def test_info_goes_to_file_not_stderr_but_warning_reaches_stderr(self) -> None:
        """GREEN：INFO 只落 bridge.log、不落 stderr；WARNING 仍落 stderr（不丢可见错误）。"""
        self.assertTrue(
            hasattr(bridge, "configure_bridge_logging"),
            "缺少 configure_bridge_logging（RED：INFO 仍会逐行写 stderr）",
        )
        fake_err = _FakeStderr()
        with tempfile.TemporaryDirectory() as tmpdir:
            bridge.configure_bridge_logging("INFO", tmpdir, stderr_stream=fake_err)
            logger = logging.getLogger("u0.bridge.denoise.probe")
            logger.setLevel(logging.INFO)
            logger.info("INFO_SHOULD_NOT_HIT_STDERR %d", 1)
            logger.warning("WARN_SHOULD_HIT_STDERR %d", 2)

            log_path = os.path.join(tmpdir, "bridge.log")
            self.assertTrue(
                _wait_contains(log_path, "INFO_SHOULD_NOT_HIT_STDERR"),
                "bridge.log 未收到 INFO —— 证据丢失（不可接受）",
            )
            self.assertTrue(
                _wait_contains(log_path, "WARN_SHOULD_HIT_STDERR"),
                "bridge.log 未收到 WARNING",
            )

        stderr_text = fake_err.getvalue()
        self.assertNotIn(
            "INFO_SHOULD_NOT_HIT_STDERR", stderr_text,
            "INFO 仍写 stderr（RED：Cherry 会当 warn 放大）",
        )
        self.assertIn(
            "WARN_SHOULD_HIT_STDERR", stderr_text,
            "WARNING 未落 stderr —— 真故障可见性丢失（不可接受）",
        )

    def test_debug_level_still_reaches_file_and_not_stderr(self) -> None:
        """EUREKA_BRIDGE_LOG_LEVEL=DEBUG 时 DEBUG 只进文件、不进 stderr。"""
        self.assertTrue(hasattr(bridge, "configure_bridge_logging"))
        fake_err = _FakeStderr()
        with tempfile.TemporaryDirectory() as tmpdir:
            bridge.configure_bridge_logging("DEBUG", tmpdir, stderr_stream=fake_err)
            logger = logging.getLogger("u0.bridge.denoise.probe2")
            logger.setLevel(logging.DEBUG)
            logger.debug("DEBUG_ONLY_IN_FILE")

            log_path = os.path.join(tmpdir, "bridge.log")
            self.assertTrue(_wait_contains(log_path, "DEBUG_ONLY_IN_FILE"))

        self.assertNotIn("DEBUG_ONLY_IN_FILE", fake_err.getvalue())


if __name__ == "__main__":
    unittest.main()
