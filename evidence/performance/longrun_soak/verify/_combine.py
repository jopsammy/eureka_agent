# -*- coding: utf-8 -*-
"""Aggregate verifier artifacts: bench_verify.json + pytest_verify.log."""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, "samples")


def load(name):
    p = os.path.join(HERE, name)
    if not os.path.exists(p):
        return None
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


agg = {
    "approval_ref": "human-20261205-longrun-soak",
    "D2": load("bench_d2.json"),
    "D3": load("bench_d3.json"),
    "D1_100k": load("bench_d1_100k.json"),
    "D1_1M": load("million_verify.json"),
    "L-KM": load("bench_lkm.json"),
    "L-MSG": load("bench_lmsg.json"),
    "L-BM": load("bench_lbm.json"),
}
with open(os.path.join(HERE, "bench_verify.json"), "w", encoding="utf-8") as fh:
    json.dump(agg, fh, ensure_ascii=False, indent=2)

def _readlog(p):
    raw = open(p, "rb").read()
    # PowerShell Tee-Object writes UTF-16 LE; pytest/Vitest writes UTF-8.
    if raw[:2] == b"\xff\xfe":
        return raw.decode("utf-16-le", errors="replace")
    try:
        return raw.decode("utf-8")
    except Exception:
        return raw.decode("utf-8", errors="replace")


# concatenate pytest logs
parts = []
for name in ("pytest_d2_d3.log", "pytest_d1.log", "pytest_lkm_lmsg.log",
             "pytest_lbm_bridge.log", "pytest_lbm_aep.log"):
    p = os.path.join(S, name)
    if os.path.exists(p):
        parts.append("===== %s =====\n%s" % (name, _readlog(p).strip()))
with open(os.path.join(HERE, "pytest_verify.log"), "w", encoding="utf-8") as fh:
    fh.write("\n\n".join(parts) + "\n")

print("bench_verify.json + pytest_verify.log written")
