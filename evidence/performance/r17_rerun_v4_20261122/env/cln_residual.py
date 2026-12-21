# -*- coding: utf-8 -*-
"""Residual scan for this leaf's helper families (observation only, no kill).

Excludes the scanner itself and its ancestors so the match is not self-referential.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import psutil

ENV = Path(r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122\env")
KEYS = ["stop_pilot", "test_entry_adapter", "run_r17", "run_p5", "run_p5_ss_n21"]


def ancestors():
    s = {psutil.Process().pid}
    try:
        s.update(p.pid for p in psutil.Process().parents())
    except Exception:  # noqa: BLE001
        pass
    return s


def main():
    own = ancestors()
    hits = []
    for proc in psutil.process_iter(["pid"]):
        pid = proc.info["pid"]
        if pid in own:
            continue
        try:
            cl = " ".join(proc.cmdline())
        except Exception:  # noqa: BLE001
            continue
        low = cl.lower()
        if any(k.lower() in low for k in KEYS):
            try:
                ct = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(proc.create_time()))
            except Exception:  # noqa: BLE001
                ct = None
            hits.append({"pid": pid, "ppid": proc.ppid(), "create_time": ct,
                         "cmdline": cl[:300]})
    payload = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "keys": KEYS,
        "scope": "observation only; leaf launched none of these families",
        "hits": hits,
        "residual_empty": not hits,
    }
    (ENV / "05_residual_scan.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                                               encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
