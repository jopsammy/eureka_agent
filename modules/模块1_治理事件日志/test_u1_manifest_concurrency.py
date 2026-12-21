# -*- coding: utf-8 -*-
"""U1 manifest 侧车并发更新回归（L-C1 soak，2026-12-05）。

RED（修复前）：固定临时文件名 `path + ".tmp"` + 无进程内串行化 → 多线程并发
`update_after_append` 时原子写相互冲突（ManifestError）且 manifest 损坏。

GREEN（修复后）：`_UPDATE_LOCK` 串行化 + 唯一临时名 → 并发更新无异常、manifest 守恒有效。

仅用 tempfile 临时目录，绝不触碰真实 data/。
"""

import json
import os
import sys
import tempfile
import threading
import unittest

# 以包目录导入（与 test_u1_manifest.py 同风格）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import u1_ledger_manifest as lm  # noqa: E402


def _seed_ledger(path: str, n: int = 40) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for i in range(n):
            f.write(json.dumps({"seq": i, "k": "v"}) + "\n")


class ManifestConcurrencyTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ledger = os.path.join(self._tmp.name, "events.jsonl")
        self.manifest = os.path.join(self._tmp.name, "events.manifest.json")
        _seed_ledger(self.ledger, 40)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_concurrent_updates_do_not_corrupt_manifest(self) -> None:
        workers = 4
        per_worker = 60
        errors = []
        barrier = threading.Barrier(workers)

        def worker() -> None:
            try:
                barrier.wait()
                for _ in range(per_worker):
                    lm.update_after_append(
                        self.ledger, self.manifest,
                        segment_max_rows=3, generations=5,
                    )
            except Exception as exc:  # noqa: BLE001
                errors.append("%s: %s" % (type(exc).__name__, exc))

        threads = [threading.Thread(target=worker) for _ in range(workers)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=60)

        # 1) 并发更新不得抛异常（原子写不能因临时文件争用失败）
        self.assertEqual(errors, [], "并发 manifest 更新抛异常: %r" % (errors[:5],))

        # 2) manifest 必须仍可解析且守恒（字节/行/哈希/轮转链）
        manifest = lm.load_manifest(self.manifest)
        validation = lm.validate_manifest(manifest, self.ledger, verify_hashes=True)
        self.assertTrue(validation.ok, "manifest 校验失败: %r" % (validation.errors,))

        # 3) 5 代轮转上限不得被并发破坏（当前 + .1..(.generations-1)）
        sidecars = sorted(
            n for n in os.listdir(self._tmp.name)
            if n.startswith("events.manifest.json")
        )
        self.assertLessEqual(len(sidecars), 5, "轮转代数超限: %r" % (sidecars,))


if __name__ == "__main__":
    unittest.main()
