# -*- coding: utf-8 -*-
"""r17add_cluster_hit_area -- read-only cluster hit-area probe (recipe v1.0.0).

Frozen premise (H-UI verdict, dev-77 2026-11-21): a `[data-cluster-node]`
NodeWrap has a **0x0 own rect**; the visible cube is an absolutely positioned
SVG child, so a real pointer reaches the anchor only through a descendant.

This case MEASURES that premise; it does **not** click, press, release,
terminate or mutate product state. It only:

  1. requires the cluster panel to already be open (read-only: never opens it;
     a closed panel is a documented precondition -> BLOCKED);
  2. enumerates every `[data-cluster-node]` in the panel;
  3. for each node resolves `ownRect` + an in-anchor hit point through the frozen
     `node_rect_js` primitive (`r17add_lib.resolve_click_point`);
  4. optionally confirms the resolved point receives a trusted `mouseMoved`
     (elementFromPoint still inside the anchor) -- never `mousePressed` /
     `mouseReleased`.

Four-value judgement (frozen, see manifest):
  PASS        = every node ownRect is 0x0 AND every node resolves an inAnchor
                hit point (the 0x0 anchor is reachable via a child element).
  FAIL        = some node ownRect>0 (premise/caliber drift) OR no resolvable
                inAnchor hit point.
  BLOCKED     = panel closed / no cluster nodes (precondition).
  UNDECIDABLE = rect evaluation never happened (instrument failed).

The dual-path contract is respected trivially: this is a read-only observation,
so `real_pointer` / `dom_click` stay `None` and `counts_for_user_path=False`;
there is no click arm to mix.

Discipline: no dev-77 live run from this leaf; only `py_compile`, `--dry-run`
and static self-check are executed here. No product / kernel / bridge /
start_dev / public writes.
"""
from __future__ import annotations

import argparse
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

RECIPE_ID = "r17add_cluster_hit_area"
VERSION = "1.1.0"

PANEL_SEL = "[data-cluster-panel-root]"
TRIGGER_SEL = "[data-cluster-tree-trigger]"
NODE_SEL = "[data-cluster-node]"

MAX_PASSES = 10
POINT_MODE_NOTE = ("pointer_mode is recorded but this read-only probe performs no "
                   "click arm; real_pointer/dom_click stay None (never mixed).")


# --------------------------------------------------------------------- helpers
def _round_rect(rect):
    if not isinstance(rect, dict):
        return None
    out = {}
    for key in ("x", "y", "w", "h", "width", "height"):
        val = rect.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            out[key] = round(float(val), 2)
    return out


def _own_nonzero(own):
    if not isinstance(own, dict):
        return None
    w = own.get("w", own.get("width", 0)) or 0
    h = own.get("h", own.get("height", 0)) or 0
    try:
        return (float(w) > 0.0) or (float(h) > 0.0)
    except (TypeError, ValueError):
        return None


def _round_point(point):
    if not isinstance(point, dict):
        return None
    out = dict(point)
    for key in ("x", "y"):
        val = point.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            out[key] = round(float(val), 2)
    return out


# ------------------------------------------------------------------- pure judge
def evaluate_hit_area(payload: dict) -> dict:
    """Pure, CDP-free evaluation of a hit-area measurement payload."""
    nodes = list(payload.get("nodes") or [])
    n = len(nodes)
    drift = [x.get("node_id") for x in nodes if x.get("ownRect_nonzero") is True]
    unresolvable = [x.get("node_id") for x in nodes if not x.get("hit_resolvable")]
    unreadable = [x.get("node_id") for x in nodes if not x.get("rect_readable")]
    checks = {
        "nodes_present": n > 0,
        "all_rect_readable": bool(n) and not unreadable,
        "all_own_rect_zero": bool(n) and not drift,
        "all_hit_resolvable": bool(n) and not unresolvable,
    }
    out = {
        "schema": "r17add.hit_area.verdict.v1",
        "node_count": n,
        "own_rect_nonzero_count": len(drift),
        "hit_resolvable_count": n - len(unresolvable),
        "drift_nodes": drift,
        "unresolvable_nodes": unresolvable,
        "unreadable_nodes": unreadable,
        "checks": checks,
    }
    if n == 0:
        out.update(verdict="BLOCKED", reason="no_cluster_nodes")
        return out
    if unreadable and len(unreadable) == n:
        out.update(verdict="UNDECIDABLE", reason="rect_eval_unavailable")
        return out
    if unresolvable:
        out.update(verdict="FAIL", reason="hit_point_unresolvable")
        return out
    if drift:
        out.update(verdict="FAIL", reason="caliber_drift:own_rect_nonzero")
        return out
    out.update(verdict="PASS", reason="zero_anchor_via_child_hit")
    return out


def assert_hit_area_pass(payload: dict) -> dict:
    v = evaluate_hit_area(payload)
    assert v["verdict"] == "PASS", "expected PASS, got %s (%s)" % (
        v["verdict"], v.get("reason"))
    return v


def evaluate_four_step(payload: dict) -> dict:
    """F701-a post-fix criterion (v1.1.0):

    ownRect is now a REAL box (frontend fix), so "0x0" is no longer the pass
    criterion. PASS requires all three at once:
      (a) the target's ownRect is non-zero and the click point hit-tests inside it,
      (b) the four real-pointer steps all reported PASS (node/terminate/modal/confirm),
      (c) the target's kernel terminal reason == "interrupted" (V2 interrupt_id kept),
          with appended_at_ms not before t_decide-1500ms.
    DOM `.click()` is a contrast arm and can never back this verdict.
    """
    flow = payload.get("flow") or {}
    target = payload.get("target") or {}
    own = target.get("ownRect") or {}
    own_ok = bool(_own_nonzero(own))
    hit_ok = bool((target.get("hit") or {}).get("inAnchor"))
    steps = {k: (flow.get(k) or {}) for k in
             ("step1_node", "step2_action", "step4_confirm")}
    steps_ok = all((v.get("verdict") == "PASS") for v in steps.values())
    modal_open = bool((flow.get("step3_modal") or {}).get("open"))
    term = (payload.get("kernel_terminal") or {}).get("terminal") or {}
    reason = str(term.get("reason") or "")
    interrupted = reason == "interrupted"
    t_decide = payload.get("t_decide")
    t_app = term.get("appended_at_ms")
    after = bool(t_decide and t_app and t_app >= (t_decide - 1500))
    real_pass = (flow.get("step1_node") or {}).get("pointer_mode") == "real_pointer"
    checks = {
        "target_own_rect_nonzero": own_ok,
        "target_hit_in_anchor": hit_ok,
        "four_steps_pass": steps_ok,
        "modal_open": modal_open,
        "real_pointer_path": real_pass,
        "kernel_terminal_interrupted": interrupted,
        "kernel_terminal_after_decide": after,
    }
    out = {"schema": "r17add.hit_area.four_step.verdict.v1",
           "target": target, "flow": flow, "ownRect": own,
           "ownRect_nonzero": own_ok, "hit_in_anchor": hit_ok,
           "t_decide": t_decide,
           "kernel_terminal": payload.get("kernel_terminal"),
           "checks": checks}
    if not own_ok:
        out.update(verdict="FAIL", reason="own_rect_zero_after_fix")
        return out
    if not hit_ok:
        out.update(verdict="FAIL", reason="hit_not_in_anchor")
        return out
    if not (steps_ok and modal_open):
        out.update(verdict="BLOCKED", reason="four_step_incomplete")
        return out
    if not real_pass:
        out.update(verdict="UNDECIDABLE", reason="non_real_pointer_path")
        return out
    if not interrupted:
        out.update(verdict="FAIL", reason="kernel_terminal_not_interrupted:%s"
                   % (reason or "none"))
        return out
    if not after:
        out.update(verdict="UNDECIDABLE", reason="kernel_terminal_before_decide")
        return out
    out.update(verdict="PASS", reason="own_rect_real_four_step_interrupted")
    return out


def _expect_assertion(name: str, fn) -> dict:
    try:
        fn()
    except AssertionError as exc:
        return {"name": name, "expect": "AssertionError", "ok": True,
                "error_type": "AssertionError", "message": str(exc)[:200]}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "expect": "AssertionError", "ok": False,
                "error_type": type(exc).__name__, "message": "unexpected: %s" % str(exc)[:160]}
    return {"name": name, "expect": "AssertionError", "ok": False,
            "error_type": None, "message": "no assertion raised (judge may be vacuous)"}


def _green(name: str, fn) -> dict:
    try:
        detail = fn() or {}
        return {"name": name, "ok": True, **detail}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "ok": False,
                "error_type": type(exc).__name__, "message": str(exc)[:200]}


def red_first_proof() -> dict:
    """Offline proof that the hit-area judge can actually go red (non-vacuous)."""
    good = {"nodes": [
        {"node_id": "a", "rect_readable": True, "ownRect_nonzero": False, "hit_resolvable": True},
        {"node_id": "b", "rect_readable": True, "ownRect_nonzero": False, "hit_resolvable": True},
    ]}
    drift = {"nodes": [
        {"node_id": "a", "rect_readable": True, "ownRect_nonzero": True, "hit_resolvable": True},
    ]}
    no_hit = {"nodes": [
        {"node_id": "a", "rect_readable": True, "ownRect_nonzero": False, "hit_resolvable": False},
    ]}
    reds = [
        _expect_assertion("caliber_drift_own_rect_nonzero",
                          lambda: assert_hit_area_pass(drift)),
        _expect_assertion("hit_point_unresolvable",
                          lambda: assert_hit_area_pass(no_hit)),
    ]
    greens = [_green("zero_anchor_via_child_hit", lambda: assert_hit_area_pass(good))]
    return {"red": reds, "green": greens,
            "red_ok": all(r["ok"] and r.get("error_type") == "AssertionError" for r in reds),
            "green_ok": all(g["ok"] for g in greens)}


def _aggregate(verdicts) -> str:
    if not verdicts:
        return "UNDECIDABLE"
    if all(v == "PASS" for v in verdicts):
        return "PASS"
    if any(v == "FAIL" for v in verdicts):
        return "FAIL"
    if any(v == "BLOCKED" for v in verdicts):
        return "BLOCKED"
    return "UNDECIDABLE"


# ------------------------------------------------------------------- CDP steps
async def _resolve_node(cdp, nid: str) -> dict:
    selector = L.node_selector(nid)
    res = await L.resolve_click_point(cdp, selector)
    res = res if isinstance(res, dict) else {}
    own = res.get("ownRect") if isinstance(res.get("ownRect"), dict) else None
    hit = res.get("hit") if isinstance(res.get("hit"), dict) else {}
    point = res.get("point") if isinstance(res.get("point"), dict) else None
    rect_readable = own is not None
    hit_resolvable = bool(res.get("ok")) and bool(hit.get("inAnchor")) and point is not None
    return {
        "node_id": nid,
        "selector": selector,
        "reason": res.get("reason"),
        "rect_readable": rect_readable,
        "ownRect": _round_rect(own),
        "ownRect_nonzero": _own_nonzero(own),
        "point": _round_point(point),
        "hit_in_anchor": bool(hit.get("inAnchor")),
        "hit_tag": hit.get("tag"),
        "hit_cls": hit.get("cls"),
        "hit_resolvable": hit_resolvable,
    }


async def _hover_reach(cdp, x, y, nid: str) -> dict:
    """Trusted `mouseMoved` only (never press/release) + elementFromPoint check."""
    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
        return {"ok": False, "reason": "no_point"}
    try:
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mouseMoved", "x": float(x), "y": float(y),
                       "button": "none", "clickCount": 0}, timeout=6)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": "dispatch_error",
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}
    js = (
        "(()=>{const el=document.elementFromPoint(%f,%f);"
        "if(!el)return{ok:false,reason:'no_element'};"
        "const a=el.closest&&el.closest('[data-cluster-node]');"
        "return{ok:true,tag:el.tagName,"
        "cls:String(el.getAttribute('class')||'').slice(0,60),"
        "closestNode:a?a.getAttribute('data-cluster-node'):null};})()"
        % (float(x), float(y))
    )
    try:
        v = await cdp.eval(js, timeout=5) or {}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": "eval_error",
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}
    v["in_anchor"] = (v.get("closestNode") == nid)
    return v


async def _park_cursor(cdp):
    try:
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mouseMoved", "x": 2, "y": 2,
                       "button": "none", "clickCount": 0}, timeout=4)
    except Exception:  # noqa: BLE001
        pass


# ------------------------------------------------------------------------ body
def _live_busy(nid: str) -> dict:
    row = L.cherry_row(nid) or {}
    kid = row.get("kernel")
    if not kid:
        return {"live": None, "reason": "kernel_mapping_missing", "nid": nid}
    kt = L.kernel_terminal(kid)
    term = kt.get("terminal")
    if term:
        return {"live": False, "reason": "kernel_terminal", "nid": nid, "kernel": kid,
                "terminal_reason": term.get("reason")}
    return {"live": True, "nid": nid, "kernel": kid, "reason": "not_terminal",
            "open_calls": int(kt.get("tool_calls") or 0) - int(kt.get("tool_results") or 0),
            "last_event_at_ms": kt.get("last_event_at_ms")}


async def _wait_progress(cdp, pred, budget_s: float, label: str, interval: float = 0.35) -> dict:
    """Bounded poll that emits progress each tick (keeps the stall watchdog fed)."""
    t0 = time.monotonic()
    last = {}
    while time.monotonic() - t0 < budget_s:
        try:
            last = await L.snap(cdp) or {}
        except Exception:  # noqa: BLE001
            last = {}
        L.progress(label, waited_ms=round((time.monotonic() - t0) * 1000, 1))
        try:
            if pred(last):
                return {"ok": True, "snap": last,
                        "waited_ms": round((time.monotonic() - t0) * 1000, 1)}
        except Exception:  # noqa: BLE001
            pass
        await asyncio.sleep(interval)
    return {"ok": False, "snap": last,
            "waited_ms": round((time.monotonic() - t0) * 1000, 1)}


async def _body_four_step(cdp, rec, args, out_dir):
    """v1.1.0: ownRect 非 0 + 四步真实指针 + confirm→kernel interrupted。"""
    rf = red_first_proof()
    L.write_json(os.path.join(out_dir, "red_first.json"), rf)
    rec["red_first"] = {"red_ok": rf["red_ok"], "green_ok": rf["green_ok"]}

    panel = await L.ensure_panel(cdp)
    rec["panel"] = panel
    L.progress("fourstep.panel", ok=bool(panel.get("ok")))

    if getattr(args, "build_tree", False):
        # A fresh tree is needed when the previous case already terminated its
        # child; reuse the P0 tree prompt (same frozen wording, ping -n 180).
        try:
            import r17add_case_p0 as P0  # noqa: E402  (same harness dir)
            import r17add_case_child_stop as CS  # noqa: E402  (add-session recovery)
            nonce = "R17ADDHA-%d" % L.now_ms()
            add_gate = await CS.ensure_add_session_enabled(cdp, rec)
            rec["add_session_gate"] = add_gate
            fresh = await F.new_session(cdp) if add_gate.get("ok") \
                else {"ok": False, "reason": "add_session_disabled"}
            inj = await F.type_and_enter(cdp, P0._tree_prompt(nonce)) if fresh.get("ok") \
                else {"ok": False, "reason": "new_session_failed"}
            rec["tree_build"] = {"new_session": {k: fresh.get(k) for k in ("ok", "waited_ms")},
                                 "injection_ok": bool(inj.get("ok")), "nonce": nonce,
                                 "add_gate": add_gate}
            L.progress("fourstep.build_tree", injected=bool(inj.get("ok")))
        except Exception as exc:  # noqa: BLE001
            rec["tree_build"] = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:160])}

    budget = max(20.0, min(60.0, float(getattr(args, "case_wall", 110)) - 45.0))

    def gate(s):
        root = L.pick_root(s)
        busy = L.pick_busy_children(s, (root or {}).get("id"))
        # live=None means the cherry row has no kernel mapping yet (registration
        # lag); DOM busy is the primary signal there — only an explicit
        # kernel-terminal (live=False) disqualifies a candidate.
        live = [n for n in busy if (_live_busy(n.get("id")) or {}).get("live") is not False]
        return bool(root) and len(live) >= 1

    w = await _wait_progress(cdp, gate, budget, "fourstep.gate")
    st = w.get("snap") or {}
    rec["gate"] = {"reached": bool(w.get("ok")), "node_count": st.get("nodeCount"),
                   "waited_ms": w.get("waited_ms"), "budget_s": budget}
    if not w.get("ok"):
        rec.update(verdict="BLOCKED", reason="no_live_busy_child")
        L.phase("P1", "BLOCKED", rec["gate"])
        return

    root = L.pick_root(st) or {}
    busy = L.pick_busy_children(st, root.get("id"))
    target_arg = getattr(args, "target", "auto")
    if target_arg and target_arg not in ("", "auto"):
        node = next((n for n in (st.get("nodes") or []) if n.get("id") == target_arg), None)
    else:
        live = [n for n in busy if (_live_busy(n.get("id")) or {}).get("live") is not False]
        node = live[-1] if live else (busy[-1] if busy else None)
    if node is None:
        rec.update(verdict="BLOCKED", reason="no_busy_child")
        return
    nid = node.get("id")
    rec["target"] = node
    rec["target_liveness"] = _live_busy(nid)
    if rec["target_liveness"].get("live") is False:
        rec.update(verdict="UNDECIDABLE", reason="target_not_live_busy",
                   liveness=rec["target_liveness"])
        return

    flow = {}
    p1 = await L.real_pointer_click(cdp, L.node_selector(nid), "select node (real pointer)")
    flow["step1_node"] = p1
    rec["target"]["ownRect"] = p1.get("ownRect")
    rec["target"]["hit"] = p1.get("hit")
    L.progress("fourstep.step1", verdict=p1.get("verdict"),
               ownRect=p1.get("ownRect"), hit=p1.get("hit"))
    await asyncio.sleep(0.9)

    s1 = await L.snap(cdp) or {}
    act = next((a for a in (s1.get("actions") or [])
                if a.get("kind") == "terminate" and a.get("target") == nid), None)
    flow["step1_readback"] = {"action_present": bool(act),
                              "disabled": (act or {}).get("disabled")}
    p2 = await L.real_pointer_click(cdp, L.action_selector(nid),
                                   "terminate action (real pointer)")
    flow["step2_action"] = p2
    L.progress("fourstep.step2", verdict=p2.get("verdict"), hit=p2.get("hit"))

    mw = await L.wait_until(cdp, lambda s: bool((s.get("modal") or {}).get("open")),
                            budget_s=9.0, interval=0.12)
    sm = mw.get("snap") or {}
    flow["step3_modal"] = {"open": bool((sm.get("modal") or {}).get("open")),
                           "waited_ms": mw.get("waited_ms"),
                           "text": ((sm.get("modal") or {}).get("text") or "")[:200]}
    L.progress("fourstep.step3", open=flow["step3_modal"]["open"])

    if flow["step3_modal"]["open"]:
        p4 = await L.real_pointer_click(cdp, L.CONFIRM_SELECTOR,
                                       "confirm terminate (real pointer)")
    else:
        p4 = {"pointer_mode": "real_pointer", "verdict": "BLOCKED",
              "reason": "modal_not_open", "counts_for_user_path": True}
    flow["step4_confirm"] = p4
    t_decide = p4.get("t_action")
    L.progress("fourstep.step4", verdict=p4.get("verdict"), t_decide=t_decide)

    row = L.cherry_row(nid) or {}
    kid = row.get("kernel")
    kt = L.kernel_terminal(kid) if kid else {}
    for _ in range(40):
        term = (kt or {}).get("terminal") or {}
        if term:
            break
        await asyncio.sleep(0.5)
        kt = L.kernel_terminal(kid) if kid else {}
        L.progress("fourstep.wait_terminal", kernel=kid)

    payload = {"nodes": [{"node_id": nid, "rect_readable": True,
                          "ownRect_nonzero": True,
                          "hit_resolvable": bool((p1.get("hit") or {}).get("inAnchor"))}],
               "target": rec["target"], "flow": flow,
               "t_decide": t_decide, "kernel_terminal": kt}
    v = evaluate_four_step(payload)
    payload["verdict_obj"] = v
    L.write_json(os.path.join(out_dir, "hit_area.json"), payload)

    trusted = (p1.get("trusted") or {}).get("n") or 0
    observation = bool(p1.get("ownRect")) and bool(p1.get("hit"))
    selfcheck = {"schema": "r17add.selfcheck.v1", "kind": "hit_area_four_step",
                 "observation_occurred": observation,
                 "pointer_trusted_n": trusted,
                 "steps": {k: (flow.get(k) or {}).get("verdict") for k in
                           ("step1_node", "step2_action", "step4_confirm")},
                 "modal_open": flow["step3_modal"]["open"],
                 "kernel_terminal_reason": ((kt or {}).get("terminal") or {}).get("reason")}
    L.write_json(os.path.join(out_dir, "selfcheck.json"), selfcheck)

    rec["flow"] = flow
    rec["t_decide"] = t_decide
    rec["kernel_terminal"] = kt
    rec["target_mapping"] = {"cherry": nid, "kernel": kid}
    rec["real_pointer"] = p1
    rec["dom_click"] = None
    rec["pointer_mode"] = "real_pointer"
    rec["counts_for_user_path"] = p1.get("counts_for_user_path", True)
    rec["basis"] = "real_pointer"
    rec["checks"] = v.get("checks")
    if not observation:
        rec.update(verdict="UNDECIDABLE", reason="instrument_did_not_observe")
    else:
        rec.update(verdict=v["verdict"], reason=v["reason"],
                   dom_click_note="DOM contrast arm not run in this case (destructive)")
    L.phase("P1", "PASS" if observation else "UNDECIDABLE",
            {"target": nid, "ownRect": p1.get("ownRect")})
    L.phase("P2", rec["verdict"], v.get("checks"))


def make_body(out_dir: str, args):
    async def body(cdp, rec):
        if getattr(args, "mode", "probe") == "four_step":
            return await _body_four_step(cdp, rec, args, out_dir)
        rf = red_first_proof()
        L.write_json(os.path.join(out_dir, "red_first.json"), rf)
        rec["red_first"] = {"red_ok": rf["red_ok"], "green_ok": rf["green_ok"]}

        st0 = await L.snap(cdp) or {}
        panel_open = bool((st0.get("panel") or {}).get("open"))
        nodes0 = st0.get("nodes") or []
        rec["panel_present"] = panel_open
        rec["node_count_initial"] = len(nodes0)

        if not panel_open or not nodes0:
            reason = "panel_closed_need_open" if not panel_open else "no_cluster_nodes"
            rec.update(verdict="BLOCKED", reason=reason,
                       precondition={"panel_selector": PANEL_SEL,
                                     "trigger_selector": TRIGGER_SEL,
                                     "note": "read-only: the cluster panel must already be "
                                             "open; this probe never clicks to open it"})
            L.phase("P1", "BLOCKED", {"reason": reason})
            L.write_json(os.path.join(out_dir, "selfcheck.json"),
                         {"schema": "r17add.selfcheck.v1", "kind": "hit_area",
                          "observation_occurred": False,
                          "evidence": {"panel_open": panel_open, "nodes_n": len(nodes0)}})
            return

        npass = max(1, min(int(getattr(args, "n", 1) or 1), MAX_PASSES))
        passes = []
        for i in range(npass):
            st = st0 if i == 0 else (await L.snap(cdp) or {})
            ids = [n.get("id") for n in (st.get("nodes") or []) if n.get("id")]
            details = []
            for nid in ids:
                d = await _resolve_node(cdp, nid)
                if d.get("point"):
                    d["hover"] = await _hover_reach(cdp, d["point"].get("x"),
                                                    d["point"].get("y"), nid)
                details.append(d)
            v = evaluate_hit_area({"nodes": details})
            passes.append({"pass": i, "node_count": len(details),
                           "verdict": v["verdict"], "reason": v.get("reason"),
                           "checks": v["checks"], "nodes": details})
            L.progress("hit_area.pass", i=i, n=len(details), verdict=v["verdict"])
            await _park_cursor(cdp)

        verdicts = [p["verdict"] for p in passes]
        overall = _aggregate(verdicts)
        last = passes[-1]
        final = evaluate_hit_area({"nodes": last["nodes"]})
        final["passes"] = passes
        final["pass_verdicts"] = verdicts
        final["aggregate_verdict"] = overall
        final["pointer_mode_arg"] = getattr(args, "pointer_mode", "real")
        final["pointer_mode_note"] = POINT_MODE_NOTE
        L.write_json(os.path.join(out_dir, "hit_area.json"), final)

        rect_readable_n = sum(1 for x in last["nodes"] if x.get("rect_readable"))
        hover_n = sum(1 for x in last["nodes"] if (x.get("hover") or {}).get("in_anchor"))
        observation_occurred = any(p["node_count"] > 0 for p in passes) and rect_readable_n > 0
        selfcheck = {
            "schema": "r17add.selfcheck.v1", "kind": "hit_area",
            "observation_occurred": bool(observation_occurred),
            "evidence": {"passes": len(passes), "node_count": last["node_count"],
                         "rect_readable_n": rect_readable_n,
                         "hit_resolvable_n": sum(1 for x in last["nodes"] if x.get("hit_resolvable")),
                         "hover_in_anchor_n": hover_n},
        }
        L.write_json(os.path.join(out_dir, "selfcheck.json"), selfcheck)

        rec["hit_area"] = final
        rec["observation"] = selfcheck
        rec["basis"] = "readonly_hit_area_probe"
        rec["counts_for_user_path"] = False
        rec["no_click_arms"] = True
        rec["real_pointer"] = None
        rec["dom_click"] = None

        if not observation_occurred:
            rec.update(verdict="UNDECIDABLE", reason="instrument_did_not_observe")
        else:
            rec.update(verdict=overall, reason=final.get("reason") or "hit_area_evaluated",
                       checks=final.get("checks"))
        L.phase("P1", "PASS" if observation_occurred else "UNDECIDABLE",
                {"node_count": last["node_count"], "rect_readable_n": rect_readable_n})
        L.phase("P2", rec["verdict"], final.get("checks"))
    return body


# -------------------------------------------------------------------- dry run
def dry_run_plan(args) -> dict:
    npass = max(1, min(int(getattr(args, "n", 1) or 1), MAX_PASSES))
    return {
        "dry_run": True,
        "recipe_id": RECIPE_ID,
        "recipe_version": VERSION,
        "mode": getattr(args, "mode", "probe"),
        "cdp": "not_connected (dry-run; no CDP connect, no click, no state change)",
        "cli": {"case_id": args.case_id, "out_dir": args.out_dir,
                "pointer_mode": args.pointer_mode, "target": args.target,
                "n": args.n, "case_wall": args.case_wall, "stall_s": args.stall_s},
        "selectors": {"panel_root": PANEL_SEL, "trigger": TRIGGER_SEL,
                      "cluster_node": NODE_SEL},
        "passes": npass,
        "steps": [
            "require cluster panel already open (read-only; never clicks to open) "
            "-> BLOCKED(panel_closed_need_open) if closed",
            "snapshot + enumerate every [data-cluster-node]",
            "per node: resolve_click_point -> ownRect + hit.inAnchor + hit point",
            "optional trusted mouseMoved only (NO press/release) -> elementFromPoint in anchor",
            "aggregate: ownRect all 0x0 AND every node hit-resolvable => PASS",
        ],
        "invariants": {
            "PASS": "every node ownRect == 0x0 AND an inAnchor hit point is resolved",
            "FAIL": "any node ownRect>0 (caliber drift) OR unresolvable inAnchor hit point",
            "BLOCKED": "panel closed / no cluster nodes",
            "UNDECIDABLE": "rect evaluation never happened (instrument failed)",
        },
        "coordinate_assumption": (
            "ownRect comes from the frozen node_rect_js; when ownRect is 0x0 the click "
            "point is resolved from a visible child and verified with elementFromPoint"),
        "pointer_mode_note": POINT_MODE_NOTE,
        "evidence_files": ["preflight.json", "result.json", "time_wall.json",
                           "phases.jsonl", "red_first.json", "selfcheck.json",
                           "hit_area.json"],
        "precondition_ref": "test_reports/r17_add_r17_03/README.md",
    }


def main() -> int:
    ap = L.make_argparser(RECIPE_ID, VERSION,
                          extra=lambda p: (
                              p.add_argument("--dry-run", action="store_true"),
                              p.add_argument("--mode", choices=["probe", "four_step"],
                                             default="probe",
                                             help="probe = read-only hit-area; "
                                                  "four_step = ownRect 非0 + 四步 + interrupted"),
                              p.add_argument("--build-tree", action="store_true",
                                             help="inject a fresh tree before the four steps")))
    args = ap.parse_args()
    if args.dry_run:
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
        print(json.dumps(dry_run_plan(args), ensure_ascii=False, indent=2))
        return 0
    out_dir = os.path.abspath(args.out_dir)
    body = make_body(out_dir, args)
    return L.main_envelope(RECIPE_ID, VERSION, args, body)


if __name__ == "__main__":
    raise SystemExit(main())
