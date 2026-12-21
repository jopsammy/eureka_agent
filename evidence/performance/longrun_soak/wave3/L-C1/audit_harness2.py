# -*- coding: utf-8 -*-
"""L-C1 targeted re-measurement: U2 (correct event_type) + U3 large-ledger O(n) append."""
from __future__ import annotations
import json, os, sys, time, uuid, tempfile, importlib

HERE = os.path.dirname(os.path.abspath(__file__))
TMP_ROOT = os.path.join(HERE, "tmp")
PROJECT_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
MODULES_DIR = os.path.join(PROJECT_ROOT, "modules")
if MODULES_DIR not in sys.path:
    sys.path.insert(0, MODULES_DIR)
os.makedirs(TMP_ROOT, exist_ok=True)


def ev(ref, etype="状态_标注"):
    return {
        "event_type": etype,
        "checkpoint_ref": ref,
        "decision": "allow",
        "rationale": "【锚点域】合成",
        "source": "规则引擎",
        "closure_status": "未闭合",
        "id": str(uuid.uuid4()),
        "timestamp": "2026-12-05T00:00:00+00:00",
    }


def u2_correct():
    proj = importlib.import_module("模块2_状态投影引擎.u2_state_projection")
    p = proj.StateProjectionProjector(name="soak")
    for _ in range(10000):
        p.consume(ev("same_ref"))
    same = len(p.checkpoints)
    for i in range(500):
        p.consume(ev("distinct_%d" % i))
    distinct = len(p.checkpoints)
    for i in range(10000):
        p.consume(ev("distinct_%d" % (i % 500)))
    after = len(p.checkpoints)
    return {
        "events_same_ref": 10000, "size_after_same_ref": same,
        "distinct_refs": 500, "size_after_distinct": distinct,
        "size_after_10k_more": after,
        "bounded_by_distinct_refs": (same == 1 and distinct == 501 and after == 501),
    }


def _seed_accepted(path, n):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for i in range(n):
            e = {
                "event_id": str(uuid.uuid4()),
                "submission_id": "seed_%06d" % i,
                "sequence": 1,
                "occurred_at": "2026-12-05T00:00:00+00:00",
                "source": "madoka",
                "expected_version": 0,
                "event_type": "accepted",
                "payload": {"payload": {"submission_id": "seed_%06d" % i, "submission_type": "contract"},
                            "content_hash": "h%d" % i, "session_id": "s", "wait": False},
            }
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def u3_large_append():
    ss = importlib.import_module("模块3_控制面闸门.submission_store")
    results = {}
    for n in (2000, 16000):
        d = tempfile.mkdtemp(prefix="u3big_", dir=TMP_ROOT)
        path = os.path.join(d, "submission_events.jsonl")
        _seed_accepted(path, n)
        t0 = time.time()
        store = ss.SubmissionStore(path)  # one-time load (O(file))
        load_s = round(time.time() - t0, 3)
        # time 40 appends at this ledger size (each _durable_tail scans whole file)
        def payload(sid):
            return {"submission_id": sid, "submission_type": "contract", "target": "sandbox/x", "what": "soak"}
        t0 = time.time()
        for i in range(40):
            store.submit(payload("new_%d" % i))
        append_avg = round((time.time() - t0) / 40.0, 6)
        t0 = time.time()
        for _ in range(20):
            store.find_by_session_id("s")
        find_avg = round((time.time() - t0) / 20.0, 6)
        size_lines = sum(1 for ln in open(path, "rb") if ln.strip())
        results["ledger_%d" % n] = {
            "lines": size_lines, "load_s": load_s,
            "append_avg_s": append_avg, "find_by_session_id_avg_s": find_avg,
            "projection_size": len(store._projection),
        }
    small = results["ledger_2000"]["append_avg_s"]
    big = results["ledger_16000"]["append_avg_s"]
    return {
        "by_size": results,
        "append_latency_ratio_16k_vs_2k": round(big / small, 2) if small else None,
        "append_scales_with_ledger_size": (big > small * 1.5),
    }


if __name__ == "__main__":
    out = {"u2_correct": u2_correct(), "u3_large_append": u3_large_append()}
    print(json.dumps(out, ensure_ascii=False, indent=2))
