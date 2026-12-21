# -*- coding: utf-8 -*-
"""Independent blind-recompute probe for Wave5 U3 (submission_store retention/TTL/tail).

Re-derives assertions from GOVERNANCE_POLICY §2 + source. Uses temp dirs only.
Own event builder (not leaf helpers). Hard watchdog; no shared DB / stack touched.

Checks:
 A default retention knobs (2000 / 7d / 24h / incremental on)
 B terminal dual cap (count) + eviction is memory-only (durable bytes unchanged)
 C after-eviction get()/find_by_session_id() fall back to durable (real, not fabricated)
 D awaiting_human TTL marks expired but does NOT auto-reject; decide still works
 E durable tail incremental vs full-scan (bytes/ms not linear)
 F rollback switches byte-for-byte old behavior (retention=0 / awaiting=0 / incremental=0)
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
MODULES_DIR = os.path.join(REPO_ROOT, "modules")
if MODULES_DIR not in sys.path:
    sys.path.insert(0, MODULES_DIR)


def _start_watchdog(seconds: float) -> None:
    def _boom():
        sys.stderr.write("WATCHDOG exceeded %.0fs\n" % seconds)
        sys.stderr.flush()
        os._exit(7)

    t = threading.Timer(seconds, _boom)
    t.daemon = True
    t.start()


def _iso(dt: datetime) -> str:
    return dt.astimezone().isoformat()


def _payload(sub_id: str, session_id: str = "") -> dict:
    body = {"submission_id": sub_id, "submission_type": "advisory", "wait": False}
    return {
        "event_id": "ev-%s-1" % sub_id,
        "submission_id": sub_id,
        "sequence": 1,
        "occurred_at": _iso(datetime.now()),
        "source": "test",
        "expected_version": 0,
        "event_type": "accepted",
        "payload": {"payload": body, "content_hash": "h-%s" % sub_id, "session_id": session_id, "wait": False},
    }


def _terminal_events(sub_id: str, when: datetime, session_id: str = "") -> list:
    accepted = _payload(sub_id, session_id=session_id)
    accepted["occurred_at"] = _iso(when)
    return [
        accepted,
        {"event_id": "ev-%s-2" % sub_id, "submission_id": sub_id, "sequence": 2,
         "occurred_at": _iso(when), "source": "madoka", "expected_version": 1,
         "event_type": "question_asked", "payload": {}},
        {"event_id": "ev-%s-3" % sub_id, "submission_id": sub_id, "sequence": 3,
         "occurred_at": _iso(when), "source": "human", "expected_version": 2,
         "event_type": "human_rejected",
         "payload": {"decision": "deny", "rationale": "verify", "decision_id": "d-%s" % sub_id}},
    ]


def _write_ledger(path: str, events: list) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for ev in events:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")


def _append_line(path: str, ev: dict) -> None:
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        f.flush()


def _env_patch(d: dict):
    old = {k: os.environ.get(k) for k in d}
    os.environ.update({k: str(v) for k, v in d.items()})
    return old


def _env_restore(old: dict) -> None:
    for k, v in old.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


def _seed_terminal(path: str, count: int, when: datetime, session_id: str = "ses-1") -> None:
    events = []
    for i in range(count):
        events.extend(_terminal_events("sub-%d" % i, when, session_id=session_id))
    _write_ledger(path, events)


def case_a_defaults(SubmissionStore) -> dict:
    tmp = tempfile.mkdtemp(prefix="v_u3a_")
    path = os.path.join(tmp, "submission_events.jsonl")
    old = _env_patch({k: None for k in [
        "EUREKA_SUBMISSION_RETENTION", "EUREKA_SUBMISSION_TERMINAL_MAX",
        "EUREKA_SUBMISSION_TERMINAL_TTL_S", "EUREKA_AWAITING_HUMAN_TTL_S",
        "EUREKA_DURABLE_TAIL_INCREMENTAL"]})
    for k in list(old):
        os.environ.pop(k, None)
    try:
        store = SubmissionStore(path)
        m = store.retention_metrics()
    finally:
        _env_restore(old)
    return m


def case_b_cap_memonly(SubmissionStore) -> dict:
    tmp = tempfile.mkdtemp(prefix="v_u3b_")
    path = os.path.join(tmp, "submission_events.jsonl")
    _seed_terminal(path, 3000, datetime.now())
    size_before = os.path.getsize(path)
    old = _env_patch({"EUREKA_SUBMISSION_TERMINAL_MAX": "2000",
                      "EUREKA_SUBMISSION_TERMINAL_TTL_S": "604800",
                      "EUREKA_DURABLE_TAIL_INCREMENTAL": "1"})
    try:
        store = SubmissionStore(path)
        m = store.retention_metrics()
        size_after = os.path.getsize(path)
        # small-cap variant
        tmp2 = tempfile.mkdtemp(prefix="v_u3b2_")
        p2 = os.path.join(tmp2, "submission_events.jsonl")
        _seed_terminal(p2, 300, datetime.now())
        os.environ["EUREKA_SUBMISSION_TERMINAL_MAX"] = "100"
        s2 = SubmissionStore(p2)
        m2 = s2.retention_metrics()
    finally:
        _env_restore(old)
    return {
        "seeded": 3000, "terminal_count": m["terminal_count"], "evictions": m["evictions"],
        "projection_size": m["projection_size"],
        "durable_size_before": size_before, "durable_size_after": size_after,
        "durable_unchanged": size_before == size_after,
        "small_seeded": 300, "small_terminal": m2["terminal_count"], "small_evictions": m2["evictions"],
    }


def case_c_durable_fallback(SubmissionStore) -> dict:
    tmp = tempfile.mkdtemp(prefix="v_u3c_")
    path = os.path.join(tmp, "submission_events.jsonl")
    _seed_terminal(path, 3000, datetime.now(), session_id="ses-fb")
    old = _env_patch({"EUREKA_SUBMISSION_TERMINAL_MAX": "2000", "EUREKA_DURABLE_TAIL_INCREMENTAL": "1"})
    try:
        store = SubmissionStore(path)
        m = store.retention_metrics()
        evicted_id = "sub-0"  # oldest seeded => first evicted
        rec = store.get(evicted_id)
        listed = store.find_by_session_id("ses-fb")
        listed_ids = {x.get("submission_id") for x in listed}
        missing = store.get("nonexistent-xyz")
        snap_missing = None
        try:
            store.snapshot("nonexistent-xyz")
        except Exception as exc:  # noqa: BLE001
            snap_missing = type(exc).__name__
    finally:
        _env_restore(old)
    return {
        "evictions": m["evictions"],
        "evicted_id": evicted_id,
        "get_evicted_status": (rec or {}).get("status"),
        "get_evicted_version": (rec or {}).get("version"),
        "get_evicted_session": (rec or {}).get("session_id"),
        "get_evicted_not_none": rec is not None,
        "find_by_session_includes_evicted": evicted_id in listed_ids,
        "find_by_session_count": len(listed),
        "get_missing_is_none": missing is None,
        "snapshot_missing_raises": snap_missing,
    }


def case_d_awaiting_ttl(SubmissionStore, ttl: str) -> dict:
    tmp = tempfile.mkdtemp(prefix="v_u3d_")
    path = os.path.join(tmp, "submission_events.jsonl")
    old = _env_patch({"EUREKA_AWAITING_HUMAN_TTL_S": ttl,
                      "EUREKA_SUBMISSION_TERMINAL_MAX": "2000"})
    try:
        store = SubmissionStore(path)
        store.submit({"submission_id": "aw-1", "submission_type": "advisory"}, session_id="ses-aw")
        store.ask_question("aw-1")
        status_before = store.snapshot("aw-1")["status"]
        store.sweep_retention(now=datetime.now() + timedelta(days=2))
        m = store.retention_metrics()
        status_mid = store.snapshot("aw-1")["status"]
        decided = store.decide("aw-1", "allow", rationale="verify")
        status_after_decide = decided["status"]
    finally:
        _env_restore(old)
    return {
        "ttl": ttl, "status_before": status_before,
        "awaiting_expired": m["awaiting_expired"],
        "awaiting_expired_ids": m["awaiting_expired_ids"],
        "status_after_sweep": status_mid,
        "auto_rejected": status_mid != "awaiting_human",
        "status_after_decide": status_after_decide,
        "decide_still_works": status_after_decide == "decision_approved",
    }


def _noise_events(count: int, prefix: str = "noise") -> list:
    now = datetime.now()
    out = []
    for i in range(count):
        ev = _payload("%s-%d" % (prefix, i))
        ev["occurred_at"] = _iso(now)
        out.append(ev)
    return out


def _bench(SubmissionStore, incremental: bool, seed_lines: int, iterations: int) -> dict:
    tmp = tempfile.mkdtemp(prefix="v_u3e_")
    path = os.path.join(tmp, "submission_events.jsonl")
    _write_ledger(path, _noise_events(seed_lines))
    old = _env_patch({
        "EUREKA_SUBMISSION_RETENTION": "0",
        "EUREKA_AWAITING_HUMAN_TTL_S": "0",
        "EUREKA_DURABLE_TAIL_INCREMENTAL": "1" if incremental else "0",
    })
    try:
        store = SubmissionStore(path)
        store._durable_tail("target")  # prime (cache miss -> full read)
        before = store.retention_metrics()["durable_bytes_read"]
        durs = []
        for i in range(iterations):
            _append_line(path, _payload("noise-%d" % (seed_lines + i)))
            t0 = time.perf_counter()
            store._durable_tail("target")
            durs.append(time.perf_counter() - t0)
        after = store.retention_metrics()["durable_bytes_read"]
    finally:
        _env_restore(old)
    return {
        "incremental": incremental, "seed_lines": seed_lines, "iterations": iterations,
        "bytes_per_call": (after - before) / float(iterations),
        "avg_ms": (sum(durs) / len(durs)) * 1000.0,
    }


def case_e_tail(SubmissionStore) -> dict:
    on_small = _bench(SubmissionStore, True, 2000, 40)
    on_large = _bench(SubmissionStore, True, 16000, 40)
    off_small = _bench(SubmissionStore, False, 2000, 40)
    off_large = _bench(SubmissionStore, False, 16000, 40)
    return {
        "on": {"small": on_small, "large": on_large,
               "bytes_ratio": on_large["bytes_per_call"] / max(on_small["bytes_per_call"], 1.0),
               "ms_ratio": on_large["avg_ms"] / max(on_small["avg_ms"], 1e-9)},
        "off": {"small": off_small, "large": off_large,
                "bytes_ratio": off_large["bytes_per_call"] / max(off_small["bytes_per_call"], 1.0),
                "ms_ratio": off_large["avg_ms"] / max(off_small["avg_ms"], 1e-9)},
    }


def case_f_rollbacks(SubmissionStore) -> dict:
    # retention=0 keeps everything
    tmp = tempfile.mkdtemp(prefix="v_u3f_")
    path = os.path.join(tmp, "submission_events.jsonl")
    _seed_terminal(path, 300, datetime.now())
    old = _env_patch({"EUREKA_SUBMISSION_RETENTION": "0", "EUREKA_DURABLE_TAIL_INCREMENTAL": "0"})
    try:
        m_ret0 = SubmissionStore(path).retention_metrics()
    finally:
        _env_restore(old)
    aw = case_d_awaiting_ttl(SubmissionStore, "0")
    tail_off = _bench(SubmissionStore, False, 2000, 20)
    return {
        "retention_off_projection": m_ret0["projection_size"],
        "retention_off_terminal": m_ret0["terminal_count"],
        "retention_off_evictions": m_ret0["evictions"],
        "awaiting_off_expired": aw["awaiting_expired"],
        "incremental_off_bytes_per_call": tail_off["bytes_per_call"],
    }


def main(argv) -> int:
    _start_watchdog(285)
    from 模块3_控制面闸门.submission_store import SubmissionStore  # noqa: E402

    defaults = case_a_defaults(SubmissionStore)
    b = case_b_cap_memonly(SubmissionStore)
    c = case_c_durable_fallback(SubmissionStore)
    d_on = case_d_awaiting_ttl(SubmissionStore, "86400")
    e = case_e_tail(SubmissionStore)
    f = case_f_rollbacks(SubmissionStore)

    verdict = {}
    verdict["A_defaults"] = "PASS" if (
        defaults["terminal_max"] == 2000 and defaults["terminal_ttl_s"] == 604800.0
        and defaults["awaiting_ttl_s"] == 86400.0 and defaults["enabled"]
        and defaults["incremental_tail"]) else "FAIL"
    verdict["B_cap_memonly"] = "PASS" if (
        b["terminal_count"] == 2000 and b["evictions"] == 1000 and b["durable_unchanged"]
        and b["small_terminal"] == 100 and b["small_evictions"] == 200) else "FAIL"
    verdict["C_durable_fallback"] = "PASS" if (
        c["get_evicted_not_none"] and c["get_evicted_status"] == "rejected"
        and c["get_evicted_version"] == 3 and c["find_by_session_includes_evicted"]
        and c["get_missing_is_none"] and c["snapshot_missing_raises"] == "SubmissionStoreError") else "FAIL"
    verdict["D_awaiting_no_autoreject"] = "PASS" if (
        d_on["awaiting_expired"] >= 1 and d_on["status_after_sweep"] == "awaiting_human"
        and not d_on["auto_rejected"] and d_on["decide_still_works"]) else "FAIL"
    verdict["E_incremental_tail"] = "PASS" if (
        e["on"]["bytes_ratio"] < 2.0 and e["off"]["bytes_ratio"] > 3.0) else "FAIL"
    verdict["F_rollbacks"] = "PASS" if (
        f["retention_off_projection"] == 300 and f["retention_off_evictions"] == 0
        and f["awaiting_off_expired"] == 0 and f["incremental_off_bytes_per_call"] > 100000) else "FAIL"

    summary = {"A_defaults": defaults, "B_cap_memonly": b, "C_durable_fallback": c,
               "D_awaiting_on": d_on, "E_tail": e, "F_rollbacks": f, "VERDICT": verdict}
    print(json.dumps(summary, ensure_ascii=False))
    out = os.path.join(HERE, "probe_u3.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(HERE, "bench_verify.json"), "w", encoding="utf-8") as fh:
        json.dump({"source": "probe_u3.py", "tail": e}, fh, ensure_ascii=False, indent=2)
    return 0 if all(v == "PASS" for v in verdict.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
