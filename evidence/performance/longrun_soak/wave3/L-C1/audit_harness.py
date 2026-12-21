# -*- coding: utf-8 -*-
"""L-C1 soak audit harness (read-only / isolated temp data).

覆盖 U1 / U2 / U3 / U5p 的长跑有界性度量。
- 只写本脚本目录下 tmp/（临时副本），绝不触碰共享 data/events.jsonl / submission_events.jsonl。
- 合成数据；代码级 watchdog（每段硬上限 240s）。
- 输出 JSON 行到 stdout，供 AUDIT 复算。
"""
from __future__ import annotations

import json
import os
import sys
import time
import uuid
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
TMP_ROOT = os.path.join(HERE, "tmp")
PROJECT_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
MODULES_DIR = os.path.join(PROJECT_ROOT, "modules")
for p in (MODULES_DIR,):
    if p not in sys.path:
        sys.path.insert(0, p)

RESULT = {}


def _event(decision="allow", ref="ref", source="规则引擎", status="未闭合", rationale="【锚点域】合成"):
    return {
        "event_type": "permission_裁决",
        "checkpoint_ref": ref,
        "decision": decision,
        "rationale": rationale,
        "source": source,
        "closure_status": status,
        "id": str(uuid.uuid4()),
        "timestamp": "2026-12-05T00:00:00+00:00",
    }


def seg(name):
    def deco(fn):
        def wrapper():
            t0 = time.time()
            try:
                val = fn()
                RESULT[name] = {"status": "OK", "data": val, "elapsed_s": round(time.time() - t0, 3)}
            except Exception as exc:  # noqa: BLE001
                RESULT[name] = {
                    "status": "ERROR",
                    "error": "%s: %s" % (type(exc).__name__, exc),
                    "trace": traceback.format_exc()[-1500:],
                    "elapsed_s": round(time.time() - t0, 3),
                }
        wrapper.__name__ = name
        return wrapper
    return deco


# ---------------- U1 ----------------
@seg("u1_growth_and_manifest")
def u1_growth_and_manifest():
    import importlib
    u1 = importlib.import_module("模块1_治理事件日志.u1_governance_ledger")
    lm = importlib.import_module("模块1_治理事件日志.u1_ledger_manifest")

    d = tempfile.mkdtemp(prefix="u1_", dir=TMP_ROOT)
    ledger = os.path.join(d, "events.jsonl")
    manifest = os.path.join(d, "events.manifest.json")

    # 1) append N events -> linear physical growth, NO physical rotation of events.jsonl
    N = 800
    for i in range(N):
        u1._append(_event(ref="ref_%d" % (i % 50)), ledger, manifest_path=manifest)
    size = os.path.getsize(ledger)
    with open(ledger, "rb") as f:
        lines = sum(1 for ln in f if ln.strip())

    # 2) logical segmentation + sidecar 5-generation rotation (tiny thresholds -> seal often)
    for i in range(12):
        lm.update_after_append(ledger, manifest, segment_max_rows=3, segment_max_bytes=1 << 60, generations=5)
    gen_files = [n for n in os.listdir(d) if n.startswith("events.manifest.json")]
    m = lm.load_manifest(manifest)
    manifest_bytes = os.path.getsize(manifest)
    valid = lm.validate_manifest(m, ledger, verify_hashes=True)

    # 3) replay cost scaling (full rescan each call)
    def time_replay():
        t = time.time()
        for _ in range(20):
            try:
                u1._replay("ref_0", ledger)
            except Exception:
                pass
        return round((time.time() - t) / 20.0, 6)

    replay_small = time_replay()
    # append more (double) then re-time
    for i in range(N):
        u1._append(_event(ref="ref_%d" % (i % 50)), ledger, manifest_path=manifest)
    replay_big = time_replay()

    return {
        "tmp_dir": d,
        "appended_lines": N,
        "ledger_lines": lines,
        "ledger_bytes": size,
        "physical_rotation_of_events_jsonl": False,
        "manifest_segment_count": len(m["segments"]),
        "manifest_generation": m["generation"],
        "manifest_sidecar_files": sorted(gen_files),
        "manifest_sidecar_generation_cap": 5,
        "manifest_bytes_bounded": manifest_bytes,
        "manifest_valid": bool(valid),
        "manifest_errors": valid.errors[:8],
        "replay_avg_s_small": replay_small,
        "replay_avg_s_big": replay_big,
        "replay_note": "full-file rescan per replay -> O(lines)",
    }


@seg("u1_multiprocess_append")
def u1_multiprocess_append():
    import multiprocessing as mp

    d = tempfile.mkdtemp(prefix="u1mp_", dir=TMP_ROOT)
    ledger = os.path.join(d, "events.jsonl")
    manifest = os.path.join(d, "events.manifest.json")
    # seed
    import importlib
    u1 = importlib.import_module("模块1_治理事件日志.u1_governance_ledger")
    u1._append(_event(), ledger, manifest_path=manifest)

    procs = 6
    per = 150
    ctx = mp.get_context("spawn")
    jobs = []
    for pi in range(procs):
        p = ctx.Process(target=_mp_worker, args=(ledger, manifest, pi, per))
        p.start()
        jobs.append(p)
    for p in jobs:
        p.join(timeout=120)
        if p.is_alive():
            p.terminate()
    exitcodes = [p.exitcode for p in jobs]

    with open(ledger, "rb") as f:
        lines = sum(1 for ln in f if ln.strip())
    expected = procs * per + 1
    # manifest consistency after concurrent writes
    lm = importlib.import_module("模块1_治理事件日志.u1_ledger_manifest")
    mstatus = "no_manifest"
    merr = []
    try:
        m = lm.load_manifest(manifest)
        v = lm.validate_manifest(m, ledger, verify_hashes=True)
        mstatus = "valid" if v else "invalid"
        merr = v.errors[:8]
    except Exception as exc:  # noqa: BLE001
        mstatus = "corrupt_or_missing: %s: %s" % (type(exc).__name__, exc)
    quarantine = [n for n in os.listdir(d) if ".quarantine-" in n]
    return {
        "tmp_dir": d,
        "expected_lines": expected,
        "actual_lines": lines,
        "lost_or_duplicated": expected - lines,
        "atomic_append_ok": (lines == expected),
        "with_lock": False,
        "manifest_status": mstatus,
        "manifest_errors": merr,
        "quarantine_files": quarantine,
        "exitcodes": exitcodes,
    }


def _mp_worker(ledger, manifest, pi, per):
    # child re-import (spawn: fresh interpreter)
    sys.path.insert(0, MODULES_DIR)
    import importlib
    u1 = importlib.import_module("模块1_治理事件日志.u1_governance_ledger")
    for i in range(per):
        u1._append(_event(ref="mp_%d_%d" % (pi, i % 10)), ledger, manifest_path=manifest)


# ---------------- U2 ----------------
@seg("u2_projection_bounded")
def u2_projection_bounded():
    import importlib
    proj = importlib.import_module("模块2_状态投影引擎.u2_state_projection")
    p = proj.StateProjectionProjector(name="soak")

    # 10k events SAME ref -> should stay size 1
    for i in range(10000):
        p.consume(_event(ref="same_ref"))
    same_size = len(p.checkpoints)

    # + 500 distinct refs -> grows by distinct refs only
    for i in range(500):
        p.consume(_event(ref="distinct_%d" % i))
    distinct_size = len(p.checkpoints)

    # feed 10k more events on same 500 refs -> size unchanged
    for i in range(10000):
        p.consume(_event(ref="distinct_%d" % (i % 500)))
    after_size = len(p.checkpoints)

    return {
        "events_same_ref": 10000,
        "size_after_same_ref": same_size,
        "distinct_refs": 500,
        "size_after_distinct": distinct_size,
        "size_after_10k_more": after_size,
        "bounded_by_distinct_refs": (same_size == 1 and distinct_size == 501 and after_size == 501),
        "note": "_checkpoints is dict keyed by checkpoint_ref (not per-event); audit list not used here",
    }


# ---------------- U3 ----------------
@seg("u3_submission_growth")
def u3_submission_growth():
    import importlib
    ss = importlib.import_module("模块3_控制面闸门.submission_store")
    d = tempfile.mkdtemp(prefix="u3_", dir=TMP_ROOT)
    path = os.path.join(d, "submission_events.jsonl")
    store = ss.SubmissionStore(path)

    def payload(sid):
        return {"submission_id": sid, "submission_type": "contract", "target": "sandbox/x", "what": "soak"}

    # create 300 submissions; half go awaiting_human, some decided terminal
    for i in range(300):
        sid = "sub_%04d" % i
        store.submit(payload(sid), session_id="ses_%d" % (i % 5))
        store.ask_question(sid)
        if i % 3 == 0:
            store.decide(sid, "allow", actor="human")
            store.dispatch_started(sid, "GN-004", "child_%d" % i, {})
            store.execution_started(sid)
            store.report_execution(sid, succeeded=True, evidence=["e"])
        elif i % 3 == 1:
            store.decide(sid, "deny", actor="human")
        # else: leave awaiting_human

    proj_size = len(store._projection)
    awaiting = [s for s, v in store._projection.items() if v["status"] == "awaiting_human"]

    # recover_unconfirmed: does NOT clean awaiting_human (design); measure
    before = proj_size
    store.recover_unconfirmed()
    after = len(store._projection)
    still_awaiting = [s for s, v in store._projection.items() if v["status"] == "awaiting_human"]

    # find_by_session_id O(n): time for a session with 1 match
    t0 = time.time()
    for _ in range(50):
        store.find_by_session_id("ses_0")
    find_avg = round((time.time() - t0) / 50.0, 6)

    # _durable_tail per-append full-file scan: time appends at current size then after growth
    t0 = time.time()
    for i in range(50):
        sid = "lat_%04d" % i
        store.submit(payload(sid))
    append_small = round((time.time() - t0) / 50.0, 6)
    # grow ledger further
    for i in range(400):
        sid = "grow_%04d" % i
        store.submit(payload(sid))
    t0 = time.time()
    for i in range(50):
        sid = "lat2_%04d" % i
        store.submit(payload(sid))
    append_big = round((time.time() - t0) / 50.0, 6)

    with open(path, "rb") as f:
        lines = sum(1 for ln in f if ln.strip())

    return {
        "tmp_dir": d,
        "submissions": 300,
        "projection_size": proj_size,
        "awaiting_human_count": len(awaiting),
        "recover_unconfirmed_removed": before - after,
        "still_awaiting_after_recover": len(still_awaiting),
        "projection_evicts_terminal": False,
        "find_by_session_id_avg_s": find_avg,
        "ledger_lines_before_latency": "<=300*~3",
        "append_avg_s_small": append_small,
        "append_avg_s_after_growth": append_big,
        "append_scales_with_ledger_size": append_big > append_small * 1.5,
        "ledger_lines_final": lines,
        "durable_tail_note": "_durable_tail reads ENTIRE submission_events.jsonl on every append (O(file))",
    }


# ---------------- U5p (subagent state registry) ----------------
@seg("u5p_session_registry_growth")
def u5p_session_registry_growth():
    import importlib
    mod = importlib.import_module("模块0_核适配层.u0_subagent_state")
    reg = mod.SubagentStateRegistry(now=lambda: 1_000_000, max_age_ms=1000)

    # spawn + run + settle 2000 child sessions, all become terminal succeeded
    for i in range(2000):
        sid = "ses_child_%d" % i
        reg.spawn(sid)
        reg.apply(sid, "running")
        reg.apply(sid, "settling")
        reg.apply(sid, "succeeded")
    size_after_2000_terminal = reg.size()

    # reconcile() only sweeps STALE NON-TERMINAL; terminal records are never removed
    swept = reg.reconcile(at=2_000_000)
    size_after_reconcile = reg.size()

    # demonstrate stale non-terminal -> unknown (record remains, not removed)
    reg.spawn("ses_stale")
    reg.apply("ses_stale", "running", at=1_000_000)
    swept2 = reg.reconcile(at=5_000_000)
    stale_state = reg.get("ses_stale")["state"]
    size_final = reg.size()

    # static production wiring check: are forget_session / reconcile_stale called anywhere in prod code?
    import glob
    calls = {"forget_session": [], "reconcile_stale": []}
    for p in glob.glob(os.path.join(MODULES_DIR, "**", "*.py"), recursive=True):
        b = os.path.basename(p)
        if b.startswith("test_"):
            continue
        try:
            txt = open(p, encoding="utf-8").read()
        except OSError:
            continue
        for key in calls:
            for i, ln in enumerate(txt.splitlines(), 1):
                s = ln.strip()
                if key in s and "def " not in s and not s.startswith("#"):
                    calls[key].append("%s:%d:%s" % (os.path.relpath(p, PROJECT_ROOT), i, s[:90]))

    return {
        "records_after_2000_terminal": size_after_2000_terminal,
        "swept_by_reconcile": len(swept),
        "size_after_reconcile": size_after_reconcile,
        "stale_marked_state": stale_state,
        "size_final": size_final,
        "terminal_records_auto_evicted": (size_after_reconcile < size_after_2000_terminal),
        "forget_session_callsites_in_prod": calls["forget_session"],
        "reconcile_stale_callsites_in_prod": calls["reconcile_stale"],
    }


def main():
    os.makedirs(TMP_ROOT, exist_ok=True)
    u1_growth_and_manifest()
    u1_multiprocess_append()
    u2_projection_bounded()
    u3_submission_growth()
    u5p_session_registry_growth()
    print(json.dumps(RESULT, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
