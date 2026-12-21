# -*- coding: utf-8 -*-
"""r17add_dtotal_child_stop_n21 v1.0.0 -- R17 add-on: child-stop D_total, n>=21.

WHAT THIS MEASURES (frozen by the F701-a group contract, 2026-11-21)
--------------------------------------------------------------------
    t_decide = page-clock instant of the trusted confirm click
               (performance.timeOrigin + performance.now(), taken from the
               in-page trusted click event -- NOT a wall-clock proxy)
    t_ui     = page-clock instant the TARGET child's terminal DOM state flips
               (MutationObserver on [data-cluster-node|render-node="<target>"],
               state in {cancelled,failed} or data-cluster-terminated="true")
    D_total  = t_ui - t_decide
    A_main   = t_main - t_decide   (main-process terminal frame/record, optional)
    B_render = t_ui   - t_main
    identity = |D_total - (A_main + B_render)| <= 2ms   (per valid sample)

Scope rules that are NOT negotiable:
  * child-stop ONLY. The cluster ROOT has no terminate action by product rule;
    root-stop (composer pause -> abort-all) is a DIFFERENT semantic and is
    excluded from the denominator by construction (``denominator_includes``).
  * The termination oracle is the TARGET child's kernel `session.terminal`
    count == 1. The root's terminal count is recorded for context only and is
    never the oracle (D-T1 oracle-scope defect class).
  * Real pointer (CDP Input.dispatchMouseEvent) is the USER PATH and the only
    arm that can support a PASS. DOM `.click()` is an explicit contrast arm:
    it is recorded on its own field, flagged `counts_for_user_path=false`, and
    can never feed the D_total KPI (`case`/`kpi` verdicts are real-pointer only).
  * The cluster node anchor may be 0x0; the click point comes from the frozen
    `node_rect_js` (ownRect + visible-child hit test). ownRect + hit.inAnchor are
    both recorded, so a 0x0 wrapper is visible evidence, not a silent failure.

STATISTICS (n>=21)
------------------
    valid_n / invalid_n (+ counter by reason) / excluded root-stop n / p50 / p95 / max
    percentile method = nearest-rank (inclusive), documented and applied identically
    PASS  : valid_n>=21 AND p50<300ms AND p95<300ms
    FAIL  : valid_n>=21 AND (p50>=300ms OR p95>=300ms)
    UNDECIDABLE(insufficient_valid_samples) : valid_n<21  (never padded / retried)
    BLOCKED : preflight or resource floor failed before a product path existed

WALLS / RESOURCES (code-level, non-negotiable)
----------------------------------------------
    step <= 30s (each click / wait bounded), case <= --case-wall (default 110s),
    whole round <= 300s, stall == 30s (inherited from r17add_lib.main_envelope).
    `--case-wall > 120` REQUIRES `--approved-overrun <human-ref>`; otherwise the
    script refuses to run (never silently exceeds the wall). A single case cannot
    hold 21 samples: the batch target is accumulated across several <=110s cases
    through an append-only `--samples-file` (see `--dry-run` plan).

DISCIPLINE
----------
    read-only on the dev stack; no product / kernel / bridge / start_dev / public
    writes; no stack restart; no fabricated D_total (unrun => `not_run`, stats
    null + reason). Evidence is run-scoped (`<out-dir>` refuses a used result.json).

CLI
---
    --case-id --out-dir --pointer-mode {real,dom,both} --target --n
    --case-wall --stall-s --dry-run
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import sqlite3
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import r17add_lib as L  # noqa: E402  (frozen v1 shared harness; read-only)
import r17f_lib as F  # noqa: E402  (frozen primitives re-exported by r17add_lib)

R17_HARNESS = os.path.join(L.ROOT, "test_reports", "r17", "_harness")
if R17_HARNESS not in sys.path:
    sys.path.insert(0, R17_HARNESS)
import term_timing_r17 as TT  # noqa: E402  (main-process terminal timestamp selector)

RECIPE_ID = "r17add_dtotal_child_stop_n21"
VERSION = "1.0.0"

MIN_VALID = 21
THRESHOLD_MS = 300.0
IDENTITY_TOL_MS = 2.0
STEP_WALL_S = L.STEP_WALL_S                       # 30s
CASE_WALL_DEFAULT = L.CASE_WALL_S                 # 110s
UNAPPROVED_CASE_WALL_MAX = 120.0                  # rules-MDLT: case_s <= 120
WHOLE_ROUND_MAX = 300.0                           # rules-MDLT: whole <= 300
AVAIL_FLOOR_MB = 6144
RSS_LIMIT_MB = 1024

FLOW_STEPS = ("node_click", "terminate_click", "modal_open", "confirm_click")


# ===================================================================== helpers
def _finite(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) \
        and math.isfinite(float(value))


def percentile_nearest_rank(values, pct):
    """Nearest-rank (inclusive) percentile; deterministic, no interpolation.

    index = max(0, ceil(pct/100 * n) - 1).  Documented once, used for p50/p95.
    """
    xs = sorted(float(v) for v in (values or []) if _finite(v))
    if not xs:
        return None
    if pct <= 0:
        return xs[0]
    if pct >= 100:
        return xs[-1]
    k = int(math.ceil((float(pct) / 100.0) * len(xs)))
    return xs[min(max(k, 1), len(xs)) - 1]


def denominator_includes(sample) -> bool:
    """Root-stop / non-child-stop samples are excluded from the KPI denominator."""
    if sample.get("stop_kind") != "child_stop":
        return False
    if sample.get("target_is_root"):
        return False
    if sample.get("kpi_contributing") is False:
        return False
    return True


def sample_valid(sample, require_identity: bool = True):
    """The frozen per-sample validity predicate. Returns (bool, [reasons])."""
    reasons = []
    if sample.get("fixture"):
        # Fixtures are only ever consumed by the static red-first selftest.
        pass
    if sample.get("stop_kind") != "child_stop":
        reasons.append("stop_kind_not_child_stop")
    if sample.get("target_is_root"):
        reasons.append("target_is_root")
    flow = sample.get("flow") or {}
    for step in FLOW_STEPS:
        if not flow.get(step):
            reasons.append("flow_missing:%s" % step)
    if sample.get("pointer_mode") != "real_pointer":
        reasons.append("pointer_mode_not_real_pointer")
    rp = sample.get("real_pointer") or {}
    if not rp.get("counts_for_user_path"):
        reasons.append("real_pointer_not_user_path")
    if int(rp.get("trusted_n") or 0) < 1:
        reasons.append("trusted_pointer_evidence_missing")
    if sample.get("target_terminal_count") != 1:
        reasons.append("target_terminal_count_ne_1(%s)" % (sample.get("target_terminal_count"),))
    if not _finite(sample.get("t_decide")):
        reasons.append("t_decide_not_finite")
    if not _finite(sample.get("t_ui")):
        reasons.append("t_ui_not_finite")
    if _finite(sample.get("t_decide")) and _finite(sample.get("t_ui")) \
            and float(sample["t_ui"]) < float(sample["t_decide"]) - 5.0:
        reasons.append("t_ui_before_t_decide")
    if not _finite(sample.get("D_total")):
        reasons.append("d_total_not_finite")
    ident = sample.get("identity") or {}
    if require_identity:
        if ident.get("ok") is not True:
            reasons.append("identity_not_ok(%s)" % (ident.get("null_reason") or "failed",))
    return (len(reasons) == 0, reasons)


def summarize(samples, min_valid: int = MIN_VALID, threshold_ms: float = THRESHOLD_MS,
              require_identity: bool = True) -> dict:
    """Aggregate one sample stream. Never invents numbers; empty => null + reason."""
    seen, unique, duplicates = set(), [], 0
    for s in samples or []:
        if not isinstance(s, dict):
            continue
        sid = s.get("sample_id")
        if sid in seen:
            duplicates += 1
            continue
        if sid is not None:
            seen.add(sid)
        unique.append(s)

    excluded_root = [s for s in unique
                     if s.get("target_is_root") or s.get("stop_kind") == "root_stop"]
    root_ids = {id(s) for s in excluded_root}
    excluded_other = [s for s in unique
                      if id(s) not in root_ids and not denominator_includes(s)]
    denom = [s for s in unique if denominator_includes(s)]

    invalid_reasons = {}
    valid = []
    for s in denom:
        ok, reasons = sample_valid(s, require_identity=require_identity)
        s["valid"] = bool(ok)
        s["invalid_reasons"] = list(reasons)
        if ok:
            valid.append(s)
        else:
            for r in reasons:
                key = r.split("(")[0]
                invalid_reasons[key] = invalid_reasons.get(key, 0) + 1

    ds = [float(s["D_total"]) for s in valid if _finite(s.get("D_total"))]
    p50 = percentile_nearest_rank(ds, 50)
    p95 = percentile_nearest_rank(ds, 95)
    maxv = max(ds) if ds else None

    out = {
        "schema": "r17add.child_stop.stats.v1",
        "samples_total": len(unique),
        "duplicates_dropped": duplicates,
        "denominator_n": len(denom),
        "valid_n": len(valid),
        "invalid_n": len(denom) - len(valid),
        "invalid_by_reason": invalid_reasons,
        "excluded_root_stop_n": len(excluded_root),
        "excluded_other_n": len(excluded_other),
        "d_total_ms": {
            "n": len(ds),
            "min": min(ds) if ds else None,
            "p50": p50,
            "p95": p95,
            "max": maxv,
            "percentile_method": "nearest-rank(inclusive)",
            "null_reason": None if ds else "no_valid_samples",
        },
        "threshold_ms": threshold_ms,
        "min_valid": min_valid,
        "require_identity": bool(require_identity),
        "verdict": None,
        "reason": None,
    }

    if not denom:
        out["verdict"] = "UNDECIDABLE"
        out["reason"] = "not_run:no_samples" if not unique else "no_denominator_samples"
    elif len(valid) < min_valid:
        out["verdict"] = "UNDECIDABLE"
        out["reason"] = "insufficient_valid_samples(%d<%d)" % (len(valid), min_valid)
    elif p50 is not None and p95 is not None and p50 < threshold_ms and p95 < threshold_ms:
        out["verdict"] = "PASS"
        out["reason"] = "p50_p95_below_%gms(p50=%g,p95=%g)" % (threshold_ms, p50, p95)
    else:
        out["verdict"] = "FAIL"
        out["reason"] = "threshold_exceeded(p50=%s,p95=%s,threshold=%gms)" % (
            p50, p95, threshold_ms)
    return out


def target_terminal_count(kernel_id) -> dict:
    """Kernel truth DB (second evidence source): session.terminal rows for ONE id."""
    out = {"kernel_id": kernel_id, "count": None, "null_reason": None,
           "latest": None, "source": "kernel_truth_db.session.terminal"}
    if not kernel_id:
        out["null_reason"] = "kernel_id_missing"
        return out
    path = F.KERNEL_DB
    if not os.path.isfile(path):
        out["null_reason"] = "kernel_db_missing"
        return out
    try:
        con = sqlite3.connect("file:%s?mode=ro" % path.replace("\\", "/"), uri=True)
        try:
            n = con.execute(
                "SELECT COUNT(*) FROM event WHERE aggregate_id=? AND type='session.terminal'",
                (kernel_id,)).fetchone()[0]
            row = con.execute(
                "SELECT seq, appended_at_ms, data FROM event "
                "WHERE aggregate_id=? AND type='session.terminal' ORDER BY seq DESC LIMIT 1",
                (kernel_id,)).fetchone()
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        out["null_reason"] = "%s:%s" % (type(exc).__name__, str(exc)[:120])
        return out
    out["count"] = int(n or 0)
    if row:
        try:
            data = json.loads(row[2] or "{}")
        except Exception:  # noqa: BLE001
            data = {}
        out["latest"] = {"seq": row[0], "appended_at_ms": row[1],
                         "reason": data.get("reason"),
                         "terminal_id": data.get("terminal_id"),
                         "interrupt_id": data.get("interrupt_id")}
    return out


def resource_gate() -> dict:
    avail, rss = L.free_mb(), L.rss_mb()
    bad = []
    if avail < AVAIL_FLOOR_MB:
        bad.append("avail_lt_%dMB(%d)" % (AVAIL_FLOOR_MB, avail))
    if rss >= RSS_LIMIT_MB:
        bad.append("rss_ge_%dMB(%d)" % (RSS_LIMIT_MB, rss))
    return {"ok": not bad, "avail_mb": avail, "rss_mb": rss,
            "reason": "resource_floor:" + ",".join(bad) if bad else None}


# ===================================================================== in-page
# Terminal DOM flip observer for exactly one target child. Records the flip with
# the page clock inside the MutationObserver callback (event-time resolution,
# not poll resolution). It also mirrors the product notify events for context.
OBS_INSTALL_TMPL = r"""(() => { try {
  const id = __TARGET_ID__;
  const now = () => performance.timeOrigin + performance.now();
  if (window.__r17addcs && window.__r17addcs.obs) {
    try { window.__r17addcs.obs.disconnect(); } catch (e) {}
    try {
      if (window.__r17addcs.onC) window.removeEventListener('eureka:cluster-terminal', window.__r17addcs.onC, true);
      if (window.__r17addcs.onS) window.removeEventListener('eureka:session-terminal', window.__r17addcs.onS, true);
    } catch (e) {}
  }
  const S = {id: id, timeOrigin: performance.timeOrigin, installed_at: now(),
             flips: {}, hits: 0, mut: 0, evt: null, evt2: null};
  window.__r17addcs = S;
  const sel = '[data-cluster-node="' + id + '"],[data-cluster-render-node="' + id + '"]';
  const snap = () => {
    try { const el = document.querySelector(sel); return el ? {
      state: el.getAttribute('data-cluster-state') || el.getAttribute('data-state'),
      terminated: el.getAttribute('data-cluster-terminated'),
      activity: el.getAttribute('data-node-activity') } : null; } catch (e) { return null; }
  };
  S.hits = document.querySelectorAll(sel).length;
  S.state_at_install = snap();
  const chk = () => {
    try {
      S.mut++;
      if (S.flips[id] == null) {
        const v = snap();
        if (v) {
          const st = String(v.state || '');
          if (st === 'cancelled' || st === 'failed' || v.terminated === 'true') {
            S.flips[id] = now();
            S.flip_state = v;
          }
        }
      }
    } catch (e) {}
  };
  S.onC = function (ev) { try { const d = (ev && ev.detail) || {};
    if (d.id === id && S.evt == null) S.evt = now(); } catch (e) {} };
  S.onS = function (ev) { try { const d = (ev && ev.detail) || {};
    if (d.id === id && S.evt2 == null) S.evt2 = now(); } catch (e) {} };
  try { window.addEventListener('eureka:cluster-terminal', S.onC, true); } catch (e) {}
  try { window.addEventListener('eureka:session-terminal', S.onS, true); } catch (e) {}
  S.obs = new MutationObserver(chk);
  S.obs.observe(document.body, {subtree: true, attributes: true, childList: true,
    attributeFilter: ['data-state', 'data-cluster-state', 'data-cluster-terminated']});
  chk();
  return {ok: true, id: id, hits: S.hits, timeOrigin: S.timeOrigin,
          installed_at: S.installed_at};
} catch (e) { return {ok: false, error: String(e && e.message || e)}; } })()"""

OBS_READ_JS = r"""(() => { try {
  const S = window.__r17addcs || null;
  if (!S) return {present: false};
  const sel = '[data-cluster-node="' + S.id + '"],[data-cluster-render-node="' + S.id + '"]';
  const el = document.querySelector(sel);
  return {present: true, id: S.id, timeOrigin: S.timeOrigin,
          now: performance.timeOrigin + performance.now(),
          hits: S.hits, mut: S.mut, flips: S.flips, evt: S.evt, evt2: S.evt2,
          flip_state: S.flip_state || null,
          state_now: el ? (el.getAttribute('data-cluster-state')
                           || el.getAttribute('data-state')) : null,
          terminated_now: el ? el.getAttribute('data-cluster-terminated') : null};
} catch (e) { return {present: false, error: String(e && e.message || e)}; } })()"""

# ============================================================ render decomp (B_render)
# Read-only instrumentation for the B_render split. Enables the existing F02 marks
# (evt / store_pre / store_post / commit / paint) plus a longtask observer; nothing
# here writes product state. Per-sample reset of the mark stores keeps first-write
# marks tied to THIS sample's target id.
F02_ENABLE_JS = r"""(() => { try {
  globalThis.__eureka_f02_instrument = true;
  try { if (window.__r17ltpo) window.__r17ltpo.disconnect(); } catch (e) {}
  window.__r17lt = []; window.__r17lt0 = performance.timeOrigin;
  try {
    const po = new PerformanceObserver(function (l) { try {
      const es = l.getEntries();
      for (let i = 0; i < es.length; i++) {
        const e = es[i];
        if (window.__r17lt.length < 600) {
          window.__r17lt.push({ at: performance.timeOrigin + e.startTime, dur: e.duration,
                                name: e.name || null });
        }
      }
    } catch (e) {} });
    po.observe({ entryTypes: ['longtask'] });
    window.__r17ltpo = po;
  } catch (e) {}
  try { delete window.__r17commit; } catch (e) {}
  try { delete window.__f02m; } catch (e) {}
  try { delete window.__f02TermId; } catch (e) {}
  // LoAF (long animation frame) attribution for the commit/delivery window.
  try { if (window.__r17loafpo) window.__r17loafpo.disconnect(); } catch (e) {}
  window.__r17loaf = [];
  try {
    const po2 = new PerformanceObserver(function (l) { try {
      const es = l.getEntries();
      for (let i = 0; i < es.length; i++) {
        const e = es[i];
        if (window.__r17loaf.length < 200) {
          window.__r17loaf.push({
            at: performance.timeOrigin + e.startTime, dur: e.duration,
            blocking: e.blockingDuration || 0,
            style_layout: (e.styleAndLayoutStart || 0) - (e.startTime || 0),
            scripts: (e.scripts || []).slice(0, 6).map(function (s) {
              return { dur: Math.round(s.duration || 0), invoker: s.invoker || null,
                       src: String(s.sourceURL || '').slice(-90),
                       fn: s.sourceFunctionName || null };
            })
          });
        }
      }
    } catch (e) {} });
    po2.observe({ type: 'long-animation-frame' });
    window.__r17loafpo = po2;
  } catch (e) {}
  // Read-only IPC wrapper: when did the renderer call clusterTerminateNode and when
  // did main answer? (tells main-side tail from renderer post-processing).
  try {
    const api = window.api && window.api.agentSessionStream;
    if (api && typeof api.clusterTerminateNode === 'function' && !window.__r17ttwrap) {
      const orig = api.clusterTerminateNode.bind(api);
      const W = { t_call: null, t_resolve: null, t_reject: null, n: 0 };
      window.__r17ttwrap = W;
      api.clusterTerminateNode = function () {
        W.n += 1;
        W.t_call = performance.timeOrigin + performance.now();
        const p = orig.apply(null, arguments);
        try {
          if (p && typeof p.then === 'function') {
            p.then(function () { W.t_resolve = performance.timeOrigin + performance.now(); },
                   function () { W.t_reject = performance.timeOrigin + performance.now(); });
          }
        } catch (e) {}
        return p;
      };
    }
  } catch (e) {}
  return { ok: true, at: performance.timeOrigin + performance.now() };
} catch (e) { return { ok: false, error: String(e && e.message || e) }; } })()"""

F02_READ_JS = r"""(() => { try {
  return { ok: true, now: performance.timeOrigin + performance.now(),
           m: globalThis.__f02m || null,
           commit: globalThis.__r17commit || null,
           lt: (window.__r17lt || []).slice(), lt0: window.__r17lt0 || null,
           loaf: (window.__r17loaf || []).slice(),
           ipc: window.__r17ttwrap || null,
           dom: window.__r17domaudit || null,
           termId: globalThis.__f02TermId || null };
} catch (e) { return { ok: false, error: String(e && e.message || e) }; } })()"""

# Which DOM subtree actually mutates during the stop window (read-only bucket audit).
DOM_AUDIT_JS = r"""(() => { try {
  try { if (window.__r17domobs) window.__r17domobs.disconnect(); } catch (e) {}
  const A = { at: performance.timeOrigin + performance.now(), n: 0,
              buckets: {}, added: {}, removed: {}, attrs: {},
              first: null, last: null };
  window.__r17domaudit = A;
  const bucketOf = (el) => {
    try {
      if (!el || el.nodeType !== 1) return 'text-or-frag';
      if (el.closest('.ant-modal-root, .ant-modal, [data-terminate-entry]')) return 'modal';
      if (el.closest('[data-cluster-panel-pos], [data-cluster-node], [data-label], [data-cluster-drag-handle]')) return 'cluster-panel';
      if (el.closest('.inputbar, [data-testid="agent-session-inputbar-shell"]')) return 'inputbar';
      if (el.closest('[data-testid], [class*="message-block"], [class*="MessageBlock"]')) return 'message';
      return 'other';
    } catch (e) { return 'other'; }
  };
  const obs = new MutationObserver(function (records) {
    try {
      for (let i = 0; i < records.length; i++) {
        const r = records[i];
        const b = bucketOf(r.target);
        A.n += 1;
        A.buckets[b] = (A.buckets[b] || 0) + 1;
        if (r.type === 'attributes') A.attrs[b] = (A.attrs[b] || 0) + 1;
        if (r.addedNodes && r.addedNodes.length) A.added[b] = (A.added[b] || 0) + r.addedNodes.length;
        if (r.removedNodes && r.removedNodes.length) A.removed[b] = (A.removed[b] || 0) + r.removedNodes.length;
        const t = performance.timeOrigin + performance.now();
        if (A.first == null) A.first = t;
        A.last = t;
      }
    } catch (e) {}
  });
  obs.observe(document.body, { subtree: true, attributes: true, childList: true });
  window.__r17domobs = obs;
  return { ok: true, at: A.at };
} catch (e) { return { ok: false, error: String(e && e.message || e) }; } })()"""


def _ms(a, b):
    if not _finite(a) or not _finite(b):
        return None
    return round(float(a) - float(b), 1)


def summarize_profile(res, top: int = 18) -> dict:
    """Aggregate a CDP CPU profile by (functionName, url:line) self time."""
    prof = (res or {}).get("profile") or {}
    nodes = prof.get("nodes") or []
    samples = prof.get("samples") or []
    deltas = prof.get("timeDeltas") or []
    by_id = {int(n.get("id") or -1): n for n in nodes}
    self_us = {}
    total_us = 0
    for i, sid in enumerate(samples):
        dt = int(deltas[i]) if i < len(deltas) else 0
        if dt <= 0:
            continue
        total_us += dt
        node = by_id.get(int(sid))
        cf = (node or {}).get("callFrame") or {}
        fn = cf.get("functionName") or "(anonymous)"
        url = str(cf.get("url") or "")
        line = int(cf.get("lineNumber") or 0) + 1
        key = "%s @ %s:%d" % (fn, url[-80:], line)
        self_us[key] = self_us.get(key, 0) + dt
    rows = sorted(self_us.items(), key=lambda kv: kv[1], reverse=True)[:top]
    by_file = {}
    for key, us in self_us.items():
        url = key.split(" @ ", 1)[-1].rsplit(":", 1)[0]
        by_file[url] = by_file.get(url, 0) + us
    file_rows = sorted(by_file.items(), key=lambda kv: kv[1], reverse=True)[:16]
    # Inclusive time per product file (walk parents per sampled node). This answers
    # "which component's render subtree owns the window" rather than "library self time".
    parent_of = {}
    url_of = {}
    for n in nodes:
        nid = int(n.get("id") or -1)
        parent_of[nid] = int(n.get("parent") or 0)
        cf = n.get("callFrame") or {}
        url_of[nid] = str(cf.get("url") or "")
    self_by_node = {}
    for i, sid in enumerate(samples):
        dt = int(deltas[i]) if i < len(deltas) else 0
        if dt > 0:
            self_by_node[int(sid)] = self_by_node.get(int(sid), 0) + dt
    incl_by_node = {}
    for nid, us in self_by_node.items():
        cur = nid
        seen = set()
        while cur and cur not in seen:
            seen.add(cur)
            incl_by_node[cur] = incl_by_node.get(cur, 0) + us
            cur = parent_of.get(cur, 0)
    incl_by_file = {}
    for nid, us in incl_by_node.items():
        u = url_of.get(nid) or ""
        if not u:
            continue
        # product sources only (renderer / module12 sources)
        if ("/src/" not in u) and ("modules/" not in u):
            continue
        incl_by_file[u] = incl_by_file.get(u, 0) + us
    incl_rows = sorted(incl_by_file.items(), key=lambda kv: kv[1], reverse=True)[:14]
    # Inclusive per product FUNCTION (answers "does NodeDetailCard/useClusterChildDetail
    # participate in the flip commit?"). product urls only.
    incl_func = {}
    fn_of = {}
    for n in nodes:
        nid = int(n.get("id") or -1)
        cf = n.get("callFrame") or {}
        u = str(cf.get("url") or "")
        if ("/src/" not in u) and ("modules/" not in u):
            continue
        fn_of[nid] = "%s @ %s" % (cf.get("functionName") or "(anonymous)",
                                  u.split("/src/")[-1] if "/src/" in u else u[-90:])
    for nid, us in incl_by_node.items():
        key = fn_of.get(nid)
        if key:
            incl_func[key] = incl_func.get(key, 0) + us
    func_rows = sorted(incl_func.items(), key=lambda kv: kv[1], reverse=True)[:16]
    return {
        "ok": True,
        "total_ms": round(total_us / 1000.0, 1),
        "profile_ms": round((float(prof.get("endTime") or 0) - float(prof.get("startTime") or 0)) / 1000.0, 1),
        "top_self": [{"key": k, "ms": round(v / 1000.0, 1),
                      "share": round(100.0 * v / total_us, 1) if total_us else None}
                     for k, v in rows],
        "by_file": [{"file": k, "ms": round(v / 1000.0, 1),
                     "share": round(100.0 * v / total_us, 1) if total_us else None}
                    for k, v in file_rows],
        "by_file_inclusive": [
            {"file": k.split("/src/")[-1] if "/src/" in k else k, "ms": round(v / 1000.0, 1),
             "share": round(100.0 * v / total_us, 1) if total_us else None}
            for k, v in incl_rows],
        "by_function_inclusive": [
            {"fn": k, "ms": round(v / 1000.0, 1),
             "share": round(100.0 * v / total_us, 1) if total_us else None}
            for k, v in func_rows],
    }


def compose_render_decomp(sample: dict, f02: dict, target_id: str) -> dict:
    """Split B_render into delivery / store / react-commit / paint, target-scoped.

    t_main  = main-process confirmedAt (via TT.select_t_main; event endedAt)
    t_evt   = f02 mark 'evt' (useClusterTerminalFacts onTerminal entered)
    t_store = f02 mark 'store_post' (facts state written)
    t_commit= f02 mark 'commit' (ClusterTreeTrigger layout effect after commit)
    t_paint = f02 mark 'paint' (raf2 after commit)
    t_ui    = MutationObserver flip (existing t_ui)
    """
    m = (f02 or {}).get("m") or {}
    def mark(stage: str):
        slot = m.get(stage) or {}
        return slot.get(target_id)

    commit_store = ((f02 or {}).get("commit") or {})
    by_id = (commit_store.get("byId") or {}).get(target_id) or {}
    t_main = sample.get("t_main")
    t_ui = sample.get("t_ui")
    t_evt = mark("evt")
    t_store_pre = mark("store_pre")
    t_store_post = mark("store_post")
    t_commit = mark("commit") if mark("commit") is not None else by_id.get("committed_at")
    t_paint = mark("paint")
    t_decide = sample.get("t_decide")
    out = {
        "target": target_id,
        "t_decide": t_decide, "t_main": t_main, "t_evt": t_evt,
        "t_store_pre": t_store_pre, "t_store_post": t_store_post,
        "t_commit": t_commit, "t_paint": t_paint, "t_ui": t_ui,
        "applied_at": by_id.get("applied_at"), "committed_at": by_id.get("committed_at"),
        "applied_seq": by_id.get("applied_seq"), "committed_seq": by_id.get("committed_seq"),
        "segments": {
            "A_main": _ms(t_main, t_decide),
            "delivery_main_to_evt": _ms(t_evt, t_main),
            "store_evt_to_post": _ms(t_store_post, t_evt),
            "react_post_to_commit": _ms(t_commit, t_store_post),
            "paint_commit_to_paint": _ms(t_paint, t_commit),
            "dom_paint_to_ui": _ms(t_ui, t_paint),
            "evt_to_ui": _ms(t_ui, t_evt),
            "B_render": _ms(t_ui, t_main),
            "D_total": _ms(t_ui, t_decide),
        },
        "f02_term_id": (f02 or {}).get("termId"),
    }
    lt = (f02 or {}).get("lt") or []
    lo = min([x for x in (t_decide, t_ui) if _finite(x)] or [0])
    hi = max([x for x in (t_decide, t_ui) if _finite(x)] or [0])
    win = [x for x in lt if _finite(x.get("at")) and lo and hi and lo <= x.get("at") <= hi]
    out["longtasks_in_window"] = {
        "n": len(win),
        "sum_ms": round(sum(float(x.get("dur") or 0) for x in win), 1),
        "max_ms": round(max([float(x.get("dur") or 0) for x in win] or [0]), 1),
        "items": [{"at": round(float(x.get("at")), 1), "dur": round(float(x.get("dur") or 0), 1)}
                  for x in win[:12]],
    }
    ipc = (f02 or {}).get("ipc") or {}
    t_call = ipc.get("t_call")
    t_resolve = ipc.get("t_resolve")
    out["ipc"] = {
        "t_call": t_call, "t_resolve": t_resolve, "t_reject": ipc.get("t_reject"),
        "n": ipc.get("n"),
        "call_roundtrip": _ms(t_resolve, t_call),
        "resolve_after_main": _ms(t_resolve, t_main),
        "evt_after_resolve": _ms(t_evt, t_resolve),
    }
    loaf = (f02 or {}).get("loaf") or []
    lwin = [x for x in loaf if _finite(x.get("at")) and lo and hi and lo <= x.get("at") <= hi + 400]
    out["loaf_in_window"] = {
        "n": len(lwin),
        "items": [{"at": round(float(x.get("at")), 1), "dur": round(float(x.get("dur") or 0), 1),
                   "blocking": round(float(x.get("blocking") or 0), 1),
                   "scripts": x.get("scripts") or []} for x in lwin[:8]],
    }
    out["dom_audit"] = (f02 or {}).get("dom")
    # full f02 stage marks for this target (read-only; stage -> t)
    stages = {}
    for stage, slot in (m or {}).items():
        try:
            if isinstance(slot, dict) and target_id in slot:
                stages[stage] = slot[target_id]
        except Exception:  # noqa: BLE001
            pass
    out["marks"] = stages
    if _finite(t_decide):
        out["marks_rel_click"] = {k: round(float(v) - float(t_decide), 1)
                                  for k, v in stages.items() if _finite(v)}
    return out



# ===================================================================== tree/prompt
def build_tree_prompt(nonce: str, ping_n: int = 180) -> str:
    """3 concurrent child tasks + a root tail, so several child samples fit one tree.

    Mirrors `r17_ui_falsify/_harness/r17f_case.build_tree_prompt` (read-only logic,
    copied here to keep this leaf's imports minimal and stable).
    """
    def child(i):
        return ("执行 bash: ping -n %d 127.0.0.1；完成后只回 OK-C%d-%s。"
                % (ping_n, i, nonce))
    parts = [
        "nonce=%s。立刻真实调用 task 工具（subagent_type=general）。禁止只回复计划、"
        "禁止解释、禁止自己先执行 bash。\n"
        "第一步：在同一条 assistant 消息里一次性并发发出 3 个 task 调用（c1/c2/c3 的 "
        "tool_calls 同时输出，不要等上一个返回）：\n" % nonce]
    for i in (1, 2, 3):
        parts.append("%d) description=TREE-R17ADD-C%d-%s, subagent_type=general, "
                     "prompt 逐字为『%s』\n" % (i, i, nonce, child(i)))
    parts.append(
        "第二步：三个 task 返回后，你必须立刻自己执行一条 bash 命令："
        "`ping -n %d 127.0.0.1`（真实执行并等待完成，不要跳过）。\n"
        "第三步：该 bash 完成后只回一行 OK-ROOT-%s。" % (ping_n, nonce))
    return "".join(parts)


def build_tree_prompt_compact(nonce: str, ping_n: int = 180, children: int = 3) -> str:
    """Short tree prompt (less renderer block than the long-text version)."""
    n = max(1, min(int(children), 10))
    lines = ["nonce=%s 只用 task 工具，在一条消息内并发 %d 个 task（禁止自己先跑 bash）："
             % (nonce, n)]
    for i in range(1, n + 1):
        lines.append('%d) task general desc=F701A-C%d-%s prompt="执行 bash: ping -n %d '
                     '127.0.0.1；完成回 OK-C%d-%s"' % (i, i, nonce, ping_n, i, nonce))
    lines.append("必须原样发出 %d 个 task；全部返回后再自己执行 bash ping -n %d 127.0.0.1，"
                 "回 OK-ROOT-%s。" % (n, ping_n, nonce))
    return "\n".join(lines)


async def safe_snap(cdp, rec: dict | None = None, label: str = "") -> dict:
    """snap() that survives a transient CDP eval timeout (renderer main-thread block).

    FACT (2026-11-21/22): under accumulated sessions the renderer sometimes blocks
    >8s; a single CDP eval timeout must not kill a whole KPI batch.
    """
    try:
        return await F.snap(cdp) or {}
    except Exception as exc:  # noqa: BLE001
        if rec is not None:
            rec.setdefault("snap_timeouts", []).append(
                "%s:%s" % (label or "snap", type(exc).__name__))
        return {}


async def _cdp_self_heal(cdp, rec: dict, why: str) -> dict:
    """One bounded Page.reload when the renderer stops answering CDP."""
    rec.setdefault("cdp_self_heal", []).append(why)
    L.progress("cdp.self_heal", why=why)
    try:
        await cdp.cmd("Page.reload", {"ignoreCache": False}, timeout=15)
        for i in range(40):
            await asyncio.sleep(0.5)
            L.progress("cdp.self_heal_wait", tick=i)
            st = await safe_snap(cdp, rec, "self_heal")
            if (st.get("textarea") or {}).get("present") and st.get("madoka"):
                return {"ok": True, "waited": i}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    return {"ok": False}


async def _wait_gate(cdp, pred, budget_s, label="gate", rec: dict | None = None):
    """Poll a predicate with heartbeat; CDP eval timeouts are tolerated/self-healed."""
    t0 = time.monotonic()
    last = {}
    timeouts = 0
    while time.monotonic() - t0 < budget_s:
        try:
            last = await F.snap(cdp) or {}
        except Exception as exc:  # noqa: BLE001
            timeouts += 1
            if rec is not None:
                rec.setdefault("snap_timeouts", []).append(
                    "%s:%s" % (label, type(exc).__name__))
            L.progress(label + ".snap_timeout", n=timeouts,
                       err=type(exc).__name__)
            if timeouts == 3 and rec is not None:
                await _cdp_self_heal(cdp, rec, "snap_timeout_tree_gate")
            await asyncio.sleep(0.5)
            continue
        try:
            if pred(last):
                return {"ok": True, "snap": last,
                        "waited_ms": round((time.monotonic() - t0) * 1000, 1)}
        except Exception:  # noqa: BLE001
            pass
        L.progress("poll:%s" % label,
                   node_count=last.get("nodeCount"),
                   busy_n=len(L.pick_busy_children(
                       last, (L.pick_root(last) or {}).get("id"))))
        await asyncio.sleep(0.35)
    return {"ok": False, "snap": last,
            "waited_ms": round((time.monotonic() - t0) * 1000, 1)}


def build_tree_prompt_n(nonce: str, ping_n: int = 180, children: int = 6) -> str:
    """N concurrent child tasks + a root tail.

    The backend lifted the 3/4/2 tool-call cap on 2026-11-21, so a single tree can
    carry more children and a KPI batch needs fewer expensive rebuilds.
    """
    n = max(1, min(int(children), 10))

    def child(i):
        return ("执行 bash: ping -n %d 127.0.0.1；完成后只回 OK-C%d-%s。"
                % (ping_n, i, nonce))

    parts = [
        "nonce=%s。立刻真实调用 task 工具（subagent_type=general）。禁止只回复计划、"
        "禁止解释、禁止自己先执行 bash。\n"
        "第一步：在同一条 assistant 消息里一次性并发发出 %d 个 task 调用"
        "（c1..c%d 的 tool_calls 同时输出，不要等上一个返回）：\n" % (nonce, n, n)]
    for i in range(1, n + 1):
        parts.append("%d) description=TREE-R17ADD-C%d-%s, subagent_type=general, "
                     "prompt 逐字为『%s』\n" % (i, i, nonce, child(i)))
    parts.append(
        "硬约束：第一步必须且只能输出上面的 %d 个 task 调用；如果你改为自己执行 bash，"
        "本次视为失败。\n" % n)
    parts.append(
        "第二步：全部 task 返回后，你必须立刻自己执行一条 bash 命令："
        "`ping -n %d 127.0.0.1`（真实执行并等待完成，不要跳过）。\n"
        "第三步：该 bash 完成后只回一行 OK-ROOT-%s。" % (ping_n, nonce))
    return "".join(parts)


ADD_JS = r"""
(() => {
  const b = Array.from(document.querySelectorAll('button'))
    .find(x => String(x.innerText || '').includes('添加会话'));
  return b ? {ok: true, disabled: !!b.disabled} : {ok: false, reason: 'button_absent'};
})()
"""

SIDEBAR_JS = r"""
(() => Array.from(document.querySelectorAll('[data-testid^="session-item-"]'))
  .map(e => String(e.getAttribute('data-testid') || '').replace('session-item-', ''))
  .filter(Boolean).slice(0, 12))()
"""


async def ensure_add_session_enabled(cdp, rec: dict) -> dict:
    """Make the 添加会话 button usable before building a tree.

    FACT (dev-77, 2026-11-21): the button is disabled while the *currently
    selected* session is running. A previous batch's root keeps running for its
    ping window, so a rebuild must first select a non-running session (kernel
    state idle/terminal) via the real pointer.
    """
    add = await cdp.eval(ADD_JS, timeout=5) or {}
    rec["add_button"] = add
    if add.get("ok") and not add.get("disabled"):
        return {"ok": True, "already": True}
    ids = await cdp.eval(SIDEBAR_JS, timeout=5) or []

    async def _select_pass(cands, tag: str):
        tried = []
        for cid in cands[:6]:
            L.progress("add.select_try", cherry=cid, tag=tag)
            sel = await L.select_session(cdp, cid, budget_s=4.0)
            tried.append({"cherry": cid, "selected": bool(sel.get("ok"))})
            if not sel.get("ok"):
                continue
            await asyncio.sleep(0.45)
            a = await cdp.eval(ADD_JS, timeout=5) or {}
            if a.get("ok") and not a.get("disabled"):
                return {"ok": True, "via": cid, "mode": tag, "tried": tried}
        return {"ok": False, "tried": tried}

    first = await _select_pass(ids, "dom_select")
    rec["add_button_tried"] = first.get("tried")
    if first.get("ok"):
        rec["add_button_after_select"] = {"cherry": first.get("via")}
        return first
    # Recovery: the renderer's running-set can stay sticky after a turn ends
    # (observed 2026-11-21: add-button disabled even with all nodes succeeded).
    # Page.reload re-syncs the renderer from kernel truth; it is NOT a stack
    # restart and does not touch the measured child-stop path.
    try:
        L.progress("add.reload")
        await cdp.cmd("Page.reload", {"ignoreCache": False}, timeout=15)
        for i in range(40):
            await asyncio.sleep(0.5)
            L.progress("add.reload_wait", tick=i)
            st = await L.snap(cdp)
            if (st.get("textarea") or {}).get("present") and st.get("madoka"):
                break
        await asyncio.sleep(1.5)
        add3 = await cdp.eval(ADD_JS, timeout=5) or {}
        rec["add_reload_recovery"] = add3
        if add3.get("ok") and not add3.get("disabled"):
            return {"ok": True, "mode": "page_reload"}
        # post-reload the selection may still be a running session: one more pass
        ids2 = await cdp.eval(SIDEBAR_JS, timeout=5) or []
        second = await _select_pass(ids2, "dom_select_after_reload")
        if second.get("ok"):
            rec["add_button_after_select"] = {"cherry": second.get("via"),
                                              "after_reload": True}
            return second
    except Exception as exc:  # noqa: BLE001
        rec["add_reload_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:120])
    return {"ok": False, "reason": "add_session_disabled",
            "tried": rec.get("add_button_tried")}


async def build_tree(cdp, args, sample_rec: dict) -> dict:
    """Build a tree with bounded attempts (model variance guard).

    A rebuild is instrumentation, not the measured behavior: if the model declines
    to emit task calls, retry once with a short gate instead of burning the whole
    case wall. Every attempt is recorded in `tree_attempts`.
    """
    tries = 1 + max(0, int(getattr(args, "tree_retries", 1) or 0))
    attempts = []
    out = {"ok": False, "reason": "not_attempted"}
    for i in range(tries):
        out = await _build_tree_once(cdp, args, sample_rec, i)
        attempts.append({k: out.get(k) for k in
                         ("ok", "reason", "gate", "new_session", "nonce",
                          "injection_verified", "children_requested")})
        if out.get("ok"):
            break
        L.progress("tree.retry", attempt=i + 1, of=tries, reason=out.get("reason"))
    out["tree_attempts"] = attempts
    sample_rec["tree_build"] = out
    return out


async def _build_tree_once(cdp, args, sample_rec: dict, attempt: int) -> dict:
    """New session + injected N-child tree; bounded and heartbeat-ed."""
    out = {"ok": False, "reason": None, "attempt": attempt}
    add_ok = await ensure_add_session_enabled(cdp, out)
    out["add_session_gate"] = add_ok
    if not add_ok.get("ok"):
        out["reason"] = "add_session_disabled"
        return out
    ns = await F.new_session(cdp)
    out["new_session"] = {k: ns.get(k) for k in ("ok", "waited_ms", "before_selected",
                                                 "after_selected")}
    if not ns.get("ok"):
        out["reason"] = "new_session_failed"
        return out
    nonce = "R17ADD-%d-%d" % (L.now_ms(), attempt)
    out["nonce"] = nonce
    children = int(getattr(args, "tree_children", 6) or 6)
    out["children_requested"] = children
    prompt = build_tree_prompt_compact(nonce, ping_n=int(args.leaf_ping_n), children=children)
    t_send = L.now_ms()
    inj = await F.type_and_enter(cdp, prompt)
    out["injection"] = {"ok": bool(inj.get("ok")),
                        "before": inj.get("before"), "after": inj.get("after")}
    if not inj.get("ok"):
        out["reason"] = "prompt_injection_failed"
        return out
    after = await F.snap(cdp) or {}
    out["inject_readback"] = {
        "textarea_cleared": (after.get("textarea") or {}).get("valueLen") == 0,
        "composer_after": inj.get("after"),
    }

    # second evidence source: the prompt must land on a kernel session (user msg)
    krow = None
    for _ in range(12):
        krow = F.kernel_latest_session(int(t_send) - 1500)
        if krow and (F.kernel_terminal(krow.get("kernel")) or {}).get("user_msgs"):
            break
        await asyncio.sleep(0.35)
    kt = F.kernel_terminal((krow or {}).get("kernel")) if krow else {}
    out["injection_verified"] = bool((kt.get("user_msgs") or 0) > 0)
    out["root_kernel"] = (krow or {}).get("kernel")

    budget = float(getattr(args, "tree_gate_s", 20.0) or 20.0)
    budget = min(budget, max(10.0, float(args.case_wall) - 30.0))

    def gate(st):
        root = L.pick_root(st)
        busy = L.pick_busy_children(st, (root or {}).get("id"))
        # Prefer a fully built tree (>=2 children ⇒ >=2 samples per tree); a
        # single child is accepted only as a bounded fallback below.
        return bool(root) and len(busy) >= 2 and int(st.get("nodeCount") or 0) >= 3

    w = await _wait_gate(cdp, gate, budget, label="tree_gate", rec=sample_rec)
    st = w.get("snap") or {}
    busy_n = len(L.pick_busy_children(st, (L.pick_root(st) or {}).get("id")))
    out["gate"] = {"reached": bool(w.get("ok")), "waited_ms": w.get("waited_ms"),
                   "budget_s": budget,
                   "node_count": st.get("nodeCount"),
                   "busy_n": busy_n}
    if not w.get("ok"):
        if busy_n >= 1:
            out["partial_tree"] = True
            out["reason"] = "tree_partial(one_child)"
        else:
            out["reason"] = "tree_gate_not_reached"
            return out
    out.update(ok=True, snap=st, root=L.pick_root(st),
               busy=L.pick_busy_children(st, (L.pick_root(st) or {}).get("id")))
    return out


def _runtime_session_ids() -> set:
    """Kernel runtime session set (empty on transport error)."""
    r = L.http_json_status("GET", L.F.KERNEL + "/session", timeout=6)
    js = r.get("json") or {}
    rows = js.get("sessions") if isinstance(js, dict) else None
    return {s.get("session_id") for s in (rows or []) if s.get("session_id")}


async def ensure_tree_and_target(cdp, args, sample_rec: dict) -> dict:
    """Reuse the live tree while a busy child remains; rebuild when exhausted OR stale.

    FACT (2026-11-21): guardian churn restarts the kernel between batches; a tree
    from the previous batch then has no runtime session, and terminate/modal
    silently no-op. A tree is only reusable when its root kernel is live.
    """
    st = await safe_snap(cdp, sample_rec, "tree") or {}
    if not (st.get("panel") or {}).get("open"):
        sample_rec["panel_open"] = await L.ensure_panel(cdp)
        st = await safe_snap(cdp, sample_rec, "tree_after_panel") or {}
    root = L.pick_root(st)
    live_ids = None
    stale = False
    if root:
        row = F.cherry_row(root.get("id")) or {}
        kid = row.get("kernel")
        live_ids = _runtime_session_ids()
        # Empty agent_session_id is a known registration gap for some root rows;
        # it must NOT force a rebuild (that would cost one tree per sample).
        live = (kid in live_ids) if kid else None
        sample_rec["tree_reuse_check"] = {"root": root.get("id"), "kernel": kid,
                                          "runtime_sessions": len(live_ids),
                                          "live": live}
        if kid and not live:
            stale = True
            sample_rec["tree_stale_rebuild"] = sample_rec["tree_reuse_check"]
    # 2026-11-21 P5: a live root is not enough — after a page reload the selected
    # session can hold a stale "running" child whose terminate action is disabled.
    # `--force-fresh-tree` builds one NEW tree on the first sample, then normal reuse.
    force_fresh = bool(getattr(args, "force_fresh_tree", False)) and bool(
        getattr(args, "_fresh_tree_pending", True))
    if not root or stale or force_fresh:
        built = await build_tree(cdp, args, sample_rec)
        if not built.get("ok"):
            return {"ok": False, "reason": built.get("reason") or "no_root"}
        args._fresh_tree_pending = False
        st, root = built["snap"], built["root"]
    busy = L.pick_busy_children(st, root.get("id"))
    rebuilt = False
    if not busy:
        built = await build_tree(cdp, args, sample_rec)
        rebuilt = True
        if not built.get("ok"):
            return {"ok": False, "reason": built.get("reason") or "no_busy_child"}
        st, root = built["snap"], built["root"]
        busy = L.pick_busy_children(st, root.get("id"))
    if not busy:
        return {"ok": False, "reason": "no_busy_child"}

    explicit = str(args.target or "auto")
    target = None
    if explicit not in ("", "auto"):
        target = next((n for n in busy if n.get("id") == explicit), None)
        if target is None:
            return {"ok": False, "reason": "target_not_busy_or_absent:%s" % explicit}
    else:
        # tail child = the long-running one; same convention as the child-stop pilot.
        target = busy[-1]

    if target.get("id") == root.get("id") or str(target.get("depth")) == "0" \
            or target.get("role") == "root":
        return {"ok": False, "reason": "only_root_busy_root_stop_excluded"}

    return {"ok": True, "rebuilt": rebuilt, "root": root, "target": target,
            "busy": busy, "nodes_at_pick": [
                {"id": n.get("id"), "role": n.get("role"), "depth": n.get("depth"),
                 "state": n.get("state"), "activity": n.get("activity"),
                 "terminated": n.get("terminated"), "sid": n.get("sid")}
                for n in (st.get("nodes") or [])],
            "node_count": st.get("nodeCount")}


# ===================================================================== four-step flow
def _arm_summary(step: dict) -> dict:
    arm = step.get("arm") or {}
    rp = arm.get("trusted") or {}
    rect = arm.get("ownRect") or (arm.get("rect") or {}).get("ownRect") or {}
    return {"selector": arm.get("selector"),
            "verdict": step.get("verdict"),
            "ok": bool(step.get("ok")),
            "reason": arm.get("reason"),
            "t_action": step.get("t_action"),
            "trusted_n": int(rp.get("n") or 0),
            "trusted_n_in_target": int(rp.get("n_in_target") or 0),
            "trusted_types": rp.get("types") or [],
            "trusted_items": (rp.get("items") or [])[:6],
            "ownRect": rect,
            "anchor_0x0": bool(rect) and rect.get("w") == 0 and rect.get("h") == 0,
            "hit_in_anchor": bool(((arm.get("hit") or {}).get("inAnchor"))),
            "xy": arm.get("xy"),
            "dom_pre_call_time": arm.get("t_action") if arm.get("pointer_mode") == "dom_click" else None}


async def _click(cdp, selector: str, mode: str, note: str) -> dict:
    """Real pointer (user path) or DOM contrast click, wrapped in the 30s step wall."""
    if mode == "dom":
        d = await asyncio.wait_for(L.dom_click_arm(cdp, selector, note), STEP_WALL_S)
        return {"mode": "dom_click", "ok": bool(d.get("ok")),
                "verdict": d.get("verdict"), "t_action": d.get("t_action"), "arm": d}
    rp = await asyncio.wait_for(L.real_pointer_click(cdp, selector, note), STEP_WALL_S)
    return {"mode": "real_pointer", "ok": bool(rp.get("ok")),
            "verdict": rp.get("verdict"), "t_action": rp.get("t_action"), "arm": rp}


def _decide_from_pointer(rp: dict):
    """t_decide = page-clock time of the trusted confirm click event (in target)."""
    items = ((rp.get("trusted") or {}).get("items") or [])
    clicks = [e for e in items if e.get("type") == "click" and e.get("inTarget")]
    downs = [e for e in items if e.get("type") == "pointerdown" and e.get("inTarget")]
    if clicks:
        return float(clicks[-1]["t"]), "trusted_click_event"
    if downs:
        return float(downs[-1]["t"]), "trusted_pointerdown_event"
    if items:
        return float(items[-1]["t"]), "trusted_event_off_target"
    return None, "no_trusted_event"


async def _wait_modal(cdp, budget_s: float = 9.0) -> dict:
    t0 = time.monotonic()
    last = {}
    while time.monotonic() - t0 < budget_s:
        last = await F.snap(cdp) or {}
        if (last.get("modal") or {}).get("open"):
            return {"ok": True, "snap": last,
                    "waited_ms": round((time.monotonic() - t0) * 1000, 1)}
        L.progress("poll:terminate_modal")
        await asyncio.sleep(0.12)
    return {"ok": False, "snap": last,
            "waited_ms": round((time.monotonic() - t0) * 1000, 1)}


async def _wait_action_present(cdp, target_id: str, budget_s: float = 6.0) -> dict:
    t0 = time.monotonic()
    last = {}
    while time.monotonic() - t0 < budget_s:
        last = await F.snap(cdp) or {}
        acts = [a for a in (last.get("actions") or [])
                if a.get("kind") == "terminate" and a.get("target") == target_id]
        if acts:
            return {"ok": True, "action": acts[0],
                    "waited_ms": round((time.monotonic() - t0) * 1000, 1)}
        L.progress("poll:terminate_action", target=target_id)
        await asyncio.sleep(0.12)
    return {"ok": False, "waited_ms": round((time.monotonic() - t0) * 1000, 1)}


async def _wait_flip(cdp, target_id: str, budget_s: float = 20.0) -> dict:
    t0 = time.monotonic()
    last, tick = {}, 0
    while time.monotonic() - t0 < budget_s:
        try:
            last = await asyncio.wait_for(cdp.eval(OBS_READ_JS, timeout=4), 6) or {}
        except Exception:  # noqa: BLE001
            last = {}
        v = (last.get("flips") or {}).get(target_id)
        if _finite(v):
            return {"ok": True, "t": float(v), "read": last,
                    "waited_ms": round((time.monotonic() - t0) * 1000, 1)}
        tick += 1
        if tick % 20 == 0:   # heartbeat without flooding progress on a fast flip
            L.progress("poll:terminal_flip", target=target_id, ticks=tick)
        await asyncio.sleep(0.05)
    return {"ok": False, "read": last, "reason": "no_terminal_dom_flip",
            "waited_ms": round((time.monotonic() - t0) * 1000, 1)}


async def _wait_target_terminal(kernel_id, want: int = 1, budget_s: float = 12.0) -> dict:
    """Bounded wait for the kernel truth DB to append the target terminal row."""
    t0 = time.monotonic()
    last = target_terminal_count(kernel_id)
    while (time.monotonic() - t0 < budget_s and last.get("count") is not None
           and int(last.get("count") or 0) < want):
        L.progress("poll:kernel_terminal", kernel=kernel_id, count=last.get("count"))
        await asyncio.sleep(0.25)
        last = target_terminal_count(kernel_id)
    last["waited_ms"] = round((time.monotonic() - t0) * 1000, 1)
    return last


async def _close_modal_if_open(cdp) -> dict:
    st = await F.snap(cdp) or {}
    if not (st.get("modal") or {}).get("open"):
        return {"closed": True, "already": True}
    try:
        for kind in ("rawKeyDown", "keyUp"):
            await cdp.cmd("Input.dispatchKeyEvent",
                          {"type": kind, "key": "Escape", "code": "Escape",
                           "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27},
                          timeout=6)
        await asyncio.sleep(0.3)
        st2 = await F.snap(cdp) or {}
        return {"closed": not bool((st2.get("modal") or {}).get("open")),
                "already": False}
    except Exception as exc:  # noqa: BLE001
        return {"closed": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}


# ===================================================================== one sample
async def run_sample(cdp, args, idx: int, mode_override: str | None = None) -> dict:
    mode = (mode_override or ("dom" if args.pointer_mode == "dom" else "real"))
    sample = {
        "sample_id": "%s#%s#%d" % (args.batch_id or args.case_id, args.case_id, idx),
        "sample_index": idx,
        "sample_kind": "dom_contrast" if mode == "dom" else "child_stop_kpi",
        "fixture": False,
        "kpi_contributing": mode == "real" and args.pointer_mode != "dom",
        "stop_kind": "child_stop",
        "pointer_mode": "real_pointer" if mode == "real" else "dom_click",
        "basis": "real_pointer" if mode == "real" else "dom_click",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "resource_at_start": {"avail_mb": L.free_mb(), "rss_mb": L.rss_mb()},
        "flow": {}, "real_pointer": None, "dom_click": None,
        "verdict_real": None, "verdict_dom": None,
    }

    tree = await ensure_tree_and_target(cdp, args, sample)
    if not tree.get("ok"):
        sample.update(target=None, target_is_root=False,
                      invalid_reasons=[tree.get("reason") or "tree_unavailable"],
                      valid=False)
        return sample

    target = tree["target"]
    root = tree["root"]
    target_id = target.get("id")
    sample.update(
        target={"cherry": target_id, "sid": target.get("sid"),
                "role": target.get("role"), "depth": target.get("depth"),
                "state_at_pick": target.get("state"),
                "activity_at_pick": target.get("activity")},
        target_is_root=False,
        root={"cherry": (root or {}).get("id"), "sid": (root or {}).get("sid")},
        tree={"rebuilt": bool(tree.get("rebuilt")),
              "node_count": tree.get("node_count"),
              "busy_ids": [n.get("id") for n in (tree.get("busy") or [])]},
        nodes_at_pick=tree.get("nodes_at_pick"),
    )

    # --- probes first (observer + main-process capture), judge after ------------
    try:
        sample["observer_install"] = await asyncio.wait_for(
            cdp.eval(OBS_INSTALL_TMPL.replace("__TARGET_ID__", json.dumps(target_id)),
                     timeout=6), 8)
    except Exception as exc:  # noqa: BLE001
        sample["observer_install"] = {"ok": False,
                                      "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    try:
        sample["tt_capture_install"] = await asyncio.wait_for(
            cdp.eval(TT.INSTALL_JS, timeout=8), 10)
    except Exception as exc:  # noqa: BLE001
        sample["tt_capture_install"] = {"installed": False,
                                        "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    sample["render_decomp_install"] = None
    if getattr(args, "render_decomp", False):
        try:
            sample["render_decomp_install"] = await asyncio.wait_for(
                cdp.eval(F02_ENABLE_JS, timeout=8), 10)
        except Exception as exc:  # noqa: BLE001
            sample["render_decomp_install"] = {"ok": False,
                                               "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
        try:
            sample["dom_audit_install"] = await asyncio.wait_for(
                cdp.eval(DOM_AUDIT_JS, timeout=8), 10)
        except Exception as exc:  # noqa: BLE001
            sample["dom_audit_install"] = {"ok": False,
                                           "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
        mode_arg = (getattr(args, "block_mode", "") or "").strip()
        if mode_arg:
            try:
                sample["block_mode"] = await asyncio.wait_for(
                    cdp.eval("(() => { globalThis.__eureka_terminal_block_mode = %s;"
                             " return {ok:true, mode: globalThis.__eureka_terminal_block_mode}; })()"
                             % json.dumps(mode_arg), timeout=8), 10)
            except Exception as exc:  # noqa: BLE001
                sample["block_mode"] = {"ok": False,
                                        "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}

    # A/B arms are independent of the read-only render instrumentation (so a KPI
    # A/B run does not pay the profiler/observer overhead).
    mode_arg = (getattr(args, "block_mode", "") or "").strip()
    frame_mode_arg = (getattr(args, "frame_block_mode", "") or "").strip()
    narrow_arg = (getattr(args, "narrow_mode", "") or "").strip()
    if mode_arg or frame_mode_arg or narrow_arg:
        js = "(() => {"
        if mode_arg:
            js += " globalThis.__eureka_terminal_block_mode = %s;" % json.dumps(mode_arg)
        if frame_mode_arg:
            js += " globalThis.__eureka_terminal_frame_block_mode = %s;" % json.dumps(frame_mode_arg)
        if narrow_arg:
            js += " globalThis.__eureka_p5_render_narrow = %s;" % json.dumps(narrow_arg != "off")
        js += (" return {ok:true, mode: globalThis.__eureka_terminal_block_mode ?? null,"
               " frameMode: globalThis.__eureka_terminal_frame_block_mode ?? null,"
               " narrow: globalThis.__eureka_p5_render_narrow ?? null}; })()")
        try:
            sample["block_mode"] = await asyncio.wait_for(cdp.eval(js, timeout=8), 10)
        except Exception as exc:  # noqa: BLE001
            sample["block_mode"] = {"ok": False,
                                    "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}

    flow = sample["flow"]
    arms = {}

    # step 1 -- select the child node
    st1 = await _click(cdp, L.node_selector(target_id), mode, "child node select")
    arms["node"] = st1
    flow["node_click"] = st1.get("verdict") == "PASS"
    act = await _wait_action_present(cdp, target_id)
    flow["action_present"] = bool(act.get("ok"))
    sample["action_present"] = {"ok": act.get("ok"), "waited_ms": act.get("waited_ms"),
                                "action": act.get("action")}

    # step 2 -- terminate action
    st2 = await _click(cdp, L.action_selector(target_id, "terminate"), mode,
                       "terminate action")
    arms["terminate"] = st2
    flow["terminate_click"] = st2.get("verdict") == "PASS"

    # step 3 -- modal
    mw = await _wait_modal(cdp)
    flow["modal_open"] = bool(mw.get("ok"))
    sample["modal"] = {"open": bool(mw.get("ok")), "waited_ms": mw.get("waited_ms"),
                       "text": ((mw.get("snap") or {}).get("modal") or {}).get("text")}

    # step 4 -- confirm (the decision instant)
    t_decide, decide_basis = None, "confirm_not_clicked"
    prof_wanted = bool(getattr(args, "render_decomp", False))
    if prof_wanted:
        try:
            await cdp.cmd("Profiler.enable", {}, timeout=8)
            await cdp.cmd("Profiler.setSamplingInterval", {"interval": 200}, timeout=8)
            await cdp.cmd("Profiler.start", {}, timeout=8)
            sample["profiler"] = {"started": True}
        except Exception as exc:  # noqa: BLE001
            sample["profiler"] = {"started": False,
                                  "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    if flow["modal_open"]:
        st4 = await _click(cdp, L.CONFIRM_SELECTOR, mode, "terminate confirm")
        arms["confirm"] = st4
        flow["confirm_click"] = st4.get("verdict") == "PASS"
        if flow["confirm_click"]:
            if mode == "real":
                t_decide, decide_basis = _decide_from_pointer(st4["arm"])
            else:
                t_decide, decide_basis = st4.get("t_action"), "dom_click_pre_call"
    else:
        flow["confirm_click"] = False

    flow["ok"] = all(bool(flow.get(k)) for k in FLOW_STEPS)

    # the two labelled arms, kept strictly separate -----------------------------
    if mode == "real":
        steps = {k: _arm_summary(v) for k, v in arms.items()}
        trusted_n = sum(int(s["trusted_n"]) for s in steps.values())
        sample["real_pointer"] = {
            "verdict": ("PASS" if flow["ok"] and trusted_n >= 1 else
                        ("UNDECIDABLE" if trusted_n < 1 else "FAIL")),
            "counts_for_user_path": True,
            "trusted_n": trusted_n,
            "trusted_types": sorted({t for s in steps.values()
                                     for t in (s.get("trusted_types") or [])}),
            "anchor_0x0_child_hit": bool(
                (steps.get("node") or {}).get("anchor_0x0")
                and (steps.get("node") or {}).get("hit_in_anchor")),
            "steps": steps,
        }
        sample["verdict_real"] = sample["real_pointer"]["verdict"]
        sample["dom_click"] = {"verdict": "NOT_EXECUTED",
                               "reason": "real_arm_is_the_user_path",
                               "counts_for_user_path": False}
        sample["verdict_dom"] = "NOT_EXECUTED"
    else:
        steps = {k: _arm_summary(v) for k, v in arms.items()}
        sample["dom_click"] = {
            "verdict": "PASS" if flow["ok"] else "FAIL",
            "path_class": "contrast_not_user_path",
            "counts_for_user_path": False,
            "kpi_contributing": False,
            "steps": steps,
        }
        sample["verdict_dom"] = sample["dom_click"]["verdict"]
        sample["real_pointer"] = {"verdict": "NOT_EXECUTED",
                                  "counts_for_user_path": False, "trusted_n": 0}
        sample["verdict_real"] = "NOT_EXECUTED"

    sample["t_decide"] = t_decide
    sample["t_decide_basis"] = decide_basis

    # --- terminal DOM flip (t_ui) ----------------------------------------------
    if flow["confirm_click"]:
        fw = await _wait_flip(cdp, target_id, budget_s=20.0)
    else:
        fw = {"ok": False, "reason": "confirm_not_clicked"}
    t_ui = float(fw["t"]) if fw.get("ok") and _finite(fw.get("t")) else None
    sample["t_ui"] = t_ui
    sample["t_ui_basis"] = "mutation_observer_flip(page_clock)" if t_ui else None
    sample["flip"] = {"ok": bool(fw.get("ok")), "reason": fw.get("reason"),
                      "waited_ms": fw.get("waited_ms"),
                      "state": (fw.get("read") or {}).get("flip_state"),
                      "notify_cluster": (fw.get("read") or {}).get("evt"),
                      "notify_session": (fw.get("read") or {}).get("evt2"),
                      "obs_mut": (fw.get("read") or {}).get("mut"),
                      "obs_hits": (fw.get("read") or {}).get("hits")}

    # --- CPU profile of [confirm click -> DOM flip] (self-time attribution) -----
    if (sample.get("profiler") or {}).get("started"):
        try:
            pres = await asyncio.wait_for(cdp.cmd("Profiler.stop", {}, timeout=25), 30)
            sample["profiler_top"] = summarize_profile(pres)
        except Exception as exc:  # noqa: BLE001
            sample["profiler_top"] = {"ok": False,
                                      "error": "%s:%s" % (type(exc).__name__, str(exc)[:140])}

    # --- second evidence source: kernel truth DB, TARGET scope -----------------
    row = F.cherry_row(target_id) or {}
    kernel_id = row.get("kernel") or target.get("sid")
    sample["target_mapping"] = {"cherry": target_id, "kernel": kernel_id,
                                "source": "agents.db" if row.get("kernel") else "dom_sid"}
    target_term = await _wait_target_terminal(kernel_id)
    sample["target_terminal"] = target_term
    sample["target_terminal_count"] = target_term.get("count")
    sample["oracle_scope"] = "target_child"

    root_row = F.cherry_row((root or {}).get("id")) or {}
    root_kid = root_row.get("kernel") or (root or {}).get("sid")
    root_term = target_terminal_count(root_kid) if root_kid else {"count": None,
                                                                 "null_reason": "root_kernel_missing"}
    sample["root_terminal_context"] = {"kernel_id": root_kid, "count": root_term.get("count"),
                                       "note": "context only; never the oracle"}

    # --- main-process timestamp (optional) -> A_main / B_render / identity -----
    try:
        cap = await asyncio.wait_for(cdp.eval(TT.READ_JS, timeout=8), 10) or {}
    except Exception as exc:  # noqa: BLE001
        cap = {"present": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    sel = TT.select_t_main(cap, [target_id], "child-stop", t_decide)
    metrics = TT.decompose(t_decide, t_ui, sel.get("value"))
    sample["t_main"] = metrics.get("t_main")
    sample["t_main_source"] = sel.get("source")
    sample["t_main_null_reason"] = sel.get("null_reason")
    sample["A_main"] = metrics.get("A_main")
    sample["B_render"] = metrics.get("B_render")
    sample["D_total"] = metrics.get("D_total")
    sample["identity"] = {
        "ok": (metrics.get("identity") or {}).get("ok"),
        "abs_err_ms": (metrics.get("identity") or {}).get("abs_err_ms"),
        "tolerance_ms": IDENTITY_TOL_MS,
        "null_reason": (metrics.get("identity") or {}).get("null_reason"),
        "formula": "|D_total-(A_main+B_render)|<=2ms",
    }
    sample["capture"] = {"present": bool(cap.get("present")),
                         "apiRecord": cap.get("apiRecord"),
                         "apiFrame": cap.get("apiFrame"),
                         "error": cap.get("error")}

    # --- B_render decomposition (read-only marks; opt-in) ----------------------
    if getattr(args, "render_decomp", False):
        await asyncio.sleep(0.06)  # let the raf2 'paint' mark land (2 frames)
        try:
            f02 = await asyncio.wait_for(cdp.eval(F02_READ_JS, timeout=8), 10) or {}
        except Exception as exc:  # noqa: BLE001
            f02 = {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
        sample["render_decomp_ok"] = bool(f02.get("ok"))
        sample["render_decomp_error"] = f02.get("error")
        sample["render_decomp"] = compose_render_decomp(sample, f02, target_id)

    sample["modal_close"] = await _close_modal_if_open(cdp)
    sample["resource_at_end"] = {"avail_mb": L.free_mb(), "rss_mb": L.rss_mb()}
    return sample


# ===================================================================== red-first
class ContractViolation(AssertionError):
    pass


def _expect_assertion(name, fn) -> dict:
    try:
        fn()
    except AssertionError as exc:
        return {"name": name, "expect": "AssertionError", "ok": True,
                "error_type": "AssertionError", "message": str(exc)[:200]}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "expect": "AssertionError", "ok": False,
                "error_type": type(exc).__name__, "message": "unexpected: %s" % str(exc)[:160]}
    return {"name": name, "expect": "AssertionError", "ok": False,
            "error_type": None, "message": "no assertion raised (guard is vacuous)"}


def _green(name, fn) -> dict:
    try:
        detail = fn() or {}
        return {"name": name, "ok": True, **detail}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "ok": False, "error_type": type(exc).__name__,
                "message": str(exc)[:200]}


def fixture_sample(**over) -> dict:
    """Static fixture ONLY (never a live sample, never product evidence)."""
    s = {
        "sample_id": "fixture#1", "fixture": True, "kpi_contributing": True,
        "stop_kind": "child_stop", "target_is_root": False,
        "pointer_mode": "real_pointer",
        "real_pointer": {"counts_for_user_path": True, "trusted_n": 2,
                         "verdict": "PASS"},
        "dom_click": None, "verdict_real": "PASS", "verdict_dom": "NOT_EXECUTED",
        "flow": {"node_click": True, "terminate_click": True,
                 "modal_open": True, "confirm_click": True},
        "target_terminal_count": 1,
        "t_decide": 1000.0, "t_ui": 1234.0,
        "t_main": 1100.0, "A_main": 100.0, "B_render": 134.0,
        "D_total": 234.0, "identity": {"ok": True, "abs_err_ms": 0.0},
    }
    s.update(over)
    return s


def _many_valid(n: int, d_total: float = 100.0, offset: int = 0) -> list:
    out = []
    for i in range(n):
        out.append(fixture_sample(
            sample_id="fixture#%d" % (offset + i),
            t_decide=1000.0 + i, t_ui=1000.0 + i + d_total,
            t_main=1000.0 + i + d_total / 2.0,
            A_main=d_total / 2.0, B_render=d_total / 2.0, D_total=d_total))
    return out


# -- invariants (the guard that must fire on a defect) ------------------------
def _invariant_valid(sample, require_identity=True):
    ok, reasons = sample_valid(sample, require_identity=require_identity)
    if not ok:
        raise AssertionError("sample should be valid; violated: %s" % reasons)


def _invariant_no_root_in_denominator(denom):
    for s in denom:
        if s.get("target_is_root") or s.get("stop_kind") == "root_stop":
            raise AssertionError("root-stop leaked into the KPI denominator")


def _invariant_pass_basis(case_verdict):
    if case_verdict.get("verdict") == "PASS" and case_verdict.get("basis") != "real_pointer":
        raise AssertionError("PASS on basis=%r is not a user-path PASS"
                             % (case_verdict.get("basis"),))


def _invariant_p95_is_nearest_rank(claimed, reference):
    if claimed != reference:
        raise AssertionError("p95=%s != nearest-rank reference %s" % (claimed, reference))


def run_red_first() -> dict:
    """Red-first for the INSTRUMENT predicates (no CDP, no live numbers).

    RED  = a defect-shaped input MUST trip the guard (AssertionError).
    GREEN= a well-formed input MUST pass the same guard.
    Every value here is an obviously synthetic fixture; this file is not product
    evidence and its numbers must never be quoted as D_total.
    """
    xs_p95 = [100.0] * 20 + [400.0]           # n=21: nearest-rank p95=100, max=400
    reds = [
        _expect_assertion(
            "valid_sample_without_trusted_pointer",
            lambda: _invariant_valid(fixture_sample(
                real_pointer={"counts_for_user_path": True, "trusted_n": 0}))),
        _expect_assertion(
            "valid_sample_with_wrong_terminal_scope",
            lambda: _invariant_valid(fixture_sample(target_terminal_count=2))),
        _expect_assertion(
            "valid_sample_with_broken_identity",
            lambda: _invariant_valid(fixture_sample(
                A_main=100.0, B_render=100.0, D_total=234.0,
                identity={"ok": False, "abs_err_ms": 34.0}))),
        _expect_assertion(
            "root_stop_counted_in_denominator",
            # simulate the buggy denominator that includes the root-stop sample
            lambda: _invariant_no_root_in_denominator(
                [fixture_sample(sample_id="fixture#root", target_is_root=True,
                                stop_kind="root_stop")])),
        _expect_assertion(
            "dom_only_pass_claim",
            lambda: _invariant_pass_basis({"verdict": "PASS", "basis": "dom_click"})),
        _expect_assertion(
            "p95_replaced_by_max",
            lambda: _invariant_p95_is_nearest_rank(
                max(xs_p95), percentile_nearest_rank(xs_p95, 95))),
    ]

    greens = [
        _green("valid_fixture_is_valid", lambda: _green_valid_fixture()),
        _green("percentile_nearest_rank_known_values", lambda: _pct_check()),
        _green("twenty_valid_is_undecidable",
               lambda: _expect_verdict(_many_valid(20), "UNDECIDABLE",
                                       "insufficient_valid_samples")),
        _green("twenty_one_valid_pass",
               lambda: _expect_verdict(_many_valid(21), "PASS", "p50_p95_below")),
        _green("twenty_one_with_p95_over_threshold_fails",
               lambda: _expect_verdict(_many_valid(19) + _many_valid(2, d_total=400.0,
                                                                    offset=19),
                                       "FAIL", "threshold_exceeded")),
        _green("root_stop_excluded_from_denominator",
               lambda: _root_exclusion_check()),
        _green("dom_only_stream_never_passes", lambda: _dom_never_passes()),
        _green("p95_nearest_rank_is_not_max_on_n21",
               lambda: _p95_not_max_check(xs_p95)),
    ]
    red_ok = all(r["ok"] and r.get("error_type") == "AssertionError" for r in reds)
    green_ok = all(g["ok"] for g in greens)
    return {"schema": "r17add.child_stop.red_first.v1", "fixture": True,
            "not_product_evidence": True,
            "note": "fixture timestamps are synthetic; never quote as D_total",
            "red": reds, "green": greens, "red_ok": red_ok, "green_ok": green_ok,
            "pair_ok": bool(red_ok and green_ok)}


def _green_valid_fixture():
    ok, reasons = sample_valid(fixture_sample())
    assert ok, "complete fixture judged invalid: %s" % reasons
    return {"valid": ok}


def _p95_not_max_check(xs):
    p95 = percentile_nearest_rank(xs, 95)
    assert p95 != max(xs), "p95 unexpectedly equals max on n=21"
    assert p95 == 100.0, p95
    return {"p95": p95, "max": max(xs)}


def _pct_check():
    xs = [10, 20, 30, 40, 50]
    p50, p95 = percentile_nearest_rank(xs, 50), percentile_nearest_rank(xs, 95)
    assert p50 == 30, "p50 nearest-rank expected 30 got %s" % p50
    assert p95 == 50, "p95 nearest-rank expected 50 got %s" % p95
    assert percentile_nearest_rank([], 50) is None
    assert percentile_nearest_rank([7], 95) == 7
    return {"p50": p50, "p95": p95}


def _expect_verdict(samples, want_verdict, want_reason_prefix):
    st = summarize(samples)
    assert st["verdict"] == want_verdict, "verdict %s != %s (%s)" % (
        st["verdict"], want_verdict, st["reason"])
    assert str(st["reason"]).startswith(want_reason_prefix), st["reason"]
    return {"verdict": st["verdict"], "reason": st["reason"],
            "valid_n": st["valid_n"], "p50": st["d_total_ms"]["p50"],
            "p95": st["d_total_ms"]["p95"]}


def _root_exclusion_check():
    stream = _many_valid(21) + [fixture_sample(sample_id="fixture#root", target_is_root=True,
                                               stop_kind="root_stop", D_total=999.0)]
    st = summarize(stream)
    assert st["excluded_root_stop_n"] == 1, st["excluded_root_stop_n"]
    assert st["valid_n"] == 21, st["valid_n"]
    assert st["d_total_ms"]["max"] == 100.0, st["d_total_ms"]
    return {"valid_n": st["valid_n"], "excluded_root_stop_n": st["excluded_root_stop_n"],
            "max": st["d_total_ms"]["max"]}


def _dom_never_passes():
    stream = []
    for i in range(21):
        s = fixture_sample(sample_id="fixture#dom%d" % i, pointer_mode="dom_click",
                           real_pointer={"counts_for_user_path": False, "trusted_n": 0},
                           kpi_contributing=False)
        stream.append(s)
    st = summarize(stream)
    assert st["valid_n"] == 0, st["valid_n"]
    assert st["verdict"] != "PASS", st["verdict"]
    return {"verdict": st["verdict"], "valid_n": st["valid_n"],
            "excluded_other_n": st["excluded_other_n"]}


# ===================================================================== I/O
def append_samples(path: str, samples: list) -> str | None:
    if not path:
        return None
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        for s in samples:
            fh.write(json.dumps(s, ensure_ascii=False) + "\n")
    return path


def read_samples(path: str) -> tuple:
    out, bad = [], 0
    if not path or not os.path.isfile(path):
        return out, {"missing": True, "path": path}
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:  # noqa: BLE001
                bad += 1
                continue
            if isinstance(obj, dict):
                out.append(obj)
            else:
                bad += 1
    return out, {"missing": False, "path": path, "malformed_lines": bad}


def write_selfcheck(out_dir: str, samples: list) -> dict:
    kinds = {"trusted_pointer_events": 0, "dom_flip_observed": 0,
             "kernel_terminal_rows": 0, "injection_readback": 0}
    for s in samples:
        rp = s.get("real_pointer") or {}
        kinds["trusted_pointer_events"] += int(rp.get("trusted_n") or 0)
        if _finite(s.get("t_ui")):
            kinds["dom_flip_observed"] += 1
        if int(s.get("target_terminal_count") or 0) > 0:
            kinds["kernel_terminal_rows"] += 1
        if (s.get("tree_build") or {}).get("inject_readback", {}).get("textarea_cleared"):
            kinds["injection_readback"] += 1
    sc = {"schema": "r17add.selfcheck.v1", "kind": "child_stop_live",
          "observation_occurred": any(v > 0 for v in kinds.values()),
          "kinds": kinds, "n_samples": len(samples),
          "n_valid": sum(1 for s in samples if s.get("valid"))}
    L.write_json(os.path.join(out_dir, "selfcheck.json"), sc)
    return sc


def write_resources(out_dir: str, samples: list) -> dict:
    readings = []
    for s in samples:
        for key in ("resource_at_start", "resource_at_end"):
            r = s.get(key) or {}
            if r:
                readings.append({"t": s.get("sample_index"), "where": key, **r})
    gate = resource_gate()
    readings.append({"t": "final", "where": "closeout", **gate})
    payload = {"schema": "r17add.resources.v1", "floor_avail_mb": AVAIL_FLOOR_MB,
               "rss_limit_mb": RSS_LIMIT_MB, "samples": readings,
               "final": {"avail_mb": gate["avail_mb"], "rss_mb": gate["rss_mb"],
                         "ok": gate["ok"], "reason": gate["reason"]}}
    L.write_json(os.path.join(out_dir, "resources.json"), payload)
    return payload


def write_orphans(out_dir: str) -> dict:
    payload = {"schema": "r17add.orphans.v1", "orphans": [],
               "basis": "no_child_processes_spawned",
               "note": "this harness spawns no processes and restarts no stack; "
                       "only short-lived tasklist reads are used by rss_mb()",
               "checked_targets": ["cdp", "kernel", "bridge"]}
    L.write_json(os.path.join(out_dir, "orphans.json"), payload)
    return payload


# ===================================================================== plan / modes
def build_plan(args) -> dict:
    per_case_wall = float(args.case_wall)
    first_tree_s = 60.0
    per_sample_s = 12.0
    samples_per_tree = 3
    est_21 = (MIN_VALID / float(samples_per_tree)) * first_tree_s + MIN_VALID * per_sample_s
    cases_needed = int(math.ceil(est_21 / max(per_case_wall, 1.0)))
    return {
        "schema": "r17add.child_stop.plan.v1",
        "recipe_id": RECIPE_ID,
        "version": VERSION,
        "status": "dry_run_not_run",
        "note": "no CDP connection was made; no D_total was produced by this command",
        "pointer_mode": args.pointer_mode,
        "target": args.target,
        "n": {"requested": int(args.n), "min_valid_gate": MIN_VALID,
              "batch_samples": int(getattr(args, "batch_samples", 0) or 0),
              "partial_batch": bool(getattr(args, "batch_samples", 0)),
              "dom_mode_effective_samples_per_case": 1 if args.pointer_mode == "dom" else None},
        "kpi": {
            "definition": "D_total = t_ui - t_decide (confirm trusted click -> target child "
                          "terminal DOM flip)",
            "components": {"A_main": "t_main - t_decide (optional, main-process)",
                           "B_render": "t_ui - t_main",
                           "identity": "|D_total-(A_main+B_render)|<=2ms"},
            "pass": "valid_n>=21 and p50<300ms and p95<300ms",
            "fail": "valid_n>=21 and (p50>=300ms or p95>=300ms)",
            "undecidable": "valid_n<21 -> insufficient_valid_samples (no retry padding)",
            "null_policy": "missing A_main/B_render/t_main => null + reason, never fabricated",
            "identity_required_for_valid": bool(args.require_identity),
            "identity_downgrade": ("--no-require-identity disables the <=2ms identity gate; "
                                   "must be stated in the report when used"),
        },
        "per_sample_steps": [
            "resource gate (avail>=6144MB, probe RSS<1024MB)",
            "ensure tree: reuse live tree while a busy child remains, else new session + "
            "3-child task prompt; gate = root present + busy child>=1 + nodeCount>=2",
            "pick target: exclude root/depth0; explicit --target must be a busy child",
            "install probes BEFORE the decision: terminal-DOM MutationObserver + main-process "
            "terminal capture",
            "step1 real pointer: [data-cluster-node=<target>] (ownRect 0x0 allowed; click point "
            "from visible child hit test; hit.inAnchor required)",
            "step2 real pointer: [data-cluster-action=terminate][target=<target>]",
            "step3 wait terminateModalOpen (bounded 9s, heartbeat)",
            "step4 real pointer: confirm -> t_decide = trusted click event page time",
            "wait target terminal DOM flip -> t_ui (MutationObserver event time, 20s bound)",
            "kernel truth: target child session.terminal count == 1 (root count context only)",
            "t_main via main-process terminal frame/record; A_main/B_render/identity; "
            "null when absent",
            "close modal if still open; record resources; append sample (append-only)",
        ],
        "valid_criteria": [
            "four flow steps all ok (node_click/terminate_click/modal_open/confirm_click)",
            "pointer_mode == real_pointer and counts_for_user_path == true",
            "at least one trusted pointer event observed",
            "target child kernel session.terminal count == 1 (target scope, not root)",
            "t_decide and t_ui are finite page-clock values",
            "|D_total-(A_main+B_render)|<=2ms (identity.ok == true)",
        ],
        "statistics": {
            "fields": ["valid_n", "invalid_n", "invalid_by_reason", "excluded_root_stop_n",
                       "excluded_other_n", "d_total_ms.n/min/p50/p95/max"],
            "percentile_method": "nearest-rank(inclusive)",
        },
        "walls": {
            "step_s": STEP_WALL_S,
            "case_s": per_case_wall,
            "whole_round_s": WHOLE_ROUND_MAX,
            "stall_s": float(args.stall_s),
            "case_wall_over_110_requires_approved_overrun": True,
            "unapproved_case_wall_max_s": UNAPPROVED_CASE_WALL_MAX,
            "resource_floor": {"avail_mb": AVAIL_FLOOR_MB, "rss_mb_lt": RSS_LIMIT_MB},
        },
        "sampling_budget_estimate": {
            "caveat": "estimates only; no live measurement was performed",
            "first_tree_s": first_tree_s,
            "marginal_sample_s": per_sample_s,
            "samples_per_tree": samples_per_tree,
            "estimated_seconds_for_21_valid": round(est_21, 1),
            "estimated_cases_of_case_wall": cases_needed,
            "means": "n>=21 CANNOT fit one <=110s case; run several cases and aggregate via "
                     "--samples-file, or obtain an explicit human-authorized window",
        },
        "stop_conditions": [
            "case wall approaching (reserve < max(20s, sample_budget/2))",
            "resource floor violated (avail<6144MB or RSS>=1024MB) -> stop, BLOCKED",
            "no busy child and tree rebuild gate not reached -> sample invalid, no retry padding",
            "stall 30s with no progress -> STALL -> UNDECIDABLE",
        ],
        "batching": {
            "samples_file": args.samples_file or "(default: <out-dir>/samples.jsonl)",
            "finalize": "python r17add_case_child_stop.py --out-dir <new-dir> "
                        "--samples-file <batch>/samples.jsonl --finalize",
            "dedupe": "sample_id is batch#case#index; re-running the same case cannot pad n",
        },
        "root_stop": "excluded by construction; recorded as excluded_root_stop_n, never a denominator member",
        "dom_contrast": "recorded on its own field only; counts_for_user_path=false; "
                        "kpi_contributing=false; can never produce PASS",
    }


def _print_plan(args) -> int:
    print(json.dumps(build_plan(args), ensure_ascii=False, indent=1))
    return 0


def _validate_wall(args) -> str | None:
    if float(args.case_wall) > WHOLE_ROUND_MAX + 1e-9 and not args.approved_overrun:
        return ("case_wall_over_whole_round_max_not_approved(%.1f>%.1f); pass "
                "--approved-overrun <human-ref>" % (float(args.case_wall), WHOLE_ROUND_MAX))
    if float(args.case_wall) > UNAPPROVED_CASE_WALL_MAX + 1e-9 and not args.approved_overrun:
        return ("case_wall_overrun_not_approved(%.1f>%.1f); pass "
                "--approved-overrun <human-ref>" % (float(args.case_wall),
                                                    UNAPPROVED_CASE_WALL_MAX))
    return None


# ===================================================================== live body
def build_body(args, out_dir: str):
    async def body(cdp, rec):
        rec["basis"] = "real_pointer" if args.pointer_mode != "dom" else "dom_click"
        rec["run_mode"] = "live"
        rec["kpi"] = None
        rec["recipe_note"] = "child-stop only; root-stop excluded; DOM contrast never KPI"

        red = run_red_first()
        rec["red_first"] = {"pair_ok": red["pair_ok"],
                            "red_ok": red["red_ok"], "green_ok": red["green_ok"]}
        L.write_json(os.path.join(out_dir, "red_first.json"), red)
        L.phase("P1", "RED_FIRST_OK" if red["pair_ok"] else "RED_FIRST_FAILED",
                {"red": len(red["red"]), "green": len(red["green"])})
        if not red["pair_ok"]:
            rec.update(verdict="UNDECIDABLE", reason="red_first_pair_failed")
            return

        samples_path = args.samples_file or os.path.join(out_dir, "samples.jsonl")
        rec["batch"] = {"batch_id": args.batch_id or args.case_id,
                        "samples_file": samples_path,
                        "requested_n": int(args.n),
                        "batch_samples": int(getattr(args, "batch_samples", 0) or 0),
                        "partial_batch": bool(getattr(args, "batch_samples", 0)),
                        "min_valid": MIN_VALID}
        L.write_json(os.path.join(out_dir, "samples_path.json"),
                     {"samples_file": samples_path})

        ui = {"eureka": await L.ensure_eureka(cdp), "panel": await L.ensure_panel(cdp)}
        rec["ui"] = ui
        L.phase("P1", "UI_READY" if (ui["eureka"].get("ok") and ui["panel"].get("ok"))
                else "UI_NOT_READY", ui)

        samples = []
        t0 = time.monotonic()
        stop_reason = None
        target_n = 1 if args.pointer_mode == "dom" else int(
            getattr(args, "batch_samples", 0) or args.n)
        idx = 0
        while idx < target_n:
            elapsed = time.monotonic() - t0
            remaining = float(args.case_wall) - elapsed
            # reserve the whole per-sample budget so a tree rebuild cannot be cut
            # mid-flight by the case wall (a cut sample is discarded, never partial).
            # Reserve enough for a fresh tree build so the adapter never has to
            # SIGKILL us mid-CDP (a killed handshake wedges the next case's CDP).
            if remaining < max(35.0, float(args.sample_budget_s)):
                stop_reason = "case_wall_reserved(remaining=%.1fs)" % remaining
                break
            gate = resource_gate()
            if not gate["ok"]:
                stop_reason = gate["reason"]
                break
            try:
                s = await run_sample(cdp, args, idx)
            except Exception as exc:  # noqa: BLE001
                # A transient CDP timeout must not kill the batch: record an invalid
                # sample, try one self-heal, and keep going.
                s = {"sample_id": "%s#%s#%d" % (args.batch_id or args.case_id,
                                                args.case_id, idx),
                     "sample_index": idx, "valid": False,
                     "invalid_reasons": ["harness_exception:%s:%s"
                                         % (type(exc).__name__, str(exc)[:160])],
                     "D_total": None, "t_decide": None, "t_ui": None,
                     "pointer_mode": "real_pointer", "kpi_contributing": True}
                await _cdp_self_heal(cdp, rec, "run_sample_exception")
            ok, reasons = sample_valid(s, require_identity=bool(args.require_identity))
            s["valid"] = bool(ok)
            s["invalid_reasons"] = list(reasons)
            samples.append(s)
            # append THIS sample to the shared stream AND this case's own copy
            for path in {samples_path, os.path.join(out_dir, "samples.jsonl")}:
                if path:
                    append_samples(path, [s])
            L.progress("sample.done", index=idx, valid=bool(ok),
                       reasons=reasons[:6], D_total=s.get("D_total"),
                       t_decide=s.get("t_decide"), t_ui=s.get("t_ui"),
                       avail_mb=(s.get("resource_at_end") or {}).get("avail_mb"))
            idx += 1

        # DOM contrast is a SEPARATE sample on a distinct busy child (double-activating
        # the same confirm would invalidate the run). It is never KPI contributing.
        if args.pointer_mode == "both":
            remaining = float(args.case_wall) - (time.monotonic() - t0)
            st_now = await F.snap(cdp) or {}
            busy_now = L.pick_busy_children(st_now, (L.pick_root(st_now) or {}).get("id"))
            if args.dom_contrast and busy_now and remaining >= 20.0 and resource_gate()["ok"]:
                c = await run_sample(cdp, args, 1000, mode_override="dom")
                _, reasons = sample_valid(c, require_identity=False)
                c["valid"] = False
                c["invalid_reasons"] = ["dom_contrast_not_kpi"] + list(reasons)
                samples.append(c)
                for path in {samples_path, os.path.join(out_dir, "samples.jsonl")}:
                    if path:
                        append_samples(path, [c])
                rec["dom_contrast"] = {"executed": True, "verdict": c.get("verdict_dom"),
                                       "counts_for_user_path": False,
                                       "kpi_contributing": False}
            else:
                rec["dom_contrast"] = {
                    "executed": False,
                    "reason": "not_requested_or_no_budget_or_no_distinct_busy_child",
                    "counts_for_user_path": False}
        else:
            rec["dom_contrast"] = {"executed": False,
                                   "reason": "pointer_mode_%s" % args.pointer_mode,
                                   "counts_for_user_path": False}

        rec["stop_reason"] = stop_reason
        rec["this_case"] = summarize(samples, require_identity=bool(args.require_identity))

        batch_samples, read_info = read_samples(samples_path)
        rec["batch"]["read_info"] = read_info
        # dedupe across the whole stream; the current case samples are already in it
        batch = summarize(batch_samples, require_identity=bool(args.require_identity))
        rec["batch_summary"] = batch

        summary = {"schema": "r17add.child_stop.summary.v1",
                   "recipe": RECIPE_ID, "version": VERSION,
                   "case_id": args.case_id, "batch_id": args.batch_id or args.case_id,
                   "pointer_mode": args.pointer_mode,
                   "this_case": rec["this_case"], "batch": batch,
                   "stop_reason": stop_reason,
                   "samples_file": samples_path}
        L.write_json(os.path.join(out_dir, "summary.json"), summary)

        write_selfcheck(out_dir, samples)
        write_resources(out_dir, samples)
        write_orphans(out_dir)
        L.phase("P2", "SUMMARY", {"this_case_valid": rec["this_case"]["valid_n"],
                                  "batch_valid": batch["valid_n"]})

        if stop_reason and str(stop_reason).startswith("resource_floor"):
            rec.update(verdict="BLOCKED", reason="resource_floor:" + str(stop_reason),
                       kpi=batch)
            return
        if args.pointer_mode == "dom":
            rec.update(verdict="OBSERVED_ONLY",
                       reason="dom_contrast_only_not_kpi(this_case_dom_pass=%s)" %
                              (rec["this_case"]["valid_n"],),
                       kpi={"verdict": "NOT_APPLICABLE",
                            "reason": "dom_contrast_only",
                            "dom_samples_n": len(samples)})
            return
        rec["kpi"] = batch
        rec.update(verdict=batch["verdict"], reason=batch["reason"])

    return body


# ===================================================================== finalize
def _finalize(args) -> int:
    out_dir = os.path.abspath(args.out_dir)
    L.require_clean_out_dir(out_dir)
    os.environ.setdefault("R17ADD_EVIDENCE_DIR", out_dir)
    rec = {"schema": "r17add.case.v1", "recipe": RECIPE_ID, "recipe_version": VERSION,
           "case_id": args.case_id, "run_mode": "finalize",
           "basis": "real_pointer", "pointer_mode_arg": args.pointer_mode,
           "target_arg": args.target, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "verdict": None, "reason": "", "kpi": None}
    batch_samples, info = read_samples(args.samples_file)
    stats = summarize(batch_samples, require_identity=bool(args.require_identity))
    rec["samples_read"] = info
    rec["kpi"] = stats
    rec["batch_summary"] = stats
    L.write_json(os.path.join(out_dir, "summary.json"),
                 {"schema": "r17add.child_stop.summary.v1", "recipe": RECIPE_ID,
                  "version": VERSION, "case_id": args.case_id, "batch": stats,
                  "samples_read": info, "run_mode": "finalize"})
    if not batch_samples:
        rec.update(verdict="UNDECIDABLE", reason="not_run:samples_file_empty_or_missing")
    elif all(s.get("kpi_contributing") is False for s in batch_samples):
        rec.update(verdict="OBSERVED_ONLY", basis="dom_click",
                   reason="dom_contrast_only_not_kpi(samples=%d)" % len(batch_samples))
    else:
        rec.update(verdict=stats["verdict"], reason=stats["reason"])
    write_selfcheck(out_dir, batch_samples)
    write_resources(out_dir, batch_samples)
    write_orphans(out_dir)
    L.phase("P3", "FINALIZE", {"valid_n": stats["valid_n"],
                               "verdict": rec["verdict"]})
    return L.finish(rec, out_dir)


# ===================================================================== selftest
def _static_selftest(args) -> int:
    out_dir = os.path.abspath(args.out_dir)
    L.require_clean_out_dir(out_dir)
    os.environ.setdefault("R17ADD_EVIDENCE_DIR", out_dir)
    rec = {"schema": "r17add.case.v1", "recipe": RECIPE_ID, "recipe_version": VERSION,
           "case_id": args.case_id, "run_mode": "static_selftest",
           "basis": "static_contract", "not_product_evidence": True,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "verdict": None, "reason": ""}
    red = run_red_first()
    L.write_json(os.path.join(out_dir, "red_first.json"), red)
    checks = {"red_all_assertionerror": red["red_ok"],
              "green_all_ok": red["green_ok"],
              "pair_ok": red["pair_ok"]}
    rec["checks"] = checks
    rec["red_first"] = {"pair_ok": red["pair_ok"], "red_ok": red["red_ok"],
                        "green_ok": red["green_ok"]}
    ok = all(checks.values())
    rec.update(verdict="PASS" if ok else "FAIL",
               reason="instrument_selftest_only" if ok else "instrument_selftest_failed",
               kpi={"verdict": "not_run", "reason": "instrument_selftest_only"})
    L.write_json(os.path.join(out_dir, "selfcheck.json"),
                 {"schema": "r17add.selfcheck.v1", "kind": "static_instrument_selftest",
                  "observation_occurred": True,
                  "note": "fixture-based predicate checks; not product evidence",
                  "red_n": len(red["red"]), "green_n": len(red["green"])})
    write_resources(out_dir, [])
    write_orphans(out_dir)
    L.phase("P2", rec["verdict"], checks)
    return L.finish(rec, out_dir)


# ===================================================================== argparse
def make_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="%s v%s -- child-stop D_total (n>=21)" % (RECIPE_ID, VERSION))
    ap.add_argument("--case-id", default=RECIPE_ID)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--pointer-mode", choices=["real", "dom", "both"], default="real",
                    help="real=user path (KPI); dom=contrast only; both=real KPI + optional contrast")
    ap.add_argument("--target", default="auto", help="busy child cherry id or auto")
    ap.add_argument("--n", type=int, default=MIN_VALID,
                    help="batch valid-sample target (default 21; never below 21)")
    ap.add_argument("--batch-samples", type=int, default=0,
                    help="multi-batch mode: per-case sample cap (1..20). The KPI gate "
                         "stays valid_n>=21 only at --finalize / whole-stream summary; "
                         "a partial batch is never KPI by itself.")
    ap.add_argument("--case-wall", type=float, default=CASE_WALL_DEFAULT)
    ap.add_argument("--stall-s", type=float, default=L.STALL_S)
    ap.add_argument("--dry-run", action="store_true",
                    help="print the sampling plan JSON and exit 0 (no CDP, no data)")
    ap.add_argument("--static-selftest", action="store_true",
                    help="run fixture-based red-first instrument checks only (no CDP)")
    ap.add_argument("--finalize", action="store_true",
                    help="aggregate an existing --samples-file into a KPI verdict (no CDP)")
    ap.add_argument("--samples-file", default="",
                    help="append-only batch sample stream shared across cases")
    ap.add_argument("--batch-id", default="",
                    help="batch identity (defaults to case-id); sample_id dedupe key")
    ap.add_argument("--leaf-ping-n", type=int, default=180,
                    help="tree child ping count (keeps children busy for several samples)")
    ap.add_argument("--tree-children", type=int, default=6,
                    help="concurrent child task calls per tree (backend cap lifted; 1..10)")
    ap.add_argument("--tree-gate-s", type=float, default=20.0,
                    help="per-attempt tree gate budget (bounded; default 20s)")
    ap.add_argument("--tree-retries", type=int, default=1,
                    help="extra tree build attempts when the model declines/slow (default 1)")
    ap.add_argument("--sample-budget-s", type=float, default=45.0,
                    help="reserve this much wall time before starting a new sample")
    ap.add_argument("--require-identity", dest="require_identity", action="store_true",
                    default=True, help="identity (<=2ms) is part of sample validity")
    ap.add_argument("--no-require-identity", dest="require_identity", action="store_false",
                    help="record identity but do not invalidate samples when absent "
                         "(must be stated in the report)")
    ap.add_argument("--dom-contrast", action="store_true",
                    help="in 'both' mode also record one DOM contrast sample on a distinct "
                         "busy child (never KPI)")
    ap.add_argument("--approved-overrun", default="",
                    help="human authorization reference required for case_wall>120s")
    ap.add_argument("--render-decomp", dest="render_decomp", action="store_true",
                    help="read-only B_render split (f02 marks + longtask); adds fields, "
                         "does not change KPI values")
    ap.add_argument("--block-mode", default="",
                    help="A/B arm for terminal projection: inline | after-facts | deferred "
                         "(sets globalThis.__eureka_terminal_block_mode before the click)")
    ap.add_argument("--frame-block-mode", default="",
                    help="A/B arm for the terminal FRAME path: inline | after-facts | deferred"
                         " | block-first (sets globalThis.__eureka_terminal_frame_block_mode)")
    ap.add_argument("--narrow-mode", default="",
                    help="A/B arm for P5 render narrowing: on | off "
                         "(sets globalThis.__eureka_p5_render_narrow before the click)")
    ap.add_argument("--force-fresh-tree", dest="force_fresh_tree", action="store_true",
                    help="build ONE fresh tree on the first sample of the batch (then reuse); "
                         "recovers from stale 'running' children with disabled terminate")
    return ap


def main() -> int:
    ap = make_parser()
    args = ap.parse_args()

    batch_cap = int(getattr(args, "batch_samples", 0) or 0)
    if batch_cap:
        if batch_cap < 1 or batch_cap > 20:
            print(json.dumps({"error": "batch_samples_out_of_range",
                              "batch_samples": batch_cap, "allowed": [1, 20]},
                             ensure_ascii=False))
            return 2
    elif int(args.n) < MIN_VALID:
        print(json.dumps({"error": "n_below_min_valid_gate",
                          "n": int(args.n), "min_valid": MIN_VALID},
                         ensure_ascii=False))
        return 2
    if args.dry_run:
        return _print_plan(args)
    if args.static_selftest:
        return _static_selftest(args)
    if args.finalize:
        if not args.samples_file:
            print(json.dumps({"error": "finalize_requires_samples_file"}))
            return 2
        return _finalize(args)

    wall_problem = _validate_wall(args)
    if wall_problem:
        print(json.dumps({"error": "wall_not_authorized", "detail": wall_problem,
                          "case_wall": float(args.case_wall),
                          "approved_overrun": args.approved_overrun or None},
                         ensure_ascii=False))
        return 2

    out_dir = os.path.abspath(args.out_dir)
    try:
        return L.main_envelope(RECIPE_ID, VERSION, args, build_body(args, out_dir))
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": "harness_exception",
                          "detail": "%s:%s" % (type(exc).__name__, str(exc)[:300]),
                          "traceback": traceback.format_exc()[-1200:]},
                         ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


