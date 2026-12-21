# -*- coding: utf-8 -*-
"""C′（2026-10-10，EP-F20F21-BRIDGE-DELIVERY）定向回归：SSE 写合并泵 + st1 异步批刷。

覆盖：帧序/批合并/计数、失败置位与丢新、closed 接口与幂等 close、st1 异步落盘。
"""
from __future__ import annotations

import json
import os
import tempfile
import time
import unittest

from 模块0_核适配层 import u0_http_bridge as bridge


class _RecordingWfile:
    """内存写件：记录写入顺序与批次时间。"""

    def __init__(self) -> None:
        self.frames = []
        self.writes = 0

    def write(self, b) -> int:
        self.writes += 1
        self.frames.append(bytes(b))
        return len(b)

    def flush(self) -> None:
        pass


class _FailingWfile:
    def write(self, b):
        raise OSError("boom")

    def flush(self) -> None:
        pass


class TestCoalescingWriter(unittest.TestCase):
    def test_frames_order_and_batching_and_metrics(self) -> None:
        metrics = bridge._BridgeServerMetrics(worker_capacity=1, listen_backlog=1)
        rec = _RecordingWfile()
        w = bridge._CoalescingWriter(rec, session_id="t", metrics=metrics)
        w.start()
        n = 50
        for i in range(n):
            w.write(("data: %d\n\n" % i).encode())
        deadline = time.time() + 3.0
        while sum(len(f) for f in rec.frames) < 0 and time.time() < deadline:
            pass
        # 等待泵批刷（间隔 20ms；给足 1s）
        expected = b"".join(("data: %d\n\n" % i).encode() for i in range(n))
        t_end = time.time() + 2.0
        while b"".join(rec.frames) != expected and time.time() < t_end:
            time.sleep(0.02)
        w.close()
        # 顺序与内容完整（批合并不重不漏不乱序）
        self.assertEqual(b"".join(rec.frames), expected)
        snap = metrics.snapshot()
        self.assertGreaterEqual(snap["sseWriteBatches"], 1)
        self.assertEqual(snap["sseWriteFrames"], n)
        self.assertEqual(snap["sseWriteBytes"], len(expected))
        # 批经济性：批次数 << 帧数（合并生效）
        self.assertLess(snap["sseWriteBatches"], n)

    def test_failure_sets_flag_and_drops(self) -> None:
        metrics = bridge._BridgeServerMetrics(worker_capacity=1, listen_backlog=1)
        w = bridge._CoalescingWriter(_FailingWfile(), metrics=metrics)
        w.start()
        w.write(b"x")
        t_end = time.time() + 2.0
        while not w.failed and time.time() < t_end:
            time.sleep(0.02)
        self.assertTrue(w.failed)
        self.assertEqual(metrics.snapshot()["sseWriteFailures"], 1)
        w.write(b"y")  # 失败后写入丢弃
        self.assertGreaterEqual(metrics.snapshot()["sseWriteDrops"], 1)
        w.close()

    def test_closed_property_and_idempotent_close(self) -> None:
        rec = _RecordingWfile()
        w = bridge._CoalescingWriter(rec)
        w.start()
        self.assertFalse(w.closed)
        w.close()
        self.assertTrue(w.closed)
        w.close()  # 幂等
        self.assertTrue(w.closed)
        self.assertEqual(b"".join(rec.frames), b"")  # 无残留帧时无写


class TestSt1AsyncTrace(unittest.TestCase):
    def test_async_batch_flush(self) -> None:
        old_path = bridge._st1_trace_path
        old_started = bridge._st1_trace_writer_started
        fd, path = tempfile.mkstemp(prefix="st1_test_", suffix=".jsonl")
        os.close(fd)
        bridge._st1_trace_path = path
        bridge._st1_trace_writer_started = False
        try:
            for i in range(10):
                bridge._st1_trace("in", i=i, typ="t")
            t_end = time.time() + 2.0
            while (not os.path.exists(path)
                   or len(open(path, encoding="utf-8").read().splitlines()) < 10) \
                    and time.time() < t_end:
                time.sleep(0.05)
            lines = open(path, encoding="utf-8").read().splitlines()
            self.assertEqual(len(lines), 10)
            rec = json.loads(lines[3])
            self.assertEqual(rec["k"], "in")
            self.assertEqual(rec["i"], 3)
            self.assertIn("tw", rec)
        finally:
            bridge._st1_trace_path = old_path
            bridge._st1_trace_writer_started = old_started
            # 写线程持句柄（Windows 不可删）——忽略清理失败，文件留在系统临时区


if __name__ == "__main__":
    unittest.main()
