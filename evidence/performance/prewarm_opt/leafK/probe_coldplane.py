# -*- coding: utf-8 -*-
"""Leaf K：测量 kernel `_start_cold_plane`（ColdPlaneService.start）在 serve 前的阻塞耗时。

安全：只在 temp 目录用 truth db 的**副本**启动冷面消费者，绝不触碰共享 truth db / cold db。
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MODULES = os.path.join(ROOT, "modules")
SRC_TRUTH = os.path.join(ROOT, "test_reports", "instances", "dev-268", "kernel-data", "truth_eureka.db")


def main() -> int:
    sys.path.insert(0, ROOT)
    sys.path.insert(0, MODULES)
    from modules.模块i_EurekaProkaryon.cold.service import ColdPlaneService

    tmp = tempfile.mkdtemp(prefix="leafK_cold_")
    truth = os.path.join(tmp, "truth_eureka.db")
    result = {"src": SRC_TRUTH, "tmp": tmp, "runs": []}
    try:
        for i in range(3):
            # 每轮用新副本 + 新 cold 目录，避免上一轮 cold.db 命中缓存。
            run_dir = os.path.join(tmp, "run%d" % i)
            os.makedirs(run_dir, exist_ok=True)
            tdb = os.path.join(run_dir, "truth_eureka.db")
            shutil.copyfile(SRC_TRUTH, tdb)
            svc = ColdPlaneService(tdb)
            t = time.perf_counter()
            try:
                svc.start()
                start_s = time.perf_counter() - t
                err = None
            except Exception as exc:  # noqa: BLE001
                start_s = time.perf_counter() - t
                err = "%s: %s" % (type(exc).__name__, exc)
            try:
                svc.stop(timeout=2.0)
            except Exception:  # noqa: BLE001
                pass
            result["runs"].append({"start_s": round(start_s, 4), "error": err})
        vals = [r["start_s"] for r in result["runs"] if r["error"] is None]
        result["median_s"] = round(sorted(vals)[len(vals) // 2], 4) if vals else None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "coldplane_result.json"), "w",
              encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
