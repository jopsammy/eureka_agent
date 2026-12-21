# -*- coding: utf-8 -*-
"""r17add_ui_normal_stop v1.0.0 — normal UI stop (non cluster-tree).

Recipe: r17add_ui_normal_stop / 1.0.0
Channel: MDLT (P0 preflight -> P1 drive -> P2 judge -> P3 closeout)

Flow (real pointer arm):
    new session -> inject a long-running bash prompt (unique nonce) ->
    wait composer pause control `svg.lucide-circle-pause` ->
    trusted CDP pointer click on the pause button ->
    read back stop evidence (kernel session.terminal with interrupt, pause gone,
    rendered body length stops growing).

Dual-path contract (frozen v1 in r17add_lib):
    pointer_mode / real_pointer / dom_click are independent verdict fields.
    Only `real_pointer` counts for the user path; a case PASS must name
    basis=real_pointer.  A DOM `.click()` run is a separate case and can only
    yield OBSERVED_ONLY.  `--pointer-mode both` on this SINGLE stop control is a
    same-target double activation and is refused as BLOCKED (destructive action
    must split into two case ids).

Read-only on the dev stack: no product / kernel / bridge / public writes, no
stack restart.  This leaf only compiles / dry-runs; a live run is driven
serially by the group lead.

Run (dry-run, no CDP):
    python test_reports/r17_add_r17/_harness/r17add_case_normal_stop.py \
      --out-dir test_reports/r17_add_r17_02/runs/<utc> --dry-run

Run (live, through the F40 adapter — the only evidence-valid entry):
    python test_reports/_harness/test_entry_adapter.py \
      --script test_reports/r17_add_r17/_harness/r17add_case_normal_stop.py \
      --script-arg --out-dir --script-arg <evidence-dir>/<case-id> \
      --case-id r17add-ui-normal-stop-01 \
      --evidence-dir <evidence-dir> \
      --mdlt-gate hard \
      --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_ui_normal_stop.md
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import r17add_lib as L  # noqa: E402
import r17f_lib as F  # noqa: E402

RECIPE_ID = "r17add_ui_normal_stop"
VERSION = "1.0.0"

REAL_SEL = "svg.lucide-circle-pause"
DOM_SEL = "button:has(svg.lucide-circle-pause)"
PAUSE_PROBE_SEL = REAL_SEL

PING_N = 30
PROGRESS_BUDGET_MAX_S = 45.0
PAUSE_BUDGET_S = 20.0
STOP_WATCH_MAX_S = 26.0


# --------------------------------------------------------------- red-first
def _expect_assertion(name: str, fn) -> dict:
    try:
        fn()
    except AssertionError as exc:
        return {"name": name, "expect": "AssertionError", "ok": True,
                "error_type": "AssertionError",
                "error_type_actual": type(exc).__name__,
                "is_assertion_error": True, "message": str(exc)[:200]}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "expect": "AssertionError", "ok": False,
                "error_type": type(exc).__name__,
                "message": "unexpected: %s" % str(exc)[:160]}
    return {"name": name, "expect": "AssertionError", "ok": False,
            "error_type": None,
            "message": "no assertion raised (guard is vacuous)"}


def _green(name: str, fn) -> dict:
    try:
        return {"name": name, "ok": True, **(fn() or {})}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "ok": False,
                "error_type": type(exc).__name__, "message": str(exc)[:200]}


def decide_stop(f: dict) -> tuple[str, str]:
    """Pure stop verdict from observed facts.  No I/O.

    Never accepts "pause disappeared" alone as stop evidence: a turn that
    completes on its own also removes the pause control (r17f_case A note).
    """
    mode = f.get("mode") or "real"
    if mode == "dom":
        if not f.get("dom_ok"):
            return "BLOCKED", "dom_click_failed"
        return "OBSERVED_ONLY", "dom_contrast_not_user_path"
    if mode == "both":
        return "BLOCKED", "same_target_double_action_refused"
    if not f.get("injection_verified"):
        return "UNDECIDABLE", "injection_not_verified"
    if not f.get("pause_seen"):
        if f.get("assistant_started") or f.get("tool_started"):
            return "FAIL", "streaming_not_observed"
        return "UNDECIDABLE", "model_not_started"
    if not (f.get("real_ok") and int(f.get("trusted_n") or 0) >= 1):
        return "UNDECIDABLE", "pointer_trusted_evidence_missing"
    if f.get("abort_by_pointer"):
        delta = f.get("terminal_delta_ms")
        max_ms = int(f.get("max_stop_ms") or 2000)
        if delta is not None and delta > max_ms:
            return "FAIL", "stop_delta_exceeds_%dms:%s" % (max_ms, delta)
        if str(f.get("terminal_reason") or "") == "completed" and not f.get("interrupt_id"):
            return "FAIL", "natural_completion_not_stop"
        return "PASS", "normal_ui_stop_effective(interrupt)"
    if not (f.get("assistant_started") or f.get("tool_started")):
        # documented physics: abort is ignored during the pre-token phase on
        # dev-77 (observed 2026-11-21).  Not a product red.
        return "UNDECIDABLE", "abort_window_pre_token_unreliable"
    return "FAIL", "stop_not_effective:%s" % (f.get("terminal_reason") or "no_terminal")


def red_pause_gone_treated_as_stop() -> dict:
    """RED: legacy criterion (pause gone == stopped) is vacuous on natural end."""
    legacy = {"pause_gone": True, "abort_by_pointer": False}

    def _legacy():
        if legacy["pause_gone"] and not legacy["abort_by_pointer"]:
            raise AssertionError(
                "legacy accepts pause-gone as stop evidence; a turn that ends "
                "on its own also clears the pause control")

    return _expect_assertion("legacy_pause_gone_as_stop", _legacy)


def red_dom_pass_cannot_back_case_pass() -> dict:
    """RED: a DOM-only PASS must not become a user-path PASS."""
    legacy_claim = {"verdict": "PASS", "basis": "dom_click"}  # old convention

    def _legacy():
        if legacy_claim["verdict"] == "PASS":
            raise AssertionError("legacy lets a DOM arm back a user-path PASS")

    return _expect_assertion("legacy_dom_pass_upgrades_case", _legacy)


def green_lib_dom_is_observed_only() -> dict:
    cv = L.case_verdict(None, "PASS", basis="dom_click")
    assert cv["verdict"] == "OBSERVED_ONLY", cv
    assert cv["basis"] == "dom_click", cv
    return {"case_verdict": cv}


def green_abort_evidence_is_pass() -> dict:
    v, r = decide_stop({"mode": "real", "injection_verified": True,
                        "pause_seen": True, "real_ok": True, "trusted_n": 2,
                        "abort_by_pointer": True, "assistant_started": True})
    assert v == "PASS", (v, r)
    return {"verdict": v, "reason": r}


def green_dom_only_is_observed_only() -> dict:
    v, r = decide_stop({"mode": "dom", "dom_ok": True})
    assert v == "OBSERVED_ONLY", (v, r)
    return {"verdict": v, "reason": r}


def green_pre_token_abort_is_undecidable() -> dict:
    v, r = decide_stop({"mode": "real", "injection_verified": True,
                        "pause_seen": True, "real_ok": True, "trusted_n": 1,
                        "abort_by_pointer": False, "assistant_started": False,
                        "tool_started": False})
    assert v == "UNDECIDABLE", (v, r)
    return {"verdict": v, "reason": r}


def green_natural_completion_is_not_pass() -> dict:
    v, r = decide_stop({"mode": "real", "injection_verified": True,
                        "pause_seen": True, "real_ok": True, "trusted_n": 1,
                        "abort_by_pointer": False, "assistant_started": True,
                        "tool_started": True, "terminal_reason": "completed"})
    assert v != "PASS", (v, r)
    return {"verdict": v, "reason": r}


def green_fast_interrupt_is_pass() -> dict:
    v, r = decide_stop({"mode": "real", "injection_verified": True,
                        "pause_seen": True, "real_ok": True, "trusted_n": 2,
                        "abort_by_pointer": True, "assistant_started": True,
                        "terminal_reason": "interrupted", "interrupt_id": "int_x",
                        "terminal_delta_ms": 11, "max_stop_ms": 2000})
    assert v == "PASS", (v, r)
    return {"verdict": v, "reason": r, "delta_ms": 11}


def green_slow_stop_is_fail() -> dict:
    v, r = decide_stop({"mode": "real", "injection_verified": True,
                        "pause_seen": True, "real_ok": True, "trusted_n": 2,
                        "abort_by_pointer": True, "assistant_started": True,
                        "terminal_reason": "interrupted", "interrupt_id": "int_x",
                        "terminal_delta_ms": 3500, "max_stop_ms": 2000})
    assert v == "FAIL", (v, r)
    assert "stop_delta_exceeds" in r, r
    return {"verdict": v, "reason": r}


# --------------------------------------------------------------- helpers
def build_prompt(nonce: str) -> str:
    return ("nonce=%s。立刻真实执行一条 bash 命令：`ping -n %d 127.0.0.1`，"
            "完成后只回 OK-STOP-%s。不要解释、不要先回复计划、不要分批。"
            % (nonce, PING_N, nonce))


def latest_session_from_snap(st: dict) -> dict | None:
    for tid in st.get("selectedSidebar") or []:
        if isinstance(tid, str) and tid.startswith("session-item-"):
            row = F.cherry_row(tid[len("session-item-"):])
            if row:
                return row
    return None


async def _resolve_kernel(t_send: int, row: dict | None) -> dict:
    ks = None
    for _ in range(30):
        ks = F.kernel_latest_session(int((t_send or L.now_ms()) - 1500))
        if ks:
            break
        await asyncio.sleep(0.3)
    return {"kernel": (ks or {}).get("kernel") or (row or {}).get("kernel"),
            "created_at_ms": (ks or {}).get("created_at_ms"),
            "event_id": (ks or {}).get("event_id"),
            "source": "kernel.event.session.created" if ks else "agents_db"}


async def _verify_injection(kid: str, t_send: int) -> tuple[bool, dict]:
    last = {}
    for _ in range(30):
        last = F.kernel_terminal(kid) if kid else {}
        if kid and ((last.get("user_msgs") or 0) > 0
                    or (last.get("last_event_at_ms") or 0) >= (t_send or 0)):
            return True, last
        await asyncio.sleep(0.3)
    return False, last


async def _progress_gate(kid: str, budget_s: float) -> dict:
    t0 = time.monotonic()
    last = {}
    while time.monotonic() - t0 < budget_s:
        last = F.kernel_terminal(kid) if kid else {}
        started = (last.get("assistant_msgs") or 0) > 0
        tool = (last.get("tool_calls") or 0) > 0
        if started or tool:
            return {"assistant_started": started, "tool_started": tool,
                    "assistant_msgs": last.get("assistant_msgs"),
                    "tool_calls": last.get("tool_calls"),
                    "waited_ms": round((time.monotonic() - t0) * 1000, 1)}
        await asyncio.sleep(0.4)
    return {"assistant_started": (last.get("assistant_msgs") or 0) > 0,
            "tool_started": (last.get("tool_calls") or 0) > 0,
            "assistant_msgs": last.get("assistant_msgs"),
            "tool_calls": last.get("tool_calls"),
            "waited_ms": round((time.monotonic() - t0) * 1000, 1)}


async def _stop_watch(cdp, kid: str, t_click_ms, seconds: float) -> dict:
    """Poll kernel truth + rendered body/pause for a bounded stop window."""
    t0 = time.monotonic()
    series = []
    last = {}
    hit = None
    while time.monotonic() - t0 < seconds:
        last = F.kernel_terminal(kid) if kid else {}
        term = last.get("terminal") or {}
        appended = term.get("appended_at_ms") or 0
        if term and appended >= (t_click_ms or 0) - 1500:
            inter = term.get("interrupt_id")
            reason = str(term.get("reason") or "")
            hit = {"terminal": term,
                   "abort": bool(inter) or reason not in ("", "completed")}
        try:
            st = await F.snap(cdp)
        except Exception:  # noqa: BLE001
            st = {}
        series.append({"t_ms": L.now_ms(),
                       "bodyLen": st.get("bodyLen"),
                       "pause_present": (st.get("pause") or {}).get("present")})
        if hit:
            break
        await asyncio.sleep(0.6)
    bodies = [x["bodyLen"] for x in series if isinstance(x.get("bodyLen"), int)]
    stable = len(bodies) >= 2 and bodies[-1] == bodies[-2]
    pause_gone = bool(series) and series[-1].get("pause_present") is False
    term_app = ((hit or {}).get("terminal") or {}).get("appended_at_ms")
    delta = (term_app - t_click_ms) if (hit and t_click_ms and term_app) else None
    return {"hit": bool(hit), "abort": bool(hit and hit.get("abort")),
            "terminal": (hit or {}).get("terminal"),
            "terminal_last": (last.get("terminal") or None),
            "terminal_delta_ms": delta,
            "pause_gone": pause_gone,
            "body_stable_tail": stable,
            "samples": len(series),
            "series_tail": series[-12:],
            "waited_ms": round((time.monotonic() - t0) * 1000, 1)}


def _aggregate(cycles: list) -> tuple[str, str]:
    if not cycles:
        return "UNDECIDABLE", "no_cycle"
    vs = [c.get("verdict") for c in cycles]
    for want in ("FAIL", "BLOCKED", "UNDECIDABLE"):
        if want in vs:
            c = next(x for x in cycles if x.get("verdict") == want)
            return want, c.get("reason") or want.lower()
    if all(v == "PASS" for v in vs):
        return "PASS", cycles[-1].get("reason") or "stop_effective"
    if all(v == "OBSERVED_ONLY" for v in vs):
        return "OBSERVED_ONLY", "dom_contrast_not_user_path"
    return vs[-1], "mixed_cycle_verdicts"


# --------------------------------------------------------------- one cycle
async def _pause_hit(cdp) -> dict:
    """Hit-test the pause centre: is the composer control occluded by an overlay?

    F701-a RED was exactly this: the floating cluster panel covered the pause
    button centre, so a *real* pointer hit the panel DIV while DOM `.click()`
    still worked. This probe makes occlusion an explicit, recorded fact.
    """
    js = r"""
(() => {
  const svg = document.querySelector(%s);
  if (!svg) return {ok: false, reason: 'pause_absent'};
  const b = svg.closest('button') || svg.parentElement;
  const r = b.getBoundingClientRect();
  const x = r.x + r.width / 2, y = r.y + r.height / 2;
  const hit = document.elementFromPoint(x, y);
  const inside = !!(hit && (hit === b || b.contains(hit) || hit.contains(svg)));
  return {ok: true, center: [Math.round(x), Math.round(y)],
          btn: {x: Math.round(r.x), y: Math.round(r.y),
                w: Math.round(r.width), h: Math.round(r.height)},
          hitTag: hit ? hit.tagName : null,
          hitCls: hit ? String(hit.getAttribute('class') || '').slice(0, 60) : null,
          occluded: !inside};
})()
""" % json.dumps(REAL_SEL)
    try:
        return await cdp.eval(js, timeout=5) or {}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": "eval_error",
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}


async def _cycle(cdp, args, idx: int) -> dict:
    cyc = {"index": idx, "verdict": "UNDECIDABLE", "reason": ""}
    fresh = await F.new_session(cdp)
    cyc["new_session"] = {k: fresh.get(k) for k in ("ok", "waited_ms")}
    if not fresh.get("ok"):
        cyc.update(verdict="BLOCKED", reason="new_session_failed", new_session=fresh)
        return cyc
    base = await F.snap(cdp)
    row = latest_session_from_snap(base) or F.newest_cherry_row(L.now_ms() - 3600_000)
    cyc["session_before"] = row

    nonce = "R17ADDN%d-%d" % (idx, L.now_ms())
    prompt = build_prompt(nonce)
    cyc["nonce"] = nonce
    cyc["prompt"] = prompt
    L.progress("cycle.inject", index=idx, nonce=nonce)
    t_send = (await F.snap(cdp)).get("now") or L.now_ms()
    inj = await F.type_and_enter(cdp, prompt)
    cyc["injection"] = {k: inj.get(k) for k in ("ok", "before", "after")}
    if not inj.get("ok"):
        cyc.update(verdict="UNDECIDABLE", reason="prompt_injection_failed")
        return cyc

    ksess = await _resolve_kernel(int(t_send), row)
    kid = ksess.get("kernel")
    cyc["kernel_session"] = ksess
    L.progress("cycle.kernel", index=idx, kernel=kid)
    verified, kt = await _verify_injection(kid, int(t_send))
    cyc["injection_verified"] = bool(verified)
    cyc["kernel_before"] = {k: kt.get(k) for k in
                            ("session_created", "user_msgs", "assistant_msgs",
                             "tool_calls", "last_event_at_ms")}
    if not verified:
        cyc.update(verdict="UNDECIDABLE", reason="injection_not_verified")
        return cyc

    progress_budget = min(PROGRESS_BUDGET_MAX_S,
                          max(5.0, float(args.case_wall) - 55.0))
    L.progress("cycle.progress_gate", index=idx, budget_s=progress_budget)
    pg = await _progress_gate(kid, progress_budget)
    cyc["progress_gate"] = pg
    L.progress("cycle.progress_gate.done", index=idx,
               assistant=pg.get("assistant_started"), tool=pg.get("tool_started"))

    w = await F.wait_until(
        cdp,
        lambda s: bool((s.get("pause") or {}).get("present")
                       and (s.get("pause") or {}).get("enabled") is not False),
        budget_s=PAUSE_BUDGET_S, interval=0.2)
    st_stream = w.get("snap") or {}
    pause_seen = bool(w.get("ok"))
    cyc["streaming"] = {"pause_seen": pause_seen,
                        "waited_ms": w.get("waited_ms"),
                        "pause": st_stream.get("pause"),
                        "textarea": st_stream.get("textarea")}
    if pause_seen:
        cyc["pause_hit"] = await _pause_hit(cdp)
        L.progress("cycle.pause_hit", index=idx,
                   occluded=(cyc["pause_hit"] or {}).get("occluded"),
                   hit=(cyc["pause_hit"] or {}).get("hitTag"))
    L.progress("cycle.pause", index=idx, seen=pause_seen,
               waited_ms=w.get("waited_ms"))

    arm = {"skipped": "pause_absent"}
    if pause_seen:
        if args.pointer_mode == "dom":
            arm = await L.dual_click(cdp, REAL_SEL, dom_selector=DOM_SEL,
                                     mode="dom", note="composer pause stop (DOM contrast)")
        else:
            arm = await L.dual_click(cdp, REAL_SEL, mode="real",
                                     note="composer pause stop (real pointer)")
    cyc["stop_click"] = arm
    rp = arm.get("real_pointer") or {}
    dc = arm.get("dom_click") or {}
    trusted = (rp.get("trusted") or {}).get("n") or 0
    cyc["pointer_mode"] = arm.get("pointer_mode")
    cyc["real_pointer_evidence"] = {
        "verdict": rp.get("verdict"), "ownRect": rp.get("ownRect"),
        "hit": rp.get("hit"), "trusted": rp.get("trusted"),
        "xy": rp.get("xy"), "t_action": rp.get("t_action")}
    cyc["dom_click_evidence"] = {
        "verdict": dc.get("verdict"), "ownRect": dc.get("ownRect"),
        "path_class": dc.get("path_class"),
        "counts_for_user_path": dc.get("counts_for_user_path")}

    t_click = (rp.get("t_action") or rp.get("t_after")) if pause_seen else None
    watch_s = min(STOP_WATCH_MAX_S, max(6.0, float(args.case_wall) - 40.0))
    effect = await _stop_watch(cdp, kid, t_click, watch_s) if pause_seen \
        else {"hit": False, "abort": False, "terminal": None, "pause_gone": None,
              "body_stable_tail": None, "samples": 0, "waited_ms": 0}
    cyc["stop_effect"] = effect
    cyc["abort_evidence"] = {
        "kernel_terminal": effect.get("terminal"),
        "pause_gone": effect.get("pause_gone"),
        "body_stable_tail": effect.get("body_stable_tail"),
        "t_click_ms": t_click}

    facts = {"mode": args.pointer_mode,
             "injection_verified": bool(verified),
             "pause_seen": pause_seen,
             "real_ok": rp.get("verdict") == "PASS",
             "trusted_n": trusted,
             "dom_ok": bool(dc.get("ok")),
             "abort_by_pointer": bool(effect.get("abort")),
             "assistant_started": bool(pg.get("assistant_started")),
             "tool_started": bool(pg.get("tool_started")),
             "terminal_reason": (effect.get("terminal") or {}).get("reason"),
             "interrupt_id": (effect.get("terminal") or {}).get("interrupt_id"),
             "terminal_delta_ms": effect.get("terminal_delta_ms"),
             "max_stop_ms": int(getattr(args, "max_stop_ms", 2000) or 2000)}
    cyc["t_decide"] = t_click
    cyc["terminal_delta_ms"] = effect.get("terminal_delta_ms")
    cyc["facts"] = facts
    v, r = decide_stop(facts)
    cyc["verdict"] = v
    cyc["reason"] = r

    final = await F.snap(cdp)
    cyc["final_dom"] = {"pause": final.get("pause"),
                        "textarea": final.get("textarea"),
                        "bodyLen": final.get("bodyLen"),
                        "bodyHasReadFail": final.get("bodyHasReadFail")}
    cyc["kernel_after_stop"] = {
        k: (F.kernel_terminal(kid) if kid else {}).get(k)
        for k in ("terminal", "user_msgs", "assistant_msgs", "tool_calls")}
    return cyc


# --------------------------------------------------------------- body
async def _heartbeat() -> None:
    while True:
        try:
            L.progress("hb")
        except Exception:  # noqa: BLE001
            pass
        await asyncio.sleep(5.0)


async def body(cdp, rec, args) -> None:
    hb = asyncio.create_task(_heartbeat())
    try:
        await _body_impl(cdp, rec, args)
    finally:
        hb.cancel()
        try:
            await hb
        except (asyncio.CancelledError, Exception):  # noqa: BLE001
            pass


async def _body_impl(cdp, rec, args) -> None:
    rec["n_requested"] = args.n
    if args.pointer_mode == "both":
        rec["collision_guard"] = L.check_collision(
            "both", REAL_SEL, REAL_SEL, allow_same_target=False)
        rec.update(verdict="BLOCKED",
                   reason="same_target_double_action_refused",
                   basis="real_pointer")
        rec["note"] = "stop is destructive: real and DOM arms must be separate case ids"
        return
    L.progress("case.start", mode=args.pointer_mode, n=args.n)

    if getattr(args, "ensure_panel", False):
        # Task B: drive the stop with the cluster panel OPEN (the F701-a RED
        # scenario where the floating panel covered the composer controls).
        panel = await L.ensure_panel(cdp)
        st_panel = await L.snap(cdp)
        rec["panel"] = {"ensure": panel,
                        "open": bool((st_panel.get("panel") or {}).get("open")),
                        "rect": (st_panel.get("panel") or {}).get("rect"),
                        "textarea": st_panel.get("textarea")}
        L.progress("case.panel", open=rec["panel"]["open"],
                   rect=rec["panel"]["rect"])

    cycles = []
    max_cycles = max(1, int(args.n))
    t0 = time.monotonic()
    for i in range(max_cycles):
        if i and (time.monotonic() - t0) > max(0.0, float(args.case_wall) - 45.0):
            cycles.append({"index": i, "verdict": "UNDECIDABLE",
                           "reason": "cycle_budget_exhausted", "executed": False})
            break
        cyc = await _cycle(cdp, args, i + 1)
        cycles.append(cyc)
        L.progress("cycle.done", index=cyc.get("index"),
                   verdict=cyc.get("verdict"), reason=cyc.get("reason"))
        if cyc.get("verdict") != "PASS":
            break
    rec["cycles"] = cycles
    rec["cycles_executed"] = sum(1 for c in cycles if c.get("executed", True) is not False)
    verdict, reason = _aggregate(cycles)
    rec.update(verdict=verdict, reason=reason,
               basis="dom_click" if args.pointer_mode == "dom" else "real_pointer")

    reds = [red_pause_gone_treated_as_stop(), red_dom_pass_cannot_back_case_pass()]
    greens = [_green("abort_evidence_is_pass", green_abort_evidence_is_pass),
              _green("dom_only_is_observed_only", green_dom_only_is_observed_only),
              _green("lib_dom_verdict_is_observed_only", green_lib_dom_is_observed_only),
              _green("pre_token_abort_undecidable", green_pre_token_abort_is_undecidable),
              _green("fast_interrupt_is_pass", green_fast_interrupt_is_pass),
              _green("slow_stop_is_fail", green_slow_stop_is_fail),
              _green("natural_completion_not_pass", green_natural_completion_is_not_pass)]
    red_ok = all(r["ok"] and r.get("error_type") == "AssertionError" for r in reds)
    green_ok = all(g["ok"] for g in greens)
    rec["red_first"] = {"red": reds, "green": greens,
                        "red_ok": red_ok, "green_ok": green_ok}

    selfcheck = {
        "schema": "r17add.selfcheck.v1", "kind": "live_normal_stop",
        "observation_occurred": any(bool((c.get("streaming") or {}).get("pause_seen"))
                                    for c in cycles),
        "pause_seen": any(bool((c.get("streaming") or {}).get("pause_seen"))
                          for c in cycles),
        "pointer_trusted_n": max(((c.get("real_pointer_evidence") or {})
                                  .get("trusted") or {}).get("n") or 0 for c in cycles),
        "kernel_session_resolved": any(bool((c.get("kernel_session") or {}).get("kernel"))
                                       for c in cycles),
        "injection_verified": any(bool(c.get("injection_verified")) for c in cycles),
        "abort_observed": any(bool((c.get("stop_effect") or {}).get("abort"))
                              for c in cycles),
        "red_first_ok": bool(red_ok and green_ok),
    }
    rec["selfcheck"] = selfcheck

    d = L.evidence_dir()
    if d:
        L.write_json(os.path.join(d, "red_first.json"), rec["red_first"])
        L.write_json(os.path.join(d, "selfcheck.json"), selfcheck)
    L.phase("P1", "PASS" if selfcheck["pause_seen"] else "UNDECIDABLE",
            {"cycles": len(cycles)})
    L.phase("P2", verdict, {"reason": reason, "selfcheck": selfcheck})


# --------------------------------------------------------------- entry
def plan(args) -> dict:
    return {
        "dry_run": True, "recipe_id": RECIPE_ID, "version": VERSION,
        "connects_cdp": False,
        "case_id": args.case_id, "out_dir": os.path.abspath(args.out_dir),
        "pointer_mode": args.pointer_mode,
        "target": args.target, "n": args.n,
        "case_wall_s": args.case_wall, "stall_s": args.stall_s,
        "selectors": {"real": REAL_SEL, "dom": DOM_SEL, "pause_probe": PAUSE_PROBE_SEL},
        "flow": [
            "F.new_session(cdp)",
            "F.type_and_enter(bash prompt: ping -n %d 127.0.0.1, unique nonce)" % PING_N,
            "F.kernel_latest_session(t_send-1500) -> kernel id (truth DB)",
            "_verify_injection: kernel user_msgs>0 or last_event_at>=t_send",
            "_progress_gate: assistant_msgs>0 or tool_calls>0 (<= %ss)" % PROGRESS_BUDGET_MAX_S,
            "F.wait_until(pause.present and pause.enabled) (<= %ss)" % PAUSE_BUDGET_S,
            "L.dual_click(real|dom) -> pointer_mode/real_pointer/dom_click (independent)",
            "_stop_watch: kernel session.terminal after click + pause gone + bodyLen tail",
            "decide_stop(facts) -> PASS|FAIL|BLOCKED|UNDECIDABLE|OBSERVED_ONLY",
        ],
        "verdict_rules": {
            "PASS": "basis=real_pointer AND trusted pointer on target AND kernel terminal with "
                    "interrupt_id (or reason != completed) appended after click",
            "OBSERVED_ONLY": "DOM contrast arm only; never a user-path PASS",
            "BLOCKED": "preflight fail / pointer-mode both (same-target double action) / "
                       "target rect not hittable",
            "UNDECIDABLE": "injection or trusted-event observation missing; pre-token abort window",
            "FAIL": "instrument valid, pause seen, stop click did not abort the turn",
        },
        "evidence": ["preflight.json", "result.json", "time_wall.json",
                     "selfcheck.json", "red_first.json", "phases.jsonl",
                     "stdout.log", "stderr.log", "progress.txt"],
        "notes": [
            "pause-gone alone is NOT stop evidence (natural completion also clears it)",
            "kernel terminal truth is read from the kernel DB, not the bridge",
            "no product/kernel/bridge writes; no stack restart",
        ],
    }


def main() -> int:
    def _extra(a):
        a.add_argument("--dry-run", action="store_true")
        a.add_argument("--ensure-panel", action="store_true",
                       help="open the cluster panel before driving (F701-a RED scenario)")
        a.add_argument("--max-stop-ms", type=int, default=2000,
                       help="max click->terminal delta for PASS (default 2000ms)")

    ap = L.make_argparser(RECIPE_ID, VERSION, extra=_extra)
    args = ap.parse_args()
    if args.dry_run:
        print(json.dumps(plan(args), ensure_ascii=False, indent=1))
        return 0

    async def _body(cdp, rec):
        await body(cdp, rec, args)

    return L.main_envelope(RECIPE_ID, VERSION, args, _body)


if __name__ == "__main__":
    raise SystemExit(main())
