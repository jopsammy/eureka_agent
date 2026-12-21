# -*- coding: utf-8 -*-
"""R15.5f P2-instr — pure-Python self-test for the opt-in commit->DOM segment payload.

No live instance, no CDP, no product code. It:
  1. defines `summary_of(seg, t_commit, t_ui)` over the exact shape R155F_READ returns;
  2. RED   : `{}` / payload-missing-`attrs` must raise AssertionError (non-tautological);
             counterfactual: post-commit attr writes moved before commit -> assert fails;
  3. GREEN : a synthetic payload (commit=1000, t_ui=1120, two attr batches at 1001/1119,
             one 80ms read) passes and prints its summary;
  4. static: py_compile the three scripts + assert the probe carries the R155F_* tokens and
             the default-off code-level guards.

Writes `selftest_r155f_seg.json` next to this file (all_ok + each red/green original text).
"""
from __future__ import annotations
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROBE = os.path.join(HERE, "probe_r155c.py")
COMMON = os.path.join(HERE, "f02deep_common_r155c.py")
SELF = os.path.abspath(__file__)
OUT = os.path.join(HERE, "selftest_r155f_seg.json")

REQUIRED_TOKENS = ("--r155f-seg", "R155F_INSTALL", "R155F_RESET", "R155F_READ", "R155F_UNINSTALL",
                   "--r155f-prof", "Profiler.start", "Profiler.stop", "prof_summary_of",
                   "span_check", "window_seq", "fn_totals", "accounted_gt_window")

COMMIT_LIKE_FNS = frozenset((
    "commitRoot", "commitRootImpl", "commitMutationEffects", "commitLayoutEffects",
    "flushPassiveEffects", "flushSyncWork", "performWorkOnRoot", "renderRootSync",
    "reconcileChildren"))


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _inw(t, lo, hi):
    return t is not None and lo <= t <= hi


def _dur(entry):
    a = _num((entry or {}).get("t0"))
    b = _num((entry or {}).get("t1"))
    return (b - a) if (a is not None and b is not None) else None


def summary_of(seg, t_commit=None, t_ui=None):
    """Summarize one R155F_READ payload. Raises AssertionError on a payload that cannot
    account for commit->DOM work (so the judge is provably not tautological)."""
    if not isinstance(seg, dict) or not seg:
        raise AssertionError("seg_missing:empty_or_not_dict")
    attrs = seg.get("attrs")
    if not isinstance(attrs, list):
        raise AssertionError("seg_missing_attrs")
    reads = seg.get("reads") or []
    storage = seg.get("storage") or []
    events = seg.get("events") or []
    mut = seg.get("mut") or []
    raf = seg.get("raf") or []
    lt = seg.get("lt") or []

    t0 = _num(seg.get("timeOrigin"))
    if t_commit is None:
        lo = t0 if t0 is not None else float("-inf")
        hi = float("inf")
    else:
        lo = t_commit - 60.0
        hi = (t_ui if t_ui is not None else (t_commit + 600.0)) + 80.0

    w_attrs = [a for a in attrs if isinstance(a, dict) and _inw(_num(a.get("t0")), lo, hi)]

    by_name = {}
    times = []
    has_state = has_term = False
    for a in w_attrs:
        name = str(a.get("name") or "")
        by_name[name] = by_name.get(name, 0) + 1
        tt = _num(a.get("t0"))
        if tt is not None:
            times.append(tt)
        if name == "data-cluster-state":
            has_state = True
        if name == "data-cluster-terminated":
            has_term = True
    cluster_attr_writes = {
        "n": len(w_attrs),
        "by_name": by_name,
        "first_t": min(times) if times else None,
        "last_t": max(times) if times else None,
        "has_cluster_state": has_state,
        "has_cluster_terminated": has_term,
    }

    buckets = {}
    for a in w_attrs:
        tt = _num(a.get("t0"))
        if tt is None:
            continue
        b = math.floor(tt / 5.0) * 5.0
        buckets[b] = buckets.get(b, 0) + 1
    write_batches = sorted(
        ({"bucket": b, "count": c} for b, c in buckets.items()),
        key=lambda r: (-r["count"], r["bucket"]))[:10]

    # Judge (counterfactual must fail): at least one attr write must land at/after commit.
    if t_commit is not None:
        post = [t for t in times if t >= t_commit]
        if not post:
            raise AssertionError("no_post_commit_attr_writes")

    reads_w = [r for r in reads if isinstance(r, dict) and _inw(_num(r.get("t0")), lo, hi)]
    reads_sorted = sorted(
        (r for r in reads_w if _dur(r) is not None), key=_dur, reverse=True)[:10]
    slow_reads = [{"dur_ms": round(_dur(r), 3), "id": r.get("id"),
                   "tag": r.get("tag"), "sel": r.get("sel")} for r in reads_sorted]

    storage_w = [s for s in storage if isinstance(s, dict) and _inw(_num(s.get("t0")), lo, hi)]
    storage_summary = {"n": len(storage_w),
                       "items": [{"key": s.get("key"), "len": s.get("len"),
                                  "dur_ms": round(_dur(s), 3) if _dur(s) is not None else None}
                                 for s in storage_w]}

    events_w = [e for e in events if isinstance(e, dict) and _inw(_num(e.get("t")), lo, hi)]
    events_summary = {"n": len(events_w),
                      "items": [{"type": e.get("type"), "t": e.get("t")} for e in events_w]}

    mut_w = [m for m in mut if isinstance(m, dict) and _inw(_num(m.get("t")), lo, hi)]
    mut_batches = {"n": len(mut_w),
                   "items": [{"t": m.get("t"), "n": m.get("n"), "ids": m.get("ids")}
                             for m in mut_w]}

    lt_w = [e for e in lt if isinstance(e, dict) and _inw(_num(e.get("start")), lo, hi)]
    raf_w = [e for e in raf if isinstance(e, dict) and _inw(_num(e.get("t")), lo, hi)]
    lt_window = {"n": len(lt_w),
                 "items": [{"start": e.get("start"), "dur": e.get("dur")} for e in lt_w],
                 "raf_n": len(raf_w)}

    accounted_ms = 0.0
    for a in w_attrs:
        d = _dur(a)
        if d is not None:
            accounted_ms += d
    for r in reads_w:
        d = _dur(r)
        if d is not None:
            accounted_ms += d
    for s in storage_w:
        d = _dur(s)
        if d is not None:
            accounted_ms += d
    window_ms = (t_ui - t_commit) if (t_commit is not None and t_ui is not None) else None
    unaccounted_ms = (round(max(0.0, window_ms - accounted_ms), 3)
                      if window_ms is not None else None)

    return {
        "window_ms": window_ms,
        "accounted_ms": round(accounted_ms, 3),
        "unaccounted_ms": unaccounted_ms,
        "counts": seg.get("counts"),
        "dropped": seg.get("dropped"),
        "cluster_attr_writes": cluster_attr_writes,
        "write_batches": write_batches,
        "slow_reads": slow_reads,
        "storage": storage_summary,
        "events": events_summary,
        "mut_batches": mut_batches,
        "lt_window": lt_window,
    }


def prof_summary_of(profile, js0, js1, t_commit, t_ui):
    """Map a synthetic CDP profile onto [t_commit, t_ui] (END-ANCHOR + slope 1).

    Oracle: raises `AssertionError("prof_accounted_zero")` when nothing maps into the
    window (non-tautological). Mapping:
        page_ms(ts_us) = js1 + (ts_us - endTime) / 1000
    timeDeltas[i] belongs to samples[i]; span_check.delta1_ms > 0 => start earlier than js0.
    """
    if not isinstance(profile, dict) or not isinstance(profile.get("samples"), list):
        raise AssertionError("prof_profile_missing")
    samples = profile.get("samples") or []
    deltas = profile.get("timeDeltas") or []
    nodes = profile.get("nodes") or []
    pstart = _num(profile.get("startTime"))
    pend = _num(profile.get("endTime"))
    if t_commit is None or t_ui is None:
        raise AssertionError("prof_missing_window")
    if not samples or not deltas or pstart is None or pend is None or js0 is None or js1 is None:
        raise AssertionError("prof_profile_or_anchor_unusable")
    span_us = float(pend) - float(pstart)
    if span_us <= 0:
        raise AssertionError("prof_non_positive_span")

    def map_ms(ts_us):
        return float(js1) + (float(ts_us) - float(pend)) / 1000.0

    id2cf = {}
    for n in nodes:
        if isinstance(n, dict):
            id2cf[n.get("id")] = (n.get("callFrame") or {})
    self_ms, commit_like, fn_totals = {}, {}, {}
    window_seq = []
    accounted = 0.0
    outside = 0.0
    cum = float(pstart)
    prev_nid = None
    for i, nid in enumerate(samples):
        d = _num(deltas[i] if i < len(deltas) else None) or 0.0
        page = map_ms(cum)
        d_ms = d / 1000.0
        if float(t_commit) <= page <= float(t_ui):
            accounted += d_ms
            cf = id2cf.get(nid) or {}
            fn = cf.get("functionName") or "(anonymous)"
            self_ms[fn] = self_ms.get(fn, 0.0) + d_ms
            ft = fn_totals.get(fn) or {"n_samples": 0, "self_ms": 0.0}
            ft["n_samples"] += 1
            ft["self_ms"] = round(ft["self_ms"] + d_ms, 3)
            fn_totals[fn] = ft
            if fn in COMMIT_LIKE_FNS:
                commit_like[fn] = commit_like.get(fn, 0) + 1
            if window_seq and prev_nid == nid:
                window_seq[-1]["dur_ms"] = round(window_seq[-1]["dur_ms"] + d_ms, 3)
            elif len(window_seq) < 60:
                window_seq.append({"fn": fn, "url": cf.get("url") or "",
                                   "line": cf.get("lineNumber"),
                                   "dur_ms": round(d_ms, 3),
                                   "t_rel_ms": round(page - float(t_commit), 3)})
            prev_nid = nid
        else:
            outside += d_ms
            prev_nid = None
        cum += d
    if accounted <= 0:
        raise AssertionError("prof_accounted_zero")
    window_ms = round(float(t_ui) - float(t_commit), 3)
    span_prof_ms = span_us / 1000.0
    span_js_ms = float(js1) - float(js0)
    cf_by_fn = {}
    for cf in id2cf.values():
        cf_by_fn.setdefault(cf.get("functionName") or "(anonymous)", cf)
    rows = []
    for fn, ms in self_ms.items():
        cf = cf_by_fn.get(fn) or {}
        rows.append({"fn": fn, "url": cf.get("url") or "",
                     "line": cf.get("lineNumber"), "col": cf.get("columnNumber"),
                     "self_ms": round(ms, 3),
                     "pct": round(100.0 * ms / window_ms, 3) if window_ms else None})
    rows.sort(key=lambda r: -r["self_ms"])
    pct = round(100.0 * accounted / window_ms, 3) if window_ms else None
    return {"present": True, "js0": js0, "js1": js1, "prof_start_us": pstart,
            "prof_end_us": pend, "n_samples": len(samples),
            "mapped_window_ms": round(span_js_ms, 3), "window_ms": window_ms,
            "accounted_ms": round(accounted, 3), "pct": pct,
            "top": rows[:200], "commit_like": commit_like, "fn_totals": fn_totals,
            "window_seq": window_seq, "outside_ms": round(outside, 3),
            "span_check": {"span_prof_ms": round(span_prof_ms, 3),
                           "span_js_ms": round(span_js_ms, 3),
                           "delta1_ms": round(span_prof_ms - span_js_ms, 3),
                           "delta1_js_minus_prof_ms": round(span_js_ms - span_prof_ms, 3),
                           "delta2_ms": 0.0},
            "accounted_gt_window": bool(window_ms and (
                accounted > window_ms + 2.0 or (pct or 0.0) > 105.0)),
            "null_reason": None}


def _assert_accounted_le_window(psum):
    """Outer judge: accounted must not exceed window + 2ms (else accounted_gt_window)."""
    acc = (psum or {}).get("accounted_ms")
    win = (psum or {}).get("window_ms")
    if acc is None or win is None or acc > win + 2.0:
        raise AssertionError("accounted_gt_window")


def _legacy_two_point_accounted(profile, js0, js1, t_commit, t_ui):
    """Counterfactual ONLY: the old stretched two-point mapping (before the fix)."""
    samples = profile.get("samples") or []
    deltas = profile.get("timeDeltas") or []
    pstart = float(profile.get("startTime"))
    pend = float(profile.get("endTime"))
    span_us = pend - pstart
    span_ms = float(js1) - float(js0)
    accounted = 0.0
    cum = pstart
    for i, _nid in enumerate(samples):
        d = _num(deltas[i] if i < len(deltas) else None) or 0.0
        page = float(js0) + (cum - pstart) * span_ms / span_us
        if float(t_commit) <= page <= float(t_ui):
            accounted += d / 1000.0
        cum += d
    return round(accounted, 3)


def _expect_assertion(fn):
    """Return (ok, assert_text): ok True iff an AssertionError is raised (red proof)."""
    try:
        fn()
    except AssertionError as exc:
        return True, str(exc)
    except Exception as exc:  # noqa: BLE001
        return False, "wrong_exception:%s:%s" % (type(exc).__name__, str(exc))
    return False, "no_exception_raised"


def _green_payload():
    return {
        "present": True,
        "timeOrigin": 900.0,
        "counts": {"attrs": 2, "reads": 1, "storage": 0, "events": 1, "mut": 1, "raf": 2, "lt": 1},
        "dropped": 0,
        "attrs": [
            {"t0": 1001.0, "t1": 1001.2, "name": "data-cluster-state", "v": "cancelled", "id": "n1"},
            {"t0": 1119.0, "t1": 1119.3, "name": "data-cluster-terminated", "v": "true", "id": "n1"},
        ],
        "reads": [
            {"t0": 1040.0, "t1": 1120.0, "id": "n1", "tag": "DIV"},
        ],
        "storage": [],
        "events": [
            {"t": 1105.0, "type": "eureka:cluster-terminal"},
        ],
        "mut": [
            {"t": 1119.5, "n": 2, "ids": ["n1"]},
        ],
        "raf": [
            {"k": 1, "t": 1119.6},
            {"k": 2, "t": 1121.0},
        ],
        "lt": [
            {"start": 1000.0, "dur": 120},
        ],
    }


def _prof_payload():
    """Synthetic profile with an early start (span 275ms, js span 200ms).

    End-anchor maps the 120ms window [1000,1120] onto the last 120ms of the profile:
    one pre-window sample (75ms) is dropped, three in-window samples (40ms each) sum to 120.
    """
    return {
        "startTime": 1000000.0,
        "endTime": 1275000.0,
        "nodes": [
            {"id": 9, "callFrame": {"functionName": "preRender", "url": "http://x/app.js",
                                    "lineNumber": 1, "columnNumber": 1}},
            {"id": 1, "callFrame": {"functionName": "commitRoot", "url": "http://x/app.js",
                                    "lineNumber": 10, "columnNumber": 2}},
            {"id": 2, "callFrame": {"functionName": "reconcileChildren", "url": "http://x/react.js",
                                    "lineNumber": 2000, "columnNumber": 5}},
            {"id": 3, "callFrame": {"functionName": "layoutSolver", "url": "http://x/tree.js",
                                    "lineNumber": 300, "columnNumber": 1}},
        ],
        "samples": [9, 1, 2, 3],
        "timeDeltas": [75000, 40000, 40000, 40000],
    }


def _prof_payload_red_275_200():
    """Counterfactual payload: profiler span 275ms mapped onto a 200ms window.

    Legacy two-point stretch selects all 275ms (=> accounted_gt_window); the end-anchor
    selects only the last 200ms (=> 8 x 25ms = 200ms).
    """
    return {
        "startTime": 1000000.0,
        "endTime": 1275000.0,
        "nodes": [
            {"id": 1, "callFrame": {"functionName": "commitRoot", "url": "http://x/app.js",
                                    "lineNumber": 10, "columnNumber": 2}},
            {"id": 2, "callFrame": {"functionName": "reconcileChildren", "url": "http://x/react.js",
                                    "lineNumber": 2000, "columnNumber": 5}},
        ],
        "samples": [1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1],
        "timeDeltas": [25000] * 11,
    }


def run_redgreen():
    checks = []

    # RED 1: empty payload
    ok1, txt1 = _expect_assertion(lambda: summary_of({}))
    checks.append({"name": "RED_empty_payload_AssertionError", "kind": "red",
                   "ok": ok1, "assert_text": txt1})

    # RED 2: payload missing `attrs`
    ok2, txt2 = _expect_assertion(
        lambda: summary_of({"timeOrigin": 900.0, "reads": [], "counts": {}}))
    checks.append({"name": "RED_missing_attrs_AssertionError", "kind": "red",
                   "ok": ok2, "assert_text": txt2})

    # RED 3: counterfactual — move BOTH post-commit writes before commit (1001->990, 1119->999)
    cf = _green_payload()
    cf["attrs"] = [
        {"t0": 990.0, "t1": 990.2, "name": "data-cluster-state", "v": "cancelled", "id": "n1"},
        {"t0": 999.0, "t1": 999.3, "name": "data-cluster-terminated", "v": "true", "id": "n1"},
    ]
    ok3, txt3 = _expect_assertion(lambda: summary_of(cf, t_commit=1000.0, t_ui=1120.0))
    checks.append({"name": "RED_post_commit_writes_moved_before_commit_AssertionError",
                   "kind": "red", "ok": ok3, "assert_text": txt3})

    # GREEN: legal synthetic payload passes and prints its summary
    seg = _green_payload()
    ok4 = True
    summary = None
    txt4 = None
    try:
        summary = summary_of(seg, t_commit=1000.0, t_ui=1120.0)
        # make the green meaningful (not just "did not raise")
        ok4 = (summary["cluster_attr_writes"]["n"] == 2
               and summary["cluster_attr_writes"]["has_cluster_state"] is True
               and summary["cluster_attr_writes"]["has_cluster_terminated"] is True
               and len(summary["write_batches"]) == 2
               and summary["slow_reads"]
               and abs(summary["slow_reads"][0]["dur_ms"] - 80.0) < 0.001
               and summary["window_ms"] == 120.0
               and summary["unaccounted_ms"] is not None)
        print("GREEN summary_of(commit=1000,t_ui=1120):")
        print(json.dumps(summary, ensure_ascii=False, indent=1))
    except AssertionError as exc:
        ok4 = False
        txt4 = str(exc)
    checks.append({"name": "GREEN_synthetic_payload_passes", "kind": "green",
                   "ok": bool(ok4), "summary": summary, "assert_text": txt4})

    # ---- profiler oracle: RED (before commit / legacy stretch) + GREEN (end-anchor) ----
    prof = _prof_payload()
    ok5, txt5 = _expect_assertion(
        lambda: prof_summary_of(prof, js0=1000.0, js1=1200.0, t_commit=1200.0, t_ui=1320.0))
    checks.append({"name": "RED_prof_all_samples_before_commit_AssertionError",
                   "kind": "red", "ok": ok5, "assert_text": txt5})

    psum = None
    ok6 = True
    txt6 = None
    try:
        psum = prof_summary_of(prof, js0=1000.0, js1=1200.0, t_commit=1000.0, t_ui=1120.0)
        _assert_accounted_le_window(psum)  # outer judge: must not raise
        ok6 = (psum["accounted_ms"] is not None and abs(psum["accounted_ms"] - 120.0) < 1e-6
               and any(r["fn"] in ("commitRoot", "reconcileChildren", "layoutSolver")
                       for r in psum["top"])
               and int(psum["commit_like"].get("commitRoot") or 0) >= 1
               and psum["window_ms"] == 120.0
               and len(psum["window_seq"]) >= 1
               and len(psum["fn_totals"]) >= 3
               and len(psum["top"]) <= 200
               and psum["accounted_gt_window"] is False
               and (psum.get("span_check") or {}).get("delta1_ms") is not None)
        print("GREEN prof_summary_of(commit=1000,t_ui=1120):")
        print(json.dumps(psum, ensure_ascii=False, indent=1))
    except AssertionError as exc:
        ok6 = False
        txt6 = str(exc)
    checks.append({"name": "GREEN_prof_in_window_passes", "kind": "green",
                   "ok": bool(ok6), "summary": psum, "assert_text": txt6})

    # RED: the OLD two-point stretch maps 275ms profiler span onto a 200ms window and
    # accounts 275ms -> the outer judge raises AssertionError(accounted_gt_window).
    red_prof = _prof_payload_red_275_200()
    legacy_acc = _legacy_two_point_accounted(red_prof, 1000.0, 1200.0, 1000.0, 1200.0)
    ok7, txt7 = _expect_assertion(
        lambda: _assert_accounted_le_window({"accounted_ms": legacy_acc, "window_ms": 200.0}))
    checks.append({"name": "RED_legacy_two_point_stretch_accounted_gt_window",
                   "kind": "red", "ok": ok7, "assert_text": txt7,
                   "legacy_accounted_ms": legacy_acc})

    # forward: end-anchor on the SAME 275/200 payload selects only the last 200ms.
    ok8 = True
    txt8 = None
    red_new = None
    try:
        red_new = prof_summary_of(red_prof, js0=1000.0, js1=1200.0, t_commit=1000.0, t_ui=1200.0)
        _assert_accounted_le_window(red_new)
        ok8 = (abs(red_new["accounted_ms"] - 200.0) < 1e-6
               and red_new["accounted_gt_window"] is False)
        print("GREEN end-anchor on 275/200 payload -> accounted_ms=%s (legacy=%s)"
              % (red_new["accounted_ms"], legacy_acc))
    except AssertionError as exc:
        ok8 = False
        txt8 = str(exc)
    checks.append({"name": "GREEN_end_anchor_same_payload_selects_200ms",
                   "kind": "green", "ok": bool(ok8),
                   "accounted_ms": (red_new or {}).get("accounted_ms"),
                   "legacy_accounted_ms": legacy_acc,
                   "span_check": (red_new or {}).get("span_check"),
                   "assert_text": txt8})

    return checks


def run_static():
    out = {"py_compile": [], "tokens": {}, "guards": {}, "ok": True}
    for path in (PROBE, SELF, COMMON):
        if not os.path.isfile(path):
            out["py_compile"].append({"path": path, "ok": False, "reason": "missing"})
            out["ok"] = False
            continue
        p = subprocess.run([sys.executable, "-m", "py_compile", path],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=30)
        rec = {"path": path, "ok": p.returncode == 0, "rc": p.returncode,
               "stderr_tail": (p.stderr or "")[-400:]}
        out["py_compile"].append(rec)
        out["ok"] = out["ok"] and rec["ok"]
    try:
        with open(PROBE, "r", encoding="utf-8") as fh:
            src = fh.read()
    except OSError as exc:
        out["ok"] = False
        out["read_error"] = str(exc)
        src = ""
    for tok in REQUIRED_TOKENS:
        present = tok in src
        out["tokens"][tok] = present
        out["ok"] = out["ok"] and present
    # default-off code-level guards must exist (zero extra eval when off)
    guards = {
        "if R155F_SEG_ON": src.count("if R155F_SEG_ON") >= 1,
        "flag_from_arg": "R155F_SEG_ON = (getattr(args, \"r155f_seg\", \"off\") == \"on\")" in src,
        "reset_guarded": ("if R155F_SEG_ON:  # R15.5f: per-sample reset" in src),
        "read_guarded": ("if R155F_SEG_ON:\n        try:\n            _t_commit" in src),
        "install_guarded": ("if R155F_SEG_ON:\n            try:\n                _seg_install" in src),
        "uninstall_guarded": ("if R155F_SEG_ON:  # R15.5f: restore" in src),
        "if R155F_PROF_ON": src.count("if R155F_PROF_ON") >= 1,
        "prof_flag_from_arg": ('R155F_PROF_ON = (getattr(args, "r155f_prof", "off") == "on")' in src),
        "prof_requires_seg": ('reason="prof_requires_seg"' in src),
        "prof_start_guarded": ('if R155F_PROF_ON:\n        try:\n            rec["r155f_prof_start"]' in src),
        "prof_stop_guarded": ('if R155F_PROF_ON and isinstance(rec.get("r155f_prof_start"), dict):' in src),
        "prof_disable_guarded": ('if R155F_PROF_ON:  # R15.5f: never leave the CDP profiler enabled.' in src),
    }
    out["guards"] = guards
    out["ok"] = out["ok"] and all(guards.values())
    out["guard_count"] = src.count("if R155F_SEG_ON")
    out["prof_guard_count"] = src.count("if R155F_PROF_ON")
    return out


def main():
    checks = run_redgreen()
    static = run_static()
    doc = {
        "name": "selftest_r155f_seg",
        "redgreen": checks,
        "static": static,
        "all_ok": bool(all(c["ok"] for c in checks) and static["ok"]),
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"all_ok": doc["all_ok"],
                      "red": [{"name": c["name"], "ok": c["ok"]}
                              for c in checks if c["kind"] == "red"],
                      "green": [{"name": c["name"], "ok": c["ok"]}
                                for c in checks if c["kind"] == "green"],
                      "static_ok": static["ok"],
                      "out": OUT}, ensure_ascii=False, indent=1))
    return 0 if doc["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
