# -*- coding: utf-8 -*-
"""W6 T18.1 · integration runner（330s 硬超时；只跑测试 + 落证据；不改产品代码）。

口径来源（T11/B7 档 summary §四）：
    $env:PYTHONPATH='D:\eureka_agent\modules'; python -m pytest tests/integration -q
conftest 注释口径：工程根下 `python -m pytest tests/integration -v`（自动注入 modules/）。
基线：12 passed + 1 skipped（spec 冻结口径，300.29s @2026-09-02 实测 / 272.80s+1F @2026-09-13）。

说明：cold-start 用例（test_dev_coldstart.py）端口占用时 skip、端口空闲时真跑
（自带 taskkill 清理自起 PID 树）——如实记录，不干预。
"""
from __future__ import annotations

import datetime
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
OUTDIR = os.path.join(ROOT, "test_reports", "s45_t18", "20261013")
PY = sys.executable
TIMEOUT_S = 330


def main() -> int:
    os.makedirs(OUTDIR, exist_ok=True)
    argv = sys.argv[1:]
    outname = "integration.txt"
    targets = ["tests/integration"]
    if argv:
        outname = argv[0]
        targets = argv[1:]
    env = dict(os.environ)
    env["PYTHONPATH"] = os.path.join(ROOT, "modules")
    env["PYTHONIOENCODING"] = "utf-8"
    cmd = [PY, "-X", "utf8", "-m", "pytest", *targets, "-v", "--durations=15"]
    started = datetime.datetime.now().isoformat(timespec="seconds")
    t0 = time.time()
    try:
        r = subprocess.run(
            cmd, cwd=ROOT, env=env, capture_output=True, timeout=TIMEOUT_S,
            creationflags=(0x08000000 if os.name == "nt" else 0),
        )
        rc = r.returncode
        raw = (r.stdout or b"") + (r.stderr or b"")
        status = "OK" if rc == 0 else f"RC={rc}"
    except subprocess.TimeoutExpired as e:
        rc = None
        raw = (e.stdout or b"") + (e.stderr or b"")
        status = f"TIMEOUT(>{TIMEOUT_S}s)"
    elapsed = time.time() - t0
    ended = datetime.datetime.now().isoformat(timespec="seconds")
    header = (
        "### suite=integration\n"
        f"### cmd={' '.join(cmd)}\n"
        f"### cwd={ROOT}\n"
        f"### started={started}  ended={ended}  elapsed={elapsed:.2f}s  status={status}\n"
        f"### timeout={TIMEOUT_S}s（§4.16 v32 硬超时口径）\n"
        "### ---- output ----\n"
    )
    text = header + raw.decode("utf-8", errors="replace") + f"\n### exit_rc={rc}\n"
    path = os.path.join(OUTDIR, outname)
    with open(path, "w", encoding="utf-8", errors="replace") as f:
        f.write(text)
    print(f"[integration] status={status} elapsed={elapsed:.2f}s -> {path}", flush=True)
    return 0 if status == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
