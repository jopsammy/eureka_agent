# -*- coding: utf-8 -*-
"""Leaf K：测量单个 aep.shard_worker 冷启 spawn → ready 耗时（真实子进程）。

安全：dummy gateway（不连接、不写 DB）+ legacy runner（隔离 shard 基建成本，不含 model runner 构造）；
绑 127.0.0.1:0 随机口；测完按自身 PID 精确 kill。绝不触碰共享核/桥/DB。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
AEP_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon")


def run_one(idx: int) -> dict:
    env = dict(os.environ)
    env.update({
        "PYTHONPATH": AEP_DIR,
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
        "EUREKA_GATEWAY_WRITE_URL": "http://127.0.0.1:59999",
        "EUREKA_PROKARYON_WRITE_TOKEN": "dummy-leafK",
        "EUREKA_MODEL_RUNNER": "legacy",
    })
    t = time.perf_counter()
    proc = subprocess.Popen(
        [sys.executable, "-m", "aep.shard_worker", "--shard-id", "probe-K%d" % idx,
         "--host", "127.0.0.1", "--port", "0"],
        cwd=AEP_DIR, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW,
    )
    ready = None
    err = None
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            line = proc.stdout.readline()
            if not line:
                if proc.poll() is not None:
                    break
                continue
            line = line.strip()
            if line.startswith("{"):
                try:
                    obj = json.loads(line)
                except ValueError:
                    continue
                if obj.get("event") == "ready":
                    ready = obj
                    break
                if obj.get("event") == "not_ready":
                    err = "not_ready"
                    break
        elapsed = time.perf_counter() - t
        if ready is None and err is None:
            err = "timeout/no-ready rc=%s" % proc.poll()
    finally:
        try:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        except Exception:  # noqa: BLE001
            pass
    return {"run": idx, "spawn_to_ready_s": round(elapsed, 4),
            "ready": ready is not None, "error": err}


def main() -> int:
    runs = [run_one(i) for i in range(3)]
    vals = [r["spawn_to_ready_s"] for r in runs if r["ready"]]
    result = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "note": "legacy runner + dummy gateway; isolates shard infra spawn->ready (real path adds model-runner construction)",
        "runs": runs,
        "median_s": round(sorted(vals)[len(vals) // 2], 4) if vals else None,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shard_result.json"), "w",
              encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
