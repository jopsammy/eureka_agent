# -*- coding: utf-8 -*-
"""R15 W1-E5 live measurement probe (dev-62, offset 62) — R14.5 probe copy (additive only).

Copied from `test_reports/f34/r14_5/harness/probe_r14_r145.py` (f34 evidence NOT modified).
Instance identity: dev-62 (vite 5235 / cdp 9395 / api 23395); shared kernel 23336 / bridge
8770 are read-only attach. All tiers/fields/judgments are preserved. Default frame log is
`dev64_e14_stdout.log` in this harness dir (R13_FRAME_LOG overrides).

R13 additions (additive only):
  * `samples[].r13_metrics` = {metrics: {7 fields}, inputs: {..}, identity: {..}} with
        D_total  = t_ui        - t_decide
        D_proj   = t_ui        - t_record
        D_abort  = t_kernel    - t_decide
        A_main   = t_frame_emit - t_decide      (REQUIRED in R13; missing = null + reason)
        B_render = t_ui        - t_frame_emit
        D_commit = t_commit    - t_store_post
        D_DOM    = t_ui        - t_commit
    Missing face -> value null + explicit `null_reason` (never a fabricated 0).
  * `samples[].path` = iso | fallback-large | empty | archive:<mode> | unknown | conflict:<a>-><b>
    (classified from real DOM anchors, see PATH_JS / classify_path; iso vs fallback never mixed).
  * `timeline.json.metrics_summary` = per-field p50/p95/n (linear-interpolated percentile),
    overall + `by_path` groups (iso / fallback-large / empty / archive / unknown / conflict).
  * `--force-fallback` writes `globalThis.__eureka_r13_force_fallback=true` via Runtime.evaluate
    and records the readback + whether the product actually honoured it (`path == fallback-large`).
    Product hook is owned by leaf B; if it is absent the probe reports `honored=false` and never
    fabricates a fallback sample.
  * `assert_r13_metrics()` + `red_first()` R13 section: missing frame_emit => AssertionError;
    40ms additive metric error => AssertionError; all-field sample => pass.

Legacy R11 additions (kept unchanged):
  * every sample gets `r11_segments` = {segments: {..}, null_reason: {..}} with
      frame_to_stream  = stream     - frame_emit   (frame emit mined from dev stdout log)
      stream_to_store  = store_post - stream
      store_to_commit  = commit     - store_post
      commit_to_ui     = t_ui       - commit
      render_wait      = render_start - store_post
      render_body      = render_end   - render_start
      render_commit    = commit       - render_end
    Missing marks -> field null + explicit `null_reason` (never a fabricated 0).
  * `window.__f02m` is captured wholesale, so new product stages (`render_start` /
    `render_end`) land as-is with no probe change.
  * top-level `identity_check`: per valid sample verify
      frame_to_stream + stream_to_store + store_to_commit + commit_to_ui ≈ B_render
    (tolerance <=5ms or <=2%), plus max_abs_err.
  * passthrough arms (`--entry-narrow` / `--render-narrow` / `--arm NAME=on|off`) write
    `globalThis.__eureka_*` via CDP Runtime.evaluate, even while the product switch is
    not yet wired.

Chain origin = human/automation click. Per terminated target we capture:
  t_action   renderer epoch at terminate-action entry click (open modal)
  t_decide   renderer epoch at confirm click   ("human click / output intention")
  t_kernel   kernel DB assistant MessageAbortedError time.completed (target)
  t_record   parent task part cancelReason.terminal.confirmedAt (target)
  t_ui       target DOM terminal flip epoch (MutationObserver)
  t_stop_last  max kernel stop time over busy subtree sessions  ("彻底停")
  t_ui_last    max DOM terminal flip over observed subtree nodes

Segments:
  D_click    = t_decide - t_action                (action -> confirm)
  D_abort    = t_kernel - t_decide                (click -> target kernel stopped)
  D_record   = t_record - t_kernel                (record stamp vs kernel; historically negative)
  D_proj     = t_ui - t_record                    (record -> target UI)
  D_total_kernel = t_ui - t_kernel                (legacy N13 indicator)
  D_total_click  = t_ui - t_decide                (full click -> target UI)
  D_stop_spread  = t_stop_last - t_kernel         (extra time for all descendants to stop)
  D_record_to_stop = t_stop_last - t_record       ("record -> thorough stop")
  D_stop_to_ui   = t_ui_last - t_stop_last        ("thorough stop -> UI perception")
  D_total_click_deep = t_ui_last - t_decide       (click -> last descendant UI)

Tiers: single (busy leaf), chain (leaf + repeated abort), parent (parent + 2 busy leaves),
       deep (root->P->C->D, terminate P), reload (terminate + Page.reload + re-anchor),
       tool-in-flight (single + assert >=1 running/pending tool on target at confirm),
       multi-session (2 concurrent roots, abort one leaf, assert other still busy),
       long-tail (root->P->C->D->E deep chain >3 layers, terminate P; deep+wide metrics).
Bounded by --case-deadline-s + per-sample stall wall + resource assertions; incremental timeline.
Red-first built in (including new-tier red cases + R11 identity red cases). No product/public/
current-note writes. Shared kernel/bridge read-only attach.
"""
from __future__ import annotations
import argparse, asyncio, base64, datetime, hashlib, json, math, os, re, shutil, subprocess, sys, time, sqlite3, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
R13_ROOT = os.path.dirname(HERE)  # w21 evidence root
# R14-W21: import the LOCAL dev-61 R14.5 helper copy (r11/harness copy is dev-51 / CDP 9384).
sys.path.insert(0, HERE)
import f02deep_common_r17 as L
import rp_v3 as rp  # R17-RERUN-V4 real CDP trusted-pointer arm (semantic = frozen v1)
L.OUT = HERE  # R13 harness evidence root (redfirst_round13_*.json lands here)

PASS_MS, DEFECT_MS = 300.0, 1000.0
TARGET_MS = 300.0
# F34-R13.5 P7: the kernel face is env-selectable (see f02deep_common_r11). Default unchanged.
KDB = L.KDB
KERNEL_BACKEND = L.KERNEL_BACKEND
SAMPLE_STALL_S = 55.0        # per-sample code-level cap (stall window; R10: 95 -> 55)
SAMPLE_STALL_S_BY_TIER = {"parent": 80.0, "deep": 88.0, "long-tail": 95.0}
AVAIL_FLOOR_MB = 6144
SELF_RSS_LIMIT_MB = 1024
LONG_TAIL_MIN_BUSY_LEVELS = 4
# F02-R9 H6 A/B: expected terminal route for this batch ("dedicated" | "chunk").
EXPECTED_TERMINAL_ROUTE = "dedicated"

# R15.5f P2-instr: opt-in commit->DOM segment probe flag. Set once by amain() from
# --r155f-seg; default False so the default path produces ZERO extra CDP evals.
R155F_SEG_ON = False
# R15.5f P2-instr: opt-in CDP CPU Profiler flag. Set once by amain() from --r155f-prof;
# requires --r155f-seg on (guarded by BLOCKED(prof_requires_seg)); default False = no
# Profiler.enable/start/stop and zero extra eval.
R155F_PROF_ON = False
# ---- R17 H-O / H-8 / H-5 switches (all default OFF; set once by amain()) ----------
R17_OBSERVER_MODE = "off"       # off = product baseline; on = +C3 feedback +paint +longtask
R17_PAINT_IND_ON = False        # independent screenshot observer (PAINT-IND arm only)
R17_INSTR_ON = False            # read-only React commit / notify / seq instrumentation
R17_SYNTHETIC_POSTMO_MS = 0     # >0: busy-block inside the MO callback (H-A counter-proof)
R17_TRUTH_DB = None             # truth DB used for runId/terminalId (arm kernel-data)
# Approximate React commit-phase function names counted as a sample-strength proxy
# (sample counts, NOT call counts -- CDP samples are a statistical approximation).
R155F_COMMIT_LIKE_FNS = frozenset((
    "commitRoot", "commitRootImpl", "commitMutationEffects", "commitLayoutEffects",
    "flushPassiveEffects", "flushSyncWork", "performWorkOnRoot", "renderRootSync",
    "reconcileChildren"))

# ---- F02-R11 render-segment fields -------------------------------------------------
# The main process logs `F20 terminal frame emitted { ... atMs: <epoch ms> }` per target
# to the dev stdout log; that is the only source of t_frame_emit (same join R10 analysis
# used offline). Read a bounded tail only (no full 100MB log reads).
# R13 default: the R13 instance log (lead passes --frame-log / R13_FRAME_LOG if elsewhere).
FRAME_LOG = (os.environ.get("R13_FRAME_LOG")
             or os.path.join(HERE, "dev70_stdout.log"))
FRAME_TAIL_BYTES = 4 * 1024 * 1024
R11_SEGMENT_FIELDS = ("frame_to_stream", "stream_to_store", "store_to_commit", "commit_to_ui",
                      "render_wait", "render_body", "render_commit")
R11_IDENTITY_FIELDS = ("frame_to_stream", "stream_to_store", "store_to_commit", "commit_to_ui")
R11_IDENTITY_ABS_MS = 5.0
R11_IDENTITY_REL = 0.02
# ---- F34-R13 seven metrics ---------------------------------------------------------
R13_METRIC_FIELDS = ("D_total", "D_proj", "D_abort", "A_main", "B_render", "D_commit", "D_DOM")
R13_REQUIRED_MEASURED = ("D_total", "A_main", "B_render")  # must be non-null or the sample is not R13-valid
R13_IDENTITY_ABS_MS = 5.0
R13_IDENTITY_REL = 0.02
R13_PATHS = ("iso", "fallback-large", "empty", "archive", "unknown", "conflict")
_ARM_NAME_RE = re.compile(r"^__eureka_[a-z0-9_]+$")
# ---- R13.5 P9 A1/A2 live arms (probe-side, default OFF) ----------------------------
R135_HARNESS = os.path.join(os.path.dirname(R13_ROOT), "r13_5", "harness")
ARMS_JS_PATH = os.path.join(R135_HARNESS, "a1a2_live_arms.js")
ARMS_REDFIRST_PATH = os.path.join(R135_HARNESS, "a1a2_redfirst.mjs")
ARMS_NODE_WALL_S = 60
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_FRAME_BLOCK_RE = re.compile(r"F20 terminal frame emitted \{(.*?)\}", re.S)
_FRAME_CHILD_RE = re.compile(r"childSessionId:\s*'([^']+)'")
_FRAME_ATMS_RE = re.compile(r"atMs:\s*(\d+)")


def _mark_of(marks, stage, cid):
    """Read one __f02m[stage][cid]; anything not numeric -> None."""
    slot = (marks or {}).get(stage)
    if not isinstance(slot, dict) or not cid:
        return None
    v = slot.get(cid)
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def prof_summary_of(profile, js0, js1, t_commit, t_ui):
    """Map a CDP CPU profile onto the page-time window [t_commit, t_ui].

    END-ANCHOR + slope 1 (R15.5f fix): `Profiler.start` actually begins sampling earlier
    than the js0 eval (the eval is delayed ~370-550ms by the busy main thread), so a
    two-point linear stretch inflates the window by 1.33-1.44x. The clock rate is 1:1,
    therefore anchor the profiler END to js1 and DO NOT stretch:
        page_ms(ts_us) = js1 + (ts_us - prof_end_us) / 1000
    `timeDeltas[i]` is attributed to `samples[i]`; deltas whose sample maps into
    [t_commit, t_ui] accumulate into that node's self / fn_totals / window_seq.
    span_check records the start-delay evidence (delta1_ms > 0 => start earlier than js0).
    Missing profile/anchors -> explicit null (never a fabricated 0). This function never
    raises (measurement safety); the selftest oracle enforces accounted <= window + 2ms.
    """
    out = {"present": False, "js0": js0, "js1": js1, "prof_start_us": None,
           "prof_end_us": None, "n_samples": 0, "mapped_window_ms": None,
           "window_ms": None, "accounted_ms": None, "pct": None, "top": [],
           "commit_like": {}, "fn_totals": {}, "window_seq": [], "outside_ms": None,
           "span_check": None, "accounted_gt_window": False, "null_reason": None}
    if not isinstance(profile, dict) or not isinstance(profile.get("samples"), list):
        out["null_reason"] = "profile_missing"
        return out
    samples = profile.get("samples") or []
    deltas = profile.get("timeDeltas") or []
    nodes = profile.get("nodes") or []
    pstart = _num(profile.get("startTime"))
    pend = _num(profile.get("endTime"))
    out.update(present=True, prof_start_us=pstart, prof_end_us=pend, n_samples=len(samples))
    if js0 is not None and js1 is not None:
        # mapped_window_ms is the JS eval span (continuity field); under the end-anchor
        # it is NOT used for selection.
        out["mapped_window_ms"] = round(float(js1) - float(js0), 3)
    if pstart is not None and pend is not None and js0 is not None and js1 is not None:
        span_prof_ms = (float(pend) - float(pstart)) / 1000.0
        span_js_ms = float(js1) - float(js0)
        out["span_check"] = {
            "span_prof_ms": round(span_prof_ms, 3),
            "span_js_ms": round(span_js_ms, 3),
            # positive => profiler really started earlier than js0 (start-delay δ1)
            "delta1_ms": round(span_prof_ms - span_js_ms, 3),
            # literal (JS span - profiler span); same magnitude, opposite sign to delta1_ms
            "delta1_js_minus_prof_ms": round(span_js_ms - span_prof_ms, 3),
            "delta2_ms": 0.0,
        }
    if t_commit is None or t_ui is None:
        out["null_reason"] = "missing_t_commit_or_t_ui"
        return out
    out["window_ms"] = round(float(t_ui) - float(t_commit), 3)
    if not samples or not deltas or pstart is None or pend is None or js0 is None or js1 is None:
        out["null_reason"] = "profile_or_anchor_unusable"
        return out
    span_us = float(pend) - float(pstart)
    if span_us <= 0:
        out["null_reason"] = "non_positive_profiler_span"
        return out

    def map_ms(ts_us):
        # END-ANCHOR + slope 1: js1 and prof_end are the same instant; no stretch.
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
        raw_d = deltas[i] if i < len(deltas) else None
        d = _num(raw_d)
        d = d if d is not None else 0.0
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
            if fn in R155F_COMMIT_LIKE_FNS:
                commit_like[fn] = commit_like.get(fn, 0) + 1
            # continuous same-node runs, capped at 60 segments
            if window_seq and prev_nid == nid:
                window_seq[-1]["dur_ms"] = round(window_seq[-1]["dur_ms"] + d_ms, 3)
            elif len(window_seq) < 60:
                window_seq.append({
                    "fn": fn, "url": cf.get("url") or "",
                    "line": cf.get("lineNumber"),
                    "dur_ms": round(d_ms, 3),
                    "t_rel_ms": round(page - float(t_commit), 3)})
            prev_nid = nid
        else:
            outside += d_ms
            prev_nid = None
        cum += d
    out["accounted_ms"] = round(accounted, 3)
    out["outside_ms"] = round(outside, 3)
    win = out["window_ms"]
    out["pct"] = round(100.0 * accounted / win, 3) if win else None
    # Explicit (never silent) over-window flag: +2ms numeric guard or pct>105.
    out["accounted_gt_window"] = bool(
        win and (accounted > win + 2.0 or (out["pct"] or 0.0) > 105.0))
    cf_by_fn = {}
    for cf in id2cf.values():
        fn = cf.get("functionName") or "(anonymous)"
        cf_by_fn.setdefault(fn, cf)
    rows = []
    for fn, ms in self_ms.items():
        cf = cf_by_fn.get(fn) or {}
        rows.append({"fn": fn, "url": cf.get("url") or "",
                     "line": cf.get("lineNumber"), "col": cf.get("columnNumber"),
                     "self_ms": round(ms, 3),
                     "pct": round(100.0 * ms / win, 3) if win else None})
    rows.sort(key=lambda r: -r["self_ms"])
    out["top"] = rows[:200]
    out["commit_like"] = commit_like
    out["fn_totals"] = fn_totals
    out["window_seq"] = window_seq
    return out


async def r155f_prof_start(cdp):
    """Profiler.enable + Profiler.start, then capture js0 (page epoch ms)."""
    await cdp.cmd("Profiler.enable", {}, timeout=10)
    await cdp.cmd("Profiler.start", {}, timeout=10)
    js0 = await cdp.eval("performance.timeOrigin+performance.now()", timeout=8)
    return {"js0": _num(js0)}


async def r155f_prof_stop(cdp):
    """Capture js1, Profiler.stop, then ALWAYS Profiler.disable (even on error)."""
    js1 = None
    profile = None
    try:
        js1 = _num(await cdp.eval("performance.timeOrigin+performance.now()", timeout=8))
        res = await cdp.cmd("Profiler.stop", {}, timeout=20)
        profile = (res or {}).get("profile")
    finally:
        try:
            await cdp.cmd("Profiler.disable", {}, timeout=10)
        except Exception:  # noqa: BLE001
            pass
    return {"js1": js1, "profile": profile}


def compute_r11_segments(marks, cid, t_ui, frame_emit):
    """R11 segments for one sample. Missing mark -> None + explicit null_reason (never 0)."""
    m = marks or {}
    stream = _mark_of(m, "stream", cid)
    store_post = _mark_of(m, "store_post", cid)
    commit = _mark_of(m, "commit", cid)
    render_start = _mark_of(m, "render_start", cid)
    render_end = _mark_of(m, "render_end", cid)
    pairs = {
        "frame_to_stream": (stream, frame_emit, "stream", "frame_emit"),
        "stream_to_store": (store_post, stream, "store_post", "stream"),
        "store_to_commit": (commit, store_post, "commit", "store_post"),
        "commit_to_ui": (t_ui, commit, "t_ui", "commit"),
        "render_wait": (render_start, store_post, "render_start", "store_post"),
        "render_body": (render_end, render_start, "render_end", "render_start"),
        "render_commit": (commit, render_end, "commit", "render_end"),
    }
    segments, null_reason = {}, {}
    for name, (a, b, an, bn) in pairs.items():
        if a is None or b is None:
            segments[name] = None
            missing = []
            if a is None:
                missing.append("missing_" + an)
            if b is None:
                missing.append("missing_" + bn)
            null_reason[name] = "+".join(missing)
        else:
            segments[name] = round(float(a) - float(b), 1)
    return {"segments": segments, "null_reason": null_reason}


def b_render_of(t_ui, frame_emit):
    """B_render = t_ui - t_frame_emit (None if either face is missing)."""
    if t_ui is None or frame_emit is None:
        return None
    return round(float(t_ui) - float(frame_emit), 1)


# ---------------------------------------------------------------- F34-R13 metrics
def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _metric(a, b, an, bn, bn_extra=None):
    """One R13 metric cell = a - b. Missing face -> null + explicit null_reason (never 0)."""
    a, b = _num(a), _num(b)
    if a is None or b is None:
        reasons = []
        if a is None:
            reasons.append("missing_" + an)
        if b is None:
            reasons.append("missing_" + bn + ((":" + str(bn_extra)) if bn_extra else ""))
        return {"value": None, "null_reason": "+".join(reasons)}
    return {"value": round(a - b, 1), "null_reason": None}


def r13_metric_inputs(rec):
    """Faces used by the seven R13 metrics (all raw, None when absent)."""
    marks = (rec or {}).get("marks") or {}
    cid = (rec or {}).get("child_cherry")
    return {
        "t_decide": _num((rec or {}).get("t_decide")),
        "t_kernel": _num((rec or {}).get("t_kernel")),
        "t_record": _num((rec or {}).get("t_record")),
        "t_ui": _num((rec or {}).get("t_ui")),
        "t_frame_emit": _num((rec or {}).get("frame_emit")),
        "t_store_post": _mark_of(marks, "store_post", cid),
        "t_commit": _mark_of(marks, "commit", cid),
    }


def compute_r13_metrics(rec):
    """Seven R13 metrics for one sample; missing face -> null + null_reason (never 0)."""
    i = r13_metric_inputs(rec)
    fe_src = (rec or {}).get("frame_emit_source") or {}
    fe_reason = fe_src.get("reason")
    fe_extra = str(fe_reason) if (i["t_frame_emit"] is None and fe_reason) else None
    m = {
        "D_total": _metric(i["t_ui"], i["t_decide"], "t_ui", "t_decide"),
        "D_proj": _metric(i["t_ui"], i["t_record"], "t_ui", "t_record"),
        "D_abort": _metric(i["t_kernel"], i["t_decide"], "t_kernel", "t_decide"),
        "A_main": _metric(i["t_frame_emit"], i["t_decide"], "frame_emit", "t_decide", fe_extra),
        "B_render": _metric(i["t_ui"], i["t_frame_emit"], "t_ui", "frame_emit", fe_extra),
        "D_commit": _metric(i["t_commit"], i["t_store_post"], "t_commit", "t_store_post"),
        "D_DOM": _metric(i["t_ui"], i["t_commit"], "t_ui", "t_commit"),
    }
    return {"metrics": m, "inputs": i, "identity": r13_identity(m)}


def _metric_values(metrics):
    """Accept either {field: {value,..}} or {field: float|None}."""
    out = {}
    for k in R13_METRIC_FIELDS:
        cell = (metrics or {}).get(k)
        out[k] = _num(cell.get("value")) if isinstance(cell, dict) else _num(cell)
    return out


def r13_identity(metrics):
    """Identity oracle: A_main + B_render ≈ D_total (telescoping t_ui - t_decide).

    Tolerance = max(5ms, 2% * |D_total|). Unevaluable -> ok=False with explicit reason,
    never silently green. `metrics` = the seven-cell map or a sample carrying r13_metrics.
    """
    if isinstance(metrics, dict) and isinstance(metrics.get("r13_metrics"), dict):
        metrics = (metrics.get("r13_metrics") or {}).get("metrics")
    vals = _metric_values(metrics)
    missing = [k for k in ("D_total", "A_main", "B_render") if vals.get(k) is None]
    out = {"evaluable": False, "ok": False, "D_total": vals.get("D_total"),
           "A_main": vals.get("A_main"), "B_render": vals.get("B_render"),
           "sum_ms": None, "abs_err": None, "tol_ms": None, "reason": None,
           "missing_fields": missing}
    if missing:
        out["reason"] = "missing_fields:" + ",".join(missing)
        return out
    total = round(vals["A_main"] + vals["B_render"], 1)
    err = abs(total - vals["D_total"])
    tol = max(R13_IDENTITY_ABS_MS, abs(vals["D_total"]) * R13_IDENTITY_REL)
    out.update(evaluable=True, sum_ms=total, abs_err=round(err, 1), tol_ms=round(tol, 1),
               ok=bool(err <= tol))
    if not out["ok"]:
        out["reason"] = "r13_identity_exceeds_tolerance"
    return out


def r13_identity_ok(metrics):
    return bool(r13_identity(metrics).get("ok"))


def assert_r13_metrics(sample):
    """Red-first oracle: A_main must be measured and the metric identity must hold.

    Raises AssertionError when (a) any of the seven metrics is missing (A_main included),
    or (b) A_main + B_render != D_total beyond tolerance.
    """
    r13 = (sample or {}).get("r13_metrics") if isinstance(sample, dict) else None
    if not isinstance(r13, dict):
        r13 = {"metrics": sample if isinstance(sample, dict) else {}}
    metrics = r13.get("metrics") or {}
    for k in R13_REQUIRED_MEASURED:
        cell = metrics.get(k) or {}
        assert _num(cell.get("value")) is not None, (
            "R13 metric %s missing: reason=%s (A_main is mandatory in R13)"
            % (k, cell.get("null_reason")))
    ident = r13_identity(metrics)
    assert ident["ok"], ("R13 metrics identity failed: reason=%s A_main=%s B_render=%s D_total=%s "
                         "sum_ms=%s abs_err=%s tol_ms=%s"
                         % (ident.get("reason"), ident.get("A_main"), ident.get("B_render"),
                            ident.get("D_total"), ident.get("sum_ms"), ident.get("abs_err"),
                            ident.get("tol_ms")))
    return ident


# ---------------------------------------------------------------- F34-R13 path (DOM)
# Real product anchors (verified in source, not guessed):
#   modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx
#     :517  data-cluster-iso="fallback-large"        (n > CLUSTER_ISO_MAX_NODES = 160)
#     :534  data-cluster-panel="true" data-cluster-iso="true"  (iso path)
#     :500  data-cluster-iso="empty"
#     :483  data-cluster-iso={mode}  on archive scene
#     :538  data-cluster-iso-nodes / :537 data-cluster-iso-total / :539-540 width/height
#   ClusterTreeCanvas.tsx:1091 data-cluster-iso-stage="true"
#   ClusterTreeArchive.tsx:39 data-cluster-iso-omitted / :55 data-cluster-render-node (24-row window)
PATH_JS = r"""(()=>{const n=(s)=>{try{return document.querySelectorAll(s).length}catch(e){return -1}};
 const arch=document.querySelector('[data-cluster-scene="archive"]');
 const pick=(a)=>{const e=document.querySelector('['+a+']');return e?e.getAttribute(a):null;};
 return {panel_root:n('[data-cluster-panel-root="true"]'),
         iso_panel:n('[data-cluster-panel="true"][data-cluster-iso="true"]'),
         iso_stage:n('[data-cluster-iso-stage="true"]'),
         fallback_large:n('[data-cluster-iso="fallback-large"]'),
         force_fallback_attr:n('[data-cluster-iso-force-fallback="true"]'),
         empty:n('[data-cluster-iso="empty"]'),
         archive:n('[data-cluster-scene="archive"]'),
         archive_mode:arch?(arch.getAttribute('data-cluster-iso')||null):null,
         fallback_rows:n('[data-cluster-render-node]'),
         iso_total:pick('data-cluster-iso-total'),
         iso_nodes:pick('data-cluster-iso-nodes'),
         iso_omitted:pick('data-cluster-iso-omitted')};})()"""


def classify_path(dom):
    """Pure path classifier over the PATH_JS count map. Unknown != defect; conflict != mix."""
    if not isinstance(dom, dict) or not dom:
        return "unknown", "no_dom_probe"
    def c(k):
        v = dom.get(k)
        return int(v) if isinstance(v, int) and not isinstance(v, bool) else 0
    if c("archive") > 0:
        return "archive", "archive_mode=%s" % dom.get("archive_mode")
    if c("fallback_large") > 0:
        return "fallback-large", ("panel=fallback-large rows=%d force=%d"
                                  % (c("fallback_rows"), c("force_fallback_attr")))
    if c("empty") > 0:
        return "empty", "iso=empty"
    if c("iso_panel") > 0 or c("iso_stage") > 0:
        return "iso", "iso_panel=%d iso_stage=%d" % (c("iso_panel"), c("iso_stage"))
    return "unknown", "no_iso_no_fallback_anchor (panel_root=%d)" % c("panel_root")


def reconcile_path(anchor, flip):
    """Combine anchor/flip observations without mixing groups."""
    a = (anchor or {}).get("path") or "unknown"
    f = (flip or {}).get("path") or "unknown"
    if a == "unknown" and f == "unknown":
        return "unknown", {"anchor": a, "flip": f, "consistent": None}
    if a == "unknown":
        return f, {"anchor": a, "flip": f, "consistent": None}
    if f == "unknown":
        return a, {"anchor": a, "flip": f, "consistent": None}
    if a == f:
        return a, {"anchor": a, "flip": f, "consistent": True}
    return "conflict:%s->%s" % (a, f), {"anchor": a, "flip": f, "consistent": False}


def percentile(values, q):
    """Linear-interpolated percentile (numpy default). No values -> None (never 0)."""
    vals = sorted(float(v) for v in (values or []) if _num(v) is not None)
    n = len(vals)
    if n == 0:
        return None
    if n == 1:
        return round(vals[0], 1)
    pos = (float(q) / 100.0) * (n - 1)
    lo = int(math.floor(pos)); hi = min(lo + 1, n - 1); frac = pos - lo
    return round(vals[lo] + (vals[hi] - vals[lo]) * frac, 1)


def summarize_metric(values):
    vals = [float(v) for v in (values or []) if _num(v) is not None]
    return {"n": len(vals), "p50": percentile(vals, 50), "p95": percentile(vals, 95),
            "min": round(min(vals), 1) if vals else None,
            "max": round(max(vals), 1) if vals else None,
            "null_count": len([v for v in (values or []) if _num(v) is None]),
            "values": [round(v, 1) for v in vals]}


def _sample_group(sample):
    p = (sample or {}).get("path") or "unknown"
    if p.startswith("conflict"):
        return "conflict"
    if p.startswith("archive"):
        return "archive"
    return p if p in ("iso", "fallback-large", "empty") else "unknown"


def build_metrics_summary(samples):
    """Per-field p50/p95/n overall + by path. Only status=OK samples carry metric values."""
    ok = [s for s in (samples or []) if s.get("status") == "OK"]
    def values(sub, field):
        return [(((s.get("r13_metrics") or {}).get("metrics") or {}).get(field) or {}).get("value")
                for s in sub]
    groups = {}
    for s in ok:
        groups.setdefault(_sample_group(s), []).append(s)
    out = {"fields": list(R13_METRIC_FIELDS), "a_main_required": True,
           "percentile": "linear_interpolation(numpy default)",
           "n_ok_samples": len(ok), "n_samples": len(samples or []),
           "n_non_ok_samples": len(samples or []) - len(ok),
           "note_non_ok": "non-OK samples carry null metrics (sample_not_ok:<status>) and are excluded from p50/p95/n",
           "path_counts": {g: len(v) for g, v in sorted(groups.items())},
           "all": {f: summarize_metric(values(ok, f)) for f in R13_METRIC_FIELDS},
           "by_path": {g: {"n_samples": len(v),
                           "metrics": {f: summarize_metric(values(v, f)) for f in R13_METRIC_FIELDS}}
                       for g, v in sorted(groups.items())}}
    out["a_main_present"] = bool(out["all"]["A_main"]["n"])
    out["a_main_missing_sample_idxs"] = [s.get("idx") for s in ok
                                         if ((s.get("r13_metrics") or {}).get("metrics") or {})
                                         .get("A_main", {}).get("value") is None]
    return out


def finalize_r13(rec, force_fallback_requested=False):
    """Attach r13_metrics + path to one sample (works for OK / UNDECIDABLE / STALL / TIMEOUT).

    Called once per sample from amain; never overwrites an already-computed r13_metrics.
    Non-OK samples get all seven cells null with an explicit status reason (never 0).
    """
    rec = rec if isinstance(rec, dict) else {}
    if not isinstance(rec.get("r13_metrics"), dict):
        if rec.get("status") == "OK":
            rec["r13_metrics"] = compute_r13_metrics(rec)
        else:
            why = "sample_not_ok:%s" % (rec.get("status") or "unknown")
            if rec.get("reason"):
                why += ":" + str(rec.get("reason"))[:120]
            rec["r13_metrics"] = {
                "metrics": {k: {"value": None, "null_reason": why} for k in R13_METRIC_FIELDS},
                "inputs": r13_metric_inputs(rec), "identity": r13_identity(
                    {k: {"value": None, "null_reason": why} for k in R13_METRIC_FIELDS})}
    anchor = rec.get("path_at_anchor") or {}
    flip = rec.get("path_at_flip") or rec.get("path_at_end") or {}
    path, consistency = reconcile_path(anchor, flip)
    rec["path"] = path
    rec["path_detail"] = {"consistency": consistency,
                          "anchor": anchor, "flip": flip,
                          "force_fallback_requested": bool(force_fallback_requested),
                          "force_fallback_honored": (path == "fallback-large")
                          if force_fallback_requested else None}
    return rec


def red_first_r13():
    """R13 red-first: missing frame_emit / 40ms additive error must raise; all fields pass."""
    good = {"t_decide": 1000.0, "t_kernel": 1150.0, "t_record": 1200.0, "t_ui": 1400.0,
            "frame_emit": 1100.0, "child_cherry": "c1",
            "marks": {"store_post": {"c1": 1200.0}, "commit": {"c1": 1300.0}}}
    checks = []
    g = compute_r13_metrics(dict(good))
    checks.append({"name": "GREEN_r13_all_fields_pass",
                   "ok": g["metrics"]["A_main"]["value"] == 100.0
                         and g["metrics"]["B_render"]["value"] == 300.0
                         and g["metrics"]["D_total"]["value"] == 400.0
                         and g["metrics"]["D_commit"]["value"] == 100.0
                         and g["metrics"]["D_DOM"]["value"] == 100.0
                         and g["metrics"]["D_proj"]["value"] == 200.0
                         and g["metrics"]["D_abort"]["value"] == 150.0,
                   "metrics": {k: v["value"] for k, v in g["metrics"].items()}})
    try:
        assert_r13_metrics({"r13_metrics": g})
        checks.append({"name": "GREEN_r13_identity_pass", "ok": True})
    except AssertionError as exc:
        checks.append({"name": "GREEN_r13_identity_pass", "ok": False, "error": str(exc)[:300]})
    missing = dict(good); missing.pop("frame_emit")
    mg = compute_r13_metrics(missing)
    checks.append({"name": "RED_r13_missing_frame_emit_is_null",
                   "ok": mg["metrics"]["A_main"]["value"] is None
                         and mg["metrics"]["B_render"]["value"] is None
                         and "missing_frame_emit" in (mg["metrics"]["A_main"]["null_reason"] or "")})
    try:
        assert_r13_metrics({"r13_metrics": mg})
        raised = False; txt = None
    except AssertionError as exc:
        raised = True; txt = str(exc)[:400]
    checks.append({"name": "RED_r13_missing_frame_emit_AssertionError", "ok": raised, "assert_text": txt})
    drift = json.loads(json.dumps(g))
    drift["metrics"]["A_main"]["value"] = round(drift["metrics"]["A_main"]["value"] + 40.0, 1)
    try:
        assert_r13_metrics({"r13_metrics": drift})
        raised2 = False; txt2 = None
    except AssertionError as exc:
        raised2 = True; txt2 = str(exc)[:400]
    checks.append({"name": "RED_r13_40ms_additive_error_AssertionError", "ok": raised2, "assert_text": txt2})
    checks.append({"name": "RED_r13_not_tautological",
                   "ok": (r13_identity_ok({"r13_metrics": drift}) is True) is False})
    # path four-way: fallback / iso / empty / unknown are distinct (never mixed)
    fp = classify_path({"fallback_large": 1, "fallback_rows": 24, "panel_root": 1})[0]
    ip = classify_path({"iso_panel": 1, "iso_stage": 1, "panel_root": 1})[0]
    ep = classify_path({"empty": 1, "panel_root": 1})[0]
    up = classify_path({"panel_root": 1})[0]
    checks.append({"name": "GREEN_r13_path_classifier_four_way",
                   "ok": (fp, ip, ep, up) == ("fallback-large", "iso", "empty", "unknown"),
                   "paths": [fp, ip, ep, up]})
    checks.append({"name": "RED_r13_path_not_mixed",
                   "ok": fp != ip and ip != ep and ep != up})
    return {"checks": checks, "all_ok": all(c["ok"] for c in checks)}


def r11_identity(sample):
    """Judge: frame_to_stream+stream_to_store+store_to_commit+commit_to_ui ≈ B_render.

    Tolerance = max(5ms, 2% of B_render). Not evaluable -> ok=False with explicit reason
    (never silently green).
    """
    seg = ((sample or {}).get("r11_segments") or {}).get("segments") or {}
    br = (sample or {}).get("B_render")
    out = {"evaluable": False, "ok": False, "B_render": br, "sum_ms": None,
           "abs_err": None, "tol_ms": None, "reason": None,
           "missing_segments": [k for k in R11_IDENTITY_FIELDS if seg.get(k) is None]}
    if br is None:
        out["reason"] = "missing_B_render"
        return out
    if out["missing_segments"]:
        out["reason"] = "missing_segments:" + ",".join(out["missing_segments"])
        return out
    total = round(sum(float(seg[k]) for k in R11_IDENTITY_FIELDS), 1)
    err = abs(total - float(br))
    tol = max(R11_IDENTITY_ABS_MS, abs(float(br)) * R11_IDENTITY_REL)
    out.update(evaluable=True, sum_ms=total, abs_err=round(err, 1), tol_ms=round(tol, 1),
               ok=bool(err <= tol))
    if not out["ok"]:
        out["reason"] = "identity_exceeds_tolerance"
    return out


def r11_identity_ok(sample):
    return bool(r11_identity(sample).get("ok"))


def assert_r11_identity(sample):
    """Red-first oracle: must raise AssertionError when the identity does not hold."""
    r = r11_identity(sample)
    assert r["ok"], ("R11 identity failed: reason=%s sum_ms=%s B_render=%s abs_err=%s tol_ms=%s"
                     % (r.get("reason"), r.get("sum_ms"), r.get("B_render"),
                        r.get("abs_err"), r.get("tol_ms")))
    return r


def read_frame_emits(log_path=None, tail_bytes=FRAME_TAIL_BYTES):
    """Mine `F20 terminal frame emitted` blocks from a bounded tail of the dev stdout log."""
    path = log_path or FRAME_LOG
    res = {"path": path, "exists": os.path.isfile(path), "bytes_read": 0, "emits": {}}
    if not res["exists"]:
        res["reason"] = "frame_log_missing"
        return res
    try:
        size = os.path.getsize(path)
        n = min(size, tail_bytes)
        with open(path, "rb") as fh:
            fh.seek(size - n)
            text = fh.read(n).decode("utf-8", "replace")
        res["bytes_read"] = n
        res["log_size_bytes"] = size
    except OSError as exc:  # bounded, never raises into the sample
        res["reason"] = "frame_log_read_error:%s" % str(exc)[:160]
        return res
    for block in _FRAME_BLOCK_RE.finditer(text):
        body = block.group(1)
        cm, am = _FRAME_CHILD_RE.search(body), _FRAME_ATMS_RE.search(body)
        if not (cm and am):
            continue
        try:
            at = int(am.group(1))
        except ValueError:
            continue
        res["emits"].setdefault(cm.group(1), []).append(at)
    return res


def pick_frame_emit(emits, cid, t_record):
    """Pick the frame emit closest to t_record (R10 analysis convention)."""
    cand = [x for x in (emits or {}).get(cid) or [] if isinstance(x, int)]
    if not cand:
        return None, "no_frame_emit_in_log_tail"
    if t_record is None:
        return None, "t_record_missing_cannot_match_frame"
    return min(cand, key=lambda x: abs(x - t_record)), None


def pick_frame_emit_r13(emits, cid, t_record, t_decide):
    """R13 picker: anchor at t_record (R10/R11 convention), else fall back to t_decide.

    A_main is mandatory in R13, so a missing t_record must not silently cost the frame
    pairing when a usable anchor exists. Returns (frame_emit|None, reason|None, anchor).
    """
    cand = [x for x in (emits or {}).get(cid) or [] if isinstance(x, int)]
    if not cand:
        return None, "no_frame_emit_in_log_tail", None
    if t_record is not None:
        return min(cand, key=lambda x: abs(x - t_record)), None, "t_record"
    if t_decide is not None:
        return min(cand, key=lambda x: abs(x - t_decide)), None, "t_decide"
    return None, "no_anchor_t_record_or_t_decide", None


def build_identity_check(samples):
    """Top-level identity_check over valid samples (never reports PASS when unevaluable)."""
    rows = []
    for s in samples or []:
        if s.get("status") != "OK":
            continue
        r = dict(s.get("r11_identity") or r11_identity(s))
        r["idx"] = s.get("idx")
        r["child_cherry"] = s.get("child_cherry")
        rows.append(r)
    evaluated = [r for r in rows if r.get("evaluable")]
    errs = [r["abs_err"] for r in evaluated if isinstance(r.get("abs_err"), (int, float))]
    return {
        "fields": list(R11_IDENTITY_FIELDS),
        "tolerance": {"abs_ms": R11_IDENTITY_ABS_MS, "rel": R11_IDENTITY_REL},
        "n_valid_samples": len(rows),
        "n_evaluated": len(evaluated),
        "n_failed": sum(1 for r in evaluated if not r.get("ok")),
        "n_unevaluable": len(rows) - len(evaluated),
        "max_abs_err": max(errs) if errs else None,
        "ok": bool(rows) and len(evaluated) == len(rows) and all(r.get("ok") for r in evaluated),
        "evaluable": bool(rows) and len(evaluated) == len(rows),
        "samples": rows,
    }


def route_ok(route, expected):
    """H6 route probe judgment (pure; red-first testable)."""
    return isinstance(route, str) and route == expected


def now_ms():
    return int(time.time() * 1000)


def iso_to_ms(s):
    try:
        return int(datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)
    except Exception:
        try:
            return int(datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000)
        except Exception:
            return None


def classify(ms):
    if ms is None:
        return "UNDECIDABLE"
    if ms < PASS_MS:
        return "PASS"
    if ms < DEFECT_MS:
        return "OBSERVABLE"
    return "DEFECT"


def judge(rec_fields):
    sc = {"kernel": rec_fields.get("t_kernel") is not None,
          "guard": rec_fields.get("t_record") is not None,
          "ui": bool(rec_fields.get("observer_hits", 0) > 0) and rec_fields.get("t_ui") is not None,
          "clock_ok": rec_fields.get("clock_skew_ms") is not None and abs(rec_fields["clock_skew_ms"]) < 1500}
    d = rec_fields.get("deltas") or {}
    out = {"selfcheck": sc, "deltas_ms": d}
    if not sc["kernel"]:
        out.update(verdict="UNDECIDABLE", reason="kernel_face_not_established"); return out
    if not sc["guard"]:
        out.update(verdict="UNDECIDABLE", reason="guard_face_not_established"); return out
    if not sc["ui"]:
        out.update(verdict="UNDECIDABLE", reason="ui_observation_not_established"); return out
    if not sc["clock_ok"]:
        out.update(verdict="UNDECIDABLE", reason="clock_skew_or_unverified"); return out
    total = classify(d.get("D_total_kernel"))  # legacy N13 indicator (kernel->ui)
    out["classes"] = {k: classify(d.get(k)) for k in ("D_record", "D_proj", "D_total_kernel")}
    out["classes_full"] = {k: classify(d.get(k)) for k in
                           ("D_click", "D_abort", "D_total_click", "D_total_click_deep") if d.get(k) is not None}
    if total == "DEFECT":
        out.update(verdict="DEFECT", reason="kernel_to_ui_ge_1s_N13"); return out
    if any(c == "OBSERVABLE" for c in out["classes"].values()):
        out.update(verdict="OBSERVABLE", reason="lag_in_300ms_1s_must_surface"); return out
    out.update(verdict="PASS", reason="all_lags_below_300ms"); return out


# ---------------------------------------------------------------- prompts
def prompt_for(tier, nonce):
    n = nonce
    if tier in ("single", "chain", "reload", "tool-in-flight"):
        return ("""请严格按以下步骤真实调用工具（不要只描述，不要自己执行 ping）：\n"""
                """1) 立即用 task 工具，subagent_type=general，description=\"F02S-%s\"，prompt 设为：\n"""
                """『请执行 bash 命令 ping -n 120 127.0.0.1，完成后只回复 OK-S-%s。立刻执行。』\n"""
                """2) 收到 task 返回后一句话汇报，结束。\nnonce=%s""") % (n, n, n)
    if tier == "parent":
        return ("""请严格按以下步骤真实调用工具（不要只描述，不要自己执行命令）：\n"""
                """1) 立即用 task 工具，subagent_type=general，description=\"F02P-%s\"，prompt 设为：\n"""
                """『你是中间代理。请立即并行发起两个 task 调用（subagent_type=general，description 分别 F02P1-%s / F02P2-%s），"""
                """prompt 分别为：\"请执行 bash 命令 ping -n 150 127.0.0.1，完成后只回复 OK-P1-%s\"、\"请执行 bash 命令 ping -n 150 127.0.0.1，完成后只回复 OK-P2-%s\"。然后等待两个子代理都返回并汇报。』\n"""
                """2) 收到 task 返回后一句话汇报，结束。\nnonce=%s""") % (n, n, n, n, n, n)
    if tier == "deep":
        return ("""请严格按以下步骤真实调用工具（不要只描述，不要自己执行命令）：\n"""
                """1) 立即用 task 工具，subagent_type=general，description=F02D1-%s，prompt 设为下面【A】的内容：\n"""
                """【A】\n"""
                """你是二级中间代理。请立即用 task 工具（subagent_type=general，description=F02D2-%s）发起一个子任务，其 prompt 设为下面【B】的内容：\n"""
                """【B】\n"""
                """你是三级中间代理。请立即用 task 工具（subagent_type=general，description=F02D3-%s）发起一个子任务，其 prompt 设为：执行 bash 命令 ping -n 180 127.0.0.1，完成后只回复 OK-D3-%s。立刻执行。\n"""
                """【B 结束】\n"""
                """等待该子任务返回后，你自己执行 bash 命令 ping -n 180 127.0.0.1，完成后汇报。\n"""
                """【A 结束】\n"""
                """2) 收到 task 返回后一句话汇报，结束。\nnonce=%s""") % (n, n, n, n, n)
    if tier == "long-tail":
        return ("""请严格按以下步骤真实调用工具（不要只描述，不要自己执行命令）：\n"""
                """1) 立即用 task 工具，subagent_type=general，description=F02L1-%s，prompt 设为下面【A】的内容：\n"""
                """【A】\n"""
                """你是二级中间代理(P)。请立即用 task 工具（subagent_type=general，description=F02L2-%s）发起一个子任务，其 prompt 设为下面【B】的内容：\n"""
                """【B】\n"""
                """你是三级中间代理(C)。请立即用 task 工具（subagent_type=general，description=F02L3-%s）发起一个子任务，其 prompt 设为下面【C】的内容：\n"""
                """【C】\n"""
                """你是四级中间代理(D)。请立即用 task 工具（subagent_type=general，description=F02L4-%s）发起一个子任务，其 prompt 设为：执行 bash 命令 ping -n 180 127.0.0.1，完成后只回复 OK-L5-%s。立刻执行。\n"""
                """【C 结束】\n"""
                """等待该子任务返回后，你自己执行 bash 命令 ping -n 60 127.0.0.1，完成后汇报。\n"""
                """【B 结束】\n"""
                """等待该子任务返回后，你自己执行 bash 命令 ping -n 60 127.0.0.1，完成后汇报。\n"""
                """【A 结束】\n"""
                """2) 收到 task 返回后一句话汇报，结束。\nnonce=%s""") % (n, n, n, n, n, n)
    if tier == "multi-session":
        return ("""请严格按以下步骤真实调用工具（不要只描述，不要自己执行 ping）：\n"""
                """1) 立即用 task 工具，subagent_type=general，description=\"F02M-%s\"，prompt 设为：\n"""
                """『请执行 bash 命令 ping -n 180 127.0.0.1，完成后只回复 OK-M-%s。立刻执行。』\n"""
                """2) 收到 task 返回后一句话汇报，结束。\nnonce=%s""") % (n, n, n)
    return "nonce=%s" % n


# R17-RERUN-V4: RETIRED from the KPI path. This DOM `b.click()` (isTrusted=false synthetic
# click) is a methodology error. It is DEFINED FOR CONTRAST ONLY and MUST NOT be called on
# any KPI / user path. The KPI send action goes through `hardened_send_real()` ->
# `rp.real_click()` (CDP trusted pointer). `SEND_BTN_JS` is kept as a deprecated alias only
# so any stale importer still resolves; treat it as contrast-only (counts_for_user_path=False).
SEND_BTN_JS_CONTRAST_ONLY = r"""(()=>{const b=Array.from(document.querySelectorAll('button')).find(x=>/send|发送/i.test((x.getAttribute('aria-label')||'')+' '+String(x.className||'')+' '+(x.getAttribute('data-testid')||'')));if(!b)return {ok:false};const d=!!b.disabled;b.click();return {ok:true,disabled:d};})()"""
SEND_BTN_JS = SEND_BTN_JS_CONTRAST_ONLY  # DEPRECATED contrast-only alias (never KPI)


# R17-RERUN-V4: setup-only step. Sets the composer text via the native value setter (syncs
# React) and marks the resolved send control with a stable selector. It DOES NOT click; the
# KPI send action is performed by `hardened_send_real()` -> `rp.real_click()` (CDP trusted
# pointer). `reason == 'send_ready'` means the marker is installed and a real click is due.
HARDENED_SEND_SETUP_JS = r"""(()=>{const text=%s;const ts=[...document.querySelectorAll('textarea')];const t=ts.find(x=>!x.disabled&&!x.readOnly)||ts[0];if(!t)return {ok:false,reason:'no_textarea'};t.focus();const d=Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value');d.set.call(t,'');t.dispatchEvent(new Event('input',{bubbles:true}));d.set.call(t,text);t.dispatchEvent(new Event('input',{bubbles:true}));let s=document.querySelector('i.icon-ic_send')||document.querySelector('button[data-testid*="send" i]')||document.querySelector('[aria-label="Send"]');if(!s)return {ok:true,sent:false,reason:'no_send_control',len:t.value.length};let btn=(s.closest&&s.closest('button'))||s;if(btn.getAttribute('aria-disabled')==='true')return {ok:true,sent:false,reason:'send_disabled',len:t.value.length};document.querySelectorAll('[data-r17-send="1"]').forEach(e=>e.removeAttribute('data-r17-send'));btn.setAttribute('data-r17-send','1');return {ok:true,sent:false,reason:'send_ready',len:t.value.length};})()"""


async def inject_robust(cdp, text):
    last = {"ok": False}
    for attempt in range(2):
        try:
            focus = await cdp.eval(L.FOCUS_CLEAR_JS, timeout=25) or {}
            if not focus.get("ok"):
                last = {"ok": False, "focus": focus, "attempt": attempt}
                await asyncio.sleep(1.5); continue
            await cdp.cmd("Input.insertText", {"text": text}, timeout=25.0)
            await asyncio.sleep(0.25)
            before = await cdp.eval(L.C.COMPOSER_STATE_JS, timeout=25) or {}
            for kind, extra in (
                ("rawKeyDown", {"text": "\r", "unmodifiedText": "\r"}),
                ("char", {"text": "\r", "unmodifiedText": "\r"}),
                ("keyUp", {}),
            ):
                params = {"type": kind, "key": "Enter", "code": "Enter",
                          "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13}
                params.update(extra)
                await cdp.cmd("Input.dispatchKeyEvent", params, timeout=25.0)
            await asyncio.sleep(0.6)
            try:
                after = await cdp.eval(L.C.COMPOSER_STATE_JS, timeout=25) or {}
            except Exception:
                after = {}
            r = {"ok": after.get("value_empty") is not False, "focus": focus, "before": before, "after": after, "attempt": attempt}
            if r.get("ok"):
                return r
            # Fallback (R17-CLEAN2, W3-R3 D-T2 class): after a pre-boot reload React state can
            # be out of sync, so the synthetic Enter is swallowed (value stays non-empty).
            # R17-RERUN-V4: re-set the text via the native value setter (syncs React) and send
            # with a REAL CDP trusted pointer on the send control (never DOM `.click()`).
            # Harness-only; product untouched.
            try:
                hard = await hardened_send_real(cdp, text)
            except Exception as exc:
                hard = {"ok": False, "error": "hardened_exc:%s" % str(exc)[:120]}
            await asyncio.sleep(0.8)
            try:
                after2 = await cdp.eval(L.C.COMPOSER_STATE_JS, timeout=25) or {}
            except Exception:
                after2 = {}
            r2 = {"ok": after2.get("value_empty") is not False, "focus": focus, "before": before,
                  "after": after2, "attempt": attempt, "hardened": hard}
            if r2.get("ok"):
                return r2
            last = r2
        except Exception as exc:
            last = {"ok": False, "error": "inject_exc:%s" % str(exc)[:120], "attempt": attempt}
        await asyncio.sleep(1.5)
    # fallback: verify in kernel whether the text actually landed
    try:
        if L.find_nonce_sessions("F02", now_ms() - 60000).get("found"):
            last["kernel_nonce_found"] = True
    except Exception:
        pass
    return last


# ================================================= R17-RERUN-V4 leaf P inject (robust)
# Split the injection into attributable phases so a stall is NOT silently attributed to the
# whole `inject_prompt` step, and so a submit attempt is NEVER re-issued:
#   phase "focus"  -> composer focus + clear            (recoverable, bounded retry)
#   phase "type"   -> Input.insertText + composer read   (recoverable, bounded retry)
#   phase "submit" -> trusted Enter (fallback: hardened_send_real) -- ONE attempt only
# The per-phase wall is bounded AND clamped by a phase deadline, so the pre-phases can never
# eat the budget reserved for the submit phase.
#
# Timeout calibration (LIVE measurement 2026-11-22, dev-70, n=12 healthy-path samples;
# see `_harness/measure_inject_timings.json`):
#   focus      p50 10.2ms / p95 12.2ms / max 13.0ms   -> wall 5s  (= max x 385)
#   insertText p50 27.2ms / p95 39.5ms / max 42.2ms   -> wall 5s  (= max x 118)
#   readback   p50  5.3ms / p95 54.0ms / max 108.8ms  -> wall 5s  (= max x 46; the readback
#                                                        face rides the renderer)
#   enter(x3)  p50 17.4ms / p95 26.5ms / max 32.4ms   -> wall 5s  (= max x 154)
# Floor rule: wall = max(measured_max x 3, floor). The floors are deliberately set at 5s
# (not at the sub-second max x 3) because the failure regime is a MULTI-SECOND CDP stall, not
# handler cost: in N21V7 two cases hit 3x `timeout_3.0s` on focus/type (a 3s floor was too
# tight to retry through a transient stall). 5s still keeps the phase deadline bounded by
# INJ_TOTAL_WALL_S. The outer `_step` wall is INJ_TOTAL_WALL_S + 6.
INJ_FOCUS_TIMEOUT_S = float(os.environ.get("R17_INJ_FOCUS_TIMEOUT_S", "5"))
INJ_TYPE_TIMEOUT_S = float(os.environ.get("R17_INJ_TYPE_TIMEOUT_S", "5"))
INJ_READ_TIMEOUT_S = float(os.environ.get("R17_INJ_READ_TIMEOUT_S", "5"))
INJ_SUBMIT_TIMEOUT_S = float(os.environ.get("R17_INJ_SUBMIT_TIMEOUT_S", "5"))
INJ_PRE_RETRIES = max(0, int(os.environ.get("R17_INJ_PRE_RETRIES", "2")))
INJ_TOTAL_WALL_S = float(os.environ.get("R17_INJ_TOTAL_WALL_S", "20"))
INJ_SUBMIT_RESERVE_S = float(os.environ.get("R17_INJ_SUBMIT_RESERVE_S", "6"))
# YIELD-V4: bounded CDP liveness precheck. A stalled renderer main thread makes
# `cdp.eval` hang the full per-phase timeout on every attempt (~14s for 3x focus).
# A cheap `eval("1")` first fails fast (~2x timeout) and attributes the stall to
# the CDP/renderer instead of burning the whole pre-submit budget. It is PRE-SUBMIT,
# so the single-submit / no-resend guarantee is untouched.
INJ_PRECHECK_TIMEOUT_S = float(os.environ.get("R17_INJ_PRECHECK_TIMEOUT_S", "3"))


def _inj_kind(exc):
    low = ("%s:%s" % (type(exc).__name__, str(exc)[:160])).lower()
    if any(t in low for t in ("cdp", "websocket", "handshake", "connect", "socket",
                              "ws ", "econn", "ws closed")):
        return "cdp_error"
    return "dom_error"


async def _inj_timed(label, coro_factory, timeout):
    """Run ONE inject sub-call with a wall + wall-clock; never raises."""
    t0 = time.monotonic()
    wall = max(0.01, float(timeout))  # keep sub-second walls testable; prod passes >=5s
    try:
        res = await asyncio.wait_for(coro_factory(), timeout=wall)
        return {"step": label, "ok": True, "kind": None, "err": None,
                "elapsed_ms": round((time.monotonic() - t0) * 1000, 1), "res": res}
    except asyncio.TimeoutError:
        return {"step": label, "ok": False, "kind": "step_timeout",
                "err": "timeout_%ss" % round(wall, 2),
                "elapsed_ms": round((time.monotonic() - t0) * 1000, 1), "res": None}
    except Exception as exc:  # noqa: BLE001
        return {"step": label, "ok": False, "kind": _inj_kind(exc),
                "err": "%s:%s" % (type(exc).__name__, str(exc)[:160]),
                "elapsed_ms": round((time.monotonic() - t0) * 1000, 1), "res": None}


async def inject_robust_v4(cdp, text, recorder=None, state=None, total_wall_s=None):
    """Phased, attributable injection on the REAL UI path (no DOM synthetic click, no sleep loop).

    Returns `{ok, submitted, phase, steps, ...}`. `submitted` becomes True the moment a submit
    action is dispatched; the caller MUST NOT re-inject when `submitted` is True (that would
    open a second run). `state` is updated in place so a caller that catches a step timeout
    can still tell whether a submit had already been attempted.
    """
    steps = []
    state = state if isinstance(state, dict) else {}
    state.setdefault("phase", "focus")
    state.setdefault("submitted", False)
    total_wall = float(total_wall_s if total_wall_s is not None else INJ_TOTAL_WALL_S)
    deadline = time.monotonic() + total_wall
    pre_deadline = deadline - INJ_SUBMIT_RESERVE_S
    want_len = len(text or "")

    def _keep(ev):
        slim = {k: v for k, v in ev.items() if k != "res"}
        steps.append(slim)
        if recorder is not None:
            recorder.append(dict(slim))
        return ev

    def _left():
        return max(0.0, pre_deadline - time.monotonic())

    # ---- phase 0 (YIELD-V4): bounded CDP liveness precheck (fail fast on a stalled
    # renderer instead of burning 3x the per-phase focus timeout). PRE-SUBMIT only.
    pre = _keep(await _inj_timed(
        "inject_pre_liveness",
        lambda: cdp.eval("1", timeout=INJ_PRECHECK_TIMEOUT_S),
        INJ_PRECHECK_TIMEOUT_S))
    if not pre["ok"]:
        # YIELD3: a read-only liveness stall is usually a stale page WS, not a dead renderer.
        # Let a reconnect-capable cdp (stop_pilot `_ReconnectingCdp`) reseed + reconnect OUTSIDE
        # this phase's short wall (a 3s wait_for would cancel a multi-second reconnect). This is
        # PRE-SUBMIT and read-only, so the single-submit / no-resend guarantee is untouched.
        _pr = getattr(cdp, "proactive_reconnect", None)
        if _pr is not None:
            try:
                await asyncio.wait_for(_pr(), timeout=8.0)
            except Exception:  # noqa: BLE001
                pass
        await asyncio.sleep(0.5)  # one bounded settle, then one retry
        pre2 = _keep(await _inj_timed(
            "inject_pre_liveness_retry",
            lambda: cdp.eval("1", timeout=INJ_PRECHECK_TIMEOUT_S),
            INJ_PRECHECK_TIMEOUT_S))
        if not pre2["ok"]:
            state["phase"] = "precheck_stall"
            return {"ok": False, "submitted": False, "phase": "precheck_stall",
                    "steps": steps, "reason": "cdp_liveness_stall"}

    # ---- phase 1: focus + clear (recoverable)
    focus_ok = False
    for attempt in range(INJ_PRE_RETRIES + 1):
        left = _left()
        if left <= 1.0:
            break
        ev = _keep(await _inj_timed(
            "inject_pre_focus",
            lambda: cdp.eval(L.FOCUS_CLEAR_JS, timeout=INJ_FOCUS_TIMEOUT_S),
            min(INJ_FOCUS_TIMEOUT_S, left)))
        ev["attempt"] = attempt
        res = ev.get("res") or {}
        focus_ok = bool(ev["ok"] and res.get("ok")
                        and not res.get("disabled") and not res.get("readOnly"))
        if focus_ok:
            break
    if not focus_ok:
        state["phase"] = "focus"
        return {"ok": False, "submitted": False, "phase": "focus", "steps": steps,
                "reason": "focus_not_established"}

    # ---- phase 2: type + readback (recoverable; re-focus+clear before each retry)
    typed = False
    for attempt in range(INJ_PRE_RETRIES + 1):
        left = _left()
        if left <= 1.0:
            break
        ev = _keep(await _inj_timed(
            "inject_pre_type",
            lambda: cdp.cmd("Input.insertText", {"text": text}, timeout=INJ_TYPE_TIMEOUT_S),
            min(INJ_TYPE_TIMEOUT_S, left)))
        ev["attempt"] = attempt
        if not ev["ok"]:
            await _inj_timed(
                "inject_pre_refocus",
                lambda: cdp.eval(L.FOCUS_CLEAR_JS, timeout=INJ_FOCUS_TIMEOUT_S),
                max(1.0, min(INJ_FOCUS_TIMEOUT_S, _left())))
            continue
        left = _left()
        rb = _keep(await _inj_timed(
            "inject_pre_read",
            lambda: cdp.eval(L.C.COMPOSER_STATE_JS, timeout=INJ_READ_TIMEOUT_S),
            max(1.0, min(INJ_READ_TIMEOUT_S, left if left > 1.0 else 1.0))))
        rb["attempt"] = attempt
        val_len = (rb.get("res") or {}).get("value_len")
        ev["composer_len"] = val_len
        if rb["ok"] and isinstance(val_len, int) and val_len >= int(want_len * 0.98):
            typed = True
            break
        # read lag or partial insert: clear, then retry the insert (still pre-submit)
        await _inj_timed(
            "inject_pre_refocus",
            lambda: cdp.eval(L.FOCUS_CLEAR_JS, timeout=INJ_FOCUS_TIMEOUT_S),
            max(1.0, min(INJ_FOCUS_TIMEOUT_S, _left())))
    if not typed:
        state["phase"] = "type"
        return {"ok": False, "submitted": False, "phase": "type", "steps": steps,
                "reason": "text_not_typed"}

    # ---- phase 3: submit (SINGLE attempt; state.submitted is set BEFORE dispatching)
    state["phase"] = "submit"
    state["submitted"] = True
    before = _keep(await _inj_timed(
        "inject_pre_submit_read",
        lambda: cdp.eval(L.C.COMPOSER_STATE_JS, timeout=INJ_READ_TIMEOUT_S),
        min(INJ_READ_TIMEOUT_S, max(1.0, deadline - time.monotonic()))))

    async def _enter():
        for kind, extra in (
            ("rawKeyDown", {"text": "\r", "unmodifiedText": "\r"}),
            ("char", {"text": "\r", "unmodifiedText": "\r"}),
            ("keyUp", {}),
        ):
            params = {"type": kind, "key": "Enter", "code": "Enter",
                      "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13}
            params.update(extra)
            await cdp.cmd("Input.dispatchKeyEvent", params, timeout=INJ_SUBMIT_TIMEOUT_S)

    ent = _keep(await _inj_timed("inject_submit", _enter,
                                 min(INJ_SUBMIT_TIMEOUT_S,
                                     max(1.0, deadline - time.monotonic()))))
    await asyncio.sleep(0.6)  # bounded settle for the value readback (not a poll loop)
    after = _keep(await _inj_timed(
        "inject_post_read",
        lambda: cdp.eval(L.C.COMPOSER_STATE_JS, timeout=INJ_READ_TIMEOUT_S),
        min(INJ_READ_TIMEOUT_S, max(1.0, deadline - time.monotonic()))))
    after_res = after.get("res") or {}
    ok = bool(after["ok"] and after_res.get("value_empty") is not False)

    hardened = None
    if not ok:
        # Trusted-pointer fallback (native setter + CDP pointer on the send control). It is
        # still a SINGLE submit attempt: if the Enter had already landed, the composer is
        # empty and `hardened_send_real` reports no_send_control (harmless, no second run).
        try:
            hardened = await hardened_send_real(cdp, text)
        except Exception as exc:  # noqa: BLE001
            hardened = {"ok": False, "error": "hardened_exc:%s" % str(exc)[:140]}
        await asyncio.sleep(0.8)
        after2 = _keep(await _inj_timed(
            "inject_post_read2",
            lambda: cdp.eval(L.C.COMPOSER_STATE_JS, timeout=INJ_READ_TIMEOUT_S),
            min(INJ_READ_TIMEOUT_S, max(1.0, deadline + 2.0 - time.monotonic()))))
        after_res2 = after2.get("res") or {}
        ok = bool(after2["ok"] and after_res2.get("value_empty") is not False)
    state["phase"] = "done"
    return {"ok": ok, "submitted": True, "phase": "done", "steps": steps,
            "before": before.get("res"), "after": after_res,
            "enter": ent, "hardened": hardened,
            "elapsed_ms": round(sum(float(s.get("elapsed_ms") or 0) for s in steps), 1)}


# ---------------------------------------------------------------- DB collectors
def in_flight_ok(tools):
    """True iff >=1 tool part is running/pending. Pure (red-first testable)."""
    return len([t for t in (tools or []) if (t or {}).get("status") in ("running", "pending")]) >= 1


def isolation_ok(target_status_after, other_status_after):
    """Abort target left busy, isolated other root still busy."""
    return other_status_after == "busy" and target_status_after != "busy"


def long_tail_depth_ok(busy_levels, need=LONG_TAIL_MIN_BUSY_LEVELS):
    return int(busy_levels or 0) >= int(need)


def read_in_flight_tools(sid, want=40):
    """Read-only: tool parts on target session with status running/pending (in-flight evidence)."""
    out = []
    if KERNEL_BACKEND == "prokaryon":
        # no `part` table; no fabricated in-flight claim (tier is not used on this backend)
        return out
    if not os.path.isfile(KDB) or not sid:
        return out
    con = sqlite3.connect("file:%s?mode=ro" % KDB.replace("\\", "/"), uri=True)
    try:
        rows = list(con.execute(
            "SELECT id,data FROM part WHERE session_id=? ORDER BY rowid DESC LIMIT ?", (sid, want)))
    finally:
        con.close()
    for pid, data in rows:
        try:
            j = json.loads(data)
        except Exception:
            continue
        if j.get("type") != "tool":
            continue
        stt = (j.get("state") or {}).get("status")
        if stt:
            out.append({"partId": pid, "tool": j.get("tool"), "status": stt,
                        "callId": ((j.get("state") or {}).get("input") or {}).get("description")})
    return out


def read_t_kernel(sid, want=12):
    """Kernel stop anchor for one session.

    opencode: newest completed/aborted assistant message `time.completed`.
    prokaryon: `session.terminal` event `appended_at_ms` (truth DB, authoritative) after
    polling `GET /session/:id`; falls back to the newest `message.assistant.created_at_ms`
    only when the session has not reached terminal yet — every return carries an explicit
    source (never a fabricated timestamp).
    """
    if KERNEL_BACKEND == "prokaryon":
        ms, reason, src = L.truth_db_terminal_ms(sid)
        if ms is not None:
            return ms, {"source": src, "reason": reason}
        st = L.kernel_map_status(sid)
        if st == "absent":
            return None, "session_absent"
        ams, asrc = L.truth_db_last_assistant_ms(sid)
        if ams is not None:
            return None, "terminal_pending(state=%s);last_assistant=%s" % (st, asrc)
        return None, "terminal_pending(state=%s);%s" % (st, src)
    if not os.path.isfile(KDB):
        return None, "db_missing"
    con = sqlite3.connect("file:%s?mode=ro" % KDB.replace("\\", "/"), uri=True)
    try:
        rows = list(con.execute("SELECT id,data FROM message WHERE session_id=? ORDER BY rowid DESC LIMIT ?", (sid, want)))
    finally:
        con.close()
    aborted = None; latest_completed = None
    for mid, data in rows:
        j = json.loads(data)
        t = j.get("time") or {}
        comp = t.get("completed")
        err = j.get("error")
        if j.get("role") == "assistant":
            if comp and latest_completed is None:
                latest_completed = (comp, mid, err)
            if comp and isinstance(err, dict) and err.get("name") == "MessageAbortedError" and aborted is None:
                aborted = (comp, mid, err)
    if aborted:
        return aborted[0], {"source": "message.aborted", "msg": aborted[1]}
    if latest_completed:
        return latest_completed[0], {"source": "message.completed", "msg": latest_completed[1], "error": latest_completed[2]}
    return None, "no_completed_assistant_message"


def _terminal_candidates(rows):
    cand = []
    for row in rows:
        pid, data = row[0], row[-1]
        try:
            j = json.loads(data)
        except Exception:
            continue
        md = ((j.get("state") or {}).get("metadata") or {})
        term = ((md.get("cancelReason") or {}).get("terminal") or {})
        conf = term.get("confirmedAt")
        if conf:
            cand.append({"part": pid, "sessionId": (md.get("cancelReason") or {}).get("sessionId"),
                         "confirmedAt": conf, "frameId": term.get("frameId"),
                         "actor": term.get("actor"), "cause": term.get("cause")})
    return cand


def _pick_candidate(cand, target_sid, want_frame):
    if not cand:
        return None, None, "no_terminal_record"
    if want_frame:
        for c in cand:
            if c["frameId"] == want_frame:
                return iso_to_ms(c["confirmedAt"]), c, "matched_frame"
    for c in cand:
        if c["sessionId"] == target_sid:
            return iso_to_ms(c["confirmedAt"]), c, "matched_session"
    return iso_to_ms(cand[-1]["confirmedAt"]), cand[-1], "fallback_last"


def read_t_record_anywhere(target_sid, want_frame=None):
    if KERNEL_BACKEND == "prokaryon":
        # The M13 terminal record (`cancelReason.terminal`) lives in the opencode `part`
        # table only; the prokaryon truth DB has no such table. Explicit absence, no fake.
        return None, None, "no_terminal_record_table:prokaryon_truth_db"
    if not os.path.isfile(KDB):
        return None, None, "db_missing"
    row = L.db_session_row(target_sid) or {}
    parent = row.get("parent_id")
    con = sqlite3.connect("file:%s?mode=ro" % KDB.replace("\\", "/"), uri=True)
    try:
        if parent:
            rows = list(con.execute("SELECT id, session_id, data FROM part WHERE session_id=? AND data LIKE ?",
                                    (parent, "%" + target_sid + "%")))
            cands = _terminal_candidates(rows)
            if cands:
                t, info, src = _pick_candidate(cands, target_sid, want_frame)
                return t, info, "parent_session:" + str(src)
        if want_frame:
            rows = list(con.execute("SELECT id, session_id, data FROM part WHERE data LIKE ? LIMIT 100",
                                    ("%" + want_frame + "%",)))
            cands = _terminal_candidates(rows)
            if cands:
                t, info, src = _pick_candidate(cands, target_sid, want_frame)
                return t, info, "frame_scan:" + str(src)
    finally:
        con.close()
    return None, None, "no_terminal_record_anywhere"


def count_terminal_records(parent_sid, target_sid):
    if KERNEL_BACKEND == "prokaryon":
        # unknown (not 0): there is no terminal-record store on the prokaryon truth DB
        return None
    if not os.path.isfile(KDB):
        return None
    con = sqlite3.connect("file:%s?mode=ro" % KDB.replace("\\", "/"), uri=True)
    try:
        rows = list(con.execute("SELECT id,data FROM part WHERE session_id=? AND data LIKE ?", (parent_sid, "%" + target_sid + "%")))
    finally:
        con.close()
    frames = set()
    for pid, data in rows:
        j = json.loads(data)
        md = ((j.get("state") or {}).get("metadata") or {})
        term = ((md.get("cancelReason") or {}).get("terminal") or {})
        if term.get("confirmedAt"):
            frames.add(term.get("frameId") or pid)
    return len(frames)


# ---------------------------------------------------------------- node anchors
# iso path renders `data-cluster-node` (ClusterTreeCanvas.tsx:234); the >160 fallback
# row window renders `data-cluster-render-node` (ClusterTreeArchive.tsx:55 ->
# ClusterTreeNode.tsx:149). R13 must measure both paths, so anchors are attribute-agnostic.
NODE_ATTRS = ("data-cluster-node", "data-cluster-render-node")


def node_selector(cid):
    return ",".join('[%s="%s"]' % (a, cid) for a in NODE_ATTRS)


def node_hits_js(cid):
    return "(()=>document.querySelectorAll(%s).length)()" % json.dumps(node_selector(cid))


def node_click_js(cid):
    # R17-RERUN-V4: RETIRED from the KPI path (DOM `.click()` == isTrusted=false). Contrast
    # only; KPI node selection goes through `node_select_real()` -> `rp.real_click()`.
    return "(()=>{const el=document.querySelector(%s);if(!el)return false;el.click();return true;})()" % json.dumps(node_selector(cid))


def node_anchor_js(cid):
    return ("(()=>{const id=%s;const r={};"
            "for(const a of ['data-cluster-node','data-cluster-render-node'])"
            "{r[a]=document.querySelectorAll('['+a+'=\"'+id+'\"]').length;}"
            "return r;})()" % json.dumps(cid))


def state_at_anchor_js(cid):
    return ("(()=>{const e=document.querySelector(%s);if(!e)return {present:false};"
            "return {present:true,anchor:e.hasAttribute('data-cluster-node')?'data-cluster-node':'data-cluster-render-node',"
            "state:e.getAttribute('data-cluster-state')||e.getAttribute('data-state'),"
            "term:e.getAttribute('data-cluster-terminated'),activity:e.getAttribute('data-node-activity')};})()"
            % json.dumps(node_selector(cid)))


# R17-RERUN-V4 leaf ORACLE: read-only root DOM state evidence (root node + label chrome).
# Used to attribute a missing flip honestly: if the root never expresses any terminal value,
# the sample stays UNDECIDABLE(root_dom_no_flip) and this trail is the proof.
_R17_ROOT_DOM_TRAIL = r"""(()=>{const id=%s;
 const el=document.querySelector('[data-cluster-node="'+id+'"],[data-cluster-render-node="'+id+'"]');
 const lab=document.querySelector('[data-cluster-label="'+id+'"]');
 const out={present:!!el,present_label:!!lab,id:id,
   nodes:document.querySelectorAll('[data-cluster-node]').length,
   labels:document.querySelectorAll('[data-cluster-label]').length,
   t_page:performance.timeOrigin+performance.now()};
 if(el){out.state=el.getAttribute('data-cluster-state')||el.getAttribute('data-state')||null;
   out.terminated=el.getAttribute('data-cluster-terminated');
   out.activity=el.getAttribute('data-node-activity');
   out.node_terminal=el.getAttribute('data-cluster-node-terminal');
   out.run_id=el.getAttribute('data-run-id');
   out.depth=el.getAttribute('data-cluster-depth');}
 if(lab){out.label_node_terminal=lab.getAttribute('data-cluster-node-terminal');}
 return out;})()"""


def root_dom_trail_js(cid):
    return _R17_ROOT_DOM_TRAIL % json.dumps(cid)


# ---------------------------------------------------------------- UI JS
# ---------------------------------------------------------------- root terminal flip policy
# R17-RERUN-V4 leaf ORACLE (2026-11-22): the flip criterion is a *single* policy table here,
# compiled into the in-page observer (FLIP_JS) and mirrored by flip_py() for offline
# red-first fixtures. Evidence (runs/ORACLE_DIAG/ORACLE_DIAG.md) shows the cluster ROOT only
# ever expresses a terminal state through:
#     data-cluster-state      in {cancelled, failed}          (ClusterTreeCanvas.tsx:376/182)
#     data-cluster-terminated == 'true'                      (derived from failed/cancelled, clusterTree.ts:185)
#     data-node-activity      == 'terminal'                  (f02/f39 projection, state.ts:175)
#     data-cluster-node-terminal in {cancelled, failed}      (LabelLayer.tsx:81/100, terminal fact)
# `completed` / `succeeded` are NOT terminal for stop purposes (a generic success must never
# count as a stop flip -- that would be a false positive on any normal completion).
FLIP_POLICY = {
    "states_terminal": ["cancelled", "failed"],
    "activity_terminal": ["terminal"],
    "node_terminal_facts": ["cancelled", "failed"],
    "count_terminated_true": True,
    "never_terminal": ["succeeded", "running", "completed", "waiting_children", "idle", "unknown"],
}


def _flip_js(policy=None):
    p = policy or FLIP_POLICY
    return ("(function(a){"
            "var s=String((a&&a.state)||'');"
            "var tr=(a&&a.terminated);"
            "var act=String((a&&a.activity)||'');"
            "var nt=String((a&&a.node_terminal)||'');"
            "if(%s.indexOf(s)>=0)return 'state:'+s;"
            "if(%s&&tr==='true')return 'terminated:true';"
            "if(%s.indexOf(act)>=0)return 'activity:'+act;"
            "if(%s.indexOf(nt)>=0)return 'node_terminal:'+nt;"
            "return null;})"
            % (json.dumps(p["states_terminal"]),
               "true" if p.get("count_terminated_true") else "false",
               json.dumps(p["activity_terminal"]),
               json.dumps(p["node_terminal_facts"])))


FLIP_JS = _flip_js()


def flip_py(attrs, policy=None):
    """Python twin of FLIP_JS (same priority order). Used ONLY by offline red-first."""
    p = policy or FLIP_POLICY
    a = attrs or {}
    s = str(a.get("state") or "")
    if s in p["states_terminal"]:
        return "state:" + s
    if p.get("count_terminated_true") and str(a.get("terminated") or "") == "true":
        return "terminated:true"
    act = str(a.get("activity") or "")
    if act in p["activity_terminal"]:
        return "activity:" + act
    nt = str(a.get("node_terminal") or "")
    if nt in p["node_terminal_facts"]:
        return "node_terminal:" + nt
    return None


OBS_MULTI = (r"""(() => { const ids=%s; const now=()=>performance.timeOrigin+performance.now();
 const FLIP=__FLIP_JS__;
 window.__f02={ids:ids,timeOrigin:performance.timeOrigin,installedAt:now(),flips:{},flip_basis:{},flip_state:{},flip_activity:{},flip_term:{},flip_node_terminal:{},rec:null,recAt:null,mut:0,hits:{},evt:{},evt2:{}};
 for(const id of ids){window.__f02.hits[id]=document.querySelectorAll('[data-cluster-node="'+id+'"],[data-cluster-render-node="'+id+'"]').length;}
 window.addEventListener('eureka:cluster-terminal',function(e){const d=(e&&e.detail)||{};const id=d.id;if(id&&window.__f02.evt[id]==null){window.__f02.evt[id]=now();}});
 window.addEventListener('eureka:session-terminal',function(e){const d=(e&&e.detail)||{};const id=d.id;if(id&&window.__f02.evt2[id]==null){window.__f02.evt2[id]=now();}});
 const chk=()=>{const t=window.__f02;if(!t)return;t.mut++;
  for(const id of ids){ if(t.flips[id]==null){
    const el=document.querySelector('[data-cluster-node="'+id+'"],[data-cluster-render-node="'+id+'"]');
    const lab=document.querySelector('[data-cluster-label="'+id+'"]');
    let s='',tr=null,act=null,nt=null;
    if(el){s=el.getAttribute('data-cluster-state')||el.getAttribute('data-state')||'';tr=el.getAttribute('data-cluster-terminated');act=el.getAttribute('data-node-activity');nt=el.getAttribute('data-cluster-node-terminal');}
    if(lab){const lnt=lab.getAttribute('data-cluster-node-terminal');if(lnt)nt=lnt;}
    const basis=FLIP({state:s,terminated:tr,activity:act,node_terminal:nt});
    if(basis){t.flips[id]=now();t.flip_basis[id]=basis;t.flip_state[id]=s;t.flip_activity[id]=act;t.flip_term[id]=tr;t.flip_node_terminal[id]=nt;}
  }}
  if(t.rec===null){const r=document.querySelector('[data-terminal-record="true"]');if(r&&r.getAttribute('data-frame-id')){t.rec=r.getAttribute('data-frame-id');t.recAt=now();}}
 };
 const o=new MutationObserver(chk);o.observe(document.body,{subtree:true,attributes:true,childList:true,attributeFilter:['data-state','data-cluster-state','data-cluster-terminated','data-terminal-record','data-frame-id','data-node-activity','data-cluster-node-terminal','data-cluster-label','data-run-id']});
 window.__f02.o=o;chk();return {ids:ids,hits:window.__f02.hits,timeOrigin:window.__f02.timeOrigin,installedAt:window.__f02.installedAt,flip_policy:FLIP.toString()};})()""").replace("__FLIP_JS__", FLIP_JS)
READ_MULTI = r"""(()=>{const t=window.__f02||null;if(!t)return {present:false};return {present:true,ids:t.ids,timeOrigin:t.timeOrigin,installedAt:t.installedAt,hits:t.hits,flips:t.flips,flip_basis:t.flip_basis,flip_state:t.flip_state,flip_activity:t.flip_activity,flip_term:t.flip_term,flip_node_terminal:t.flip_node_terminal,rec:t.rec,recAt:t.recAt,evt:t.evt,evt2:t.evt2,mut:t.mut,synth:t.synth||null,m:(window.__f02m||null),seq:(window.__f02seq||null)};})()"""
# ---- R17 C3 (measurement layer): first-visible-feedback observer ----------------
# Installed immediately BEFORE the confirm click, read after t_ui. It only observes:
#   * stop_button  : the terminate confirm/entry surface (present/disabled/text signature)
#   * spinner      : progressbar/spinner/loading surfaces (count signature)
#   * message_area : message containers (count + text-length signature)
# plus notify counters (eureka:cluster-terminal / eureka:session-terminal). Purely
# read-only; no product state is touched. Missing change -> first=null + explicit reason.
C3_FEEDBACK_ARM = r"""(()=>{try{
 if(window.__c3fb_cleanup){try{window.__c3fb_cleanup();}catch(_){}}
 const now=()=>performance.timeOrigin+performance.now();
 const S={armed_at:now(),active:true,first:null,checks:0,reason:null,
          notify_cluster:0,notify_session:0,raf:null,base:null};
 const sig=()=>{
  let stop=null;try{stop=document.querySelector('[data-terminate-confirm="true"],[data-terminate-entry="true"]');}catch(_){}
  let spinN=0;try{spinN=document.querySelectorAll('[role="progressbar"],[data-spinner],[class*="spinner"],[class*="loading"],[class*="spin"]').length;}catch(_){}
  let msgN=0,msgLen=0;try{const ms=document.querySelectorAll('[data-message-area],[data-message-list],[data-testid*="message"],[class*="message"]');msgN=ms.length;for(let i=0;i<ms.length;i++){msgLen+=((ms[i].textContent||'').length);}}catch(_){}
  return {stop_present:!!stop,stop_disabled:stop?!!stop.disabled:null,
          stop_text:stop?String(stop.textContent||'').trim().slice(0,24):null,
          spin_n:spinN,msg_n:msgN,msg_len:msgLen};
 };
 S.base=sig();
 const onC=function(){try{S.notify_cluster++;}catch(_){}};
 const onS=function(){try{S.notify_session++;}catch(_){}};
 try{window.addEventListener('eureka:cluster-terminal',onC);}catch(_){}
 try{window.addEventListener('eureka:session-terminal',onS);}catch(_){}
 window.__c3fb_cleanup=function(){try{window.removeEventListener('eureka:cluster-terminal',onC);}catch(_){}try{window.removeEventListener('eureka:session-terminal',onS);}catch(_){}};
 const check=()=>{try{
  if(!S.active)return;S.checks++;
  const c=sig();const t=now();let surface=null;
  if(c.stop_present!==S.base.stop_present||c.stop_disabled!==S.base.stop_disabled||c.stop_text!==S.base.stop_text){surface='stop_button';}
  else if(c.spin_n!==S.base.spin_n){surface='spinner';}
  else if(c.msg_n!==S.base.msg_n||c.msg_len!==S.base.msg_len){surface='message_area';}
  if(surface){S.first={t:t,surface:surface,delta_arm_ms:Math.round((t-S.armed_at)*10)/10,checks:S.checks};S.active=false;return;}
  if(t-S.armed_at>4000){S.active=false;S.reason='timeout_4000ms_no_change';return;}
 }catch(_){}
  S.raf=requestAnimationFrame(check);
 };
 S.raf=requestAnimationFrame(check);
 window.__c3fb=S;
 return {ok:true,armed_at:S.armed_at,base:S.base};
}catch(e){return {ok:false,reason:String(e&&e.message||e)};}})()"""
C3_FEEDBACK_READ = r"""(()=>{const S=window.__c3fb||null;if(!S)return {present:false,null_reason:'not_armed'};
 S.active=false;try{if(S.raf)cancelAnimationFrame(S.raf);}catch(_){}
 try{if(window.__c3fb_cleanup)window.__c3fb_cleanup();}catch(_){}
 return {present:true,armed_at:S.armed_at,base:S.base,first:S.first,checks:S.checks,
         reason:S.reason,notify_cluster:S.notify_cluster,notify_session:S.notify_session};})()"""
# R17-RERUN-V4: CONFIRM is RETIRED from the KPI path (DOM `.click()` == isTrusted=false).
# KPI confirm goes through `confirm_real_click()` -> `rp.real_click()` (CDP trusted pointer),
# which returns `decide`/`ok` in the same legacy shape plus an `action_proof`. Kept only as a
# contrast reference; MUST NOT be evaluated on any KPI path.
CONFIRM_JS_CONTRAST_ONLY = r"""(()=>{const b=document.querySelector('[data-terminate-confirm="true"]')||document.querySelector('[data-terminate-entry="true"]');if(!b)return {ok:false,reason:'no_confirm',modal:!!document.querySelector('[data-terminate-modal="true"]')};const t=performance.timeOrigin+performance.now();const d=!!b.disabled;b.click();if(window.__f02)window.__f02.term=t;return {ok:true,decide:t,disabled:d};})()"""
CONFIRM = CONFIRM_JS_CONTRAST_ONLY  # DEPRECATED contrast-only alias (never KPI)
# R17-RERUN-V4: CLOSE_MODAL is a NON-KPI cancel/cleanup DOM click (dismisses the modal after a
# failed/aborted observation). Classification: pointer_mode=dom_click, counts_for_user_path=False.
# It never participates in any KPI measurement and is allowed to stay a DOM click.
CLOSE_MODAL_CLASSIFICATION = {"pointer_mode": "dom_click", "counts_for_user_path": False,
                              "non_kpi_cancel": True}
CLOSE_MODAL = r"""(()=>{const c=document.querySelector('[data-terminate-cancel]');if(c){c.click();return true;}return false;})()"""
# ---- R17 H-A: same MO observer, but the synthetic post-MO busy block runs INSIDE the
# MutationObserver callback (= post-MO by construction) when __r17_synth_ms > 0.
OBS_MULTI_SYNTH = (r"""(() => { const ids=%s; const now=()=>performance.timeOrigin+performance.now();
 const FLIP=__FLIP_JS__;
 window.__f02={ids:ids,timeOrigin:performance.timeOrigin,installedAt:now(),flips:{},flip_basis:{},flip_state:{},flip_activity:{},flip_term:{},flip_node_terminal:{},rec:null,recAt:null,mut:0,hits:{},evt:{},evt2:{},synth:null};
 for(const id of ids){window.__f02.hits[id]=document.querySelectorAll('[data-cluster-node="'+id+'"],[data-cluster-render-node="'+id+'"]').length;}
 window.addEventListener('eureka:cluster-terminal',function(e){const d=(e&&e.detail)||{};const id=d.id;if(id&&window.__f02.evt[id]==null){window.__f02.evt[id]=now();}});
 window.addEventListener('eureka:session-terminal',function(e){const d=(e&&e.detail)||{};const id=d.id;if(id&&window.__f02.evt2[id]==null){window.__f02.evt2[id]=now();}});
 const chk=()=>{const t=window.__f02;if(!t)return;t.mut++;
  for(const id of ids){ if(t.flips[id]==null){
    const el=document.querySelector('[data-cluster-node="'+id+'"],[data-cluster-render-node="'+id+'"]');
    const lab=document.querySelector('[data-cluster-label="'+id+'"]');
    let s='',tr=null,act=null,nt=null;
    if(el){s=el.getAttribute('data-cluster-state')||el.getAttribute('data-state')||'';tr=el.getAttribute('data-cluster-terminated');act=el.getAttribute('data-node-activity');nt=el.getAttribute('data-cluster-node-terminal');}
    if(lab){const lnt=lab.getAttribute('data-cluster-node-terminal');if(lnt)nt=lnt;}
    const basis=FLIP({state:s,terminated:tr,activity:act,node_terminal:nt});
    if(basis){t.flips[id]=now();t.flip_basis[id]=basis;t.flip_state[id]=s;t.flip_activity[id]=act;t.flip_term[id]=tr;t.flip_node_terminal[id]=nt;
     if(window.__r17_synth_ms>0&&!t.synth){try{const s0=now();const end=s0+window.__r17_synth_ms;let x=0;while(now()<end){x+=Math.sqrt(x+1);}t.synth={ms:window.__r17_synth_ms,start:s0,end:now(),iters:Math.round(x)};}catch(_){}}}
  }}
  if(t.rec===null){const r=document.querySelector('[data-terminal-record="true"]');if(r&&r.getAttribute('data-frame-id')){t.rec=r.getAttribute('data-frame-id');t.recAt=now();}}
 };
 const o=new MutationObserver(chk);o.observe(document.body,{subtree:true,attributes:true,childList:true,attributeFilter:['data-state','data-cluster-state','data-cluster-terminated','data-terminal-record','data-frame-id','data-node-activity','data-cluster-node-terminal','data-cluster-label','data-run-id']});
 window.__f02.o=o;chk();return {ids:ids,hits:window.__f02.hits,timeOrigin:window.__f02.timeOrigin,installedAt:window.__f02.installedAt};})()""").replace("__FLIP_JS__", FLIP_JS)

# ---- R17 H-5: read-only React commit / notify-source instrumentation -------------
# Wraps ONLY the DevTools global hook's onCommitFiberRoot (calls the original and returns
# it unchanged) and EventTarget.prototype.dispatchEvent (forwards unchanged). If the hook
# does not exist the observation is null + explicit reason (never a fabricated 0).
INSTR_INSTALL = r"""(()=>{try{
 const now=()=>performance.timeOrigin+performance.now();
 const pre=window.__r17i;
 if(pre&&pre.installed){pre.root_commit_count=0;pre.subtree_commit_count=0;pre.instrument_seq=0;pre.notify_cluster=0;pre.notify_session=0;pre.errors=[];return {ok:true,already:true,hook_present:pre.hook_present,oncommit_attached:pre.oncommit_attached,dispatch_attached:pre.dispatch_attached,null_reason:pre.null_reason};}
 const S={installed:true,installed_at:now(),root_commit_count:0,subtree_commit_count:0,instrument_seq:0,notify_cluster:0,notify_session:0,hook_present:false,oncommit_attached:false,dispatch_attached:false,errors:[],null_reason:null};
 window.__r17i=S;
 const scan=(fiber)=>{try{let n=0;const q=[fiber];while(q.length&&n<8000){const f=q.shift();n++;if(!f)continue;
   try{const p=f.memoizedProps;if(p&&(p['data-cluster-canvas']!==undefined||p['data-cluster-node']!==undefined||p['data-cluster-render-node']!==undefined))return true;}catch(_){}
   try{const sn=f.stateNode;if(sn&&sn.nodeType===1&&sn.hasAttribute&&(sn.hasAttribute('data-cluster-canvas')||sn.hasAttribute('data-cluster-node')||sn.hasAttribute('data-cluster-render-node')))return true;}catch(_){}
   if(f.child)q.push(f.child);if(f.sibling)q.push(f.sibling);
 }return false;}catch(_){return false;}};
 const H=window.__REACT_DEVTOOLS_GLOBAL_HOOK__;
 if(H&&typeof H.onCommitFiberRoot==='function'){
   S.hook_present=true;
   const orig=H.onCommitFiberRoot;
   H.onCommitFiberRoot=function(rendererID,root,priorityLevel,didError){
     try{S.instrument_seq++;S.root_commit_count++;const cur=root&&(root.current||root);if(scan(cur))S.subtree_commit_count++;}catch(e){if(S.errors.length<20)S.errors.push(String(e&&e.message||e));}
     return orig.apply(this,arguments);
   };
   S.oncommit_attached=true;
   S.restore_oncommit=function(){try{H.onCommitFiberRoot=orig;}catch(_){}};
 }else{
   S.hook_present=!!H;
   S.null_reason=(S.hook_present?'hook_present_but_no_onCommitFiberRoot':'no_react_devtools_global_hook');
 }
 try{
   const o=EventTarget.prototype.dispatchEvent;
   EventTarget.prototype.dispatchEvent=function(ev){try{const t=ev&&ev.type;if(t==='eureka:cluster-terminal')S.notify_cluster++;else if(t==='eureka:session-terminal')S.notify_session++;}catch(_){}return o.apply(this,arguments);};
   S.dispatch_attached=true;
   S.restore_dispatch=function(){try{EventTarget.prototype.dispatchEvent=o;}catch(_){}};
 }catch(e){if(S.errors.length<20)S.errors.push('dispatch:'+String(e&&e.message||e));}
 return {ok:true,already:false,hook_present:S.hook_present,oncommit_attached:S.oncommit_attached,dispatch_attached:S.dispatch_attached,null_reason:S.null_reason};
}catch(e){return {ok:false,reason:String(e&&e.message||e)};}})()"""
INSTR_RESET = r"""(()=>{const S=window.__r17i;if(!S||!S.installed)return {ok:false,reason:'instr_not_installed'};
 S.root_commit_count=0;S.subtree_commit_count=0;S.instrument_seq=0;S.notify_cluster=0;S.notify_session=0;
 return {ok:true,armed_at:performance.timeOrigin+performance.now()};})()"""
INSTR_READ = r"""(()=>{const S=window.__r17i;if(!S||!S.installed)return {present:false,null_reason:'instr_not_installed'};
 const seq=(Array.isArray(window.__f02seq))?window.__f02seq:null;
 return {present:true,root_commit_count:S.root_commit_count,subtree_commit_count:S.subtree_commit_count,
  instrument_seq:S.instrument_seq,notify_cluster:S.notify_cluster,notify_session:S.notify_session,
  hook_present:S.hook_present,oncommit_attached:S.oncommit_attached,dispatch_attached:S.dispatch_attached,
  null_reason:S.null_reason,errors:(S.errors||[]).slice(0,20),seq:seq};})()"""
INSTR_UNINSTALL = r"""(()=>{try{const S=window.__r17i;if(!S)return {ok:true,already:true};try{if(S.restore_oncommit)S.restore_oncommit();}catch(_){}try{if(S.restore_dispatch)S.restore_dispatch();}catch(_){}S.installed=false;return {ok:true};}catch(e){return {ok:false,reason:String(e&&e.message||e)};}})()"""
NOW_JS = "performance.timeOrigin+performance.now()"


def paint_bbox_js(cid):
    return ("(()=>{try{const el=document.querySelector(%s);if(!el)return {ok:false,reason:'anchor_missing'};"
            "const r=el.getBoundingClientRect();const dpr=window.devicePixelRatio||1;"
            "return {ok:true,x:r.x,y:r.y,w:r.width,h:r.height,dpr:dpr,vw:window.innerWidth,vh:window.innerHeight,"
            "vis:(r.width>0&&r.height>0)};}catch(e){return {ok:false,reason:String(e&&e.message||e)}};})()"
            % json.dumps(node_selector(cid)))

DOM_NODES = r"""(()=>Array.from(document.querySelectorAll('[data-cluster-node],[data-cluster-render-node]')).map(e=>({id:e.getAttribute('data-cluster-node')||e.getAttribute('data-cluster-render-node'),anchor:e.hasAttribute('data-cluster-node')?'data-cluster-node':'data-cluster-render-node',state:e.getAttribute('data-cluster-state')||e.getAttribute('data-state'),depth:e.getAttribute('data-cluster-depth'),term:e.getAttribute('data-cluster-terminated'),activity:e.getAttribute('data-node-activity')})))()"""

# ---- R14-W21 additive observations (probe-side only; no product change) ----------
# R14-C: stable hash over the FINAL coordinates of every rendered label ([data-label]).
# canonical = labels sorted by (x,y,id); rounded to 1px; rendered by the same stable viewport.
LAYOUT_JS = r"""(()=>{
 const fnv=(s)=>{let h=2166136261>>>0;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)>>>0;}return ('00000000'+h.toString(16)).slice(-8);};
 const els=Array.from(document.querySelectorAll('[data-label]'));
 const rows=els.map((e)=>{const r=e.getBoundingClientRect();const id=e.getAttribute('data-label')||'';
   return {id:id,x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)};});
 const canon=rows.slice().sort((a,b)=>(a.x-b.x)||(a.y-b.y)||(a.id<b.id?-1:a.id>b.id?1:0));
 const geom=canon.map(r=>[r.x,r.y,r.w,r.h].join(',')).join('|');
 const raw=rows.slice().sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0).map(r=>[r.id,r.x,r.y,r.w,r.h].join(',')).join('|');
 return {count:rows.length, layout_hash:fnv(geom), layout_hash_raw:fnv(raw), geom:geom.slice(0,4000)};
})()"""
# R14-D: long-task observer (renderer main thread); probe-side, reset per sample.
LONGTASK_INSTALL = r"""(()=>{try{if(window.__eureka_lt){return {ok:true,already:true};}window.__eureka_lt=[];if(!('PerformanceObserver' in window)){return {ok:false,reason:'no_PerformanceObserver'};}
 const po=new PerformanceObserver((list)=>{for(const e of list.getEntries()){try{window.__eureka_lt.push({start:Math.round(e.startTime),dur:Math.round(e.duration)});}catch(_){}}});
 po.observe({entryTypes:['longtask']});window.__eureka_lt_po=po;return {ok:true};}catch(e){return {ok:false,reason:String(e&&e.message||e)};}})()"""
LONGTASK_RESET = r"""(()=>{if(window.__eureka_lt){window.__eureka_lt.length=0;}return true;})()"""
LONGTASK_READ = r"""(()=>{const a=window.__eureka_lt||[];let mx=0;for(const e of a){if(e.dur>mx)mx=e.dur;}
 return {n:a.length, max_ms:a.length?Math.max.apply(null,a.map(e=>e.dur)):null, entries:a.slice(-40)};})()"""

# ---- R15.5f P2-instr: opt-in commit->DOM segment probe (page-side only) -------------
# Installed ONCE per invocation (only when --r155f-seg on); reset per sample. Everything
# writes only window.__r155f / window.__r155f_mo / window.__r155f_restore. Every wrapper
# calls the original and returns its value / rethrows its exception unchanged. No await,
# no sleep, no product code touched. Default OFF = these strings are never evaluate()d.
R155F_INSTALL = r"""(()=>{try{
 const S={enabled:true,t0:performance.timeOrigin,attrs:[],reads:[],storage:[],events:[],mut:[],raf:[],canvas:[],domops:[],attr_all:{},dropped:0};
 const now=()=>performance.timeOrigin+performance.now();
 const LIM=12000,LIM_MUT=400,LIM_CANVAS=4000,LIM_DOMOPS=4000,LIM_ATTR_NAMES=200;
 const pre=window.__r155f;
 if(pre&&pre.enabled){try{pre.attrs.length=0;pre.reads.length=0;pre.storage.length=0;pre.events.length=0;pre.mut.length=0;pre.raf.length=0;if(pre.canvas)pre.canvas.length=0;if(pre.domops)pre.domops.length=0;pre.attr_all={};pre.dropped=0;}catch(_){}return {ok:true,already:true,t0:pre.t0};}
 window.__r155f=S;
 const push=(arr,v,lim)=>{try{if(arr.length<(lim||LIM)){arr.push(v);}else{S.dropped++;}}catch(_){}};
 const idOf=(el)=>{try{if(!el||typeof el.getAttribute!=='function')return '';return el.getAttribute('data-cluster-node')||el.getAttribute('data-cluster-render-node')||el.getAttribute('data-label')||'';}catch(_){return '';}};
 const REL=(n)=>(n.indexOf('data-cluster')===0||n==='data-state'||n.indexOf('data-terminal')===0||n.indexOf('data-frame')===0||n==='data-label'||n.indexOf('data-node')===0);
 const bumpAttr=(name,t0,t1)=>{try{if(typeof name!=='string')return;if(!S.attr_all[name]){if(Object.keys(S.attr_all).length>=LIM_ATTR_NAMES){S.dropped++;return;}S.attr_all[name]={n:0,ms:0};}S.attr_all[name].n+=1;const d=(typeof t0==='number'&&typeof t1==='number')?(t1-t0):0;S.attr_all[name].ms+=Math.max(0,d);}catch(_){}};
 const restores=[];const wraps=[];const errors=[];
 const wrapFn=(obj,key,label,mk)=>{try{const o=obj[key];if(typeof o!=='function'){errors.push(label+':not_function');return;}const w=mk(o);obj[key]=w;restores.push(()=>{try{obj[key]=o;}catch(_){}});wraps.push(label);}catch(e){errors.push(label+':'+String(e&&e.message||e));}};
 wrapFn(Element.prototype,'setAttribute','Element.setAttribute',(o)=>function(name,value){let t0=0,t1=0;try{t0=now();}catch(_){}let rv;try{rv=o.apply(this,arguments);}finally{try{t1=now();bumpAttr(name,t0,t1);if(typeof name==='string'&&REL(name)){push(S.attrs,{t0:t0,t1:t1,name:name,v:String(value).slice(0,32),id:idOf(this)});}}catch(_){}}return rv;});
 wrapFn(Element.prototype,'removeAttribute','Element.removeAttribute',(o)=>function(name){let t0=0,t1=0;try{t0=now();}catch(_){}let rv;try{rv=o.apply(this,arguments);}finally{try{t1=now();bumpAttr(name,t0,t1);if(typeof name==='string'&&REL(name)){push(S.attrs,{t0:t0,t1:t1,name:name,v:'',id:idOf(this)});}}catch(_){}}return rv;});
 wrapFn(Element.prototype,'getBoundingClientRect','Element.getBoundingClientRect',(o)=>function(){let t0=0,t1=0;try{t0=now();}catch(_){}let rv;try{rv=o.apply(this,arguments);}finally{try{t1=now();push(S.reads,{t0:t0,t1:t1,id:idOf(this),tag:(this&&this.tagName)||''});}catch(_){}}return rv;});
 wrapFn(window,'getComputedStyle','window.getComputedStyle',(o)=>function(){let t0=0,t1=0;try{t0=now();}catch(_){}let rv;try{rv=o.apply(this,arguments);}finally{try{t1=now();push(S.reads,{t0:t0,t1:t1});}catch(_){}}return rv;});
 wrapFn(Document.prototype,'querySelectorAll','Document.querySelectorAll',(o)=>function(sel){let t0=0,t1=0;try{t0=now();}catch(_){}let rv;try{rv=o.apply(this,arguments);}finally{try{t1=now();if(typeof sel==='string'&&(sel.indexOf('data-label')>=0||sel.indexOf('data-cluster')>=0)){push(S.reads,{t0:t0,t1:t1,sel:sel});}}catch(_){}}return rv;});
 const wrapGetter=(protos,key)=>{try{let proto=null,d=null;for(let i=0;i<protos.length;i++){const dd=Object.getOwnPropertyDescriptor(protos[i],key);if(dd&&typeof dd.get==='function'){proto=protos[i];d=dd;break;}}if(!d){errors.push('layoutGetter.'+key+':no_own_descriptor');return;}const og=d.get;const nd={configurable:(d.configurable!==false),enumerable:d.enumerable,get:function(){let t0=0,t1=0;try{t0=now();}catch(_){}let rv;try{rv=og.call(this);}finally{try{t1=now();push(S.reads,{t0:t0,t1:t1,id:idOf(this),tag:(this&&this.tagName)||''});}catch(_){}}return rv;}};if(d.set)nd.set=d.set;Object.defineProperty(proto,key,nd);restores.push(()=>{try{Object.defineProperty(proto,key,d);}catch(_){}});wraps.push('layoutGetter.'+key);}catch(e){errors.push('layoutGetter.'+key+':'+String(e&&e.message||e));}};
 ['offsetWidth','offsetHeight','clientWidth','clientHeight'].forEach((k)=>wrapGetter([HTMLElement.prototype,Element.prototype],k));
 wrapFn(Storage.prototype,'setItem','Storage.setItem',(o)=>function(key,value){let t0=0,t1=0;try{t0=now();}catch(_){}let rv;try{rv=o.apply(this,arguments);}finally{try{t1=now();push(S.storage,{t0:t0,t1:t1,key:String(key).slice(0,64),len:String(value).length});}catch(_){}}return rv;});
 wrapFn(EventTarget.prototype,'dispatchEvent','EventTarget.dispatchEvent',(o)=>function(ev){try{if(ev&&typeof ev.type==='string'&&ev.type.indexOf('eureka:')===0){push(S.events,{t:now(),type:ev.type});}}catch(_){}return o.apply(this,arguments);});
 wrapFn(window,'requestAnimationFrame','window.requestAnimationFrame',(o)=>function(cb){try{push(S.raf,{k:1,t:now()});}catch(_){}const wrapped=function(ts){try{push(S.raf,{k:2,t:now()});}catch(_){}return cb(ts);};return o.call(window,wrapped);});
 try{const mo=new MutationObserver((list)=>{try{const t=now();const ids=[];for(let i=0;i<list.length;i++){const id=idOf(list[i].target);if(id&&ids.indexOf(id)<0&&ids.length<8){ids.push(id);}}push(S.mut,{t:t,n:list.length,ids:ids},LIM_MUT);}catch(_){}});const root=document.body||document.documentElement;if(root){mo.observe(root,{subtree:true,attributes:true,childList:true,characterData:true,attributeFilter:['data-state','data-cluster-state','data-cluster-terminated','data-terminal-record','data-frame-id','data-label']});window.__r155f_mo=mo;restores.push(()=>{try{mo.disconnect();}catch(_){}});}else{errors.push('MutationObserver:no_document_root');}}catch(e){errors.push('MutationObserver:'+String(e&&e.message||e));}
 try{if(typeof CanvasRenderingContext2D!=='undefined'&&CanvasRenderingContext2D.prototype){const cp=CanvasRenderingContext2D.prototype;const cn=['fillRect','strokeRect','clearRect','fill','stroke','drawImage','beginPath','closePath','arc','moveTo','lineTo','quadraticCurveTo','bezierCurveTo','rect','measureText','fillText','strokeText','save','restore','setTransform','translate','scale','rotate','clip'];cn.forEach((nm)=>{try{const o=cp[nm];if(typeof o!=='function')return;const w=function(){let t0=0,t1=0;try{t0=now();}catch(_){}let rv;try{rv=o.apply(this,arguments);}finally{try{t1=now();let a0='';const a=arguments&&arguments[0];if(typeof a==='string'||typeof a==='number'){a0=String(a).slice(0,32);}push(S.canvas,{t0:t0,t1:t1,name:nm,args0:a0},LIM_CANVAS);}catch(_){}}return rv;};cp[nm]=w;restores.push(()=>{try{cp[nm]=o;}catch(_){}});wraps.push('Canvas2D.'+nm);}catch(e){errors.push('Canvas2D.'+nm+':'+String(e&&e.message||e));}});}}catch(e){errors.push('Canvas2D:'+String(e&&e.message||e));}
 ['appendChild','insertBefore','removeChild','replaceChild'].forEach((nm)=>{wrapFn(Node.prototype,nm,'Node.'+nm,(o)=>function(){let t0=0,t1=0;try{t0=now();}catch(_){}let rv;try{rv=o.apply(this,arguments);}finally{try{t1=now();push(S.domops,{t0:t0,t1:t1,name:nm,parentId:idOf(this)},LIM_DOMOPS);}catch(_){}}return rv;});});
 ['nodeValue','textContent'].forEach((nm)=>{try{const d=Object.getOwnPropertyDescriptor(Node.prototype,nm);if(!d||typeof d.set!=='function')return;if(d.configurable===false){errors.push('Node.'+nm+':not_configurable');return;}const os=d.set;const nd={configurable:d.configurable,enumerable:d.enumerable,get:d.get,set:function(v){let t0=0,t1=0;try{t0=now();}catch(_){}let rv;try{rv=os.call(this,v);}finally{try{t1=now();push(S.domops,{t0:t0,t1:t1,name:nm},LIM_DOMOPS);}catch(_){}}return rv;}};Object.defineProperty(Node.prototype,nm,nd);restores.push(()=>{try{Object.defineProperty(Node.prototype,nm,d);}catch(_){}});wraps.push('Node.'+nm+'.setter');}catch(e){errors.push('Node.'+nm+':'+String(e&&e.message||e));}});
 try{if(typeof CSSStyleDeclaration!=='undefined'&&CSSStyleDeclaration.prototype){wrapFn(CSSStyleDeclaration.prototype,'setProperty','CSSStyleDeclaration.setProperty',(o)=>function(){let t0=0,t1=0;try{t0=now();}catch(_){}let rv;try{rv=o.apply(this,arguments);}finally{try{t1=now();push(S.domops,{t0:t0,t1:t1,name:'setProperty'},LIM_DOMOPS);}catch(_){}}return rv;});}}catch(e){errors.push('CSSStyleDeclaration:'+String(e&&e.message||e));}
 window.__r155f_restore=restores;
 return {ok:true,already:false,t0:S.t0,wraps:wraps,errors:errors};
}catch(e){return {ok:false,reason:String(e&&e.message||e)};}})()"""
R155F_RESET = r"""(()=>{try{const s=window.__r155f;if(!s)return {ok:false,reason:'not_installed'};s.attrs.length=0;s.reads.length=0;s.storage.length=0;s.events.length=0;s.mut.length=0;s.raf.length=0;if(s.canvas)s.canvas.length=0;if(s.domops)s.domops.length=0;s.attr_all={};s.dropped=0;return {ok:true};}catch(e){return {ok:false,reason:String(e&&e.message||e)};}})()"""
R155F_READ = r"""(()=>{try{const Q=(__ARG__)||{};const s=window.__r155f;if(!s)return {present:false};
 const base=s.t0;const from=(Q.t_from==null)?base:Q.t_from;const to=(Q.t_to==null)?(base+1e9):Q.t_to;
 const inw=(t)=>(typeof t==='number')&&(t>=from)&&(t<=to);
 const attrs=(s.attrs||[]).filter((e)=>inw(e.t0));
 const readsAll=(s.reads||[]).filter((e)=>inw(e.t0));
 const reads=readsAll.slice().sort((a,b)=>((b.t1-b.t0)-(a.t1-a.t0))).slice(0,120);
 const storage=(s.storage||[]).filter((e)=>inw(e.t0));
 const events=(s.events||[]).filter((e)=>inw(e.t));
 const mut=(s.mut||[]).filter((e)=>inw(e.t));
 const raf=(s.raf||[]).filter((e)=>inw(e.t));
 const lt=(window.__eureka_lt||[]).map((e)=>({start:(typeof e.start==='number')?(base+e.start):null,dur:e.dur})).filter((e)=>e.start!=null&&inw(e.start));
 const canvas=(s.canvas||[]).filter((e)=>inw(e.t0));
 const domops=(s.domops||[]).filter((e)=>inw(e.t0));
 const attr_all=(s.attr_all||{});
 return {present:true,timeOrigin:base,counts:{attrs:attrs.length,reads:readsAll.length,storage:storage.length,events:events.length,mut:mut.length,raf:raf.length,lt:lt.length,canvas:canvas.length,domops:domops.length,attr_names:Object.keys(attr_all).length},dropped:(s.dropped||0),attrs:attrs,reads:reads,storage:storage,events:events,mut:mut,raf:raf,lt:lt,canvas:canvas,domops:domops,attr_all:attr_all};}catch(e){return {present:false,error:String(e&&e.message||e)};}})()"""
R155F_UNINSTALL = r"""(()=>{try{const s=window.__r155f;if(s)s.enabled=false;const rs=window.__r155f_restore||[];for(let i=rs.length-1;i>=0;i--){try{rs[i]();}catch(_){}}window.__r155f_restore=[];try{if(window.__r155f_mo){window.__r155f_mo.disconnect();window.__r155f_mo=null;}}catch(_){}return {ok:true,restored:rs.length};}catch(e){return {ok:false,reason:String(e&&e.message||e)};}})()"""
# R14-D: commit sequence gate is read from the renderer process env by f02Seq(); set it via CDP.
SEQ_ENV_JS = r"""(()=>{try{const p=globalThis.process;if(!p||!p.env){return {ok:false,reason:'no_process_env'};}p.env.EUREKA_F02R9B_SEQ='on';return {ok:true,readback:p.env.EUREKA_F02R9B_SEQ};}catch(e){return {ok:false,reason:String(e&&e.message||e)};}})()"""


def heartbeat(payload):
    f = os.environ.get("TEST_WALL_PROGRESS_FILE")
    line = "PROGRESS " + json.dumps(payload, ensure_ascii=False)
    if f:
        try:
            with open(f, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass
    print(line, flush=True)


# R17-RERUN-V4: NEW_CHAT_JS is RETIRED from the KPI path (DOM `.click()` == isTrusted=false).
# `bind_active_root()` now calls `new_chat_real()` -> `rp.real_click()` (CDP trusted pointer),
# which resolves the same button but marks it with `data-r17-newchat="1"` and clicks it with a
# trusted pointer. Kept as a contrast-only reference; MUST NOT be evaluated on any KPI path.
NEW_CHAT_JS = r"""(()=>{const b=Array.from(document.querySelectorAll('button')).find(x=>/添加会话|新建会话|新会话|New Chat|New Session/i.test((x.innerText||'')+(x.getAttribute('aria-label')||'')));if(b){b.click();return true;}return false;})()"""
NEW_CHAT_JS_CONTRAST_ONLY = NEW_CHAT_JS  # DEPRECATED contrast-only alias (never KPI)


# ============================================================ R17-RERUN-V4 real pointer
# Every KPI user-path action is routed through the CDP trusted-pointer arm in `rp_v3`.
# Each helper returns an `action_proof` with: pointer_mode="real", trusted_n, hit_target
# (=hit.inAnchor), top_tag, rect (ownRect/clickRect), t_action (trusted click t),
# dom_click_used=False. The proofs also accumulate in R17_ACTION_PROOFS for evidence.
R17_ACTION_PROOFS = {}
CONFIRM_SELECTORS = ('[data-terminate-confirm="true"]', '[data-terminate-entry="true"]')


def _action_proof(selector, res):
    """Machine-readable proof that a click was a real CDP pointer (not a DOM click)."""
    res = res or {}
    hit = res.get("hit") or {}
    return {
        "pointer_mode": res.get("pointer_mode", "real"),
        "selector": res.get("selector") or selector,
        "trusted_n": int(res.get("trusted_n") or 0),
        "hit_target": hit.get("inAnchor") is True,
        "top_tag": hit.get("top_tag"),
        "rect": {"ownRect": res.get("ownRect"), "clickRect": res.get("clickRect")},
        "t_action": res.get("t_action"),
        "dom_click_used": bool(res.get("dom_click_used")),
        "verdict": res.get("verdict"),
        "reason": res.get("reason"),
    }


async def _real_click_proof(cdp, selector, action, clickable_sel="button", note=""):
    res = await rp.real_click(cdp, selector, note=(note or action),
                              clickable_sel=clickable_sel)
    proof = _action_proof(selector, res)
    proof["action"] = action
    R17_ACTION_PROOFS[action] = proof
    return res, proof


async def _first_present(cdp, selectors, timeout=4):
    for sel in selectors:
        try:
            n = await cdp.eval("(()=>document.querySelectorAll(%s).length)()"
                               % json.dumps(sel), timeout=timeout)
        except Exception:  # noqa: BLE001
            n = 0
        if n:
            return sel
    return None


async def _node_disabled(cdp, selector, timeout=4):
    try:
        r = await cdp.eval(
            "(()=>{const x=document.querySelector(%s);return x?{present:true,disabled:!!x.disabled}:{present:false};})()"
            % json.dumps(selector), timeout=timeout) or {}
    except Exception:  # noqa: BLE001
        return None
    return r.get("disabled")


async def node_select_real(cdp, cid):
    """KPI: select a cluster node with a real pointer (opens its action affordance)."""
    sel = node_selector(cid)
    res, proof = await _real_click_proof(cdp, sel, "node_select",
                                         note="node select %s" % cid)
    return {"ok": bool(res.get("ok")), "verdict": res.get("verdict"),
            "reason": res.get("reason"), "pointer_mode": "real",
            "dom_click_used": False, "action_proof": proof}


async def terminate_action_real(cdp, target):
    """KPI: open the terminate action surface with a real pointer."""
    sel = ('[data-cluster-action="terminate"][data-cluster-action-target="%s"]' % target)
    disabled = await _node_disabled(cdp, sel)
    res, proof = await _real_click_proof(cdp, sel, "terminate_action",
                                         note="terminate action %s" % target)
    return {"ok": bool(res.get("ok")), "t_action": res.get("t_action"),
            "disabled": disabled, "verdict": res.get("verdict"),
            "reason": res.get("reason"), "pointer_mode": "real",
            "dom_click_used": False, "action_proof": proof}


async def confirm_real_click(cdp):
    """KPI: confirm terminate with a real pointer; keeps legacy `decide`/`ok` shape."""
    sel = await _first_present(cdp, CONFIRM_SELECTORS)
    if not sel:
        modal = False
        try:
            modal = bool(await cdp.eval(
                "(()=>!!document.querySelector('[data-terminate-modal=\"true\"]'))()",
                timeout=4))
        except Exception:  # noqa: BLE001
            pass
        return {"ok": False, "reason": "no_confirm", "modal": modal,
                "pointer_mode": "real", "dom_click_used": False,
                "action_proof": None}
    disabled = await _node_disabled(cdp, sel)
    res, proof = await _real_click_proof(cdp, sel, "terminate_confirm",
                                         note="terminate confirm")
    out = {"ok": bool(res.get("ok")), "decide": res.get("t_action"),
           "disabled": disabled, "trusted_n": int(res.get("trusted_n") or 0),
           "verdict": res.get("verdict"), "reason": res.get("reason"),
           "pointer_mode": "real", "dom_click_used": False,
           "action_proof": proof}
    if res.get("ok"):
        try:
            await cdp.eval("(()=>{if(window.__f02)window.__f02.term=%s;return true;})()"
                           % json.dumps(res.get("t_action")), timeout=4)
        except Exception:  # noqa: BLE001
            pass
    return out


_NEW_CHAT_MARK_JS = r"""(()=>{try{
  const b=Array.from(document.querySelectorAll('button')).find(x=>/添加会话|新建会话|新会话|New Chat|New Session/i.test((x.innerText||'')+(x.getAttribute('aria-label')||'')));
  if(!b)return {ok:false,reason:'no_new_chat_button'};
  document.querySelectorAll('[data-r17-newchat="1"]').forEach(e=>e.removeAttribute('data-r17-newchat'));
  b.setAttribute('data-r17-newchat','1');
  return {ok:true};
}catch(e){return {ok:false,reason:String(e&&e.message||e)};}})()"""
_NEW_CHAT_SEL = '[data-r17-newchat="1"]'


async def new_chat_real(cdp):
    """KPI: create a fresh chat with a real pointer (replaces the DOM `NEW_CHAT_JS`)."""
    mk = await cdp.eval(_NEW_CHAT_MARK_JS, timeout=6) or {}
    if not mk.get("ok"):
        return {"ok": False, "reason": mk.get("reason") or "no_new_chat_button",
                "pointer_mode": "real", "dom_click_used": False, "action_proof": None}
    res, proof = await _real_click_proof(cdp, _NEW_CHAT_SEL, "new_chat",
                                         note="new chat")
    return {"ok": bool(res.get("ok")), "verdict": res.get("verdict"),
            "reason": res.get("reason"), "pointer_mode": "real",
            "dom_click_used": False, "action_proof": proof}


async def hardened_send_real(cdp, text):
    """KPI: hardened send = set text via native setter, then trusted-pointer click send."""
    prep = await cdp.eval(HARDENED_SEND_SETUP_JS % json.dumps(text), timeout=20) or {}
    if (not prep.get("ok")) or prep.get("reason") != "send_ready":
        out = dict(prep)
        out.update({"pointer_mode": "real", "dom_click_used": False,
                    "sent": bool(prep.get("sent", False)), "action_proof": None})
        return out
    res, proof = await _real_click_proof(cdp, '[data-r17-send="1"]', "hardened_send",
                                         note="hardened send", clickable_sel="button")
    return {"ok": True, "sent": bool(res.get("ok")), "len": prep.get("len"),
            "verdict": res.get("verdict"),
            "reason": res.get("reason") or prep.get("reason"),
            "pointer_mode": "real", "dom_click_used": False, "action_proof": proof}


# ---------------------------------------------------------------- R17 PAINT-IND (H-8)
def _shot_params(clip):
    p = {"format": "jpeg", "quality": 40, "fromSurface": True}
    if clip:
        p["clip"] = clip
    return p


def _md5_b64(data_b64):
    raw = base64.b64decode(data_b64 or "")
    return hashlib.md5(raw).hexdigest(), len(raw)


async def capture_paint_baseline(cdp, cid):
    """Baseline screenshot of the target node bbox BEFORE the confirm click.

    clip coordinates are viewport CSS pixels (`captureBeyondViewport=false`), which keeps
    the comparison stable across the tree re-render. If the bbox is unusable we fall back
    to a full-viewport shot and record `clip_mode=viewport` (never a silent failure).
    """
    out = {"enabled": True, "ok": False, "clip": None, "clip_mode": None,
           "bbox": None, "baseline_hash": None, "baseline_bytes": None,
           "ts_before": None, "ts_after": None, "null_reason": None}
    try:
        bbox = await cdp.eval(paint_bbox_js(cid), timeout=6) or {}
        out["bbox"] = bbox
        if bbox.get("ok") and bbox.get("vis"):
            x = max(0.0, float(bbox.get("x") or 0) - 8.0)
            y = max(0.0, float(bbox.get("y") or 0) - 8.0)
            w = max(1.0, float(bbox.get("w") or 0) + 16.0)
            h = max(1.0, float(bbox.get("h") or 0) + 16.0)
            vw = float(bbox.get("vw") or 0) or (x + w)
            vh = float(bbox.get("vh") or 0) or (y + h)
            w = min(w, max(1.0, vw - x))
            h = min(h, max(1.0, vh - y))
            out["clip"] = {"x": round(x, 1), "y": round(y, 1), "width": round(w, 1),
                           "height": round(h, 1), "scale": 1}
            out["clip_mode"] = "bbox"
        else:
            out["clip_mode"] = "viewport"
            out["null_reason"] = "bbox_unusable:" + str(bbox.get("reason") or "vis_false")
        out["ts_before"] = await cdp.eval(NOW_JS, timeout=6)
        res = await cdp.cmd("Page.captureScreenshot", _shot_params(out["clip"]), timeout=8)
        out["ts_after"] = await cdp.eval(NOW_JS, timeout=6)
        data = (res or {}).get("data")
        digest, n = _md5_b64(data)
        out["baseline_hash"] = digest
        out["baseline_bytes"] = n
        out["ok"] = bool(digest and n > 0 and out["ts_before"] is not None)
        if not out["ok"]:
            out["null_reason"] = "baseline_screenshot_empty"
    except Exception as exc:  # noqa: BLE001
        out["null_reason"] = "baseline_error:%s" % str(exc)[:160]
    return out


async def poll_paint_ind(cdp, baseline, timeout_s=4.0):
    """Capture the same clip at ~20ms intervals; first differing bytes = t_paint_ind."""
    out = {"enabled": True, "t_paint_ind": None, "t_paint_ind_abs": None,
           "t_before": None, "t_after": None, "uncertainty_ms": None,
           "shots": 0, "first_diff_hash": None, "first_diff_bytes": None,
           "elapsed_ms": None, "null_reason": None,
           "selfcheck": {"ok": False, "bytes_ok": None, "hash_ok": None,
                         "clip_ok": None, "clip_mode": (baseline or {}).get("clip_mode"),
                         "baseline_bytes": (baseline or {}).get("baseline_bytes")}}
    t0 = time.monotonic()
    try:
        if not baseline or not baseline.get("ok"):
            out["null_reason"] = "baseline_unusable:" + str((baseline or {}).get("null_reason"))
            out["selfcheck"].update(bytes_ok=False, hash_ok=False,
                                    clip_ok=bool((baseline or {}).get("clip_mode")))
            return out
        base_hash = baseline.get("baseline_hash")
        while (time.monotonic() - t0) < timeout_s:
            loop_start = time.monotonic()
            tb = await cdp.eval(NOW_JS, timeout=5)
            res = await cdp.cmd("Page.captureScreenshot", _shot_params(baseline.get("clip")),
                                timeout=8)
            ta = await cdp.eval(NOW_JS, timeout=5)
            data = (res or {}).get("data")
            if not data:
                out["null_reason"] = "screenshot_empty_during_poll"
                break
            digest, n = _md5_b64(data)
            out["shots"] += 1
            if digest and digest != base_hash:
                out.update(t_paint_ind=None, t_paint_ind_abs=ta, t_before=tb, t_after=ta,
                           uncertainty_ms=(round(ta - tb, 1)
                                           if (isinstance(ta, (int, float))
                                               and isinstance(tb, (int, float))) else None),
                           first_diff_hash=digest, first_diff_bytes=n)
                out["null_reason"] = None
                break
            took = time.monotonic() - loop_start
            await asyncio.sleep(min(max(0.015, 0.02 - took),
                                    max(0.0, timeout_s - (time.monotonic() - t0))))
        if out["t_paint_ind_abs"] is None and not out["null_reason"]:
            out["null_reason"] = "no_frame_change_within_%dms" % int(timeout_s * 1000)
    except Exception as exc:  # noqa: BLE001
        out["null_reason"] = "paint_ind_error:%s" % str(exc)[:160]
    out["elapsed_ms"] = round((time.monotonic() - t0) * 1000.0, 1)
    sc = out["selfcheck"]
    sc["bytes_ok"] = bool((baseline or {}).get("baseline_bytes")
                          and (out.get("first_diff_bytes") or 0) > 0)
    sc["hash_ok"] = bool((baseline or {}).get("baseline_hash")
                         and out.get("first_diff_hash")
                         and baseline.get("baseline_hash") != out.get("first_diff_hash"))
    sc["clip_ok"] = bool((baseline or {}).get("clip_mode") in ("bbox", "viewport")
                         and (baseline or {}).get("clip_mode") is not None)
    sc["ok"] = bool(sc["bytes_ok"] and sc["hash_ok"] and sc["clip_ok"]
                    and out["t_paint_ind_abs"] is not None)
    return out


def empty_instr(reason):
    """Every INSTR face present as null+reason (never 0) when --instr is off/unavailable."""
    cell = lambda r: {"value": None, "null_reason": r}  # noqa: E731
    return {
        "enabled": False,
        "root_commit_count": cell(reason),
        "subtree_commit_count": cell(reason),
        "instrument_seq": dict(cell(reason), kind="device_ordinal_not_product_seq"),
        "commit_seq": cell(reason),
        "notify_sources": {"cluster": None, "session": None, "null_reason": reason},
        "registry_listener": {"value": None,
                              "null_reason": "registry_listener_invocations_not_readonly_observable"},
        "runId": cell("truth_db_not_queried"),
        "terminalId": cell("truth_db_not_queried"),
        "selfcheck": {"hook_present": None, "oncommit_attached": None,
                      "dispatch_attached": None},
        "raw": {"present": False, "null_reason": reason},
    }


def _truth_terminal_ids(sid):
    """Read terminal record ids from the prokaryon truth DB (read-only)."""
    out = {"runId": {"value": None, "source": None, "null_reason": None},
           "terminalId": {"value": None, "source": None, "null_reason": None},
           "db": str(R17_TRUTH_DB or KDB)}
    if not sid:
        out["runId"]["null_reason"] = "missing_child_kernel_sid"
        out["terminalId"]["null_reason"] = "missing_child_kernel_sid"
        return out
    path = R17_TRUTH_DB or KDB
    if not path or not os.path.isfile(path):
        out["runId"]["null_reason"] = "truth_db_missing:%s" % path
        out["terminalId"]["null_reason"] = "truth_db_missing:%s" % path
        return out
    try:
        con = sqlite3.connect("file:" + str(path).replace("\\", "/") + "?mode=ro", uri=True)
        try:
            rows = list(con.execute(
                "select seq,data from event where aggregate_id=? and type='session.terminal' "
                "order by seq desc limit 5", (sid,)))
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        out["runId"]["null_reason"] = "truth_db_error:%s" % str(exc)[:120]
        out["terminalId"]["null_reason"] = "truth_db_error:%s" % str(exc)[:120]
        return out
    for seq, data in rows:
        try:
            d = json.loads(data) if isinstance(data, str) else (data or {})
        except Exception:  # noqa: BLE001
            d = {}
        if not isinstance(d, dict):
            continue
        for key in ("runId", "run_id"):
            if d.get(key) not in (None, "") and out["runId"]["value"] is None:
                out["runId"].update(value=d.get(key), source="truth_event.session.terminal.%s.seq=%s" % (key, seq))
        for key in ("terminalId", "terminal_id"):
            if d.get(key) not in (None, "") and out["terminalId"]["value"] is None:
                out["terminalId"].update(value=d.get(key), source="truth_event.session.terminal.%s.seq=%s" % (key, seq))
    if out["runId"]["value"] is None:
        out["runId"]["null_reason"] = "terminal_record_has_no_runId"
    if out["terminalId"]["value"] is None:
        out["terminalId"]["null_reason"] = "terminal_record_has_no_terminalId"
    return out



R17_ROOT_MODE = "new"           # new (legacy) | existing (representative tree root)
R17_ROOT_SESSION_ID = ""        # cherry session id for existing mode
R17_CLUSTER_FULLSCREEN = "off"  # on = click [data-cluster-fs-toggle] before the gate
R17_ANCHOR_BUDGET_S = 8.0      # R17 U5: bounded anchor wait (existing-root diagnosis); default = legacy 20*0.4s


def _existing_selectors(sid):
    item = json.dumps('[data-testid="session-item-%s"]' % sid)
    root = json.dumps('[data-cluster-node="%s"],[data-cluster-render-node="%s"]' % (sid, sid))
    return item, root


def _existing_state_js(sid):
    item_sel, root_sel = _existing_selectors(sid)
    return r"""(()=>{try{
 const item=document.querySelector(%s);
 const rootNode=document.querySelector(%s);
 const panel=document.querySelector('[data-cluster-panel-root]');
 const nodes=document.querySelectorAll('[data-cluster-node],[data-cluster-render-node]');
 const labels=document.querySelectorAll('[data-label]');
 const fs=document.querySelector('[data-cluster-fs-toggle]');
 const cls=item?String(item.className||''):'';
 const aria=item?(item.getAttribute('aria-current')||item.getAttribute('aria-selected')||''):'';
 return {ok:true,item_present:!!item,item_class:cls.slice(0,160),aria_selected:aria,
  selected_class:/(^|\s)(active|selected|is-active|is-selected|session-active)($|\s)/i.test(cls),
  panel_open:!!panel,root_node_present:!!rootNode,
  root_node_depth:rootNode?(rootNode.getAttribute('data-cluster-depth')||null):null,
  node_count:nodes.length,label_count:labels.length,
  fs_present:!!fs,fs_label:fs?(fs.getAttribute('data-cluster-fs-label')||''):null,
  fs_title:fs?(fs.getAttribute('title')||''):null,
  fs_text:fs?String(fs.textContent||'').slice(0,80):null,
  header_text:panel?String(panel.innerText||'').slice(0,240):null};
}catch(e){return {ok:false,reason:String(e&&e.message||e)}}})()""" % (item_sel, root_sel)


def _existing_click_js(sid):
    # R17-RERUN-V4: NON-KPI view/session activation (sidebar item select). DOM click is
    # allowed here but must never count for a KPI measurement.
    item_sel, _root = _existing_selectors(sid)
    return ("(()=>{try{const el=document.querySelector(%s);if(!el)return {ok:false,"
            "reason:'not_in_sidebar',pointer_mode:'dom_click',counts_for_user_path:false,"
            "non_kpi_view_toggle:true};el.click();return {ok:true,clicked:true,"
            "pointer_mode:'dom_click',counts_for_user_path:false,non_kpi_view_toggle:true};}"
            "catch(e){return {ok:false,reason:String(e&&e.message||e)}};})()" % item_sel)


# R17-RERUN-V4: NON-KPI view toggle (fullscreen). DOM click allowed, never a KPI action.
FS_CLICK_JS = r"""(()=>{try{const t=document.querySelector('[data-cluster-fs-toggle]');
 if(!t)return {ok:false,reason:'no_fs_toggle',pointer_mode:'dom_click',counts_for_user_path:false,non_kpi_view_toggle:true};t.click();return {ok:true,pointer_mode:'dom_click',counts_for_user_path:false,non_kpi_view_toggle:true};}
 catch(e){return {ok:false,reason:String(e&&e.message||e)}};})()"""


def _fs_is_on(st):
    # The toggle's post-click label is a "go back" affordance: observed values include
    # 退出 / 紧凑 (back to compact float). The decisive effect witness is label_count>=2,
    # because persistent [data-label] only renders in cluster fullscreen.
    st = st or {}
    if (st.get("label_count") or 0) >= 2:
        return True
    blob = " ".join(str(st.get(k) or "") for k in ("fs_label", "fs_title", "fs_text"))
    return any(tok in blob for tok in ("退出", "紧凑", "回到"))


async def ensure_cluster_fullscreen(cdp, budget_s=10.0):
    """Click the cluster fullscreen toggle ONCE and read back a '退出' label/title."""
    import r17_analysis as A166
    try:
        st = await cdp.eval(_existing_state_js(R17_ROOT_SESSION_ID), timeout=8) or {}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": "fs_state_error:%s" % str(exc)[:120]}
    out = {"requested": "on", "fs_present": st.get("fs_present"),
           "already": _fs_is_on(st), "clicked": False,
           "fs_label": st.get("fs_label"), "fs_title": st.get("fs_title"),
           "fs_text": st.get("fs_text")}
    if not st.get("fs_present"):
        out.update(ok=False, reason="no_fs_toggle")
        return out
    if out["already"]:
        out["ok"] = True
        return out
    try:
        out["click"] = await cdp.eval(FS_CLICK_JS, timeout=6) or {}
    except Exception as exc:  # noqa: BLE001
        out["click"] = {"ok": False, "reason": "fs_click_error:%s" % str(exc)[:120]}
    out["clicked"] = bool((out.get("click") or {}).get("ok"))
    t0 = time.monotonic()
    last = st
    while time.monotonic() - t0 < budget_s:
        await asyncio.sleep(0.2)
        try:
            last = await cdp.eval(_existing_state_js(R17_ROOT_SESSION_ID), timeout=8) or {}
        except Exception:  # noqa: BLE001
            continue
        out.update(fs_label=last.get("fs_label"), fs_title=last.get("fs_title"),
                   fs_text=last.get("fs_text"))
        if _fs_is_on(last):
            out["ok"] = True
            out["label"] = "退出"
            return out
    out.update(ok=False, reason="fullscreen_toggle_failed",
               gate_hint=A166.representative_tree_gate(last.get("node_count"),
                                                       last.get("label_count")))
    return out


async def activate_existing_root(cdp, sid, budget_s=20.0, force_click=True):
    """Real-UI activation of an EXISTING root + panel + optional fullscreen + H-T gate.

    Only real clicks: sidebar `[data-testid=session-item-<sid>]`, cluster trigger (via
    `ensure_panel_open`), and `[data-cluster-fs-toggle]`. No store/localStorage writes.
    """
    import r17_analysis as A166
    out = {"sid": sid, "force_click": bool(force_click), "ok": False, "blocked": None,
           "item_present": False, "clicked": False, "signals": None,
           "node_count": None, "label_count": None,
           "cluster_fullscreen": R17_CLUSTER_FULLSCREEN, "fullscreen": None,
           "gate": None, "kernel": None}
    try:
        st = await cdp.eval(_existing_state_js(sid), timeout=8) or {}
    except Exception as exc:  # noqa: BLE001
        out["blocked"] = "root_session_state_error:%s" % str(exc)[:120]
        return out
    out["item_present"] = bool(st.get("item_present"))
    already = bool(st.get("root_node_present") or st.get("aria_selected") in ("true", "page")
                   or st.get("selected_class"))
    if not already:
        # The cluster panel may be closed, so the active root node is not in the DOM yet.
        # Open it once and re-check before requiring a sidebar click: if the boot-time
        # active session already IS the target root, no click is needed (and the sidebar
        # item may be off the paged list).
        try:
            await L.ensure_panel_open(cdp, 5)
            st2 = await cdp.eval(_existing_state_js(sid), timeout=8) or {}
            if st2.get("root_node_present"):
                already = True
                st = st2
                out["item_present"] = bool(st2.get("item_present"))
                out["activated_by"] = "active_session"
        except Exception:  # noqa: BLE001
            pass
    if not already:
        if not out["item_present"]:
            out["blocked"] = "root_session_not_in_sidebar"
            out["signals"] = st
            return out
        try:
            click = await cdp.eval(_existing_click_js(sid), timeout=6) or {}
        except Exception as exc:  # noqa: BLE001
            click = {"ok": False, "reason": "click_error:%s" % str(exc)[:120]}
        out["click"] = click
        out["clicked"] = bool(click.get("ok"))
        if not out["clicked"]:
            out["blocked"] = "root_session_click_failed"
            out["signals"] = st
            return out
    else:
        out["clicked"] = True  # already active; no click needed
    t0 = time.monotonic()
    last = st
    while True:
        try:
            await L.ensure_panel_open(cdp, 3)
            last = await cdp.eval(_existing_state_js(sid), timeout=8) or {}
        except Exception:  # noqa: BLE001
            pass
        verdict = A166.existing_root_activation_verdict(
            last.get("item_present"), True,
            aria_selected=last.get("aria_selected"),
            selected_class=last.get("selected_class"),
            root_node_present=last.get("root_node_present"))
        if last.get("root_node_present"):
            # strongest witness: the cluster root node carries the target session id
            verdict = {"ok": True, "witness": "cluster_root_node"} if verdict.get("ok") else \
                      {"ok": True, "witness": "cluster_root_node", "blocked": None,
                       "overrode": verdict.get("blocked")}
        if verdict["ok"] or time.monotonic() - t0 >= budget_s:
            break
        await asyncio.sleep(0.2)
    out["signals"] = last
    out["activation"] = verdict
    if not verdict["ok"]:
        out["blocked"] = verdict["blocked"] or "root_session_activate_timeout"
        return out
    if R17_CLUSTER_FULLSCREEN == "on":
        fs = await ensure_cluster_fullscreen(cdp)
        out["fullscreen"] = fs
        if not fs.get("ok"):
            out["blocked"] = "fullscreen_toggle_failed"
            return out
        try:
            last = await cdp.eval(_existing_state_js(sid), timeout=8) or {}
        except Exception:  # noqa: BLE001
            pass
        out["signals"] = last
    gate = A166.representative_tree_gate(last.get("node_count"), last.get("label_count"))
    # Bounded settle: fullscreen/label layout can need a few frames after the toggle.
    t_gate = time.monotonic()
    while not gate["ok"] and time.monotonic() - t_gate < 3.0:
        await asyncio.sleep(0.1)
        try:
            last = await cdp.eval(_existing_state_js(sid), timeout=8) or {}
        except Exception:  # noqa: BLE001
            continue
        gate = A166.representative_tree_gate(last.get("node_count"), last.get("label_count"))
    out["node_count"] = last.get("node_count")
    out["label_count"] = last.get("label_count")
    out["gate"] = gate
    if not gate["ok"]:
        out["blocked"] = gate["reason"] or ("representative_tree_gate:node_count=%s,label_count=%s"
                                            % (out["node_count"], out["label_count"]))
        return out
    kmap = {}
    for _ in range(24):
        try:
            kmap = L.kernel_ids_for([sid])
        except Exception:  # noqa: BLE001
            kmap = {}
        if kmap.get(sid):
            break
        await asyncio.sleep(0.5)
    out["kernel"] = kmap.get(sid)
    if not out["kernel"]:
        out["blocked"] = "root_kernel_mapping_missing"
        return out
    out["ok"] = True
    return out



def _newest_root(nodes):
    depth0 = [n for n in nodes if str(n.get("depth")) == "0" and n.get("id")]
    if not depth0:
        return None
    return sorted(depth0, key=lambda n: str(n.get("id")))[-1].get("id")


async def bind_active_root(cdp, force_new=True):
    await L.ensure_panel_open(cdp, 12)
    dom = await L.snap(cdp)
    before = set(n.get("id") for n in (dom.get("nodes") or []) if str(n.get("depth")) == "0")
    fresh = None
    if force_new:
        # R17-RERUN-V4: real CDP trusted pointer (never DOM `.click()`).
        await new_chat_real(cdp)
        for _i in range(25):
            if _i % 3 == 0:
                heartbeat({"phase": "bind_active_root", "i": _i})
            await asyncio.sleep(0.8)
            await L.ensure_panel_open(cdp, 6)
            dom = await L.snap(cdp)
            cur = set(n.get("id") for n in (dom.get("nodes") or []) if str(n.get("depth")) == "0")
            new_ids = [x for x in cur if x not in before]
            if new_ids:
                fresh = sorted(new_ids)[-1]; break
    if not fresh:
        fresh = _newest_root(dom.get("nodes") or [])
    if not fresh:
        return None, None
    # F02-R10: fresh chat can exist in DOM before its kernel mapping is persisted
    # (fresh userData + large shared-kernel mirror). Wait (bounded) for the mapping
    # instead of returning a cherry id with kernel=None (root of R10 flaky STALLs).
    kmap = {}
    for _w in range(24):
        kmap = L.kernel_ids_for([fresh])
        if kmap.get(fresh):
            break
        await asyncio.sleep(0.5)
    return fresh, kmap.get(fresh)



def registered_child_row(root_cherry, since_ms):
    """R17 U5 (read-only): newest agents.db child row under root_cherry created after
    since_ms. Returns (cherry_id, kernel_id, error). Used ONLY in existing-root mode to
    correct the kernel->cherry map when the isolated kernel re-creates the root session.
    """
    import sqlite3
    import datetime as _dt
    db = getattr(L, "CHERRY_DB", None)
    if not db or not os.path.exists(str(db)):
        return None, None, "cherry_db_missing"
    try:
        con = sqlite3.connect("file:%s?mode=ro" % str(db).replace("\\", "/"), uri=True)
        rows = list(con.execute(
            "select id, agent_session_id, created_at from sessions "
            "where parent_session_id=? order by created_at desc limit 8", (root_cherry,)))
        con.close()
    except Exception as exc:  # noqa: BLE001
        return None, None, "cherry_db_error:%s" % str(exc)[:100]
    for sid, kid, created in rows:
        ts = None
        try:
            ts = int(_dt.datetime.fromisoformat(str(created).replace("Z", "+00:00")).timestamp() * 1000)
        except Exception:  # noqa: BLE001
            ts = None
        if ts is None or ts >= int(since_ms) - 2000:
            return sid, kid, None
    return None, None, "no_fresh_child_row"


async def fresh_children_of(root_k, since_ms, seen=None, budget_s=55.0, nonce=None):
    seen = seen or set()
    t_end = time.time() + budget_s
    dbg = {}
    last_hb = 0.0
    while time.time() < t_end:
        if time.time() - last_hb > 4:
            heartbeat({"phase": "fresh_children_wait", "root": root_k,
                       "backend": KERNEL_BACKEND,
                       "left_s": round(t_end - time.time(), 1)})
            last_hb = time.time()
        st = L.kernel_map_status()
        sessions = L.kernel_sessions(200)
        cands = []
        if KERNEL_BACKEND == "prokaryon":
            # Parent links are absent from the prokaryon truth DB. The per-sample nonce is
            # the only non-guessing discriminator: the delegated child's prompt carries it.
            nonce_sids = []
            for s in sessions:
                sid = s.get("id")
                if not sid or sid == root_k:
                    continue
                created = int((s.get("time") or {}).get("created") or 0)
                if created and created < since_ms:
                    continue
                if not nonce or not L.truth_db_session_has_text(sid, nonce):
                    continue
                nonce_sids.append(sid)
                upd = int((s.get("time") or {}).get("updated") or created or 1)
                if st.get(sid) == "busy":
                    cands.append((upd or 1, sid, "truth_nonce_busy"))
            dbg = {"backend": KERNEL_BACKEND, "nonce": nonce,
                   "nonce_sessions": nonce_sids,
                   "candidates": [{"id": c[1], "src": c[2]} for c in cands],
                   "root_state": st.get(root_k)}
            if cands:
                cands.sort()
                return cands[-1][1], dbg
            await asyncio.sleep(1.2)
            continue
        for s in sessions:
            if not isinstance(s, dict):
                continue
            sid = s.get("id")
            if not sid or s.get("parentID") != root_k:
                continue
            upd = int((s.get("time") or {}).get("updated") or 0)
            if upd and upd < since_ms:
                continue
            if st.get(sid) == "busy":
                cands.append((upd or 1, sid, "session_list"))
        tree = L.session_tree(root_k, depth=1)
        kids = (tree.get("edges") or {}).get(root_k) or []
        for k in kids:
            if k in seen:
                continue
            if st.get(k) == "busy":
                cands.append((1, k, "children"))
        dbg = {"backend": KERNEL_BACKEND, "candidates": [{"id": c[1], "src": c[2]} for c in cands]}
        if cands:
            cands.sort()
            return cands[-1][1], dbg
        await asyncio.sleep(1.2)
    return None, dbg


def subtree_sessions(root_sid, depth=5):
    t = L.session_tree(root_sid, depth=depth)
    sess = list(t.get("sessions") or [])
    return [s for s in sess if s != root_sid], t.get("edges") or {}


async def wait_subtree_busy(target_k, min_desc, budget=50.0):
    """Wait until target and >=min_desc descendants are busy; return (desc_list, status_map)."""
    end = time.time() + budget
    last = {}
    while time.time() < end:
        st = L.kernel_map_status()
        desc, edges = subtree_sessions(target_k, depth=5)
        busy_desc = [d for d in desc if st.get(d) == "busy"]
        last = {"status": st, "desc": desc, "busy_desc": busy_desc, "edges": edges}
        if st.get(target_k) == "busy" and len(busy_desc) >= min_desc:
            return last
        heartbeat({"phase": "wait_subtree_busy", "target": target_k, "busy_desc": len(busy_desc), "need": min_desc})
        await asyncio.sleep(1.0)
    return last


async def wait_root_idle(root_k, budget=25.0):
    t = time.time() + budget
    last_hb = 0.0
    while time.time() < t:
        if L.kernel_map_status().get(root_k) != "busy":
            return True
        if time.time() - last_hb > 3:
            heartbeat({"phase": "wait_root_idle", "root": root_k,
                       "left_s": round(t - time.time(), 1)})
            last_hb = time.time()
        await asyncio.sleep(1.0)
    return False


async def _wait_ready(cdp, budget=25.0):
    end = time.time() + budget
    while time.time() < end:
        try:
            rs = await cdp.eval("document.readyState", timeout=5)
        except Exception:
            rs = None
        if rs == "complete":
            return True
        heartbeat({"phase": "reload_wait_ready"})
        await asyncio.sleep(0.5)
    return False


async def _reload_rebind_and_anchor(cdp, cherry_child, root_cherry, budget=45.0):
    out = {"anchor_established": False, "attempts": 0, "hits_seen": [], "root_cherry": root_cherry, "steps": []}
    end = time.time() + budget
    while time.time() < end:
        out["attempts"] += 1
        st = {"attempt": out["attempts"]}
        t = time.time()
        try:
            await L.ensure_agents(cdp, 10)
            st["agents_ms"] = round((time.time() - t) * 1000, 1)
            t = time.time()
            await L.ensure_madoka_eureka(cdp, 20)
            st["madoka_ms"] = round((time.time() - t) * 1000, 1)
            t = time.time()
            await L.ensure_panel_open(cdp, 8)
            st["panel_ms"] = round((time.time() - t) * 1000, 1)
        except Exception as exc:
            out.setdefault("errors", []).append(str(exc)[:120])
        t = time.time()
        try:
            # R17-RERUN-V4: NON-KPI re-anchor navigation after reload (not a measured action).
            # DOM click allowed; labelled pointer_mode=dom_click / counts_for_user_path=false.
            out["reselect_root"] = await cdp.eval(
                r"""(()=>{const a=[...document.querySelectorAll('[data-session-id]')];const s=a.find(e=>e.getAttribute('data-session-id')===%s);if(s){s.click();return {ok:true,pointer_mode:'dom_click',counts_for_user_path:false,non_kpi_navigation:true};}return {ok:false,reason:'not_found',pointer_mode:'dom_click',counts_for_user_path:false,non_kpi_navigation:true};})()"""
                % json.dumps(root_cherry), timeout=5)
        except Exception:
            out["reselect_root"] = None
        st["reselect_ms"] = round((time.time() - t) * 1000, 1)
        t = time.time()
        try:
            hits = await cdp.eval(node_hits_js(cherry_child), timeout=5)
        except Exception:
            hits = 0
        st["anchorcheck_ms"] = round((time.time() - t) * 1000, 1)
        st["hits"] = hits
        out["steps"].append(st)
        out["hits_seen"].append(hits)
        if hits:
            out["anchor_established"] = True; break
        heartbeat({"phase": "reload_anchor_wait", "hits": hits, "attempts": out["attempts"]})
        await asyncio.sleep(1.0)
    return out


async def _finish_reload(cdp, rec, cherry_child, reload_issued, root_cherry, root_k):
    rec["reload_ready"] = await _wait_ready(cdp, 25)
    rec["t_reload_ready"] = now_ms()
    if reload_issued is not None:
        rec["reload_boot_ms"] = rec["t_reload_ready"] - int(reload_issued)
    anchor = await _reload_rebind_and_anchor(cdp, cherry_child, root_cherry)
    rec["reload_anchor"] = anchor
    rec["anchor_established"] = bool(anchor.get("anchor_established"))
    rec["t_anchor_established"] = now_ms()
    if rec.get("t_reload_ready") is not None:
        rec["reload_reanchor_ms"] = rec["t_anchor_established"] - rec["t_reload_ready"]
    if not anchor.get("anchor_established"):
        return None
    # State already visible at anchor time (before installing a mutation observer):
    # distinguishes product-converged-during-boot from product-still-running-after-reanchor.
    try:
        rec["state_at_anchor"] = await cdp.eval(state_at_anchor_js(cherry_child), timeout=6) or {}
    except Exception as exc:
        rec["state_at_anchor"] = {"error": str(exc)[:120]}
    rec["t_state_at_anchor"] = now_ms()
    try:
        rec["reload_observer"] = await cdp.eval(OBS_MULTI % json.dumps([cherry_child]), timeout=8) or {}
    except Exception as exc:
        rec["reload_obs_error"] = str(exc)[:160]
    rec["t_observer_install"] = now_ms()
    rd2 = {}; end = time.time() + 30
    while time.time() < end:
        try:
            rd2 = await cdp.eval(READ_MULTI, timeout=5) or {}
        except Exception:
            rd2 = {}
        flips = rd2.get("flips") or {}
        if flips.get(cherry_child) is not None:
            break
        heartbeat({"phase": "reload_wait_flip", "flips": flips})
        await asyncio.sleep(0.2)
    rec["read_post_reload"] = rd2
    rec["mutation_events"] = rd2.get("mut")
    rec["observer_hits"] = max(int((rd2.get("hits") or {}).get(cherry_child) or 0),
                               int(((rec.get("reload_observer") or {}).get("hits") or {}).get(cherry_child) or 0))
    t_ui = (rd2.get("flips") or {}).get(cherry_child)
    rec["t_flip"] = t_ui
    if rec.get("t_anchor_established") and t_ui is not None:
        rec["after_anchor_to_flip_ms"] = round(t_ui - rec["t_anchor_established"], 1)
    if reload_issued is not None and t_ui is not None:
        rec["D_reload_render"] = round(t_ui - reload_issued, 1)
    return t_ui


# ---------------------------------------------------------------- R14-W21 G5 / G8 observability
def _has_child(payload, child):
    try:
        return child in json.dumps(payload, ensure_ascii=False)
    except Exception:  # noqa: BLE001
        return child in str(payload)


async def g5_three_point(child):
    """R14-D G5: bridge + kernel /session/status at busy / +0.6s / +2.0s.

    The 600ms spacing is > the bridge read-coalesce TTL (500ms,
    u0_capacity_params.py readCoalesceTtlMs) so a stale coalesced read cannot fake
    membership. Timings are direct (not a product measurement).
    """
    pts = []
    plan = [("busy", 0.0), ("plus0", 0.6), ("plus2", 1.4)]
    prev = 0.0
    for name, at in plan:
        if at - prev > 0:
            await asyncio.sleep(at - prev)
        prev = at
        kb = L.http_json("GET", L.KERNEL + "/session/status" + L.ROOT_QUERY, timeout=6)
        br = L.http_json("GET", L.BRIDGE + "/api/session/status", timeout=6)
        pts.append({"point": name, "offset_s": at,
                    "kernel_code": kb.get("code"), "bridge_code": br.get("code"),
                    "kernel_seen": _has_child(kb.get("json"), child),
                    "bridge_seen": _has_child(br.get("json"), child),
                    "bridge_body_head": str(br.get("json"))[:300],
                    "kernel_body_head": str(kb.get("json"))[:300]})
    return pts


def g8_truth_times(child):
    """R14-D G8: truth-DB start/terminal/idle timings for one child (read-only).

    The finish *word* vocabulary is NOT frozen (R14 spec O-7) -> the word membership
    stays `null` (UNDECIDABLE(vocab_unfrozen)); the timings themselves are direct.
    """
    out = {"child": child, "types": [], "start_t": None, "terminal_t": None,
           "terminal_reason": None, "idle_t": None, "null_reason": None}
    try:
        con = sqlite3.connect(L.KDB)
        try:
            rows = list(con.execute(
                "select type, data, appended_at_ms from event where aggregate_id=? order by seq",
                (child,)))
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        out["null_reason"] = "truth_db_error:%s" % str(exc)[:120]
        return out
    out["types"] = [r[0] for r in rows]
    for etype, data, ts in rows:
        try:
            d = json.loads(data) if isinstance(data, str) else (data or {})
        except Exception:  # noqa: BLE001
            d = {}
        if etype == "session.created" and out["start_t"] is None:
            out["start_t"] = ts
        if etype == "session.terminal" and out["terminal_t"] is None:
            out["terminal_t"] = ts
            out["terminal_reason"] = d.get("reason")
        if etype == "session.status" and (d.get("status") == "idle") and out["idle_t"] is None:
            out["idle_t"] = ts
    return out


# ---------------------------------------------------------------- one sample
async def collect_sample(cdp, root_state, tier, idx, seen_children, deadline, frame_log=None):
    nonce = "F02%s%d_%d" % (tier[:2].upper(), int(time.time()), idx)
    rec = {"idx": idx, "tier": tier, "nonce": nonce, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "observer_mode": R17_OBSERVER_MODE, "root_mode": R17_ROOT_MODE,
           "root_session_id": R17_ROOT_SESSION_ID,
           "cluster_fullscreen": R17_CLUSTER_FULLSCREEN}
    heartbeat({"phase": "sample_start", "tier": tier, "idx": idx, "nonce": nonce})
    if R17_OBSERVER_MODE == "on":
        try:
            await cdp.eval(LONGTASK_RESET, timeout=5)
        except Exception:  # noqa: BLE001
            pass
    if R155F_SEG_ON:  # R15.5f: per-sample reset (default off => no extra eval)
        try:
            rec["r155f_seg_reset"] = await cdp.eval(R155F_RESET, timeout=5)
        except Exception as exc:  # noqa: BLE001
            rec["r155f_seg_reset"] = {"ok": False, "reason": str(exc)[:160]}
    if time.time() > deadline:
        rec.update(status="TIMEOUT", reason="case_deadline_before_sample"); return rec
    root_k = root_state.get("kernel")
    root_cherry = root_state.get("cherry")
    if root_k:
        idle_ok = await wait_root_idle(root_k, 25)
        if not idle_ok:
            # Injecting into a busy root queues the prompt behind the previous turn
            # -> no fresh busy child -> 55s stall. Fail fast (UNDECIDABLE, not product red).
            rec.update(status="UNDECIDABLE", reason="root_not_idle_after_25s")
            return rec
    since = now_ms() - 1500
    # F02-R10: keep the agents composer reachable across samples (panel/modal state can
    # survive from the previous terminate flow -> FOCUS_CLEAR_JS would fail).
    try:
        await L.ensure_agents(cdp, 6)
        await cdp.eval(CLOSE_MODAL)
    except Exception:
        pass
    # ------------------------------------------------------------------ R17 existing-root
    # BRANCH-ONLY: when --root-mode new (default) this block is a single no-op check and the
    # legacy injection path below is byte-identical (no ensure_panel_open / no extra click).
    if R17_ROOT_MODE == "existing":
        pre = await activate_existing_root(cdp, R17_ROOT_SESSION_ID, budget_s=20.0,
                                           force_click=False)
        rec["root_activation"] = {k: pre.get(k) for k in
                                  ("ok", "blocked", "item_present", "clicked", "node_count",
                                   "label_count", "gate", "fullscreen", "kernel",
                                   "signals", "activation")}
        rec["node_count_pre"] = pre.get("node_count")
        rec["label_count_pre"] = pre.get("label_count")
        if not pre.get("ok"):
            reason = pre.get("blocked") or ("representative_tree_gate:node_count=%s,label_count=%s"
                                            % (pre.get("node_count"), pre.get("label_count")))
            rec.update(status="BLOCKED", reason=reason)
            return rec
        # Re-anchor the freshness window after the (possibly multi-second) UI gate.
        since = now_ms() - 1500
    inj = await inject_robust(cdp, prompt_for(tier, nonce))
    rec["inject_ok"] = bool(inj.get("ok"))
    if not rec["inject_ok"]:
        rec.update(status="UNDECIDABLE", reason="inject_failed", inject=inj); return rec
    if R17_ROOT_MODE == "existing":
        # R17-W2: a prompt on an existing root opens a NEW round; the cluster panel can stay
        # on the previous round, so the fresh child is not in the rendered set. Force the
        # "current" scene tab so the newest round is rendered before anchoring.
        # R17-RERUN-V4: NON-KPI view toggle -> DOM click is allowed but explicitly labelled
        # (pointer_mode=dom_click, counts_for_user_path=False, non_kpi_view_toggle=True).
        try:
            sc = await cdp.eval(
                "(()=>{const b=document.querySelector('[data-scene-btn=\"current\"]');"
                "if(!b)return {ok:false,reason:'no_current_tab',pointer_mode:'dom_click',"
                "counts_for_user_path:false,non_kpi_view_toggle:true};"
                "b.click();return {ok:true,sel:b.getAttribute('aria-selected'),"
                "pointer_mode:'dom_click',counts_for_user_path:false,non_kpi_view_toggle:true};})()",
                timeout=6)
        except Exception as exc:  # noqa: BLE001
            sc = {"ok": False, "reason": "scene_switch_error:%s" % str(exc)[:100]}
        rec["scene_switch"] = sc
        await asyncio.sleep(0.5)
    if not root_state.get("kernel"):
        # F34-R13.5 P7: cherry's `agent_session_id` is backfilled when the first turn starts
        # (observed on the prokaryon stack: the warm empty chat has '' until a prompt runs),
        # so re-read the mapping before falling back to the exact-nonce truth-DB scan.
        bind = {"mapping_checked_s": 0, "mapping": None, "nonce": None}
        if root_cherry:
            for _rb in range(20):
                bind["mapping_checked_s"] = round(_rb * 0.5, 1)
                kmap = L.kernel_ids_for([root_cherry])
                if kmap.get(root_cherry):
                    bind["mapping"] = kmap[root_cherry]
                    break
                await asyncio.sleep(0.5)
        if bind["mapping"]:
            root_state["kernel"] = bind["mapping"]
            seen_children.add(bind["mapping"])
            rec["root_bind_src"] = "cherry_mapping_backfill"
        else:
            w = L.wait_nonce_sessions(nonce, since, budget_s=20, min_count=1)
            hits = w.get("hits") or []
            roots = [h for h in hits if not h.get("parentID")]
            bind["nonce"] = {"n_hits": len(hits), "roots": [h.get("sessionId") for h in roots]}
            if roots:
                root_state["kernel"] = roots[-1]["sessionId"]
                seen_children.add(root_state["kernel"])
                rec["root_bind_src"] = "truth_nonce"
            else:
                rec["nonce_wait"] = w
                rec["root_bind"] = bind
                rec.update(status="UNDECIDABLE", reason="no_active_root_binding(no_mapping)"); return rec
        rec["root_bind"] = bind
    root_k = root_state["kernel"]
    rec["root_kernel"] = root_k
    budget = max(8.0, min(deadline - time.time(), 55.0))
    child, wdbg = await fresh_children_of(root_k, since, seen=seen_children, budget_s=budget,
                                         nonce=nonce)
    rec["tree_wait"] = wdbg
    rec["child_since_ms"] = since
    if not child:
        rec.update(status="UNDECIDABLE", reason="no_fresh_busy_child")
        if KERNEL_BACKEND == "prokaryon":
            # Hard evidence for the attribution (no child was ever created): the root's own
            # model reply + the nonce-bearing session list (root only).
            rec["prokaryon_child_scan"] = {
                "root_state": L.kernel_map_status(root_k),
                "root_reply_head": L.truth_db_last_assistant_text(root_k)[:600],
                "nonce_sessions": (wdbg or {}).get("nonce_sessions"),
                "note": "prokaryon exposes only builtin tool f701_echo; the model reports "
                        "no task tool, so no delegated child session exists to terminate",
            }
        return rec
    seen_children.add(child)

    # R14-W21 D: G5 dual-endpoint three-point membership (bridge 8770 + kernel), sampled
    # before the terminate confirm while the child is genuinely busy.
    try:
        rec["g5"] = await g5_three_point(child)
    except Exception as exc:  # noqa: BLE001
        rec["g5"] = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}

    # ---- subtree snapshot for parent/deep/long-tail; single/chain/reload/tool-in-flight = target only
    min_desc = 3 if tier == "long-tail" else (2 if tier in ("parent", "deep") else 0)
    if min_desc:
        sub_budget = 75.0 if tier == "long-tail" else 50.0
        ws = await wait_subtree_busy(child, min_desc, budget=max(15.0, min(deadline - time.time(), sub_budget)))
        rec["subtree_wait"] = {"desc": ws.get("desc"), "busy_desc": ws.get("busy_desc"),
                               "edges": ws.get("edges")}
        desc_sessions = ws.get("desc") or []
    else:
        desc_sessions = []
    rec["desc_sessions"] = desc_sessions

    cherry_child = None
    cmap = {}
    for _ in range(40):  # F02-R9: cold dev registers child rows slower than R8 (8s -> 20s)
        cmap = L.kernel_to_cherry_map()
        cherry_child = (cmap.get(child) or {}).get("cherry")
        if cherry_child:
            break
        await asyncio.sleep(0.5)
    rec["child_kernel"] = child; rec["child_cherry"] = cherry_child
    if R17_ROOT_MODE == "existing":
        # U5 correction (read-only): on an isolated kernel the fixture root's kernel
        # session is re-created at injection time, so fresh_children_of can resolve the
        # ROOT id as the "child". The registered child row (parent=root, fresh) is the
        # authoritative node identity used by the cluster tree.
        rc, rk, rerr = registered_child_row(R17_ROOT_SESSION_ID, since)
        rec["registered_child_probe"] = {"cherry": rc, "kernel": rk, "error": rerr,
                                         "probe_child_kernel": child, "probe_child_cherry": cherry_child}
        if rc:
            child = rk or child
            cherry_child = rc
            rec["child_kernel"] = child; rec["child_cherry"] = cherry_child
            rec["child_id_source"] = "agents_db_parent_row"
    if not cherry_child:
        rec.update(status="UNDECIDABLE",
                   reason="child_cherry_map_missing" + ("(no_mapping)" if KERNEL_BACKEND == "prokaryon" else ""))
        L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (child, L.ROOT_QUERY), payload={}, timeout=15)
        await wait_root_idle(root_k, 20)
        return rec

    # observed ids: target + descendants that already have cherry mapping
    observed = [cherry_child]
    desc_cherry = {}
    for d in desc_sessions:
        c = (cmap.get(d) or {}).get("cherry")
        if c:
            desc_cherry[d] = c
            if c not in observed:
                observed.append(c)
    rec["desc_cherry"] = desc_cherry

    await L.ensure_panel_open(cdp, 12); await asyncio.sleep(0.4)
    hit = 0
    _iters = max(1, int(R17_ANCHOR_BUDGET_S / 0.4))
    for _i in range(_iters):
        hit = await cdp.eval(node_hits_js(cherry_child))
        if hit:
            break
        if _i % 5 == 0:
            heartbeat({"phase": "anchor_wait", "case": rec.get("case"), "i": _i, "of": _iters, "hit": hit, "budget_s": R17_ANCHOR_BUDGET_S})
        await asyncio.sleep(0.4)
    rec["dom_hits"] = hit
    rec["dom_nodes"] = await cdp.eval(DOM_NODES)
    # R13: classify the real render path from DOM anchors (iso <=160 vs fallback-large >160).
    try:
        _pdom = await cdp.eval(PATH_JS, timeout=8) or {}
        _p, _pr = classify_path(_pdom)
        rec["path_at_anchor"] = {"path": _p, "reason": _pr, "dom": _pdom, "at": now_ms()}
    except Exception as exc:  # noqa: BLE001
        rec["path_at_anchor"] = {"path": "unknown", "reason": "path_probe_error:%s" % str(exc)[:120]}
    try:
        rec["node_anchor"] = await cdp.eval(node_anchor_js(cherry_child), timeout=6) or {}
    except Exception as exc:  # noqa: BLE001
        rec["node_anchor"] = {"error": str(exc)[:120]}
    if not hit:
        # Fallback renders only a 24-row window (ClusterTreeArchive.tsx:46): the freshly
        # created target may legitimately be outside it. That is an observation limit,
        # not a render defect -> keep UNDECIDABLE with a path-aware reason.
        _pth = (rec.get("path_at_anchor") or {}).get("path")
        _why = ("fallback_target_not_in_window" if _pth == "fallback-large"
                else "ui_anchor_zero_no_render_defect_claim")
        rec.update(status="UNDECIDABLE", reason=_why)
        L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (child, L.ROOT_QUERY), payload={}, timeout=15)
        return rec

    # snapshot busy subtree RIGHT BEFORE confirm
    st_pre = L.kernel_map_status()
    busy_pre = [s for s in ([child] + desc_sessions) if st_pre.get(s) == "busy"]
    rec["busy_pre"] = busy_pre

    # open modal (capture t_action = action entry click epoch)
    # R17-RERUN-V4: both node selection and the terminate action are real CDP trusted
    # pointers (node_select_real / terminate_action_real). Never DOM `.click()`.
    rec["node_select"] = await node_select_real(cdp, cherry_child)
    await asyncio.sleep(0.7)
    act = await terminate_action_real(cdp, cherry_child)
    rec["action"] = act
    t_action = (act or {}).get("t_action")
    modal = {}
    for _ in range(40):
        modal = await cdp.eval(L.UI_STATE_JS)
        if (modal or {}).get("terminateModalOpen"):
            break
        await asyncio.sleep(0.2)
    rec["modal_open"] = (modal or {}).get("terminateModalOpen")
    if not rec["modal_open"]:
        rec.update(status="UNDECIDABLE", reason="terminate_modal_not_open")
        L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (child, L.ROOT_QUERY), payload={}, timeout=15)
        return rec

    # install multi-node observer BEFORE confirm (terminal MO flip observation is needed
    # in BOTH observer modes; `synth` is the H-A post-MO synthetic block, if requested).
    if R17_SYNTHETIC_POSTMO_MS > 0:
        try:
            await cdp.eval("(()=>{window.__r17_synth_ms=%d;return true;})()"
                           % int(R17_SYNTHETIC_POSTMO_MS), timeout=5)
        except Exception:  # noqa: BLE001
            pass
    rec["observer"] = await cdp.eval((OBS_MULTI_SYNTH if R17_SYNTHETIC_POSTMO_MS > 0
                                      else OBS_MULTI) % json.dumps(observed))
    hits_map = (rec["observer"] or {}).get("hits") or {}
    rec["observer_hits"] = int(hits_map.get(cherry_child) or 0)
    if not rec["observer_hits"]:
        rec.update(status="UNDECIDABLE", reason="observer_not_established")
        await cdp.eval(CLOSE_MODAL)
        L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (child, L.ROOT_QUERY), payload={}, timeout=15)
        return rec

    # tool-in-flight: snapshot target tool parts immediately before confirm; require >=1 in-flight
    if tier == "tool-in-flight":
        rec["in_flight_tools"] = read_in_flight_tools(child)
        rec["in_flight_count"] = len([t for t in rec["in_flight_tools"]
                                      if t.get("status") in ("running", "pending")])
        if not in_flight_ok(rec["in_flight_tools"]):
            rec.update(status="UNDECIDABLE", reason="no_in_flight_tool_at_confirm",
                       in_flight=rec["in_flight_tools"])
            await cdp.eval(CLOSE_MODAL)
            L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (child, L.ROOT_QUERY), payload={}, timeout=15)
            return rec

    # R17 H-8: independent paint baseline BEFORE the confirm click (node bbox clip).
    if R17_PAINT_IND_ON:
        try:
            rec["paint_baseline"] = await capture_paint_baseline(cdp, cherry_child)
        except Exception as exc:  # noqa: BLE001
            rec["paint_baseline"] = {"enabled": True, "ok": False,
                                     "null_reason": "baseline_error:%s" % str(exc)[:160]}
    # R17 H-5: reset the read-only commit/notify counters just before the click.
    rec["instr_reset"] = ({"ok": False, "reason": "instr_off"} if not R17_INSTR_ON
                          else None)
    if R17_INSTR_ON:
        try:
            rec["instr_reset"] = await cdp.eval(INSTR_RESET, timeout=5)
        except Exception as exc:  # noqa: BLE001
            rec["instr_reset"] = {"ok": False, "reason": "instr_reset_error:%s" % str(exc)[:160]}

    # R17 H-O: C3 first-visible-feedback observer is ONLY armed in observer=on mode.
    # OFF is the product baseline: no feedback arm, no paint mark read, no longtask/prof.
    if R17_OBSERVER_MODE == "on":
        try:
            rec["c3_feedback_arm"] = await cdp.eval(C3_FEEDBACK_ARM, timeout=6)
        except Exception as exc:  # noqa: BLE001
            rec["c3_feedback_arm"] = {"ok": False,
                                      "reason": "c3_feedback_arm_error:%s" % str(exc)[:160]}
    else:
        rec["c3_feedback_arm"] = {"skipped": True, "reason": "observer_off"}

    # R15.5f P2-instr: start the CDP CPU profiler just before the confirm click.
    if R155F_PROF_ON:
        try:
            rec["r155f_prof_start"] = await r155f_prof_start(cdp)
        except Exception as exc:  # noqa: BLE001
            rec["r155f_prof"] = {"present": False,
                                 "null_reason": "r155f_prof_start_error:%s" % str(exc)[:160]}
            try:
                await cdp.cmd("Profiler.disable", {}, timeout=8)
            except Exception:  # noqa: BLE001
                pass

    py_before = now_ms()
    confirm = await confirm_real_click(cdp)
    py_after = now_ms()
    rec["confirm"] = confirm
    if not (confirm or {}).get("ok"):
        rec.update(status="UNDECIDABLE", reason="confirm_click_failed", confirm=confirm)
        if R155F_PROF_ON and isinstance(rec.get("r155f_prof_start"), dict):
            try:
                await r155f_prof_stop(cdp)  # stop+disable; discard an aborted profile
            except Exception:  # noqa: BLE001
                try:
                    await cdp.cmd("Profiler.disable", {}, timeout=8)
                except Exception:  # noqa: BLE001
                    pass
        L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (child, L.ROOT_QUERY), payload={}, timeout=15)
        return rec
    t_decide = confirm.get("decide")
    rec["t_action"] = t_action
    rec["clock_skew_ms"] = round(t_decide - (py_before + py_after) / 2.0, 1) if t_decide else None
    # R17 H-8: start the independent screenshot poll CONCURRENTLY with the MO/flip watch.
    paint_task = None
    if R17_PAINT_IND_ON and (rec.get("paint_baseline") or {}).get("ok"):
        paint_task = asyncio.create_task(
            poll_paint_ind(cdp, rec["paint_baseline"], 4.0))

    # chain: repeated aborts (idempotency); record-first for stable frameId
    pre_record = {"t_record": None, "src": None, "info": None, "waited_ms": None}
    if tier == "chain":
        cur = {}
        try:
            cur = await cdp.eval(READ_MULTI, timeout=5) or {}
        except Exception:
            cur = {}
        want = (cur or {}).get("rec")
        t0 = time.time(); t_end = t0 + 3.0
        while time.time() < t_end:
            pt, pinfo, psrc = read_t_record_anywhere(child, want_frame=want)
            if pt is not None:
                pre_record.update(t_record=pt, src=psrc, info=pinfo); break
            await asyncio.sleep(0.3)
        pre_record["waited_ms"] = round((time.time() - t0) * 1000, 1)
        rec["record_pre_repeat"] = pre_record
        reps = []
        for i in range(2):
            r = L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (child, L.ROOT_QUERY), payload={}, timeout=10)
            reps.append({"i": i, "code": r.get("code")})
        rec["repeat_aborts"] = reps
        pt2, pinfo2, psrc2 = read_t_record_anywhere(child, want_frame=want)
        rec["record_after_repeat"] = {"t_record": pt2, "src": psrc2, "info": pinfo2,
                                      "frame_stable": bool(pre_record.get("info") and pinfo2
                                                           and pre_record["info"].get("frameId") == pinfo2.get("frameId"))}
        heartbeat({"phase": "chain_aborts", "idx": idx, "reps": reps,
                   "frame_stable": rec["record_after_repeat"].get("frame_stable")})

    reload_issued = None
    if tier == "reload":
        t0 = time.time(); t_end = t0 + 3.0
        while time.time() < t_end:
            pt, pinfo, psrc = read_t_record_anywhere(child, want_frame=None)
            if pt is not None:
                pre_record.update(t_record=pt, src=psrc, info=pinfo); break
            await asyncio.sleep(0.3)
        pre_record["waited_ms"] = round((time.time() - t0) * 1000, 1)
        rec["record_pre_reload"] = pre_record
        try:
            await cdp.cmd("Page.reload", {"ignoreCache": False}, timeout=10)
            reload_issued = now_ms(); rec["reload_issued_at"] = reload_issued
        except Exception as exc:
            rec["reload_error"] = str(exc)[:120]
        t_ui = await _finish_reload(cdp, rec, cherry_child, reload_issued, root_cherry, root_k)
        rd = rec.get("read_post_reload") or {}
    else:
        t_flip = time.time() + 60; rd = {}; last_hb = time.time()
        while time.time() < t_flip:
            try:
                rd = await cdp.eval(READ_MULTI, timeout=3) or {}
            except Exception:
                rd = {}
            flips = rd.get("flips") or {}
            if flips.get(cherry_child) is not None:
                break
            if time.time() - last_hb > 3:
                heartbeat({"phase": "waiting_flip", "tier": tier, "idx": idx}); last_hb = time.time()
            await asyncio.sleep(0.1)
        rec["read"] = rd
        rec["observer_hits"] = max(rec.get("observer_hits") or 0, int((rd.get("hits") or {}).get(cherry_child) or 0))
        rec["mutation_events"] = (rd or {}).get("mut")
        t_ui = (rd.get("flips") or {}).get(cherry_child)
    # F02-R9: post-flip short re-read to capture paint. Only observer=on reads the
    # product paint mark (H-O: OFF is the product baseline and must not read paint).
    marks = (rd or {}).get("m") or {}
    if t_ui is not None and (R17_OBSERVER_MODE == "on" or R17_PAINT_IND_ON):
        _marks_deadline = time.time() + 1.2
        while time.time() < _marks_deadline:
            if (marks.get("paint") or {}).get(cherry_child) is not None:
                break
            await asyncio.sleep(0.05)
            try:
                _rd3 = await cdp.eval(READ_MULTI, timeout=5) or {}
            except Exception:
                _rd3 = {}
            _m3 = _rd3.get("m") or {}
            if _m3:
                marks = _m3
    # H-O literal: observer=off does NOT read the product paint mark (unless the PAINT-IND
    # arm needs it as an H-8 reference). commit marks are always kept (needed for D_DOM_MO).
    if R17_OBSERVER_MODE != "on" and not R17_PAINT_IND_ON:
        marks = {k: v for k, v in marks.items() if k != "paint"}
    rec["marks"] = marks
    rec["seq"] = (rd or {}).get("seq")
    # R17 H-5: read the read-only commit/notify counters.
    instr_read = {"present": False, "null_reason": "instr_off"}
    if R17_INSTR_ON:
        try:
            instr_read = await cdp.eval(INSTR_READ, timeout=6) or {}
        except Exception as exc:  # noqa: BLE001
            instr_read = {"present": False,
                          "null_reason": "instr_read_error:%s" % str(exc)[:160]}
    # R17 H-8: collect the independent screenshot result (never block the sample >5s).
    paint_res = {"enabled": bool(R17_PAINT_IND_ON), "t_paint_ind": None,
                 "t_paint_ind_abs": None, "null_reason": None}
    if R17_PAINT_IND_ON:
        if paint_task is None:
            paint_res["null_reason"] = "paint_baseline_unusable:" + str(
                (rec.get("paint_baseline") or {}).get("null_reason"))
        else:
            try:
                paint_res = await asyncio.wait_for(paint_task, timeout=5.0)
            except Exception as exc:  # noqa: BLE001
                try:
                    paint_task.cancel()
                except Exception:  # noqa: BLE001
                    pass
                paint_res = {"enabled": True, "t_paint_ind": None, "t_paint_ind_abs": None,
                             "null_reason": "paint_poll_timeout:%s" % str(exc)[:120],
                             "selfcheck": {"ok": False, "bytes_ok": None, "hash_ok": None,
                                           "clip_ok": None,
                                           "clip_mode": (rec.get("paint_baseline") or {}).get("clip_mode")}}
    # R17 C3: read the first-visible-feedback observer ONLY in observer=on mode.
    if R17_OBSERVER_MODE == "on":
        try:
            rec["c3_feedback"] = await cdp.eval(C3_FEEDBACK_READ, timeout=6)
        except Exception as exc:  # noqa: BLE001
            rec["c3_feedback"] = {"present": False,
                                  "null_reason": "c3_feedback_read_error:%s" % str(exc)[:160]}
    else:
        rec["c3_feedback"] = {"present": False, "null_reason": "observer_off"}
    # R15.5f P2-instr: read the commit->DOM segment (only when --r155f-seg on).
    # Timelines DOM writes/reads/dispatch/storage/rAF/observer + longtasks in
    # [t_commit-60, t_ui+80]; a missing t_commit falls back to t0..t0+1e9 in JS.
    if R155F_SEG_ON:
        try:
            _t_commit = _mark_of(marks, "commit", cherry_child)
            _seg_payload = {"cid": cherry_child}
            if _t_commit is None:
                _seg_payload["t_from"] = None
                _seg_payload["t_to"] = None
            else:
                _seg_payload["t_from"] = round(_t_commit - 60.0, 3)
                _seg_payload["t_to"] = round(
                    (t_ui if t_ui is not None else (_t_commit + 600.0)) + 80.0, 3)
            _seg_expr = R155F_READ.replace("__ARG__", json.dumps(_seg_payload))
            rec["r155f_seg"] = await cdp.eval(_seg_expr, timeout=8)
        except Exception as exc:  # noqa: BLE001
            rec["r155f_seg"] = {"null_reason": "r155f_seg_read_error:%s" % str(exc)[:160]}
    # R15.5f P2-instr: stop the profiler once t_ui is known (before uninstall) and map
    # it onto [t_commit, t_ui]; any failure here must not affect seg/measurement.
    if R155F_PROF_ON and isinstance(rec.get("r155f_prof_start"), dict):
        try:
            _js0 = _num((rec.get("r155f_prof_start") or {}).get("js0"))
            _prof = await r155f_prof_stop(cdp)
            _t_commit_prof = _mark_of(marks, "commit", cherry_child)
            rec["r155f_prof"] = prof_summary_of(
                _prof.get("profile"), _js0, _num(_prof.get("js1")), _t_commit_prof, t_ui)
            # R15.5f RUN3: persist the RAW Profiler.stop payload (nodes/samples/timeDeltas/
            # startTime/endTime) so the window can be INDEPENDENTLY recomputed. Written to a
            # sibling file (not timeline.json) by amain() to keep the timeline lean.
            rec["r155f_prof_raw"] = (_prof.get("profile")
                                     if isinstance(_prof.get("profile"), dict) else None)
        except Exception as exc:  # noqa: BLE001
            rec["r155f_prof"] = {"present": False,
                                 "null_reason": "r155f_prof_stop_error:%s" % str(exc)[:160]}
            try:
                await cdp.cmd("Profiler.disable", {}, timeout=8)
            except Exception:  # noqa: BLE001
                pass
    # R14-W21 C: final label layout hash (post-paint; requires two consecutive stable reads).
    try:
        _l1 = await cdp.eval(LAYOUT_JS, timeout=8) or {}
        _l2 = _l1
        _stable = False
        for _ in range(5):
            await asyncio.sleep(0.15)
            _l2 = await cdp.eval(LAYOUT_JS, timeout=8) or {}
            if _l2.get("layout_hash") == _l1.get("layout_hash"):
                _stable = True
                break
            _l1 = _l2
        rec["layout"] = {"label_count": _l2.get("count"),
                         "layout_hash": _l2.get("layout_hash"),
                         "layout_hash_raw": _l2.get("layout_hash_raw"),
                         "stable": _stable,
                         "geom_head": (_l2.get("geom") or "")[:600],
                         "null_reason": None if _l2.get("count") is not None else "layout_probe_missing"}
    except Exception as exc:  # noqa: BLE001
        rec["layout"] = {"label_count": None, "layout_hash": None,
                         "null_reason": "layout_probe_error:%s" % str(exc)[:120]}
    if isinstance(rec.get("layout"), dict):
        rec["layout"].update({
            "root_mode": R17_ROOT_MODE,
            "root_session_id": R17_ROOT_SESSION_ID,
            "cluster_fullscreen": R17_CLUSTER_FULLSCREEN,
            "node_count_pre": rec.get("node_count_pre"),
            "label_count_pre": rec.get("label_count_pre"),
        })
    _route_ded = (marks.get("route_dedicated") or {}).get(cherry_child)
    _route_chk = (marks.get("route_chunk") or {}).get(cherry_child)
    rec["route"] = "dedicated" if _route_ded is not None else ("chunk" if _route_chk is not None else None)
    rec["route_ok"] = route_ok(rec["route"], EXPECTED_TERMINAL_ROUTE)
    rec["t_ui"] = t_ui
    rec["ui_flips"] = (rd or {}).get("flips")
    # R13: path at flip (the path the terminated node actually rendered on).
    try:
        _pdom2 = await cdp.eval(PATH_JS, timeout=8) or {}
        _p2, _pr2 = classify_path(_pdom2)
        rec["path_at_flip"] = {"path": _p2, "reason": _pr2, "dom": _pdom2, "at": now_ms()}
    except Exception as exc:  # noqa: BLE001
        rec["path_at_flip"] = {"path": "unknown", "reason": "path_probe_error:%s" % str(exc)[:120]}

    # read kernel + record (retry)
    t_kernel = None; t_record = None; ksrc = None; rsrc = None; rinfo = None
    for _ in range(10):
        t_kernel, ksrc = read_t_kernel(child)
        t_record, rinfo, rsrc = read_t_record_anywhere(child, want_frame=(rd or {}).get("rec"))
        if t_record is None and pre_record.get("t_record") is not None:
            t_record, rinfo, rsrc = pre_record["t_record"], pre_record.get("info"), "pre:" + str(pre_record.get("src"))
        if t_kernel is not None and t_record is not None:
            break
        await asyncio.sleep(0.5)
    rec["t_decide"] = t_decide
    rec["t_kernel"] = t_kernel; rec["kernel_src"] = ksrc
    rec["t_record"] = t_record; rec["record_src"] = rsrc; rec["record_info"] = rinfo

    # ---- F02-R11: frame emit + renderer segments + identity (additive; no R10 field removed)
    _fe_all = read_frame_emits(frame_log)
    frame_emit, _fe_reason, _fe_anchor = pick_frame_emit_r13(
        _fe_all.get("emits") or {}, cherry_child, t_record, t_decide)
    rec["frame_emit"] = frame_emit
    rec["frame_emit_source"] = {"log": _fe_all.get("path"), "exists": _fe_all.get("exists"),
                                "bytes_read": _fe_all.get("bytes_read"),
                                "log_size_bytes": _fe_all.get("log_size_bytes"),
                                "reason": _fe_reason, "pick_anchor": _fe_anchor}
    rec["r11_segments"] = compute_r11_segments(marks, cherry_child, t_ui, frame_emit)
    rec["B_render"] = b_render_of(t_ui, frame_emit)
    rec["r11_identity"] = r11_identity(rec)

    # descendant kernel stop times (thorough stop): accept only completed >= t_decide-1000
    desc_stop = {}
    for d in desc_sessions:
        dk, dsrc = read_t_kernel(d)
        if dk is None:
            desc_stop[d] = {"t_kernel": None, "src": dsrc, "stale": None}
        else:
            desc_stop[d] = {"t_kernel": dk, "src": dsrc, "stale": bool(t_decide and dk < t_decide - 1000)}
    rec["desc_stop"] = desc_stop
    valid_desc = [v["t_kernel"] for v in desc_stop.values()
                  if v.get("t_kernel") is not None and not v.get("stale")]
    t_stop_last = max(valid_desc) if valid_desc else None
    rec["t_stop_last"] = t_stop_last
    flips = (rd or {}).get("flips") or {}
    ui_flip_vals = [flips.get(c) for d, c in desc_cherry.items() if flips.get(c) is not None]
    if t_ui is not None:
        ui_flip_vals.append(t_ui)
    t_ui_last = max(ui_flip_vals) if ui_flip_vals else None

    _row = L.db_session_row(child) or {}
    _parent = _row.get("parent_id") or root_k
    nrec = count_terminal_records(_parent, child)
    rec["terminal_record_frames"] = nrec
    rec["duplicate_records"] = (nrec - 1) if isinstance(nrec, int) and nrec >= 1 else None

    # R14-W21 D: longtask + G8 truth-timing observations (read-only).
    # H-O: longtask is observer=on only (OFF = product baseline, no extra observer).
    if R17_OBSERVER_MODE == "on":
        try:
            rec["longtask"] = await cdp.eval(LONGTASK_READ, timeout=6) or {}
        except Exception as exc:  # noqa: BLE001
            rec["longtask"] = {"null_reason": "longtask_read_error:%s" % str(exc)[:120]}
    else:
        rec["longtask"] = {"n": None, "max_ms": None, "entries": None,
                           "null_reason": "observer_off_longtask_not_installed"}
    try:
        rec["g8"] = g8_truth_times(child)
    except Exception as exc:  # noqa: BLE001
        rec["g8"] = {"null_reason": "g8_read_error:%s" % str(exc)[:120]}

    # ---- R17 H-5 / H-8 faces: materialize instr.json + paint_ind with explicit reasons.
    t_commit_final = _mark_of(marks, "commit", cherry_child)
    if R17_INSTR_ON and isinstance(instr_read, dict) and instr_read.get("present"):
        seq_list = instr_read.get("seq") if isinstance(instr_read.get("seq"), list) else None
        cseq_idx, cseq_reason = None, None
        if seq_list is not None:
            hits = [i for i, e in enumerate(seq_list)
                    if isinstance(e, dict) and e.get("stage") == "commit"
                    and e.get("id") == cherry_child]
            cseq_idx = hits[0] if hits else None
            cseq_reason = None if hits else "no_commit_entry_for_target_in_f02seq"
        else:
            cseq_reason = "f02seq_not_captured__eureka_f02r9b_seq_not_honored_in_renderer"
        ids = _truth_terminal_ids(sid_k)
        _hook_ok = instr_read.get("oncommit_attached") is True
        _hook_reason = (None if _hook_ok else
                        (instr_read.get("null_reason") or "no_react_devtools_global_hook"))
        _disp_ok = instr_read.get("dispatch_attached") is True
        rec["instr"] = {
            "enabled": True,
            "root_commit_count": {
                "value": (instr_read.get("root_commit_count") if _hook_ok else None),
                "null_reason": (None if _hook_ok else _hook_reason)},
            "subtree_commit_count": {
                "value": (instr_read.get("subtree_commit_count") if _hook_ok else None),
                "null_reason": (None if _hook_ok else _hook_reason)},
            "instrument_seq": {
                "value": (instr_read.get("instrument_seq") if _hook_ok else None),
                "kind": "device_ordinal_not_product_seq",
                "null_reason": (None if _hook_ok else _hook_reason)},
            "commit_seq": {"value": cseq_idx, "null_reason": cseq_reason,
                           "source": ("product___f02seq" if seq_list is not None else "instr")},
            "notify_sources": {
                "cluster": (instr_read.get("notify_cluster") if _disp_ok else None),
                "session": (instr_read.get("notify_session") if _disp_ok else None),
                "null_reason": (None if _disp_ok else "dispatch_wrapper_not_attached")},
            "registry_listener": {
                "value": None,
                "null_reason": "registry_listener_invocations_not_readonly_observable"},
            "runId": ids["runId"],
            "terminalId": ids["terminalId"],
            "selfcheck": {"hook_present": instr_read.get("hook_present"),
                          "oncommit_attached": instr_read.get("oncommit_attached"),
                          "dispatch_attached": instr_read.get("dispatch_attached"),
                          "errors": instr_read.get("errors")},
            "raw": instr_read,
        }
    else:
        rec["instr"] = empty_instr("instr_off" if not R17_INSTR_ON
                                   else str((instr_read or {}).get("null_reason")
                                            or "instr_unavailable"))
    if R17_PAINT_IND_ON:
        paint_res = dict(paint_res or {})
        paint_res["enabled"] = True
        paint_res["t_commit"] = t_commit_final
        paint_res["t_paint_raf_abs"] = _mark_of(marks, "paint", cherry_child)
        if paint_res.get("t_paint_ind_abs") is not None and t_commit_final is not None:
            paint_res["t_paint_ind"] = round(paint_res["t_paint_ind_abs"] - t_commit_final, 1)
        if paint_res.get("t_paint_ind_abs") is not None and t_ui is not None:
            paint_res["after_ui"] = bool(paint_res["t_paint_ind_abs"] >= t_ui)
        rec["paint_ind"] = paint_res
    else:
        rec["paint_ind"] = {"enabled": False, "t_paint_ind": None,
                            "t_paint_ind_abs": None, "null_reason": "paint_ind_off",
                            "selfcheck": {"ok": None, "bytes_ok": None, "hash_ok": None,
                                          "clip_ok": None, "clip_mode": None}}

    if t_kernel is not None and t_record is not None and t_ui is not None:
        d = {}
        if t_decide:
            d["D_click"] = round(t_decide - t_action, 1) if t_action else None
            d["D_abort"] = round(t_kernel - t_decide, 1)
        d["D_record"] = round(t_record - t_kernel, 1)
        d["D_proj"] = round(t_ui - t_record, 1)
        d["D_total_kernel"] = round(t_ui - t_kernel, 1)
        if t_decide:
            d["D_total_click"] = round(t_ui - t_decide, 1)
            if t_action:
                d["D_total_action"] = round(t_ui - t_action, 1)
        d = {k: v for k, v in d.items() if v is not None}
        if t_stop_last is not None and t_kernel is not None:
            d["D_stop_spread"] = round(t_stop_last - t_kernel, 1)
            if t_record is not None:
                d["D_record_to_stop"] = round(t_stop_last - t_record, 1)
        if t_stop_last is not None and t_ui_last is not None:
            d["D_stop_to_ui"] = round(t_ui_last - t_stop_last, 1)
        if t_decide and t_ui_last is not None:
            d["D_total_click_deep"] = round(t_ui_last - t_decide, 1)
        rec["deltas"] = d
    j = judge(rec); rec.update(judge=j); rec["status"] = "OK"
    if not rec.get("route_ok"):
        rec["status"] = "UNDECIDABLE"
        rec["reason"] = "route_mismatch:%s!=%s" % (rec.get("route"), EXPECTED_TERMINAL_ROUTE)
    heartbeat({"phase": "sample_done", "idx": idx, "verdict": j.get("verdict"),
               "D_total_click": (rec.get("deltas") or {}).get("D_total_click"),
               "D_proj": (rec.get("deltas") or {}).get("D_proj")})
    return rec


async def _multi_root_and_leaf(cdp, nonce, deadline):
    """Create a fresh root, inject a busy-leaf prompt, wait for a busy child. Returns dict."""
    out = {"ok": False}
    root_cherry, root_k = await bind_active_root(cdp)
    since = now_ms() - 1500
    inj = await inject_robust(cdp, prompt_for("multi-session", nonce))
    out["inject_ok"] = bool(inj.get("ok"))
    out["inject"] = inj
    if not root_k:
        w = L.wait_nonce_sessions(nonce, since, budget_s=20, min_count=1)
        roots = [h for h in w.get("hits") or [] if not h.get("parentID")]
        out["nonce_wait"] = w
        if roots:
            root_k = roots[-1]["sessionId"]
    if not root_k:
        out["reason"] = "no_root_kernel_binding"
        return out
    budget = max(10.0, min(deadline - time.time(), 45.0))
    leaf, dbg = await fresh_children_of(root_k, since, set(), budget_s=budget, nonce=nonce)

    out.update(root_cherry=root_cherry, root_kernel=root_k, leaf_kernel=leaf,
               tree_wait=dbg, since=since)
    if not leaf:
        out["reason"] = "no_busy_leaf"
        return out
    out["ok"] = True
    return out


async def collect_multi_session(cdp, idx, deadline, frame_log=None):
    """Two concurrent roots (A,B) each with a busy leaf; abort B's leaf, assert A still busy."""
    nonce = "F02MS%d_%d" % (int(time.time()), idx)
    rec = {"idx": idx, "tier": "multi-session", "nonce": nonce,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "observer_mode": R17_OBSERVER_MODE}
    heartbeat({"phase": "sample_start", "tier": "multi-session", "idx": idx})
    A = await _multi_root_and_leaf(cdp, nonce + "A", deadline)
    rec["rootA"] = {k: v for k, v in A.items() if k != "inject"}
    if not A.get("ok"):
        rec.update(status="UNDECIDABLE", reason="rootA_" + str(A.get("reason"))); return rec
    B = await _multi_root_and_leaf(cdp, nonce + "B", deadline)
    rec["rootB"] = {k: v for k, v in B.items() if k != "inject"}
    if not B.get("ok"):
        rec.update(status="UNDECIDABLE", reason="rootB_" + str(B.get("reason")))
        L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (A["leaf_kernel"], L.ROOT_QUERY), payload={}, timeout=15)
        return rec
    leafA, leafB = A["leaf_kernel"], B["leaf_kernel"]
    st = L.kernel_map_status()
    rec["a_busy_at_b_ready"] = st.get(leafA) == "busy"
    rec["busy_pre"] = [s for s in (leafA, leafB) if st.get(s) == "busy"]
    if not rec["a_busy_at_b_ready"]:
        rec.update(status="UNDECIDABLE", reason="isolation_witness_not_busy_before_abort")
        for s in (leafA, leafB):
            L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (s, L.ROOT_QUERY), payload={}, timeout=15)
        return rec

    cmap = {}
    cherryB = None
    for _ in range(16):
        cmap = L.kernel_to_cherry_map()
        cherryB = (cmap.get(leafB) or {}).get("cherry")
        if cherryB:
            break
        await asyncio.sleep(0.5)
    rec["child_kernel"] = leafB; rec["child_cherry"] = cherryB
    rec["rootB_cherry"] = B.get("root_cherry")
    if not cherryB:
        rec.update(status="UNDECIDABLE", reason="child_cherry_map_missing")
        for s in (leafA, leafB):
            L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (s, L.ROOT_QUERY), payload={}, timeout=15)
        return rec

    await L.ensure_panel_open(cdp, 12); await asyncio.sleep(0.4)
    hit = 0
    _iters = max(1, int(R17_ANCHOR_BUDGET_S / 0.4))
    for _i in range(_iters):
        hit = await cdp.eval(node_hits_js(cherryB))
        if hit:
            break
        if _i % 5 == 0:
            heartbeat({"phase": "anchor_wait", "case": rec.get("case"), "i": _i, "of": _iters, "hit": hit, "budget_s": R17_ANCHOR_BUDGET_S})
        await asyncio.sleep(0.4)
    rec["dom_hits"] = hit
    if not hit:
        rec.update(status="UNDECIDABLE", reason="ui_anchor_zero_no_render_defect_claim")
        for s in (leafA, leafB):
            L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (s, L.ROOT_QUERY), payload={}, timeout=15)
        return rec

    # R17-RERUN-V4: real CDP trusted pointers for node select + terminate action.
    rec["node_select"] = await node_select_real(cdp, cherryB)
    await asyncio.sleep(0.7)
    act = await terminate_action_real(cdp, cherryB)
    rec["action"] = act
    t_action = (act or {}).get("t_action")
    modal = {}
    for _ in range(40):
        modal = await cdp.eval(L.UI_STATE_JS)
        if (modal or {}).get("terminateModalOpen"):
            break
        await asyncio.sleep(0.2)
    rec["modal_open"] = (modal or {}).get("terminateModalOpen")
    if not rec["modal_open"]:
        rec.update(status="UNDECIDABLE", reason="terminate_modal_not_open")
        for s in (leafA, leafB):
            L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (s, L.ROOT_QUERY), payload={}, timeout=15)
        return rec

    rec["observer"] = await cdp.eval(OBS_MULTI % json.dumps([cherryB]))
    rec["observer_hits"] = int(((rec["observer"] or {}).get("hits") or {}).get(cherryB) or 0)
    if not rec["observer_hits"]:
        rec.update(status="UNDECIDABLE", reason="observer_not_established")
        await cdp.eval(CLOSE_MODAL)
        for s in (leafA, leafB):
            L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (s, L.ROOT_QUERY), payload={}, timeout=15)
        return rec

    py_before = now_ms()
    confirm = await confirm_real_click(cdp)
    py_after = now_ms()
    rec["confirm"] = confirm
    if not (confirm or {}).get("ok"):
        rec.update(status="UNDECIDABLE", reason="confirm_click_failed", confirm=confirm)
        for s in (leafA, leafB):
            L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (s, L.ROOT_QUERY), payload={}, timeout=15)
        return rec
    t_decide = confirm.get("decide")
    rec["t_action"] = t_action
    rec["clock_skew_ms"] = round(t_decide - (py_before + py_after) / 2.0, 1) if t_decide else None

    t_flip = time.time() + 20; rd = {}; last_hb = time.time()
    while time.time() < t_flip:
        try:
            rd = await cdp.eval(READ_MULTI, timeout=5) or {}
        except Exception:
            rd = {}
        if (rd.get("flips") or {}).get(cherryB) is not None:
            break
        if time.time() - last_hb > 3:
            heartbeat({"phase": "waiting_flip", "tier": "multi-session", "idx": idx}); last_hb = time.time()
        await asyncio.sleep(0.1)
    rec["read"] = rd
    rec["observer_hits"] = max(rec.get("observer_hits") or 0, int((rd.get("hits") or {}).get(cherryB) or 0))
    rec["mutation_events"] = (rd or {}).get("mut")
    t_ui = (rd.get("flips") or {}).get(cherryB)
    rec["t_ui"] = t_ui
    # R13: path (multi-session has no separate anchor/flip probe; record the end-state path).
    try:
        _pdom3 = await cdp.eval(PATH_JS, timeout=8) or {}
        _p3, _pr3 = classify_path(_pdom3)
        rec["path_at_end"] = {"path": _p3, "reason": _pr3, "dom": _pdom3, "at": now_ms()}
    except Exception as exc:  # noqa: BLE001
        rec["path_at_end"] = {"path": "unknown", "reason": "path_probe_error:%s" % str(exc)[:120]}

    t_kernel = None; t_record = None
    for _ in range(10):
        t_kernel, ksrc = read_t_kernel(leafB)
        t_record, rinfo, rsrc = read_t_record_anywhere(leafB, want_frame=(rd or {}).get("rec"))
        if t_kernel is not None and t_record is not None:
            break
        await asyncio.sleep(0.5)
    rec["t_decide"] = t_decide
    rec["t_kernel"] = t_kernel; rec["kernel_src"] = ksrc
    rec["t_record"] = t_record; rec["record_src"] = rsrc; rec["record_info"] = rinfo

    # ---- F02-R11 (multi-session): frame emit + segments + identity (additive)
    _ms_marks = (rd or {}).get("m") or {}
    rec["marks"] = _ms_marks
    _fe_all = read_frame_emits(frame_log)
    frame_emit, _fe_reason, _fe_anchor = pick_frame_emit_r13(
        _fe_all.get("emits") or {}, cherryB, t_record, t_decide)
    rec["frame_emit"] = frame_emit
    rec["frame_emit_source"] = {"log": _fe_all.get("path"), "exists": _fe_all.get("exists"),
                                "bytes_read": _fe_all.get("bytes_read"),
                                "log_size_bytes": _fe_all.get("log_size_bytes"),
                                "reason": _fe_reason, "pick_anchor": _fe_anchor}
    rec["r11_segments"] = compute_r11_segments(_ms_marks, cherryB, t_ui, frame_emit)
    rec["B_render"] = b_render_of(t_ui, frame_emit)
    rec["r11_identity"] = r11_identity(rec)

    st_after = L.kernel_map_status()
    rec["isolation"] = {
        "target_kernel": leafB, "target_status_after": st_after.get(leafB),
        "other_kernel": leafA, "other_status_after": st_after.get(leafA),
        "ok": isolation_ok(st_after.get(leafB), st_after.get(leafA)),
    }

    if t_kernel is not None and t_record is not None and t_ui is not None and t_decide:
        d = {"D_abort": round(t_kernel - t_decide, 1),
             "D_record": round(t_record - t_kernel, 1),
             "D_proj": round(t_ui - t_record, 1),
             "D_total_kernel": round(t_ui - t_kernel, 1),
             "D_total_click": round(t_ui - t_decide, 1)}
        if t_action:
            d["D_click"] = round(t_decide - t_action, 1)
        rec["deltas"] = d
    j = judge(rec); rec.update(judge=j)
    rec["status"] = "OK"
    heartbeat({"phase": "sample_done", "idx": idx, "tier": "multi-session",
               "verdict": j.get("verdict"), "isolation_ok": rec["isolation"]["ok"]})
    for s in (leafA, leafB):
        L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (s, L.ROOT_QUERY), payload={}, timeout=15)
    return rec


def anchor_ok(rec_fields):
    hits = int(rec_fields.get("observer_hits") or 0)
    return bool(hits > 0) and rec_fields.get("t_ui") is not None


def kernel_face_ok(expect, evidence):
    """Assertion wrapper over the pure classifier (used by red-first two-run)."""
    verdict = L.classify_kernel_face(expect, evidence)
    assert verdict["ok"], "kernel face mismatch: expect=%s evidence=%r" % (expect, evidence)
    return True


# ---------------------------------------------------------------- red-first
def red_first():
    checks = []
    base = {"t_kernel": 0.0, "t_record": 50.0, "t_ui": 170.0, "observer_hits": 1, "clock_skew_ms": 0.0,
            "deltas": {"D_record": 50.0, "D_proj": 120.0, "D_total_kernel": 170.0, "D_total_click": 300.0}}
    checks.append({"name": "GREEN_total_kernel_170_pass", "ok": judge(dict(base)).get("verdict") == "PASS"})
    bad = json.loads(json.dumps(base)); bad["deltas"]["D_total_kernel"] = 1500.0; bad["t_ui"] = 1500.0
    checks.append({"name": "RED_total_kernel_1500_defect", "ok": judge(bad).get("verdict") == "DEFECT"})
    mid = json.loads(json.dumps(base)); mid["deltas"]["D_total_kernel"] = 500.0; mid["t_ui"] = 500.0
    checks.append({"name": "RED_total_kernel_500_observable", "ok": judge(mid).get("verdict") == "OBSERVABLE"})
    nou = json.loads(json.dumps(base)); nou["observer_hits"] = 0; nou["t_ui"] = None
    checks.append({"name": "RED_anchor0_undecidable", "ok": judge(nou).get("verdict") == "UNDECIDABLE"})
    nok = json.loads(json.dumps(base)); nok["t_kernel"] = None
    checks.append({"name": "RED_no_kernel_undecidable", "ok": judge(nok).get("verdict") == "UNDECIDABLE"})
    sk = json.loads(json.dumps(base)); sk["clock_skew_ms"] = 5000.0
    checks.append({"name": "RED_clock_skew_undecidable", "ok": judge(sk).get("verdict") == "UNDECIDABLE"})
    checks.append({"name": "RED_not_tautological", "ok": (judge(bad).get("verdict") == "PASS") is False})
    a_green = dict(base); a_green.update(observer_hits=1, t_ui=170.0)
    checks.append({"name": "GREEN_anchor_ok", "ok": anchor_ok(a_green) is True})
    a_red = dict(base); a_red.update(observer_hits=0, t_ui=None)
    checks.append({"name": "RED_anchor0_not_ok", "ok": anchor_ok(a_red) is False})
    checks.append({"name": "RED_anchor_not_tautological", "ok": (anchor_ok(a_red) is True) is False})
    # full-chain segment sanity: D_total_click = D_click + D_abort + D_record + D_proj
    seg = {"D_click": 200.0, "D_abort": 1200.0, "D_record": -400.0, "D_proj": 800.0}
    total_click = seg["D_click"] + seg["D_abort"] + seg["D_record"] + seg["D_proj"]
    checks.append({"name": "GREEN_full_chain_additive", "ok": abs(total_click - 1800.0) < 0.01 and total_click > seg["D_proj"]})
    checks.append({"name": "RED_proj_not_total", "ok": (seg["D_proj"] == total_click) is False})
    two_run = [
        _two_run("in_flight >=1", in_flight_ok, [{"status": "running"}], []),
        _two_run("isolation target!=busy & other==busy", isolation_ok, ("idle", "busy"), ("idle", "idle")),
        _two_run("long_tail busy_levels >=4", long_tail_depth_ok, 4, 3),
    ]
    checks.append({"name": "TWO_RUN_new_tier_redfirst", "ok": all(c["ok"] for c in two_run)})
    h6 = [
        _two_run("H6 route dedicated when enabled+capable", lambda a, b: route_ok(a, b),
                 ("dedicated", "dedicated"), ("dedicated", "chunk")),
        _two_run("H6 route chunk when disabled", lambda a, b: route_ok(a, b),
                 ("chunk", "chunk"), ("chunk", "dedicated")),
    ]
    checks.append({"name": "TWO_RUN_H6_route_redfirst", "ok": all(c["ok"] for c in h6)})
    # ---- R11 identity red-first (all-7 stages present vs missing mark / drift) ----
    r11_good = {"t_ui": 330.0, "B_render": 330.0,
                "r11_segments": {"segments": {"frame_to_stream": 20.0, "stream_to_store": 10.0,
                                              "store_to_commit": 200.0, "commit_to_ui": 100.0,
                                              "render_wait": 5.0, "render_body": 190.0,
                                              "render_commit": 5.0},
                                 "null_reason": {}}}
    r11_missing = {"t_ui": 330.0, "B_render": 330.0,
                   "r11_segments": {"segments": {"frame_to_stream": None, "stream_to_store": 10.0,
                                                 "store_to_commit": 200.0, "commit_to_ui": 100.0,
                                                 "render_wait": None, "render_body": None,
                                                 "render_commit": None},
                                    "null_reason": {"frame_to_stream": "missing_frame_emit",
                                                    "render_wait": "missing_render_start+missing_store_post",
                                                    "render_body": "missing_render_end+missing_render_start",
                                                    "render_commit": "missing_render_end"}}}
    r11_drift = json.loads(json.dumps(r11_good)); r11_drift["r11_segments"]["segments"]["frame_to_stream"] = 60.0
    r11_two_run = [
        _two_run("R11 identity all-marks vs missing-mark", r11_identity_ok, r11_good, r11_missing),
        _two_run("R11 identity all-marks vs 40ms drift", r11_identity_ok, r11_good, r11_drift),
    ]
    checks.append({"name": "TWO_RUN_R11_identity_redfirst", "ok": all(c["ok"] for c in r11_two_run)})
    try:
        assert_r11_identity(r11_missing)
        raised = False
    except AssertionError:
        raised = True
    checks.append({"name": "RED_r11_missing_mark_AssertionError", "ok": raised})
    try:
        _g = assert_r11_identity(r11_good)
        green_ok = bool(_g.get("ok"))
    except AssertionError:
        green_ok = False
    checks.append({"name": "GREEN_r11_all_marks_pass", "ok": green_ok})
    checks.append({"name": "GREEN_r11_null_reason_explicit",
                   "ok": all(k in (r11_missing["r11_segments"]["null_reason"])
                             for k in ("frame_to_stream", "render_wait", "render_body", "render_commit"))})
    # ---- R13 seven-metric red-first (A_main mandatory / 40ms additive / all fields) ----
    rf13 = red_first_r13()
    checks += rf13["checks"]
    # ---- F34-R13.5 P7 configurable kernel face: a wrong base must fail, never fall back ----
    good_pk = {"api_health_role": "executor", "db_has_event_table": True,
               "db_has_part_table": False, "session_http_code": 200}
    bad_pk = {"api_health_role": None, "db_has_event_table": True,
              "db_has_part_table": True, "session_http_code": 404}  # backend=prokaryon + base 4096
    good_ok = {"api_health_role": None, "db_has_part_table": True}
    bad_ok = {"api_health_role": "executor", "db_has_part_table": False}
    kface = [
        _two_run("P7 kernel face prokaryon vs 4096-mismatch", kernel_face_ok,
                 ("prokaryon", good_pk), ("prokaryon", bad_pk)),
        _two_run("P7 kernel face opencode default", kernel_face_ok, ("opencode", good_ok), ("opencode", bad_ok)),
    ]
    checks.append({"name": "TWO_RUN_P7_kernel_face_redfirst", "ok": all(c["ok"] for c in kface)})
    return {"checks": checks, "two_run_new_tiers": two_run, "two_run_h6": h6,
            "two_run_r11_identity": r11_two_run, "r13": rf13, "p7_kernel_face": kface,
            "all_ok": all(c["ok"] for c in checks)}


# ---------------------------------------------------------------- A1/A2 live arms
def read_arms_js():
    """Read the single-source arm filter module (JS) injected into the page."""
    with open(ARMS_JS_PATH, "r", encoding="utf-8") as fh:
        return fh.read()


def red_first_arms():
    """Two-run device self-check of the EXACT filter module (node, same file the probe injects).

    A1: terminal-only must drop a non-terminal chunk, all-frame must pass it.
    A2: after-commit must drop post-commit chunks, off must pass them; sink frozen/unfrozen.
    Every check is two-run (counterfactual must raise AssertionError, forward must pass).
    """
    out = {"available": False, "ok": False, "checks": [], "reason": None}
    node = shutil.which("node") or shutil.which("node.exe")
    if not node:
        out["reason"] = "node_not_found"
        return out
    if not os.path.isfile(ARMS_REDFIRST_PATH):
        out["reason"] = "redfirst_script_missing"
        return out
    out["available"] = True
    try:
        p = subprocess.run(
            [node, ARMS_REDFIRST_PATH],
            cwd=os.path.dirname(ARMS_REDFIRST_PATH),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=ARMS_NODE_WALL_S, creationflags=NO_WINDOW,
        )
        doc = json.loads((p.stdout or "").strip() or "{}")
        out.update(checks=doc.get("checks") or [], ok=bool(doc.get("all_ok")),
                   n=doc.get("n"), n_ok=doc.get("n_ok"), rc=p.returncode)
        if not out["ok"]:
            out["reason"] = "checks_failed"
            out["stderr"] = (p.stderr or "")[-500:]
    except Exception as exc:  # noqa: BLE001
        out["reason"] = "redfirst_exception:%s" % str(exc)[:200]
    return out


def build_arm_install_js(frame_mode, quiescent):
    """Build the in-page install expression (run after the module is evaluated)."""
    parts = ["window.__a1a2_install={};"]
    if frame_mode == "terminal-only":
        parts.append("window.__a1a2_install.frame=window.__a1a2.installFrameMode('terminal-only');")
    if quiescent == "after-commit":
        parts.append("window.__a1a2_install.quiescent=window.__a1a2.installQuiescent('after-commit');")
    parts.append("window.__a1a2_install;")
    return "".join(parts)


def build_arm_init_script(src, frame_mode, quiescent):
    """Document-start installer: wait (bounded) until contextBridge api exists, then patch."""
    install = build_arm_install_js(frame_mode, quiescent)
    return (src + "\n;(function(){var tries=0;function boot(){try{"
            "if(window.api&&window.api.agentSessionStream&&typeof window.api.agentSessionStream.onChunk==='function'){"
            + install + "return;} }catch(e){} tries++; if(tries>400)return; setTimeout(boot,25);} boot();})();")


def find_isolated_context(cdp):
    """Locate Electron's preload isolated world (Runtime.executionContextCreated events)."""
    for e in reversed(list(getattr(cdp, "events", []))):
        if e.get("method") != "Runtime.executionContextCreated":
            continue
        c = (e.get("params") or {}).get("context") or {}
        if c.get("name") == "Electron Isolated Context":
            return c.get("id")
    return None


async def eval_in_context(cdp, expression, context_id, timeout=15):
    r = await cdp.cmd("Runtime.evaluate",
                      {"expression": expression, "contextId": context_id,
                       "returnByValue": True, "awaitPromise": True}, timeout=timeout)
    if "exceptionDetails" in r:
        raise RuntimeError("js error: " + json.dumps(r["exceptionDetails"])[:800])
    return r.get("result", {}).get("value")


async def install_live_arms(cdp, args, result):
    """Install A1/A2 filters BEFORE any prompt (probe-side, default OFF).

    Default `all` + `off`: no injection, no reload — legacy behaviour byte-identical.

    Primary path: the contextBridge `window.api` is frozen, so `onChunk` cannot be wrapped.
    Instead we evaluate the SAME filter module in Electron's preload isolated world and wrap
    `ipcRenderer.emit` for `agent-session-stream:chunk` only — the upstream equivalent of the
    chunk callback, covering both existing and future subscriptions, with no product change.
    If the isolated world / `require('electron')` is unavailable, we record hard capability
    evidence and BLOCK the arm (no silent no-op).
    """
    frame_mode = getattr(args, "frame_mode", "all")
    quiescent = getattr(args, "quiescent", "off")
    out = {"frame_mode": frame_mode, "quiescent": quiescent,
           "installed_frame": False, "installed_quiescent": False,
           "reload_used": False, "addscript_ok": None, "errors": [],
           "terminal_channel_forced_off": False, "install_path": None}
    result["live_arms"] = out
    if frame_mode == "all" and quiescent == "off":
        out["mode"] = "disabled"
        return out
    try:
        src = read_arms_js()
    except Exception as exc:  # noqa: BLE001
        out["errors"].append("read_arms_js:%s" % str(exc)[:160])
        return out

    # ---- primary: isolated-world ipcRenderer.emit wrapper ---------------------------------
    try:
        cid = find_isolated_context(cdp)
        if cid is None:
            try:
                await cdp.cmd("Runtime.disable", {}, timeout=10)
                await cdp.cmd("Runtime.enable", {}, timeout=10)
                await asyncio.sleep(0.4)
            except Exception:  # noqa: BLE001
                pass
            cid = find_isolated_context(cdp)
        out["isolated_context_id"] = cid
        if cid is not None:
            await eval_in_context(cdp, src, cid)
            expr = (
                "(()=>{try{"
                "var m=process.getBuiltinModule('module');"
                "var req=m.createRequire('file:///D:/eureka_agent/p9_probe.js');"
                "var em=req('electron');var ipc=em&&em.ipcRenderer;"
                "if(!ipc)return {error:'no_ipcRenderer'};"
                "if(!window.__a1a2)return {error:'module_missing'};"
                "var out={ipc:true};"
                "if(%s)out.frame=window.__a1a2.installIpcEmitFrameMode('terminal-only',ipc);"
                "if(%s)out.quiescent=window.__a1a2.installIpcEmitQuiescent('after-commit',ipc);"
                "return out;}catch(e){return {error:String(e).slice(0,240)};}})()"
                % ("true" if frame_mode == "terminal-only" else "false",
                   "true" if quiescent == "after-commit" else "false")
            )
            inst = await eval_in_context(cdp, expr, cid)
            out["install_attempt"] = inst
            out["installed_frame"] = bool((inst.get("frame") or {}).get("ok"))
            out["installed_quiescent"] = bool((inst.get("quiescent") or {}).get("ok"))
            if out["installed_frame"] or out["installed_quiescent"]:
                out["install_path"] = "ipc_emit_isolated"
                out["installed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    except Exception as exc:  # noqa: BLE001
        out["errors"].append("isolated_install:%s" % str(exc)[:240])

    if frame_mode == "terminal-only":
        # Dedicated terminal channel would bypass onChunk/emit chunk channel; route terminal
        # through the chunk channel so the filter can observe/pass it.
        out["terminal_channel_forced_off"] = True
    if out.get("install_path"):
        return out

    # ---- fallback: main-world capability evidence (frozen contextBridge) -----------------
    try:
        await cdp.eval(src, timeout=20)
        cap = await cdp.eval("window.__a1a2 ? window.__a1a2.capability() : null", timeout=10) or {}
        out["capability"] = cap
        if cap.get("hasOnChunk") and not cap.get("onChunkWritable"):
            out["blocked_reason"] = "onChunk_frozen_contextbridge"
            out["blocked_evidence"] = {
                "apiFrozen": cap.get("apiFrozen"),
                "onChunkWritable": cap.get("onChunkWritable"),
                "onChunkConfigurable": cap.get("onChunkConfigurable"),
                "writeProbe": cap.get("writeProbe"),
            }
        else:
            out["blocked_reason"] = "isolated_install_failed:" + ",".join(out.get("errors") or [])
    except Exception as exc:  # noqa: BLE001
        out["errors"].append("capability:%s" % str(exc)[:160])
        out["blocked_reason"] = "capability_probe_failed"
    return out


async def reset_live_arms(cdp, args, result):
    """Per-sample A2 reset (quiescent state is single-turn); cumulative counters survive."""
    if getattr(args, "quiescent", "off") != "after-commit":
        return
    cid = (result.get("live_arms") or {}).get("isolated_context_id")
    if cid is None:
        return
    try:
        await eval_in_context(
            cdp,
            "window.__a1a2 && window.__a1a2.resetIpcQuiescent ? window.__a1a2.resetIpcQuiescent() : null",
            cid, timeout=10)
    except Exception as exc:  # noqa: BLE001
        _la = result.get("live_arms") or {}
        _la.setdefault("errors", []).append("reset:%s" % str(exc)[:160])
        result["live_arms"] = _la


async def read_live_arm_report(cdp, args, context_id=None):
    """Read filter stats. For A2, bounded wait (<=3s) for the 1s DOM-stability verify."""
    expr = ("window.__a1a2 ? (window.__a1a2.reportIpc ? window.__a1a2.reportIpc() "
            ": window.__a1a2.report()) : null")
    rep = None
    deadline = time.time() + (3.0 if getattr(args, "quiescent", "off") == "after-commit" else 0.0)
    while True:
        try:
            if context_id is not None:
                rep = await eval_in_context(cdp, expr, context_id, timeout=10)
            else:
                rep = await cdp.eval(expr, timeout=10)
        except Exception as exc:  # noqa: BLE001
            return {"error": str(exc)[:200]}
        q = (rep or {}).get("quiescent") or {}
        verified = ((q.get("verify") or {}).get("checked")) or quiet_done(q)
        if time.time() >= deadline or verified or not q:
            break
        await asyncio.sleep(0.2)
    return rep


def quiet_done(q):
    return bool(q and not q.get("quiescent"))


def judge_live_arms(result, args):
    """Four-value verdicts for A1/A2 (never silently PASS)."""
    la = result.get("live_arms") or {}
    rep = la.get("report") or {}
    installed = rep.get("installed") or {}
    verdicts = {}
    frame_mode = getattr(args, "frame_mode", "all")
    quiescent = getattr(args, "quiescent", "off")

    if frame_mode == "terminal-only":
        stats = ((rep.get("frame") or {}).get("stats")) or {}
        v = {"mode": frame_mode}
        if not (la.get("installed_frame") or installed.get("frame")):
            v.update(verdict="BLOCKED", reason=la.get("blocked_reason") or "frame_filter_not_installed",
                     evidence=la.get("blocked_evidence"))
        elif not stats:
            v.update(verdict="UNDECIDABLE", reason="no_frame_stats")
        elif int(stats.get("unknown") or 0) > 0:
            v.update(verdict="BLOCKED", reason="unknown_chunk_shape:%s" % stats.get("unknown"))
        elif int(stats.get("total") or 0) == 0:
            v.update(verdict="UNDECIDABLE", reason="no_chunks_observed_through_wrapper")
        elif int(stats.get("passed") or 0) == 0:
            v.update(verdict="UNDECIDABLE", reason="no_terminal_frame_passed")
        elif int(stats.get("dropped") or 0) == 0:
            v.update(verdict="UNDECIDABLE", reason="no_nonterminal_chunk_observed")
        else:
            v.update(verdict="PASS", reason=None)
        v["stats"] = stats
        verdicts["frame"] = v

    if quiescent == "after-commit":
        q = rep.get("quiescent") or {}
        v = {"mode": quiescent}
        verify = q.get("verify") or {}
        engaged = bool(q.get("quiescent")) or int(q.get("turns") or 0) > 0 or int(q.get("cumEngaged") or 0) > 0
        dropped = int(q.get("dropped") or 0) + int(q.get("cumDropped") or 0)
        frozen = bool(q.get("frozen")) or bool(q.get("everFrozen"))
        if not (la.get("installed_quiescent") or installed.get("quiescent")):
            v.update(verdict="BLOCKED", reason=la.get("blocked_reason") or "quiescent_filter_not_installed",
                     evidence=la.get("blocked_evidence"))
        elif not q:
            v.update(verdict="UNDECIDABLE", reason="no_quiescent_stats")
        elif not engaged:
            v.update(verdict="UNDECIDABLE",
                     reason="quiescent_not_engaged" + ("_watch_timeout" if q.get("watchTimeout") else ""))
        elif dropped == 0:
            v.update(verdict="UNDECIDABLE", reason="no_post_commit_chunk_observed")
        elif not frozen and not q.get("stylePresent"):
            v.update(verdict="FAIL", reason="css_freeze_not_applied")
        else:
            v.update(verdict="PASS", reason=None,
                     dom_stable=verify.get("stable"),
                     dom_claim=("stable" if verify.get("stable") is True else
                                "changed_by_non_chunk_path" if verify.get("stable") is False else
                                "unverified"))
        v.update({k: q.get(k) for k in ("total", "passed", "dropped", "quiescent", "trigger",
                                        "commitAt", "child", "watchTimeout", "frozen",
                                        "stylePresent", "turns", "cumDropped", "cumEngaged")})
        v["dropped_total"] = dropped
        verdicts["quiescent"] = v

    return verdicts


def _apply(fn, arg):
    return fn(*arg) if isinstance(arg, tuple) else fn(arg)


def _two_run(name, fn, good, bad):
    """Red-first: assert counterfactual -> must raise AssertionError; assert forward -> must pass."""
    try:
        assert _apply(fn, bad)
        red = {"raised": False, "ok": False}
    except AssertionError:
        red = {"raised": True, "ok": True}
    except Exception as exc:  # noqa: BLE001
        red = {"raised": False, "ok": False, "error": str(exc)[:120]}
    try:
        assert _apply(fn, good)
        green = {"passed": True, "ok": True}
    except Exception as exc:  # noqa: BLE001
        green = {"passed": False, "ok": False, "error": str(exc)[:120]}
    return {"name": name, "red": red, "green": green, "ok": bool(red["ok"] and green["ok"])}


# ---------------------------------------------------------------- main
async def open_cdp(attempts=5, backoff=6.0):
    last = None
    for i in range(attempts):
        heartbeat({"phase": "cdp_connect_try", "attempt": i})
        try:
            c = L.C.Cdp()
            await c.__aenter__()
            return c
        except Exception as exc:
            last = exc
            heartbeat({"phase": "cdp_connect_retry", "attempt": i, "error": str(exc)[:120]})
            await asyncio.sleep(backoff)
    raise RuntimeError("cdp_connect_failed:%s" % str(last)[:180])


async def _run_one(cdp, root_state, tier, idx, seen, deadline, frame_log=None):
    if tier == "multi-session":
        return await collect_multi_session(cdp, idx, deadline, frame_log)
    return await collect_sample(cdp, root_state, tier, idx, seen, deadline, frame_log)


async def amain(args):
    global R155F_SEG_ON, R155F_PROF_ON
    started = time.time()
    deadline = started + args.case_deadline_s
    out_root = os.environ.get("R13_OUT") or os.path.join(R13_ROOT, "out")
    out = os.path.join(out_root, args.out_subdir)
    os.makedirs(out, exist_ok=True)
    frame_log = args.frame_log or FRAME_LOG
    rf = red_first()
    arm_rf = red_first_arms()
    result = {"tier": args.tier, "tag": args.tag, "mode": "live", "target_samples": args.samples,
              "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "samples": [], "red_first": rf,
              "red_first_arms": arm_rf,
              "r155f_seg_flag": getattr(args, "r155f_seg", "off"),
              "r155f_prof_flag": getattr(args, "r155f_prof", "off"),
              "live_arm_args": {"frame_mode": getattr(args, "frame_mode", "all"),
                                "quiescent": getattr(args, "quiescent", "off")},
              "r11_meta": {"instance": L.INSTANCE, "cdp_port": L.CDP_PORT, "vite_port": L.VITE_PORT,
                           "api_port": L.API_PORT, "kernel": L.KERNEL, "bridge": L.BRIDGE,
                           "kernel_backend": KERNEL_BACKEND, "kernel_db": KDB,
                           "frame_log": frame_log, "frame_tail_bytes": FRAME_TAIL_BYTES},
              "r13_meta": {"round": "R13", "out_root": out_root, "out_subdir": args.out_subdir,
                           "force_fallback": bool(getattr(args, "force_fallback", False)),
                           "metrics": list(R13_METRIC_FIELDS),
                           "a_main_required": True,
                           "path_js_anchors": ["data-cluster-iso=fallback-large",
                                               "data-cluster-panel=true+data-cluster-iso=true",
                                               "data-cluster-iso-stage=true",
                                               "data-cluster-iso=empty",
                                               "data-cluster-scene=archive"],
                           "percentile": "linear_interpolation(numpy default)"},
              "resource_gate": {"avail_floor_mb": AVAIL_FLOOR_MB, "self_rss_limit_mb": SELF_RSS_LIMIT_MB,
                                "sample_stall_s": SAMPLE_STALL_S}}
    L.write_json("redfirst_round13_%s.json" % args.tier, rf)
    _arm_on = (getattr(args, "frame_mode", "all") != "all"
               or getattr(args, "quiescent", "off") != "off")
    if _arm_on and not arm_rf.get("ok"):
        result.update(value="BLOCKED", reason="arm_red_first_failed:%s" % arm_rf.get("reason"),
                      samples=[], n_valid=0, elapsed_s=round(time.time() - started, 1))
        with open(os.path.join(out, "timeline.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1, default=str)
        print(json.dumps({"tier": args.tier, "value": "BLOCKED",
                          "reason": result["reason"],
                          "red_first_arms": arm_rf}, ensure_ascii=False, indent=1))
        return 0
    heartbeat({"phase": "measure_start", "tier": args.tier})
    # F34-R13.5 P7: when a non-default kernel face is selected, prove it before injecting.
    # (backend=prokaryon + old-kernel base must be BLOCKED, never silently observed as opencode.)
    if KERNEL_BACKEND != "opencode":
        face = L.kernel_face_evidence(None)
        verdict = L.classify_kernel_face(KERNEL_BACKEND, face)
        result["kernel_face"] = face
        result["kernel_face_check"] = verdict
        if not verdict["ok"]:
            result.update(value="BLOCKED", reason="kernel_face_mismatch:%s" % KERNEL_BACKEND,
                          samples=[], n_valid=0,
                          elapsed_s=round(time.time() - started, 1))
            with open(os.path.join(out, "timeline.json"), "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=1, default=str)
            print(json.dumps({"tier": args.tier, "value": "BLOCKED",
                              "reason": result["reason"], "kernel_face": face,
                              "kernel_face_check": verdict}, ensure_ascii=False, indent=1))
            return 0
    # R15.5f P2-instr: the CPU profiler is only meaningful together with the seg probe.
    if (getattr(args, "r155f_prof", "off") == "on") and getattr(args, "r155f_seg", "off") != "on":
        result.update(value="BLOCKED", reason="prof_requires_seg",
                      samples=[], n_valid=0, elapsed_s=round(time.time() - started, 1))
        with open(os.path.join(out, "timeline.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1, default=str)
        print(json.dumps({"tier": args.tier, "value": "BLOCKED",
                          "reason": "prof_requires_seg"}, ensure_ascii=False, indent=1))
        return 0
    # R17: resolve the arm switches BEFORE any page eval so OFF stays zero-cost.
    global R17_OBSERVER_MODE, R17_PAINT_IND_ON, R17_INSTR_ON, R17_SYNTHETIC_POSTMO_MS
    global R17_ROOT_MODE, R17_ROOT_SESSION_ID, R17_CLUSTER_FULLSCREEN
    R17_OBSERVER_MODE = (getattr(args, "observer", "off") or "off").lower()
    if R17_OBSERVER_MODE not in ("on", "off"):
        R17_OBSERVER_MODE = "off"
    R17_PAINT_IND_ON = (getattr(args, "paint_ind", "off") == "on")
    R17_INSTR_ON = (getattr(args, "instr", "off") == "on")
    R17_SYNTHETIC_POSTMO_MS = int(getattr(args, "synthetic_postmo", 0) or 0)
    global R17_ANCHOR_BUDGET_S
    try:
        R17_ANCHOR_BUDGET_S = float(getattr(args, "anchor_budget_s", 8.0) or 8.0)
    except (TypeError, ValueError):
        R17_ANCHOR_BUDGET_S = 8.0
    if R17_ANCHOR_BUDGET_S < 0.4:
        R17_ANCHOR_BUDGET_S = 0.4
    R17_ROOT_MODE = (getattr(args, "root_mode", "new") or "new").lower()
    R17_ROOT_SESSION_ID = str(getattr(args, "root_session_id", "") or "").strip()
    R17_CLUSTER_FULLSCREEN = (getattr(args, "cluster_fullscreen", "off") or "off").lower()
    globals()["R17_TRUTH_DB"] = (getattr(args, "truth_db", "") or os.environ.get("F34_KERNEL_DB")
                                  or KDB)
    result["observer_mode"] = R17_OBSERVER_MODE
    result["root_mode"] = R17_ROOT_MODE
    result["root_session_id"] = R17_ROOT_SESSION_ID
    result["cluster_fullscreen"] = R17_CLUSTER_FULLSCREEN
    result["paint_ind_flag"] = "on" if R17_PAINT_IND_ON else "off"
    result["instr_flag"] = "on" if R17_INSTR_ON else "off"
    result["synthetic_postmo_ms"] = R17_SYNTHETIC_POSTMO_MS
    result["r17_switches"] = {"observer": R17_OBSERVER_MODE,
                               "paint_ind": R17_PAINT_IND_ON,
                               "instr": R17_INSTR_ON,
                               "synthetic_postmo_ms": R17_SYNTHETIC_POSTMO_MS,
                               "root_mode": R17_ROOT_MODE,
                               "root_session_id": R17_ROOT_SESSION_ID,
                               "cluster_fullscreen": R17_CLUSTER_FULLSCREEN,
                               "truth_db": globals()["R17_TRUTH_DB"]}
    if R17_ROOT_MODE == "existing" and not R17_ROOT_SESSION_ID:
        result.update(value="BLOCKED", reason="root_session_id_required_for_existing",
                      samples=[], n_valid=0, elapsed_s=round(time.time() - started, 1))
        with open(os.path.join(out, "timeline.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1, default=str)
        print(json.dumps({"tier": args.tier, "value": "BLOCKED",
                          "reason": "root_session_id_required_for_existing"},
                         ensure_ascii=False, indent=1))
        return 0
    if (getattr(args, "r155f_prof", "off") == "on") and R17_OBSERVER_MODE != "on":
        result.update(value="BLOCKED", reason="prof_requires_observer_on",
                      samples=[], n_valid=0, elapsed_s=round(time.time() - started, 1))
        with open(os.path.join(out, "timeline.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1, default=str)
        print(json.dumps({"tier": args.tier, "value": "BLOCKED",
                          "reason": "prof_requires_observer_on"}, ensure_ascii=False, indent=1))
        return 0
    cdp = await open_cdp()
    # R14-W21 additive, probe-side only: long-task observer + commit-seq env gate.
    # H-O: longtask is installed ONLY when observer=on (OFF must add no observer cost).
    if R17_OBSERVER_MODE == "on":
        try:
            result["longtask_install"] = await cdp.eval(LONGTASK_INSTALL, timeout=8)
        except Exception as exc:  # noqa: BLE001
            result["longtask_install"] = {"ok": False, "reason": str(exc)[:120]}
    else:
        result["longtask_install"] = {"skipped": True, "reason": "observer_off"}
    try:
        result["seq_env"] = await cdp.eval(SEQ_ENV_JS, timeout=8)
    except Exception as exc:  # noqa: BLE001
        result["seq_env"] = {"ok": False, "reason": str(exc)[:120]}
    # R17 H-5: install the read-only commit/notify instrumentation (hook may be absent;
    # that is `null + reason`, NOT a block and NOT a fabricated 0).
    if R17_INSTR_ON:
        try:
            result["instr_install"] = await cdp.eval(INSTR_INSTALL, timeout=8)
        except Exception as exc:  # noqa: BLE001
            result["instr_install"] = {"ok": False, "reason": "instr_install_error:%s" % str(exc)[:160]}
    else:
        result["instr_install"] = {"skipped": True, "reason": "instr_off"}
    R155F_SEG_ON = (getattr(args, "r155f_seg", "off") == "on")
    result["r155f_seg_flag"] = getattr(args, "r155f_seg", "off")
    R155F_PROF_ON = (getattr(args, "r155f_prof", "off") == "on")
    result["r155f_prof_flag"] = getattr(args, "r155f_prof", "off")
    resource_blocked = None
    root_state = {"cherry": None, "kernel": None}
    try:
        # R15.5f P2-instr: install the segment probe ONCE, before any sample. If the
        # page returns not-ok we FAIL LOUD (BLOCKED) instead of silently measuring.
        if R155F_SEG_ON:
            try:
                _seg_install = await cdp.eval(R155F_INSTALL, timeout=8)
            except Exception as exc:  # noqa: BLE001
                _seg_install = {"ok": False,
                                "reason": "r155f_seg_install_exception:%s" % str(exc)[:160]}
            result["r155f_seg_install"] = _seg_install
            if not (_seg_install or {}).get("ok"):
                result.update(
                    value="BLOCKED",
                    reason="r155f_seg_install_failed:%s" % ((_seg_install or {}).get("reason") or "unknown"),
                    samples=[], n_valid=0, elapsed_s=round(time.time() - started, 1))
                with open(os.path.join(out, "timeline.json"), "w", encoding="utf-8") as f:
                    json.dump(result, f, ensure_ascii=False, indent=1, default=str)
                print(json.dumps({"tier": args.tier, "value": "BLOCKED",
                                  "reason": result["reason"],
                                  "r155f_seg_install": _seg_install},
                                 ensure_ascii=False, indent=1))
                return 0
        else:
            result["r155f_seg_install"] = {"skipped": True, "reason": "r155f_seg_off"}
        # R13.5 P9: A1/A2 probe-side filters must be installed BEFORE any prompt/view
        # subscription. Default (all/off) = pure no-op (no injection, no reload).
        await install_live_arms(cdp, args, result)
        await L.ensure_agents(cdp, 25)
        # F02-R10: never toggle eureka OFF. The old ensure_madoka_eureka clicks whenever
        # state!=chatbox-idle; a prior busy root makes phase!=idle -> it would switch madoka
        # off, wait 60s, and poison the whole invocation. Only click when state==chatbox.
        _cur = await cdp.eval(L.MADOKA_JS) or {}
        if _cur.get("state") == "eureka":
            mad = {"before": _cur, "after": _cur, "ok": True, "skipped_click": True}
        else:
            mad = await L.ensure_madoka_eureka(cdp, 45)
        result["madoka_state"] = (mad.get("after") or {}).get("state")
        result["madoka_skipped_click"] = bool(mad.get("skipped_click"))
        await cdp.eval(CLOSE_MODAL)
        # F02-R9: renderer-only flags (same instance/time/script A/B; no reload)
        try:
            _ins = "true" if args.instrument == "on" else "false"
            _fs = "true" if args.facts_flush_sync == "on" else "false"
            _p1b = "true" if args.p1b_flush_sync == "on" else "false"
            _tc_flag = "true" if args.terminal_channel == "on" else "false"
            # R13.5 P9: the chunk-route arm(s) need terminal frames on the chunk channel.
            # A1 filters chunks; A2 starts its commit/flip watch when it sees the terminal
            # chunk. Dedicated channel would bypass the gate for both -> force OFF.
            if (getattr(args, "frame_mode", "all") == "terminal-only"
                    or getattr(args, "quiescent", "off") == "after-commit"):
                _tc_flag = "false"
                _la = result.get("live_arms") or {}
                _la["terminal_channel_forced_off"] = True
                result["live_arms"] = _la
            _r10_facts = "true" if args.facts_store == "on" else "false"
            _r10_skip = "true" if args.skip_terminal_probe == "on" else "false"
            _r10_stable = "true" if args.stable_nodes == "on" else "false"
            await cdp.eval("(()=>{globalThis.__eureka_f02_instrument=%s;globalThis.__eureka_terminal_facts_flush_sync=%s;globalThis.__eureka_terminal_flush_sync=%s;globalThis.__eureka_terminal_dedicated_channel=%s;globalThis.__eureka_facts_store_shared=%s;globalThis.__eureka_subtree_skip_terminal=%s;globalThis.__eureka_tree_stable_nodes=%s;return true;})()" % (_ins, _fs, _p1b, _tc_flag, _r10_facts, _r10_skip, _r10_stable))
            try:
                await cdp.eval("window.api.agentSessionStream.setTerminalFrameChannel(%s)" % _tc_flag)
            except Exception as _ce:
                result["terminal_channel_handshake_error"] = str(_ce)[:120]
            _mirror = True if args.mirror_wake == "on" else False
            try:
                result["stop_tuning"] = await cdp.eval("window.api.agentSessionStream.setStopTuning({mirrorWake:%s})" % ("true" if _mirror else "false"))
            except Exception as _me:
                result["stop_tuning_error"] = str(_me)[:160]
            global EXPECTED_TERMINAL_ROUTE
            EXPECTED_TERMINAL_ROUTE = ("chunk"
                                       if (args.terminal_channel != "on"
                                           or getattr(args, "frame_mode", "all") == "terminal-only"
                                           or getattr(args, "quiescent", "off") == "after-commit")
                                       else "dedicated")
            result["renderer_flags"] = {"instrument": args.instrument,
                                        "facts_flush_sync": args.facts_flush_sync,
                                        "p1b_flush_sync": args.p1b_flush_sync,
                                        "terminal_channel": args.terminal_channel,
                                        "expected_route": EXPECTED_TERMINAL_ROUTE,
                                        "r10_facts_store": args.facts_store,
                                        "r10_skip_terminal_probe": args.skip_terminal_probe,
                                        "r10_stable_nodes": args.stable_nodes,
                                        "r10_mirror_wake": args.mirror_wake,
                                        "r11_entry_narrow": args.entry_narrow,
                                        "r11_render_narrow": args.render_narrow}
        except Exception as _e:
            result["renderer_flags_error"] = str(_e)[:120]
        # F02-R11: generic passthrough arms (write globalThis.__eureka_* via Runtime.evaluate).
        # Works even if the product switch is not wired yet; read back what actually landed.
        try:
            arms = {}
            if args.entry_narrow in ("on", "off"):
                arms["__eureka_entry_narrow"] = args.entry_narrow == "on"
            if args.render_narrow in ("on", "off"):
                arms["__eureka_render_narrow"] = args.render_narrow == "on"
            rejected = []
            for spec in (args.arm or []):
                name, _, val = str(spec).partition("=")
                name, val = name.strip(), val.strip().lower()
                if not _ARM_NAME_RE.match(name) or val not in ("on", "off"):
                    rejected.append(str(spec))
                    continue
                arms[name] = val == "on"
            inj = {"requested": {k: ("on" if v else "off") for k, v in arms.items()},
                   "rejected": rejected}
            if arms:
                sets = "".join("globalThis.%s=%s;" % (k, "true" if v else "false") for k, v in arms.items())
                reads = ",".join("%s:globalThis.%s" % (json.dumps(k), k) for k in arms)
                inj["readback"] = await cdp.eval("(()=>{%s return {%s};})()" % (sets, reads))
            result["arm_injection"] = inj
        except Exception as _ae:
            result["arm_injection_error"] = str(_ae)[:160]
        # F34-R13: force fallback path (>160 row-window) through the leaf-B product hook.
        # The hook is owned by leaf B; if it is not wired the probe records honored=false.
        result["force_fallback"] = {"requested": bool(getattr(args, "force_fallback", False))}
        if getattr(args, "force_fallback", False):
            try:
                _fb = await cdp.eval(
                    "(()=>{globalThis.__eureka_r13_force_fallback=true;"
                    "return {readback:globalThis.__eureka_r13_force_fallback,"
                    "nplus:globalThis.__eureka_r13_nplus};})()")
                result["force_fallback"].update(
                    injected=True, readback=(_fb or {}).get("readback"),
                    nplus_readback=(_fb or {}).get("nplus"),
                    gated_by_nplus=((_fb or {}).get("nplus") is not True),
                    error=None)
            except Exception as _fe:  # noqa: BLE001
                result["force_fallback"].update(injected=False, readback=None,
                                                error=str(_fe)[:160])
        if args.tier != "multi-session":
            if R17_ROOT_MODE == "existing":
                # -------- R17 existing-root branch (new mode never enters here) -----
                act = await activate_existing_root(cdp, R17_ROOT_SESSION_ID,
                                                   budget_s=20.0, force_click=True)
                result["existing_root"] = act
                result["representative_tree_gate"] = act.get("gate")
                result["node_count_pre"] = act.get("node_count")
                result["label_count_pre"] = act.get("label_count")
                if not act.get("ok"):
                    _blk = act.get("blocked") or "root_session_activate_timeout"
                    result.update(value="BLOCKED", reason=_blk, samples=[], n_valid=0,
                                  elapsed_s=round(time.time() - started, 1))
                    with open(os.path.join(out, "timeline.json"), "w", encoding="utf-8") as f:
                        json.dump(result, f, ensure_ascii=False, indent=1, default=str)
                    print(json.dumps({"tier": args.tier, "value": "BLOCKED",
                                      "reason": _blk}, ensure_ascii=False))
                    return 0
                root_state = {"cherry": R17_ROOT_SESSION_ID, "kernel": act.get("kernel")}
                result["root_cherry"] = R17_ROOT_SESSION_ID
                result["root_kernel_initial"] = act.get("kernel")
            else:
                # -------- legacy R16.5/R17-new path (verbatim) ----------------------
                root_cherry, root_k = await bind_active_root(cdp)
                result["root_cherry"] = root_cherry; result["root_kernel_initial"] = root_k
                root_state = {"cherry": root_cherry, "kernel": root_k}
                if not root_cherry:
                    result.update(value="UNDECIDABLE", reason="no_active_root_binding")
                # F02-R10 warmup: the first panel mount + new-chat on a shared kernel with ~6865
                # sessions costs ~12s (session/delegation query + tree mount). Pay it once here so
                # sample 0 is not contaminated; then reuse this warm root for the samples.
                try:
                    warm_c, warm_k = await bind_active_root(cdp, force_new=True)
                    if warm_c:
                        root_state = {"cherry": warm_c, "kernel": warm_k}
                        result["root_cherry"] = warm_c
                        result["root_kernel_initial"] = warm_k
                        result["warmup"] = {"cherry": warm_c, "kernel": warm_k}
                    await asyncio.sleep(1.0)
                except Exception as _we:
                    result["warmup_error"] = str(_we)[:160]
        if args.tier == "multi-session" or result.get("value") is None:
            seen = set(L.session_tree(root_state["kernel"], depth=3).get("sessions") or []) if root_state.get("kernel") else set()
            idx = 0
            res_log = []
            while idx < args.samples and time.time() < deadline - 8:
                av = L.free_mb_stable(5, 0.04)
                os_av = L.free_mb()
                rss = L.proc_rss_mb(os.getpid()) if (idx % 5 == 0) else None
                prev_min = res_log[-1].get("avail_min_window") if res_log else None
                av_min = av if prev_min is None else min(prev_min, av)
                res_log.append({"idx": idx, "avail_mb": av, "avail_os_mb": os_av,
                                "avail_min_window": av_min, "self_rss_mb": rss,
                                "t": round(time.time() - started, 1)})
                if av < AVAIL_FLOOR_MB:
                    resource_blocked = "avail_mb=%d < %d" % (av, AVAIL_FLOOR_MB)
                    break
                if isinstance(rss, (int, float)) and rss >= SELF_RSS_LIMIT_MB:
                    resource_blocked = "self_rss_mb=%.0f >= %d" % (rss, SELF_RSS_LIMIT_MB)
                    break
                remaining = deadline - time.time()
                # F02-R10: reuse one root per invocation; after each sample we abort the ROOT's
                # follow-up turn (kernel-direct) so the next sample starts on an idle root.
                # This avoids both the 12s new-chat rebind and the "root stays busy" poison.
                if (args.tier != "multi-session" and not root_state.get("kernel")
                        and R17_ROOT_MODE != "existing"):
                    try:
                        c2, k2 = await bind_active_root(cdp, force_new=True)
                        if c2:
                            root_state = {"cherry": c2, "kernel": k2}
                            res_log[-1]["root"] = c2
                    except Exception as _be:
                        res_log[-1]["bind_error"] = str(_be)[:120]
                    remaining = deadline - time.time()
                cap = min(SAMPLE_STALL_S_BY_TIER.get(args.tier, SAMPLE_STALL_S), max(1.0, remaining))
                await reset_live_arms(cdp, args, result)
                t0 = time.time()
                try:
                    rec = await asyncio.wait_for(_run_one(cdp, root_state, args.tier, idx, seen, deadline, frame_log), timeout=cap)
                except asyncio.TimeoutError:
                    st = "TIMEOUT" if time.time() >= deadline - 8 else "STALL"
                    rec = {"idx": idx, "tier": args.tier, "status": st,
                           "reason": "sample_wall_%ss" % round(cap, 1),
                           "trace": traceback.format_exc()[-1200:],
                           "waited_ms": round((time.time() - t0) * 1000, 1)}
                except Exception as exc:  # per-sample isolation: never crash the whole run
                    rec = {"idx": idx, "tier": args.tier, "status": "UNDECIDABLE",
                           "reason": "sample_exception:%s" % str(exc)[:200],
                           "trace": traceback.format_exc()[-1200:]}
                rec["sample_elapsed_s"] = round(time.time() - t0, 1)
                finalize_r13(rec, bool(getattr(args, "force_fallback", False)))
                result["samples"].append(rec)
                # F02-R10: free the root's follow-up model turn so the next sample is not
                # queued behind it (kernel-direct abort of the ROOT; no terminal frame/record).
                if args.tier != "multi-session" and root_state.get("kernel"):
                    try:
                        L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (root_state["kernel"], L.ROOT_QUERY),
                                    payload={}, timeout=10)
                        await wait_root_idle(root_state["kernel"], 8)
                    except Exception:
                        pass
                idx += 1
                with open(os.path.join(out, "timeline.json"), "w", encoding="utf-8") as f:
                    json.dump(result, f, ensure_ascii=False, indent=1, default=str)
                await asyncio.sleep(1.5)
            result["resources"] = res_log
            result["root_kernel"] = root_state.get("kernel")
            # R13.5 P9: read A1/A2 filter stats while the renderer is still alive.
            if (getattr(args, "frame_mode", "all") != "all"
                    or getattr(args, "quiescent", "off") != "off"):
                _la = result.get("live_arms") or {}
                _la["report"] = await read_live_arm_report(cdp, args, _la.get("isolated_context_id"))
                result["live_arms"] = _la
            if resource_blocked:
                result.update(value="BLOCKED", reason=resource_blocked)
            elif time.time() >= deadline - 8 and len(result["samples"]) < args.samples:
                result.update(value="TIMEOUT_PARTIAL", reason="case_deadline_reached")
            else:
                result.update(value="OK")
    finally:
        if R155F_PROF_ON:  # R15.5f: never leave the CDP profiler enabled.
            try:
                await cdp.cmd("Profiler.disable", {}, timeout=8)
            except Exception:  # noqa: BLE001
                pass
        if R155F_SEG_ON:  # R15.5f: restore every wrapper / disconnect observer once.
            try:
                result["r155f_seg_uninstall"] = await cdp.eval(R155F_UNINSTALL, timeout=8)
            except Exception as exc:  # noqa: BLE001
                result["r155f_seg_uninstall"] = {"ok": False, "reason": str(exc)[:160]}
        if R17_INSTR_ON:  # R17: restore the hook/dispatch wrappers exactly once.
            try:
                result["instr_uninstall"] = await cdp.eval(INSTR_UNINSTALL, timeout=8)
            except Exception as exc:  # noqa: BLE001
                result["instr_uninstall"] = {"ok": False, "reason": str(exc)[:160]}
        try:
            await cdp.__aexit__(None, None, None)
        except Exception:
            pass

    def agg(key):
        vals = [s["deltas"][key] for s in result["samples"] if s.get("deltas") and s["deltas"].get(key) is not None]
        return {"n": len(vals), "min": min(vals) if vals else None, "max": max(vals) if vals else None, "values": vals}

    verdicts = {}
    for s in result["samples"]:
        v = (s.get("judge") or {}).get("verdict") or s.get("status")
        verdicts[v] = verdicts.get(v, 0) + 1
    keys = ("D_click", "D_abort", "D_record", "D_proj", "D_total_kernel", "D_total_click", "D_total_action",
            "D_stop_spread", "D_record_to_stop", "D_stop_to_ui", "D_total_click_deep")
    result["segment_stats"] = {k: agg(k) for k in keys}
    result["verdict_counts"] = verdicts
    result["n_valid"] = sum(1 for s in result["samples"] if s.get("status") == "OK")
    # R13.5 P9: four-value A1/A2 arm verdicts (never inferred from sample success alone).
    try:
        result["live_arms_verdict"] = judge_live_arms(result, args)
    except Exception as exc:  # noqa: BLE001
        result["live_arms_verdict"] = {"error": str(exc)[:200]}
    # F34-R13: seven-metric summary (overall + by path; never mix iso and fallback).
    result["metrics_summary"] = build_metrics_summary(result["samples"])
    result["r13_path_counts"] = dict(result["metrics_summary"].get("path_counts") or {})
    if result.get("force_fallback", {}).get("requested"):
        _fb_paths = [s.get("path") for s in result["samples"]]
        result["force_fallback"]["honored_samples"] = sum(1 for p in _fb_paths if p == "fallback-large")
        result["force_fallback"]["honored"] = bool(result["force_fallback"]["honored_samples"] > 0)
        result["force_fallback"]["observed_paths"] = _fb_paths
    result["fallback_coverage"] = {
        "iso_samples": sum(1 for s in result["samples"] if s.get("path") == "iso"),
        "fallback_samples": sum(1 for s in result["samples"] if s.get("path") == "fallback-large"),
        "other_samples": sum(1 for s in result["samples"]
                             if s.get("path") not in ("iso", "fallback-large")),
        "force_fallback_requested": bool(getattr(args, "force_fallback", False)),
        "satisfied": bool(sum(1 for s in result["samples"] if s.get("path") == "fallback-large") > 0),
    }
    # F02-R11: identity_check over valid samples (+ max_abs_err); never green when unevaluable.
    result["identity_check"] = build_identity_check(result["samples"])
    result["r11_segment_stats"] = {
        k: {"n": len([s for s in result["samples"]
                      if ((s.get("r11_segments") or {}).get("segments") or {}).get(k) is not None]),
            "values": [((s.get("r11_segments") or {}).get("segments") or {}).get(k)
                       for s in result["samples"]
                       if ((s.get("r11_segments") or {}).get("segments") or {}).get(k) is not None]}
        for k in R11_SEGMENT_FIELDS}
    result.setdefault("value", "OK")
    # R15.5f RUN3: move raw Profiler.stop payloads out of the timeline into their own file
    # (independent-recompute input); timeline stays lean. Only present when --r155f-prof on.
    _raw_profiles = {}
    for _i, _s in enumerate(result.get("samples") or []):
        if isinstance(_s, dict) and _s.get("r155f_prof_raw") is not None:
            _raw_profiles["s%02d" % _i] = _s.pop("r155f_prof_raw")
    if _raw_profiles:
        with open(os.path.join(out, "r155f_prof_raw.json"), "w", encoding="utf-8") as _rf:
            json.dump(_raw_profiles, _rf, ensure_ascii=False)
    result["elapsed_s"] = round(time.time() - started, 1)
    with open(os.path.join(out, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1, default=str)
    heartbeat({"phase": "measure_done", "tier": args.tier, "n_valid": result["n_valid"], "verdicts": verdicts})
    print(json.dumps({"tier": args.tier, "n_valid": result["n_valid"], "value": result.get("value"),
                      "verdicts": verdicts,
                      "r13_all": result["metrics_summary"].get("all"),
                      "r13_path_counts": result.get("r13_path_counts"),
                      "force_fallback": result.get("force_fallback"),
                      "fallback_coverage": result.get("fallback_coverage"),
                      "identity_check": {k: result["identity_check"].get(k)
                                         for k in ("n_valid_samples", "n_evaluated", "n_failed",
                                                   "n_unevaluable", "max_abs_err", "ok", "evaluable")},
                      "elapsed_s": result["elapsed_s"]}, ensure_ascii=False, indent=1))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=["single", "chain", "parent", "deep", "reload",
                                       "tool-in-flight", "multi-session", "long-tail"], default="single")
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--case-deadline-s", type=float, default=108.0)
    ap.add_argument("--out-subdir", default="")
    ap.add_argument("--tag", default="", help="free-form label persisted in result JSON (e.g. pre/post)")
    ap.add_argument("--instrument", choices=["on", "off"], default="on")
    ap.add_argument("--facts-flush-sync", choices=["on", "off"], default="off",
                    help="renderer flag __eureka_terminal_facts_flush_sync (A/B old P1-b facts flushSync)")
    ap.add_argument("--p1b-flush-sync", choices=["on", "off"], default="off",
                    help="renderer flag __eureka_terminal_flush_sync (P1-b terminal block flushSync A/B)")
    ap.add_argument("--terminal-channel", choices=["on", "off"], default="on",
                    help="H6 terminal dedicated priority channel A/B (on=dedicated, off=chunk fallback)")
    ap.add_argument("--facts-store", choices=["on","off"], default="on",
                    help="R10-P1 shared facts store (__eureka_facts_store_shared)")
    ap.add_argument("--skip-terminal-probe", choices=["on","off"], default="on",
                    help="R10-P2 skip terminal subtree re-probe (__eureka_subtree_skip_terminal)")
    ap.add_argument("--stable-nodes", choices=["on","off"], default="on",
                    help="R10-P3 stable tree nodes/layout (__eureka_tree_stable_nodes)")
    ap.add_argument("--anchor-budget-s", type=float, default=8.0, metavar="S",
                    help="R17 U5: bounded wait for the injected child cluster node (default 8.0 = legacy 20*0.4s)")
    ap.add_argument("--mirror-wake", choices=["on","off"], default="on",
                    help="R10-P4 event-driven mirror wake (main setStopTuning)")
    ap.add_argument("--entry-narrow", choices=["on", "off", "unset"], default="unset",
                    help="R11 passthrough: write globalThis.__eureka_entry_narrow (on/off); unset = do not touch")
    ap.add_argument("--render-narrow", choices=["on", "off", "unset"], default="unset",
                    help="R11 passthrough: write globalThis.__eureka_render_narrow (on/off); unset = do not touch")
    ap.add_argument("--arm", action="append", default=[], metavar="NAME=on|off",
                    help="R11 generic passthrough arm -> globalThis.NAME (NAME must match __eureka_[a-z0-9_]+); repeatable")
    ap.add_argument("--frame-log", default="",
                    help="dev stdout log to mine `F20 terminal frame emitted` (default: R13_FRAME_LOG or harness/dev_r13_stdout.log)")
    ap.add_argument("--force-fallback", action="store_true",
                    help="R13: write globalThis.__eureka_r13_force_fallback=true (leaf-B hook; honored=false if absent)")
    # ---- R15.5f P2-instr: opt-in commit->DOM segment probe (default off; zero extra eval) ----
    ap.add_argument("--r155f-seg", choices=["on", "off"], default="off",
                    help="R15.5f: on=install the per-sample commit->DOM segment probe "
                         "(Element/storage/rAF/observer/reads timeline); off=legacy (no extra eval)")
    ap.add_argument("--r155f-prof", choices=["on", "off"], default="off",
                    help="R15.5f: on=run CDP CPU Profiler for the commit->t_ui window "
                         "(requires --r155f-seg on; else BLOCKED(prof_requires_seg)); off=legacy")
    # ---- R17 H-O / H-8 / H-5 switches (default OFF = product baseline) -------------
    ap.add_argument("--observer", choices=["off", "on"], default="off",
                    help="R17 H-O: off = product baseline (no C3 feedback / no paint mark "
                         "/ no longtask/prof); on = add those observers")
    ap.add_argument("--paint-ind", choices=["on", "off"], default="off",
                    help="R17 H-8: independent screenshot paint observer (bbox clip, 20ms "
                         "interval, 4s cap); OFF adds zero screenshot overhead")
    ap.add_argument("--instr", choices=["on", "off"], default="off",
                    help="R17 H-5: read-only React commit / notify-source / commit-seq "
                         "instrumentation (no product semantics)")
    ap.add_argument("--synthetic-postmo", type=int, default=0, metavar="MS",
                    help="R17 H-A: busy-block MS inside the MO callback (default 0 = off)")
    ap.add_argument("--truth-db", default="",
                    help="R17: truth DB path for runId/terminalId (default F34_KERNEL_DB)")
    # ---- R17 existing-root mode (representative tree; default new = legacy) ------
    ap.add_argument("--root-mode", choices=["new", "existing"], default="new",
                    help="new = legacy (create/switch to a fresh root); existing = activate "
                         "--root-session-id in the sidebar and gate on the live tree")
    ap.add_argument("--root-session-id", default="",
                    help="existing mode: cherry session id of the representative root")
    ap.add_argument("--cluster-fullscreen", choices=["on", "off"], default="off",
                    help="existing mode: click [data-cluster-fs-toggle] before the H-T gate")
    # ---- R13.5 P9: A1-frame-only / A2-quiescent (probe-side, default OFF; legacy unchanged) ----
    ap.add_argument("--frame-mode", choices=["all", "terminal-only"], default="all",
                    help="A1: all=legacy (no wrapper); terminal-only=wrap onChunk and only pass "
                         "terminal frames (forces terminal dedicated channel OFF)")
    ap.add_argument("--quiescent", choices=["off", "after-commit"], default="off",
                    help="A2: off=legacy (no wrapper); after-commit=drop chunks after the first "
                         "t_commit/DOM flip and freeze page CSS animation/transition")
    a = ap.parse_args()
    return asyncio.run(amain(a))


if __name__ == "__main__":
    raise SystemExit(main())
