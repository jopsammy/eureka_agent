# -*- coding: utf-8 -*-
"""f37 W5-03 日志轮转 helper 套件（通道 A；红先证两跑制；无可见窗）。

被测：`modules/模块0_核适配层/u0_log_rotation.py`。
契约：`test_reports/f37/w5/trips.md §2`（maxBytes/backupCount、归档不删、B7 独立日志）。

钉住的判据：
- L1 `maxBytes` 触轮转；活动 + `backup_count` 个备份有界。
- L2 **归档不删**：最旧一代移入 `archive/`（唯一名），全量行数守恒（零丢失）。
- L3 B7 独立日志：`b7.log` 与根 logger（桥日志）物理分离，`propagate=False`，幂等挂载。
- L4 单行上限（防巨行绕过轮转）。
- L5 无可见窗：模块不 spawn 任何进程（静态钉住）；纯文件 IO。
- 红先证：每条新判据先证明能红再判绿。

运行：python -m pytest modules/模块0_核适配层/test_u0_log_rotation.py -q
"""

import glob
import inspect
import logging
import os
import shutil
import sys
import tempfile
import time
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_log_rotation as rotation  # noqa: E402


def _read_lines(path: str) -> list:
    with open(path, "r", encoding="utf-8") as fh:
        return [line for line in fh.read().splitlines() if line]


class _Tmp(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="w5_logrot_")
        self.path = os.path.join(self.tmp, "b7.log")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestL1L2Rotation(_Tmp):
    def test_l1_no_rotation_under_limit(self) -> None:
        policy = rotation.RotationPolicy(max_bytes=1024, backup_count=2)
        result = rotation.append_line(self.path, "hello", policy)
        self.assertFalse(result["rotated"])
        self.assertEqual(_read_lines(self.path), ["hello"])
        self.assertEqual(rotation.list_archives(self.path), [])
        # RED：把「未达上限也轮转」断言为真必须失败
        with self.assertRaises(AssertionError):
            self.assertTrue(result["rotated"])

    def test_l2_rotation_keeps_lines_and_archives_oldest(self) -> None:
        policy = rotation.RotationPolicy(max_bytes=64, backup_count=2)
        for i in range(12):
            rotation.append_line(self.path, "line-%02d-%s" % (i, "x" * 8), policy)
        live = [self.path]
        live += ["%s.%d" % (self.path, i) for i in (1, 2)]
        seen = []
        for path in live:
            if os.path.isfile(path):
                seen.extend(_read_lines(path))
        archives = rotation.list_archives(self.path)
        self.assertGreaterEqual(len(archives), 1, "L2：应至少产生一份归档（不删）")
        for path in archives:
            seen.extend(_read_lines(path))
        self.assertEqual(len(seen), 12, "L2：全量行数守恒（归档不删、无丢失）")
        self.assertEqual(len(set(seen)), 12, "L2：无重复行")
        # 活动 + 备份有界：反复轮转后恰好 1 + backupCount 个（多代均保留）
        live_files = [p for p in live if os.path.isfile(p)]
        self.assertEqual(len(live_files), 1 + policy.backup_count,
                         "L2：活动 + backupCount 个备份均有界保留")
        # RED：断言「归档被删除」必须失败
        with self.assertRaises(AssertionError):
            self.assertEqual(rotation.list_archives(self.path), [])

    def test_l2_backup_count_zero_still_archives(self) -> None:
        policy = rotation.RotationPolicy(max_bytes=32, backup_count=0)
        for i in range(4):
            rotation.append_line(self.path, "row-%d-%s" % (i, "y" * 8), policy)
        live = [p for p in [self.path, self.path + ".1"] if os.path.isfile(p)]
        seen = []
        for path in live:
            seen.extend(_read_lines(path))
        for path in rotation.list_archives(self.path):
            seen.extend(_read_lines(path))
        self.assertEqual(len(seen), 4, "L2：backup_count=0 时活动文件直接归档，不丢行")

    def test_l2_unique_archive_names(self) -> None:
        policy = rotation.RotationPolicy(max_bytes=32, backup_count=1)
        for i in range(10):
            rotation.append_line(self.path, "row-%d-%s" % (i, "z" * 8), policy)
        archives = rotation.list_archives(self.path)
        self.assertGreaterEqual(len(archives), 2)
        self.assertEqual(len(archives), len(set(archives)), "L2：归档名唯一，不覆盖历史")

    def test_l3_b7_logger_independent(self) -> None:
        log_dir = os.path.join(self.tmp, "logs")
        logger = rotation.get_b7_logger(log_dir, name="eureka.b7.test")
        same = rotation.get_b7_logger(log_dir, name="eureka.b7.test")
        self.assertIs(logger, same)
        self.assertFalse(logger.propagate, "L3：B7 logger 不得回流根 logger")
        self.assertEqual(len(logger.handlers), 1, "L3：同一落点只挂一个 handler")
        bridge_log = os.path.join(self.tmp, "bridge.log")
        root = logging.getLogger()
        bridge_handler = logging.FileHandler(bridge_log, encoding="utf-8")
        root.addHandler(bridge_handler)
        try:
            logger.info("b7-only-line")
        finally:
            bridge_handler.flush()
            root.removeHandler(bridge_handler)
            bridge_handler.close()
        b7_path = rotation.b7_log_path(log_dir)
        self.assertTrue(os.path.isfile(b7_path), "L3：B7 独立日志文件应存在")
        self.assertIn("b7-only-line", "\n".join(_read_lines(b7_path)))
        bridge_lines = _read_lines(bridge_log) if os.path.isfile(bridge_log) else []
        self.assertFalse([l for l in bridge_lines if "b7-only-line" in l],
                         "L3：B7 日志不得写入桥日志")
        # RED：断言 B7 logger 传播到根（propagate=True）必须失败
        with self.assertRaises(AssertionError):
            self.assertTrue(logger.propagate)

    def test_l4_single_line_cap(self) -> None:
        policy = rotation.RotationPolicy(max_bytes=1024 * 1024, backup_count=1)
        huge = "A" * (rotation.MAX_LINE_BYTES + 1024)
        result = rotation.append_line(self.path, huge, policy)
        self.assertLess(result["bytes"], rotation.MAX_LINE_BYTES + 64,
                        "L4：巨行须截断（不得绕过轮转）")
        text = "\n".join(_read_lines(self.path))
        self.assertIn("[truncated]", text)
        # RED：断言巨行完整写入必须失败
        with self.assertRaises(AssertionError):
            self.assertEqual(result["bytes"], len(huge) + 1)

    def test_l5_module_spawns_no_process(self) -> None:
        source = inspect.getsource(rotation)
        self.assertNotIn("subprocess", source, "L5：轮转模块不得 spawn 进程（防可见窗）")
        self.assertNotIn("Popen", source)

    def test_self_check_files_actually_written(self) -> None:
        policy = rotation.RotationPolicy(max_bytes=48, backup_count=1)
        for i in range(6):
            rotation.append_line(self.path, "self-check-%d-%s" % (i, "q" * 6), policy)
        files = [p for p in glob.glob(self.path + "*") if os.path.isfile(p)]
        archives = rotation.list_archives(self.path)
        self.assertGreaterEqual(len(files), 1, "自检：活动文件缺失")
        self.assertGreaterEqual(len(archives), 1, "自检：归档目录未产生")
        self.assertGreater(os.path.getsize(self.path), 0, "自检：写动作未发生")


class TestL6BridgeLogWiring(unittest.TestCase):
    """W5-05 接线核验：桥的 B7 独立 logger 与 bridge.log 物理分离；writer 线程轮转。"""

    _ENV_KEYS = ("EUREKA_B7_LOG_DIR", "EUREKA_B7_DIR")

    def setUp(self) -> None:
        self._saved = {key: os.environ.get(key) for key in self._ENV_KEYS}
        self.tmp = tempfile.mkdtemp(prefix="w5_bridge_log_")
        os.environ["EUREKA_B7_DIR"] = os.path.join(self.tmp, "b7")
        os.environ["EUREKA_B7_LOG_DIR"] = os.path.join(self.tmp, "logs")

    def tearDown(self) -> None:
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_l6_bridge_b7_logger_does_not_write_bridge_log(self) -> None:
        import 模块0_核适配层.u0_http_bridge as bridge

        log_dir = os.path.join(self.tmp, "logs")
        bridge_log = os.path.join(self.tmp, "bridge.log")
        root = logging.getLogger()
        bridge_handler = logging.FileHandler(bridge_log, encoding="utf-8")
        root.addHandler(bridge_handler)
        try:
            bridge._b7_logger().info("w5-bridge-b7-line")
        finally:
            bridge_handler.flush()
            root.removeHandler(bridge_handler)
            bridge_handler.close()
        b7_path = rotation.b7_log_path(log_dir)
        self.assertTrue(os.path.isfile(b7_path), "L6：桥侧 B7 日志文件应存在")
        self.assertIn("w5-bridge-b7-line", "\n".join(_read_lines(b7_path)))
        bridge_lines = _read_lines(bridge_log) if os.path.isfile(bridge_log) else []
        self.assertFalse([l for l in bridge_lines if "w5-bridge-b7-line" in l],
                         "L6：B7 行不得混入 bridge.log")
        # RED：断言 B7 行写入桥日志必须失败
        with self.assertRaises(AssertionError):
            self.assertTrue(bool([l for l in bridge_lines if "w5-bridge-b7-line" in l]))

    def test_l6_bridge_async_writer_rotates_without_loss(self) -> None:
        import 模块0_核适配层.u0_http_bridge as bridge

        path = os.path.join(self.tmp, "bridge.log")
        policy = rotation.RotationPolicy(max_bytes=256, backup_count=2)
        writer = bridge._AsyncLogWriter(path, policy)
        total = 20
        try:
            for index in range(total):
                writer.emit(logging.LogRecord(
                    name="u0.bridge", level=logging.INFO, pathname=__file__,
                    lineno=index, msg="w5-rot-%03d-%s" % (index, "y" * 40),
                    args=(), exc_info=None))
                if index % 4 == 3:
                    time.sleep(0.3)
            deadline = time.monotonic() + 6.0
            while time.monotonic() < deadline:
                with writer._lock:
                    pending = len(writer._buf)
                if pending == 0 and rotation.list_archives(path):
                    break
                time.sleep(0.1)
            time.sleep(0.4)
        finally:
            writer.close()
        archives = rotation.list_archives(path)
        self.assertGreaterEqual(len(archives), 1, "L6：writer 线程应触发轮转")
        self.assertTrue(os.path.isfile(path), "L6：活动文件必须保留")
        self.assertGreater(os.path.getsize(path), 0, "L6：轮转后活动文件非空")
        files = [path, path + ".1", path + ".2"] + archives
        seen = []
        for file_path in files:
            if os.path.isfile(file_path):
                seen.extend(_read_lines(file_path))
        self.assertEqual(len(seen), total, "L6：轮转 + 归档不得丢行")
        self.assertEqual(writer._dropped, 0, "L6：低速率写入不得触发 drop-oldest")
        self.assertGreaterEqual(writer._rotations, 1)
        # RED：把「归档为空（即删除）」断言为真必须失败
        with self.assertRaises(AssertionError):
            self.assertEqual(archives, [])


class TestPolicy(unittest.TestCase):
    def test_policy_validation(self) -> None:
        self.assertEqual(rotation.resolve_policy(), rotation.DEFAULT_POLICY)
        with self.assertRaises(ValueError):
            rotation.RotationPolicy(max_bytes=0)
        with self.assertRaises(ValueError):
            rotation.RotationPolicy(backup_count=-1)
        with self.assertRaises(ValueError):
            rotation.RotationPolicy(max_bytes=True)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main(verbosity=2)
