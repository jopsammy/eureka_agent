# -*- coding: utf-8 -*-
"""Confirm U1 ledger multi-process append loss and isolate manifest from ledger write."""
import multiprocessing as mp
import importlib
import os
import sys
import tempfile
import uuid

MODS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "modules"))


def _ev():
    return {
        "event_type": "permission_裁决", "checkpoint_ref": "r", "decision": "allow",
        "rationale": "x", "source": "规则引擎", "closure_status": "未闭合",
        "id": str(uuid.uuid4()), "timestamp": "2026-12-05T00:00:00+00:00",
    }


def worker(ledger, n, use_manifest):
    sys.path.insert(0, MODS)
    u1 = importlib.import_module("模块1_治理事件日志.u1_governance_ledger")
    for _ in range(n):
        u1._append(_ev(), ledger, update_manifest=use_manifest)


if __name__ == "__main__":
    ctx = mp.get_context("spawn")
    out = {}
    for use_manifest in (True, False):
        d = tempfile.mkdtemp()
        ledger = os.path.join(d, "events.jsonl")
        ps = [ctx.Process(target=worker, args=(ledger, 150, use_manifest)) for _ in range(6)]
        for p in ps:
            p.start()
        for p in ps:
            p.join(120)
        lines = sum(1 for ln in open(ledger, "rb") if ln.strip())
        out["manifest_%s" % use_manifest] = {
            "expected": 900, "actual": lines, "lost": 900 - lines,
            "exitcodes": [p.exitcode for p in ps],
        }
    print(out)
