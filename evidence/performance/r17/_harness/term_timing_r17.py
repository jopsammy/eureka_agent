# -*- coding: utf-8 -*-
"""R17-A W7 instrument: main-process terminal timestamp capture + A_main/B_render split.

Read-only observation of the live renderer. No product/kernel/bridge writes.

Data sources (all pre-existing, no contract change):
  * `window.api.agentSessionStream.onTerminalRecord` (preload IPC, f39 W7-3):
    root stop record -> `confirmedAt` (ISO8601, main-process confirm time).
  * `window.api.agentSessionStream.onTerminalFrame` (preload IPC, F02-R9 H6):
    child terminal frame -> `atMs` (main-process emit time) +
    `terminalProjection.confirmedAt`.
  * `window.addEventListener('eureka:cluster-terminal')`: renderer fact event;
    `detail.endedAt` == record/frame confirmedAt (main-process time, NOT renderer proxy).
  * document-level click capture: epoch + performance timestamps of the click that
    triggers the stop (composer pause / terminate confirm).

Definitions (spec §3, A2-3):
  t_click  = stop click (page epoch ms, performance.timeOrigin + performance.now())
  t_main   = main-process terminal timestamp (source field recorded)
  t_ui     = first terminal DOM flip (MO epoch ms)
  A_main   = t_main - t_click
  B_render = t_ui   - t_main
  D_total  = t_ui   - t_click
  identity : |D_total - (A_main + B_render)| <= 2ms  (per-sample)

Discipline: G0 -> popper-sword -> popper-sword-coding. Probe before judge; the
selector is red-first tested (counterfactual must raise); missing fields are
`null + reason`, never substituted by a renderer proxy.
"""
from __future__ import annotations

import datetime
import json

IDENTITY_TOL_MS = 2.0

# R17-A3 W15: direct read of the main-process `terminalRecordStore` (preload API,
# read-only invoke `agent-session-stream:terminal-record-list`). This is the *second
# read channel* for the root record `confirmedAt`: the push channel
# (`onTerminalRecord`) can miss a record that WAS produced (timing / listener), while
# the store is populated by `rememberTerminalRecord` inside `emitTerminalRecord`
# before push. Querying both makes the read path identical for C0 and C2.
STORE_LIST_JS_TMPL = r"""(async () => {
  const out = {ok:false, ids: %s, perId: {}, error:null, api:null};
  try {
    const api = window.api && window.api.agentSessionStream;
    const store = api && api.terminalRecordStore;
    out.api = store ? {list: typeof store.list, getByFrameId: typeof store.getByFrameId} : null;
    if (!store || typeof store.list !== 'function') { out.error = 'no_terminal_record_store'; return out; }
    for (const sid of out.ids) {
      try {
        const rows = await store.list(sid);
        out.perId[sid] = Array.isArray(rows) ? rows : [];
      } catch (e) {
        out.perId[sid] = {__error: String(e && e.message || e)};
      }
    }
    out.ok = true;
  } catch (e) { out.error = String(e && e.message || e); }
  return out;
})()"""


def store_records_js(session_ids):
    """Build the async JS expression that direct-reads terminalRecordStore.list(sid)."""
    ids = [i for i in (session_ids or []) if isinstance(i, str) and i]
    return STORE_LIST_JS_TMPL % json.dumps(ids)


def flatten_store_records(store_payload, fetched_at):
    """Normalise direct-read store rows into the same dict shape as push `records`.

    Adds `recvAt = fetched_at` (so `select_t_main` freshness filter applies) and a
    `channel = 'store'` marker. Never fabricates a timestamp — `confirmedAt` is taken
    verbatim from the main-process record; malformed rows are dropped with a reason.
    """
    out = {"records": [], "errors": [], "raw_ids": [], "ok": bool((store_payload or {}).get("ok"))}
    if not isinstance(store_payload, dict):
        out["errors"].append("store_payload_not_object")
        return out
    if store_payload.get("error"):
        out["errors"].append("store_error:%s" % store_payload.get("error"))
    per_id = store_payload.get("perId") or {}
    if not isinstance(per_id, dict):
        out["errors"].append("perId_not_object")
        return out
    seen = set()
    for sid, rows in per_id.items():
        if isinstance(rows, dict):
            out["errors"].append("list_error[%s]:%s" % (sid, rows.get("__error")))
            continue
        if not isinstance(rows, list):
            out["errors"].append("rows_not_list[%s]" % sid)
            continue
        for rec in rows:
            if not isinstance(rec, dict):
                continue
            fid = rec.get("frameId")
            dedupe = fid if isinstance(fid, str) and fid else json.dumps(
                [rec.get("targetSessionId"), rec.get("confirmedAt")], ensure_ascii=False)
            if dedupe in seen:
                continue
            seen.add(dedupe)
            affected = rec.get("affected") if isinstance(rec.get("affected"), list) else []
            out["records"].append({
                "recvAt": fetched_at,
                "channel": "store",
                "frameId": fid,
                "targetSessionId": rec.get("targetSessionId"),
                "parentSessionId": rec.get("parentSessionId"),
                "scope": rec.get("scope"),
                "state": rec.get("state"),
                "cause": rec.get("cause"),
                "requestedAt": rec.get("requestedAt"),
                "confirmedAt": rec.get("confirmedAt"),
                "affected": affected,
            })
            if isinstance(fid, str):
                out["raw_ids"].append(fid)
    return out

# Install on the CURRENT document (call after any pre-boot reload, before the stop click).
INSTALL_JS = r"""(() => {
  const now = () => performance.timeOrigin + performance.now();
  if (window.__r17_term && window.__r17_term.installedAt) {
    return {already: true, installedAt: window.__r17_term.installedAt};
  }
  // R17-A3 W11: enable read-only product marks (no semantics; only __f02m/__r17commit writes).
  let instrumentPre = null;
  try { instrumentPre = globalThis.__eureka_f02_instrument; globalThis.__eureka_f02_instrument = true; } catch (e) {}
  const S = {installedAt: now(), timeOrigin: performance.timeOrigin, instrumentPre: instrumentPre,
             records: [], frames: [], events: [], clicks: [],
             apiRecord: false, apiFrame: false};
  window.__r17_term = S;
  try {
    const api = window.api && window.api.agentSessionStream;
    if (api && typeof api.onTerminalRecord === 'function') {
      S.unsubRecord = api.onTerminalRecord(function (record) {
        try {
          S.records.push({
            recvAt: now(), recvPerf: performance.now(),
            frameId: record && record.frameId,
            targetSessionId: record && record.targetSessionId,
            parentSessionId: record && record.parentSessionId,
            scope: record && record.scope,
            state: record && record.state,
            cause: record && record.cause,
            requestedAt: record && record.requestedAt,
            confirmedAt: record && record.confirmedAt,
            affected: record && record.affected
          });
        } catch (e) {}
      });
      S.apiRecord = true;
    }
    if (api && typeof api.onTerminalFrame === 'function') {
      S.unsubFrame = api.onTerminalFrame(function (chunk) {
        try {
          const rv = chunk && chunk.chunk && chunk.chunk.rawValue;
          if (!rv || rv.type !== 'subagent-terminal') return;
          const proj = rv.terminalProjection || null;
          S.frames.push({
            recvAt: now(), recvPerf: performance.now(),
            childSessionId: rv.childSessionId,
            childKernelSessionId: rv.childKernelSessionId || null,
            atMs: (typeof rv.atMs === 'number' ? rv.atMs : null),
            terminal: rv.terminal, reason: rv.reason || null, cause: rv.cause,
            projectionConfirmedAt: proj && proj.confirmedAt,
            projectionFrameId: proj && proj.frameId,
            projectionTargetSessionId: proj && proj.targetSessionId
          });
        } catch (e) {}
      });
      S.apiFrame = true;
    }
  } catch (e) { S.apiError = String(e); }
  window.addEventListener('eureka:cluster-terminal', function (ev) {
    try {
      const d = (ev && ev.detail) || {};
      S.events.push({recvAt: now(), recvPerf: performance.now(),
        id: d.id || null, state: d.state || null, endedAt: d.endedAt || null,
        frameId: d.frameId || null, actor: d.actor || null,
        scope: d.scope || null, runId: d.runId || null});
    } catch (e) {}
  }, true);
  window.addEventListener('click', function (ev) {
    try {
      const t = ev && ev.target;
      const btn = t && t.closest ? t.closest('button, [data-cluster-action]') : null;
      S.clicks.push({at: now(), perf: performance.now(),
        aria: btn ? (btn.getAttribute('aria-label') || null) : null,
        testid: btn ? (btn.getAttribute('data-testid') || null) : null,
        action: btn ? (btn.getAttribute('data-cluster-action') || null) : null,
        actionTarget: btn ? (btn.getAttribute('data-cluster-action-target') || null) : null,
        text: btn ? String(btn.textContent || '').slice(0, 40) : null});
    } catch (e) {}
  }, true);
  return {installed: true, timeOrigin: S.timeOrigin, apiRecord: S.apiRecord,
          apiFrame: S.apiFrame, apiError: S.apiError || null,
          instrumentPre: S.instrumentPre};
})()"""

READ_JS = r"""(() => {
  const S = window.__r17_term || null;
  if (!S) return {present: false};
  const trim = (a) => (a || []).slice(-40);
  return {present: true, installedAt: S.installedAt, timeOrigin: S.timeOrigin,
          now: performance.timeOrigin + performance.now(),
          apiRecord: !!S.apiRecord, apiFrame: !!S.apiFrame,
          apiError: S.apiError || null,
          instrumentPre: S.instrumentPre,
          records: trim(S.records), frames: trim(S.frames),
          events: trim(S.events), clicks: trim(S.clicks),
          commit_marks: (window.__r17commit || null),
          f02m: (window.__f02m || null),
          f02seq: (window.__f02seq || null)};
})()"""


# ------------------------------------------------------------------ pure helpers
def parse_iso_ms(value):
    """ISO8601 (main-process `new Date().toISOString()`) -> epoch ms, else None."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.timestamp() * 1000.0


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _match_target(ids, *values):
    ids = set(ids or [])
    return any(isinstance(v, str) and v in ids for v in values)


def select_t_main(snapshot, target_ids, mode, t_click, store_records=None):
    """Pick the main-process terminal timestamp for `target_ids`.

    Priority is mode-dependent (root-stop has no root terminal *frame*; the root
    record is its authoritative main-process timestamp):
      root-stop : record.confirmedAt -> store.confirmedAt -> cluster-terminal.endedAt -> frame.atMs
      child-stop: frame.atMs -> projection.confirmedAt -> cluster-terminal.endedAt
                  -> record.confirmedAt -> store.confirmedAt
    Only entries received at/after (t_click - 100ms) are eligible.

    `store_records` (R17-A3 W15) = rows from `flatten_store_records` — the direct-read
    copy of the same main-process record. It is inserted next to the push record so a
    record that was produced but whose push was missed still yields `t_main`; the read
    path is therefore identical for C0 and C2 (same source family, same arithmetic).
    """
    out = {"value": None, "source": None, "null_reason": None,
           "candidates": [], "t_click": t_click}
    if not snapshot or not snapshot.get("present"):
        out["null_reason"] = "capture_not_installed"
        return out
    if not _finite(t_click):
        out["null_reason"] = "t_click_missing"
        return out
    lo = float(t_click) - 100.0
    ids = list(target_ids or [])

    def fresh(entry):
        return _finite(entry.get("recvAt")) and float(entry["recvAt"]) >= lo

    def add(value, source, entry, **extra):
        if not _finite(value):
            return
        cand = {"value": round(float(value), 3), "source": source,
                "recvAt": entry.get("recvAt")}
        cand.update(extra)
        out["candidates"].append(cand)

    for rec in snapshot.get("records") or []:
        if not fresh(rec):
            continue
        affected = rec.get("affected") if isinstance(rec.get("affected"), list) else []
        if _match_target(ids, rec.get("targetSessionId")) or _match_target(ids, *affected):
            add(parse_iso_ms(rec.get("confirmedAt")), "terminal_record.confirmedAt", rec,
                frameId=rec.get("frameId"), target=rec.get("targetSessionId"),
                state=rec.get("state"), scope=rec.get("scope"))
    # R17-A3 W15: direct-read store rows (same main-process record, alternate channel).
    for rec in (store_records or []):
        if not isinstance(rec, dict):
            continue
        if not fresh(rec):
            continue
        affected = rec.get("affected") if isinstance(rec.get("affected"), list) else []
        if _match_target(ids, rec.get("targetSessionId")) or _match_target(ids, *affected):
            add(parse_iso_ms(rec.get("confirmedAt")), "terminal_record_store.confirmedAt", rec,
                frameId=rec.get("frameId"), target=rec.get("targetSessionId"),
                state=rec.get("state"), scope=rec.get("scope"))
    for ev in snapshot.get("events") or []:
        if not fresh(ev):
            continue
        if _match_target(ids, ev.get("id")):
            add(parse_iso_ms(ev.get("endedAt")), "eureka:cluster-terminal.endedAt", ev,
                frameId=ev.get("frameId"), target=ev.get("id"),
                state=ev.get("state"), scope=ev.get("scope"))
    for fr in snapshot.get("frames") or []:
        if not fresh(fr):
            continue
        if _match_target(ids, fr.get("childSessionId"), fr.get("projectionTargetSessionId")):
            add(fr.get("atMs"), "terminal_frame.atMs", fr,
                frameId=fr.get("projectionFrameId"), target=fr.get("childSessionId"),
                state=fr.get("terminal"), cause=fr.get("cause"))
            add(parse_iso_ms(fr.get("projectionConfirmedAt")),
                "terminal_frame.terminalProjection.confirmedAt", fr,
                frameId=fr.get("projectionFrameId"), target=fr.get("childSessionId"),
                state=fr.get("terminal"), cause=fr.get("cause"))

    if not out["candidates"]:
        out["null_reason"] = "no_main_terminal_timestamp_for_target"
        return out

    order = (["terminal_record.confirmedAt", "terminal_record_store.confirmedAt",
              "eureka:cluster-terminal.endedAt",
              "terminal_frame.atMs", "terminal_frame.terminalProjection.confirmedAt"]
             if mode != "child-stop" else
             ["terminal_frame.atMs", "terminal_frame.terminalProjection.confirmedAt",
              "eureka:cluster-terminal.endedAt", "terminal_record.confirmedAt",
              "terminal_record_store.confirmedAt"])
    rank = {name: i for i, name in enumerate(order)}
    # earliest receipt wins inside the same source; source priority dominates.
    best = sorted(out["candidates"],
                  key=lambda c: (rank.get(c["source"], 99), c.get("recvAt") or 0.0))[0]
    out.update(value=best["value"], source=best["source"], pick=best)
    return out


def decompose(t_click, t_ui, t_main):
    """A_main / B_render / D_total + per-sample identity (≤2ms)."""
    out = {"t_click": t_click, "t_ui": t_ui, "t_main": t_main,
           "A_main": None, "B_render": None, "D_total": None,
           "identity": {"ok": None, "abs_err_ms": None,
                        "tolerance_ms": IDENTITY_TOL_MS,
                        "null_reason": None}}
    if not all(_finite(v) for v in (t_click, t_ui, t_main)):
        missing = [n for n, v in (("t_click", t_click), ("t_ui", t_ui), ("t_main", t_main))
                   if not _finite(v)]
        out["identity"]["null_reason"] = "missing:" + ",".join(missing)
        return out
    a = round(float(t_main) - float(t_click), 1)
    b = round(float(t_ui) - float(t_main), 1)
    d = round(float(t_ui) - float(t_click), 1)
    err = round(abs(d - (a + b)), 3)
    out.update(A_main=a, B_render=b, D_total=d)
    out["identity"].update(ok=bool(err <= IDENTITY_TOL_MS), abs_err_ms=err)
    return out


# --------------------------------------------------------------- red-first pair
# ------------------------------------------------- t_ui min-adoption (spec A2-2, W8 R2)
def adopt_t_ui(t_ui_root, t_ui_first_nonroot):
    """Spec A2-2 instrumented: t_ui = min(t_ui_root, t_ui_first_nonroot).

    Returns {t_ui_adopted, adopted_source in {root, first_nonroot, none},
             candidates, null_reason}. Deterministic tie -> 'root' (canonical KPI prefers
    the main-session/root terminal). This replaces the earlier hand-derived min.
    """
    cands = {}
    if _finite(t_ui_root):
        cands["root"] = float(t_ui_root)
    if _finite(t_ui_first_nonroot):
        cands["first_nonroot"] = float(t_ui_first_nonroot)
    out = {"t_ui_adopted": None, "adopted_source": "none",
           "candidates": dict(cands), "null_reason": None}
    if not cands:
        out["null_reason"] = "no_terminal_dom_flip"
        return out
    # min value; deterministic tie -> prefer `root`.
    source = min(cands.keys(), key=lambda k: (cands[k], 0 if k == "root" else 1))
    out.update(t_ui_adopted=round(cands[source], 3), adopted_source=source)
    return out


def decompose_adopted(t_click, t_ui_adopted, t_main):
    """A_main / B_render_adopted / D_total_adopted + per-sample identity (<=2ms).

    Delegates to `decompose` (same arithmetic), then aliases the adopted labels so the
    identity is computed and recorded *as an instrument* on the adopted t_ui, not hand-derived.
    """
    out = decompose(t_click, t_ui_adopted, t_main)
    out["B_render_adopted"] = out["B_render"]
    out["D_total_adopted"] = out["D_total"]
    out["t_ui_adopted"] = t_ui_adopted
    return out


def red_first_tui_min():
    """RED = counterfactual must raise AssertionError; GREEN = forward must pass.

    Lead-specified red: root EARLIER than nonroot but the selector picks nonroot -> the
    counterfactual assertion (`adopted_source == 'first_nonroot'`) must FAIL (raise), proving
    the min selector actually compares timestamps instead of being root-preferred or constant.
    """
    red = False
    r1 = adopt_t_ui(1000.0, 1200.0)  # root earlier
    try:
        assert r1["adopted_source"] == "first_nonroot", "counterfactual expected nonroot (wrong pick)"
    except AssertionError:
        red = True
    green1 = (r1["adopted_source"] == "root" and r1["t_ui_adopted"] == 1000.0)
    r2 = adopt_t_ui(1200.0, 1000.0)  # nonroot earlier
    green2 = (r2["adopted_source"] == "first_nonroot" and r2["t_ui_adopted"] == 1000.0)
    green3 = adopt_t_ui(None, 900.0)["adopted_source"] == "first_nonroot"
    green4 = adopt_t_ui(900.0, None)["adopted_source"] == "root"
    r0 = adopt_t_ui(None, None)
    green5 = r0["t_ui_adopted"] is None and bool(r0["null_reason"])
    good = decompose_adopted(500.0, 1300.0, 1000.0)  # A=500, B=300, D_adopted=800
    red_id = False
    try:
        assert good["identity"]["ok"] is False, "counterfactual expected identity fail"
    except AssertionError:
        red_id = True
    green_id = bool(good["identity"]["ok"] is True and good["D_total_adopted"] == 800.0)
    return {"min_red_raised": red,
            "min_green_forward": bool(green1 and green2 and green3 and green4 and green5),
            "min_tie_prefers_root": adopt_t_ui(1000.0, 1000.0)["adopted_source"] == "root",
            "adopted_identity_red_raised": red_id, "adopted_identity_green": green_id,
            "pair_ok": bool(red and green1 and green2 and green3 and green4 and green5
                            and red_id and green_id)}


def red_first_pair():
    """RED = counterfactual expectation must raise; GREEN = forward must pass.

    Proves the selector and the identity predicate are discriminating (not constant).
    """
    snapshot = {
        "present": True,
        "records": [{"recvAt": 1000.0, "targetSessionId": "root",
                     "confirmedAt": "2026-11-19T00:00:01.000Z",
                     "affected": ["root", "c1"], "frameId": "f1", "state": "cancelled",
                     "scope": "root"}],
        "events": [], "frames": [],
    }
    t_click = 500.0
    sel = select_t_main(snapshot, ["root"], "root-stop", t_click)
    red_sel = False
    try:
        assert sel.get("value") is None, "counterfactual expected no t_main"
    except AssertionError:
        red_sel = True
    green_sel = bool(_finite(sel.get("value")) and
                     sel.get("source") == "terminal_record.confirmedAt")

    good = decompose(1000.0, 1500.0, 1200.0)
    red_id = False
    try:
        assert good["identity"]["ok"] is False, "counterfactual expected identity fail"
    except AssertionError:
        red_id = True
    green_id = bool(good["identity"]["ok"] is True and good["D_total"] == 500.0)

    empty = select_t_main({"present": True, "records": [], "events": [], "frames": []},
                          ["root"], "root-stop", t_click)
    null_ok = empty.get("value") is None and bool(empty.get("null_reason"))

    return {"selector_red_raised": red_sel, "selector_green_passed": green_sel,
            "identity_red_raised": red_id, "identity_green_passed": green_id,
            "missing_is_null_with_reason": null_ok,
            "pair_ok": bool(red_sel and green_sel and red_id and green_id and null_ok)}


def red_first_store():
    """RED = counterfactual must raise; GREEN = forward passes; absent -> null+reason.

    Proves the store direct-read selector is discriminating: with an empty store it
    must yield no `t_main` (raise the counterfactual while asserting otherwise), and
    with a store record for the target it must pick `terminal_record_store.confirmedAt`.
    """
    t_click = 500.0
    empty = flatten_store_records({"ok": True, "perId": {"root": []}}, fetched_at=900.0)
    sel_empty = select_t_main({"present": True, "records": [], "events": [], "frames": []},
                              ["root"], "root-stop", t_click, store_records=empty["records"])
    red_empty = False
    try:
        assert sel_empty.get("value") is not None, "counterfactual expected no t_main from empty store"
    except AssertionError:
        red_empty = True
    green_empty = (sel_empty.get("value") is None and bool(sel_empty.get("null_reason")))

    payload = {"ok": True, "perId": {"root": [
        {"frameId": "fS", "targetSessionId": "root", "scope": "root", "state": "cancelled",
         "cause": "human_terminated", "requestedAt": "2026-11-19T00:00:00.000Z",
         "confirmedAt": "2026-11-19T00:00:01.200Z", "affected": ["c1"]}]}}
    flat = flatten_store_records(payload, fetched_at=1000.0)
    sel = select_t_main({"present": True, "records": [], "events": [], "frames": []},
                        ["root"], "root-stop", t_click, store_records=flat["records"])
    red_hit = False
    try:
        assert sel.get("value") is None, "counterfactual expected a store t_main"
    except AssertionError:
        red_hit = True
    green_hit = bool(_finite(sel.get("value"))
                     and sel.get("source") == "terminal_record_store.confirmedAt")
    # Idempotent: a malformed store row is dropped (null+reason), never 0/False.
    malformed = flatten_store_records({"ok": True, "perId": {"root": [{"frameId": "x"}]}},
                                      fetched_at=1000.0)
    bad = select_t_main({"present": True, "records": [], "events": [], "frames": []},
                        ["root"], "root-stop", t_click, store_records=malformed["records"])
    malformed_ok = (bad.get("value") is None and bool(bad.get("null_reason")))
    return {"store_empty_red_raised": red_empty, "store_empty_green_null": green_empty,
            "store_hit_red_raised": red_hit, "store_hit_green": green_hit,
            "store_malformed_is_null_with_reason": malformed_ok,
            "pair_ok": bool(red_empty and green_empty and red_hit and green_hit and malformed_ok)}


# ------------------------------------------------- R17-A3 W11 commit mark (read-only)
def _pick_commit_mark(snapshot, target_ids):
    """Pick the per-session mark from the read-only `__r17commit` snapshot.

    Prefers a target id present in `byId`; falls back to the most recent `order`
    entry. Returns ((id, mark), None) or (None, null_reason).
    """
    marks = (snapshot or {}).get("commit_marks")
    if not isinstance(marks, dict):
        return None, "commit_marks_absent"
    by_id = marks.get("byId")
    if not isinstance(by_id, dict):
        return None, "commit_marks_byId_absent"
    ids = [i for i in (target_ids or []) if isinstance(i, str) and i in by_id]
    if not ids:
        order = marks.get("order") if isinstance(marks.get("order"), list) else []
        for i in reversed(order):
            if isinstance(i, str) and i in by_id:
                ids = [i]
                break
    if not ids:
        return None, "no_commit_mark_for_target"
    mark = by_id.get(ids[0])
    if not isinstance(mark, dict):
        return None, "commit_mark_not_object"
    return (ids[0], mark), None


def select_commit_mark(snapshot, target_ids):
    """Read applied_at / committed_at / commit_seq for a target (null+reason if absent).

    Valid only when committed_seq == applied_seq and applied <= committed; otherwise the
    pair is `valid=False` with a null_reason (never coerced to 0 / False).
    """
    out = {"target_id": None, "applied_at": None, "committed_at": None,
           "notified_at": None, "commit_seq": None, "D_commit": None,
           "valid": False, "null_reason": None, "source": "__r17commit"}
    picked, reason = _pick_commit_mark(snapshot, target_ids)
    if picked is None:
        out["null_reason"] = reason
        return out
    tid, mark = picked
    out["target_id"] = tid
    applied = mark.get("applied_at") if _finite(mark.get("applied_at")) else None
    committed = mark.get("committed_at") if _finite(mark.get("committed_at")) else None
    out["applied_at"] = applied
    out["committed_at"] = committed
    out["notified_at"] = mark.get("notified_at") if _finite(mark.get("notified_at")) else None
    out["commit_seq"] = mark.get("commit_seq") if _finite(mark.get("commit_seq")) else None
    if applied is None:
        out["null_reason"] = "applied_at_missing"
        return out
    if committed is None:
        out["null_reason"] = "not_committed_yet"
        return out
    applied_seq = mark.get("applied_seq")
    committed_seq = mark.get("committed_seq")
    if applied_seq != committed_seq:
        out["null_reason"] = "commit_seq_mismatch(applied=%s,committed=%s)" % (applied_seq, committed_seq)
        return out
    if float(committed) < float(applied):
        out["null_reason"] = "committed_before_applied"
        return out
    out["D_commit"] = round(float(committed) - float(applied), 1)
    out["valid"] = True
    return out


def decompose_dom(t_ui, commit_mark):
    """D_DOM = t_ui - committed_at (None + reason if either face is missing)."""
    out = {"D_DOM": None, "null_reason": None, "t_ui": t_ui}
    if not _finite(t_ui):
        out["null_reason"] = "t_ui_missing"
        return out
    cm = commit_mark or {}
    if not cm.get("valid"):
        out["null_reason"] = cm.get("null_reason") or "commit_mark_invalid"
        return out
    committed = cm.get("committed_at")
    if not _finite(committed):
        out["null_reason"] = "committed_at_missing"
        return out
    if float(t_ui) < float(committed):
        out["null_reason"] = "t_ui_before_committed"
        return out
    out["D_DOM"] = round(float(t_ui) - float(committed), 1)
    return out


def red_first_commit_mark():
    """RED = counterfactual must raise; GREEN = forward passes; absent -> null+reason."""
    good = {"commit_marks": {"byId": {"c1": {"applied_at": 1000.0, "applied_seq": 3,
                                             "committed_at": 1050.0, "committed_seq": 3,
                                             "commit_seq": 1}}, "order": ["c1"]}}
    sel = select_commit_mark(good, ["c1"])
    red = False
    try:
        assert sel["valid"] is False, "counterfactual expected invalid pair"
    except AssertionError:
        red = True
    green = bool(sel["valid"] and sel["D_commit"] == 50.0)

    miss = select_commit_mark({"commit_marks": {"byId": {}, "order": []}}, ["c1"])
    null_ok = (miss["valid"] is False and miss["D_commit"] is None
               and bool(miss["null_reason"]))

    pending = {"commit_marks": {"byId": {"c1": {"applied_at": 1000.0, "applied_seq": 1,
                                                "committed_at": None, "committed_seq": None,
                                                "commit_seq": 0}}, "order": ["c1"]}}
    pending_sel = select_commit_mark(pending, ["c1"])
    pending_ok = (pending_sel["valid"] is False
                  and pending_sel["null_reason"] == "not_committed_yet")

    bad = {"commit_marks": {"byId": {"c1": {"applied_at": 1100.0, "applied_seq": 1,
                                            "committed_at": 1050.0, "committed_seq": 1,
                                            "commit_seq": 1}}, "order": ["c1"]}}
    bad_sel = select_commit_mark(bad, ["c1"])
    order_ok = (bad_sel["valid"] is False
                and bad_sel["null_reason"] == "committed_before_applied")

    dom = decompose_dom(1200.0, sel)
    dom_ok = dom["D_DOM"] == 150.0
    dom_missing = decompose_dom(None, sel)
    dom_null_ok = (dom_missing["D_DOM"] is None
                   and dom_missing["null_reason"] == "t_ui_missing")

    return {"commit_red_raised": red, "commit_green_passed": green,
            "missing_is_null_with_reason": null_ok,
            "pending_is_null_not_zero": pending_ok,
            "committed_before_applied_rejected": order_ok,
            "dom_green": dom_ok, "dom_missing_is_null": dom_null_ok,
            "pair_ok": bool(red and green and null_ok and pending_ok and order_ok
                            and dom_ok and dom_null_ok)}
