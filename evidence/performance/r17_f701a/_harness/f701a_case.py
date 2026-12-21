# -*- coding: utf-8 -*-
"""F701-a (UI lead) case driver.

Groups
------
diag : root-cause probe for the composer pause button hit-test (real pointer primary,
       DOM click only as contrast). Dumps the hit stack at the pause centre and tries
       a real-pointer click at a hit-tested point inside the pause button.
stop : post-fix verification of the normal-UI stop path (real trusted pointer at the
       pause button centre -> kernel terminal must be interrupted / non-completed).
node : post-fix verification of the cluster-tree hit area (`[data-cluster-node]`
       ownRect non-zero, real pointer at its centre hits the anchor, click bubbles
       with clusterNode == node id).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import traceback

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "r17_ui_falsify", "_harness")
if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)

import r17f_lib as L  # noqa: E402
from r17f_case import p0, latest_session_from_snap  # noqa: E402

WALL = L.CASE_WALL_S


DIAG_JS = r"""
(() => {
  const desc = (el) => {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return {
      tag: el.tagName, cls: String(el.getAttribute('class') || '').slice(0, 110),
      id: el.id || null, role: el.getAttribute('role'),
      rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)],
      pos: cs.position, z: cs.zIndex, pe: cs.pointerEvents, vis: cs.visibility,
      op: cs.opacity, disp: cs.display, bg: cs.backgroundColor,
      text: String(el.childElementCount ? '' : (el.textContent || '')).slice(0, 30),
      outer: (el.outerHTML || '').slice(0, 220)
    };
  };
  const pause = document.querySelector('svg.lucide-circle-pause');
  if (!pause) return {present: false};
  const btn = pause.closest('button') || pause.parentElement;
  const r = btn.getBoundingClientRect();
  const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
  const stack = document.elementsFromPoint(cx, cy).slice(0, 10).map(desc);
  const send = document.querySelector('i.icon-ic_send');
  const sendR = send ? send.getBoundingClientRect() : null;
  const anc = [];
  let p = btn;
  for (let i = 0; i < 9 && p && p !== document.body; i++) { anc.push(desc(p)); p = p.parentElement; }
  const fracs = [[0.5,0.5],[0.2,0.5],[0.8,0.5],[0.5,0.15],[0.5,0.85],[0.15,0.25],[0.85,0.25]];
  const pts = [];
  for (const [fx, fy] of fracs) {
    const x = r.x + r.width * fx, y = r.y + r.height * fy;
    const hit = document.elementFromPoint(x, y);
    pts.push({fx, fy, x: Math.round(x), y: Math.round(y),
              hit: desc(hit),
              inButton: !!(hit && (btn === hit || btn.contains(hit)))});
  }
  return {
    present: true,
    btn: desc(btn),
    btnRect: {x: r.x, y: r.y, w: r.width, h: r.height, cx, cy},
    stack, sendRect: sendR ? {x: sendR.x, y: sendR.y, w: sendR.width, h: sendR.height} : null,
    ancestors: anc, points: pts,
    viewport: {w: innerWidth, h: innerHeight}
  };
})()
"""


async def dump_at_point(cdp, x: float, y: float) -> dict:
    js = r"""
(() => {
  const desc = (el) => {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return {tag: el.tagName, cls: String(el.getAttribute('class') || '').slice(0, 110),
      rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)],
      pos: cs.position, z: cs.zIndex, pe: cs.pointerEvents, outer: (el.outerHTML || '').slice(0, 160)};
  };
  const x = %s, y = %s;
  return {x, y, stack: document.elementsFromPoint(x, y).slice(0, 8).map(desc)};
})()
""" % (json.dumps(x), json.dumps(y))
    return await cdp.eval(js, timeout=6) or {}


async def click_xy(cdp, x: float, y: float) -> dict:
    out = {"type": "real_pointer", "xy": [x, y], "ok": False}
    try:
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mouseMoved", "x": x, "y": y, "button": "none", "clickCount": 0}, timeout=8)
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mousePressed", "x": x, "y": y, "button": "left",
                       "buttons": 1, "clickCount": 1}, timeout=8)
        await cdp.cmd("Input.dispatchMouseEvent",
                      {"type": "mouseReleased", "x": x, "y": y, "button": "left",
                       "buttons": 0, "clickCount": 1}, timeout=8)
        out.update(ok=True, t=round(time.monotonic(), 3))
    except Exception as exc:  # noqa: BLE001
        out.update(reason="dispatch_error", error="%s:%s" % (type(exc).__name__, str(exc)[:160]))
    return out


async def abort_watch(kid: str, seconds: float) -> dict:
    t0 = time.monotonic()
    last = {}
    while time.monotonic() - t0 < seconds:
        last = L.kernel_terminal(kid) if kid else {}
        term = last.get("terminal") or {}
        if term:
            return {"hit": True, "terminal": term, "waited_ms": round((time.monotonic() - t0) * 1000, 1)}
        await asyncio.sleep(0.4)
    return {"hit": False, "terminal": (last.get("terminal") or None),
            "waited_ms": round((time.monotonic() - t0) * 1000, 1)}


async def start_streaming_turn(cdp, rec, n: int) -> tuple[str | None, bool]:
    """Open/find a session, inject a slow prompt, wait until the pause is live."""
    fresh = await L.new_session(cdp)
    rec["new_session"] = {"ok": fresh.get("ok"),
                          "after_selected": fresh.get("after_selected")}
    if not fresh.get("ok"):
        return None, False
    base = await L.snap(cdp)
    nonce = "F701A%d-%d" % (n, L.now_ms())
    rec["nonce"] = nonce
    prompt = ("nonce=%s。立刻真实执行一条 bash 命令：`ping -n 30 127.0.0.1`，"
              "完成后只回 OK-%s。不要解释、不要先回复计划。" % (nonce, nonce))
    t_send = (await L.snap(cdp)).get("now")
    inj = await L.type_and_enter(cdp, prompt)
    rec["injection"] = {k: inj.get(k) for k in ("ok", "before", "after")}
    if not inj.get("ok"):
        return None, False
    ks = None
    for _ in range(30):
        ks = L.kernel_latest_session(int((t_send or L.now_ms()) - 1500))
        if ks:
            break
        await asyncio.sleep(0.3)
    kid = (ks or {}).get("kernel")
    rec["kernel_session"] = {"kernel": kid,
                             "source": "kernel.event.session.created" if ks else None}
    if not kid:
        row = latest_session_from_snap(base)
        kid = (row or {}).get("kernel")
        rec["kernel_session"]["source"] = "agents_db" if kid else None
    t0 = time.monotonic()
    while time.monotonic() - t0 < min(60.0, WALL - 45):
        cur = L.kernel_terminal(kid) if kid else {}
        if (cur.get("assistant_msgs") or 0) > 0:
            break
        await asyncio.sleep(0.4)
    rec["progress_gate"] = {"assistant_started": bool(kid and (L.kernel_terminal(kid).get("assistant_msgs") or 0) > 0)}
    if not rec["progress_gate"]["assistant_started"]:
        return kid, False
    await asyncio.sleep(float(os.environ.get("F701A_A_DELAY", "8")))
    w = await L.wait_until(cdp, lambda s: bool((s.get("pause") or {}).get("present")
                                               and (s.get("pause") or {}).get("enabled") is not False),
                           budget_s=15.0, interval=0.2)
    st = w.get("snap") or {}
    rec["streaming"] = {"seen": bool(w.get("ok")), "waited_ms": w.get("waited_ms"),
                        "pause": st.get("pause")}
    return kid, bool(w.get("ok"))


async def run_diag(cdp, rec, n: int) -> dict:
    kid, ok = await start_streaming_turn(cdp, rec, n)
    if not ok:
        rec.update(verdict="UNDECIDABLE", reason="streaming_not_observed")
        return rec
    geom = await cdp.eval(DIAG_JS, timeout=8) or {}
    rec["pause_geometry"] = geom
    if not geom.get("present"):
        rec.update(verdict="UNDECIDABLE", reason="pause_not_present_at_probe")
        return rec
    await L.ptr_install(cdp)
    cx = float((geom.get("btnRect") or {}).get("cx") or 0)
    cy = float((geom.get("btnRect") or {}).get("cy") or 0)
    # reproduce: real pointer at the pause button centre
    rec["click_centre"] = await click_xy(cdp, cx, cy)
    ev1 = await L.ptr_read(cdp)
    rec["pointer_events_centre"] = ev1
    watch1 = await abort_watch(kid, 7.0)
    rec["centre_abort"] = watch1
    if not watch1.get("hit"):
        pts = [p for p in (geom.get("points") or []) if p.get("inButton")]
        if pts:
            p0_ = pts[0]
            rec["click_inbutton_point"] = await click_xy(cdp, float(p0_["x"]), float(p0_["y"]))
            ev2 = await L.ptr_read(cdp)
            rec["pointer_events_inbutton"] = ev2
            rec["inbutton_abort"] = await abort_watch(kid, 10.0)
    term = (rec.get("centre_abort") or {}).get("terminal") or (rec.get("inbutton_abort") or {}).get("terminal") or {}
    rec["abort_evidence"] = {"terminal_reason": term.get("reason"),
                             "interrupt_id": term.get("interrupt_id")}
    centre_hit_pause = False
    stack = geom.get("stack") or []
    if stack:
        top = stack[0]
        centre_hit_pause = "circle-pause" in json.dumps(top) or "lucide" in json.dumps(top) or (
            top.get("tag") == "BUTTON")
    rec["diagnosis"] = {"centre_top_tag": (stack[0] or {}).get("tag") if stack else None,
                        "centre_hit_pause": centre_hit_pause,
                        "cover": (stack[0] if stack else None)}
    if rec["centre_abort"].get("hit"):
        rec.update(verdict="PASS", reason="centre_click_aborted(latent)")
    else:
        rec.update(verdict="FAIL", reason="centre_click_not_abort")
    return rec


async def run_stop(cdp, rec, n: int) -> dict:
    kid, ok = await start_streaming_turn(cdp, rec, n)
    if not ok:
        rec.update(verdict="UNDECIDABLE", reason="streaming_not_observed")
        return rec
    await L.ptr_install(cdp)
    clk = await L.click_real(cdp, "svg.lucide-circle-pause", "composer pause (real pointer)")
    ev = await L.ptr_read(cdp)
    rec["stop_click"] = clk
    rec["pointer_events"] = ev
    trusted = [e for e in (ev.get("items") or []) if e.get("isTrusted")]
    rec["pointer_trusted_n"] = len(trusted)
    watch = await abort_watch(kid, 20.0)
    rec["stop_effect"] = {"real_pointer_terminal": watch}
    term = watch.get("terminal") or {}
    inter = term.get("interrupt_id")
    reason = str(term.get("reason") or "")
    aborted = bool(watch.get("hit")) and (bool(inter) or reason not in ("", "completed"))
    rec["abort_evidence"] = {"real_pointer_abort": aborted, "terminal_reason": reason, "interrupt_id": inter}
    if not (clk.get("ok") and len(trusted) >= 1):
        rec.update(verdict="UNDECIDABLE", reason="pointer_trusted_evidence_missing")
    elif aborted:
        rec.update(verdict="PASS", reason="normal_ui_stop_effective")
    else:
        rec.update(verdict="FAIL", reason="stop_not_effective:%s" % (reason or "no_terminal"))
    return rec


NODE_JS = r"""
((id) => {
  let el = null;
  if (id) el = document.querySelector('[data-cluster-node="' + id + '"]');
  if (!el) el = document.querySelector('[data-cluster-node]');
  if (!el) return {ok: false, reason: 'no_cluster_node'};
  const r = el.getBoundingClientRect();
  const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
  const hit = document.elementFromPoint(cx, cy);
  const desc = (n) => n ? {tag: n.tagName, cls: String(n.getAttribute('class') || '').slice(0, 80)} : null;
  return {
    ok: true,
    id: el.getAttribute('data-cluster-node'),
    ownRect: {x: r.x, y: r.y, w: r.width, h: r.height, cx, cy},
    zero: !(r.width > 0 && r.height > 0),
    hit: desc(hit),
    hitInAnchor: !!(hit && (hit === el || el.contains(hit))),
    count: document.querySelectorAll('[data-cluster-node]').length
  };
})
"""


async def run_node(cdp, rec, target: str, click_dom: bool) -> dict:
    st = await L.snap(cdp)
    rec["snapshot_nodes"] = st.get("nodeCount")
    js = NODE_JS + "(%s)" % json.dumps(target or "")
    g = await cdp.eval(js, timeout=8) or {}
    rec["anchor"] = g
    if not g.get("ok"):
        rec.update(verdict="BLOCKED", reason="no_cluster_node_on_page")
        return rec
    if g.get("zero") or not g.get("hitInAnchor"):
        rec.update(verdict="FAIL", reason="anchor_not_hittable")
        return rec
    await L.ptr_install(cdp)
    cx = float((g.get("ownRect") or {}).get("cx") or 0)
    cy = float((g.get("ownRect") or {}).get("cy") or 0)
    rec["click"] = await click_xy(cdp, cx, cy) if not click_dom else await L.click_dom(
        cdp, '[data-cluster-node="%s"]' % g.get("id"), "node (DOM contrast)")
    ev = await L.ptr_read(cdp)
    rec["pointer_events"] = ev
    items = ev.get("items") or []
    trusted = [e for e in items if e.get("isTrusted")]
    rec["pointer_trusted_n"] = len(trusted)
    bubbled = [e for e in items if e.get("clusterNode") == g.get("id")]
    rec["bubbled_to_anchor"] = bubbled
    # step-1 reachability of the four-step flow: selecting the node must surface the
    # terminate action in the detail card (same selector the R17 B flow used).
    rec["terminate_action_n"] = await cdp.eval(
        "(() => document.querySelectorAll('[data-cluster-action=\"terminate\"]').length)()", timeout=6)
    rec["selected_n"] = await cdp.eval(
        "(() => document.querySelectorAll('[data-cluster-node][data-selected=\"1\"]').length)()", timeout=6)
    if click_dom:
        rec.update(verdict="UNDECIDABLE", reason="dom_click_contrast_only")
    elif len(trusted) >= 1 and bubbled:
        rec.update(verdict="PASS", reason="anchor_real_pointer_hit")
    elif len(trusted) >= 1:
        rec.update(verdict="FAIL", reason="click_did_not_bubble_to_anchor")
    else:
        rec.update(verdict="UNDECIDABLE", reason="no_trusted_pointer_event")
    return rec


BUSY_STATES = ("running", "busy", "writing", "working", "streaming")


def node_selector(node_id: str) -> str:
    return '[data-cluster-node="%s"]' % node_id


def action_selector(node_id: str, kind: str = "terminate") -> str:
    return '[data-cluster-action="%s"][data-cluster-action-target="%s"]' % (kind, node_id)


async def run_four(cdp, rec, n: int) -> dict:
    """Four-step flow re-verification with the NEW anchor ownRect path.

    Builds a live tree with a long-running child (`ping -n 120`), then:
      step1 real pointer at the BUSY node anchor's own-rect centre (no child fallback)
      step2 real pointer on [data-cluster-action=terminate][target=id]
      step3 termination modal opens
      step4 real pointer on [data-terminate-entry=true]
      terminal: kernel session.terminal appended after decide
    """
    fresh = await L.new_session(cdp)
    rec["new_session"] = {"ok": fresh.get("ok"), "after_selected": fresh.get("after_selected")}
    if not fresh.get("ok"):
        rec.update(verdict="BLOCKED", reason="new_session_failed")
        return rec
    nonce = "F701A4-%d-%d" % (n, L.now_ms())
    rec["nonce"] = nonce
    prompt = (
        "nonce=%s。立刻用 task 工具（subagent_type=general）并行发起 2 个子任务；"
        "每个子任务的 prompt 原文为：执行 bash: `ping -n 120 127.0.0.1`，完成后只回 OK-C$I-%s。"
        "不要自己执行 bash，不要先解释计划，不要串行等待一个再发下一个。" % (nonce, nonce)
    )
    inj = await L.type_and_enter(cdp, prompt)
    rec["injection"] = {k: inj.get(k) for k in ("ok", "before", "after")}
    if not inj.get("ok"):
        rec.update(verdict="UNDECIDABLE", reason="prompt_injection_failed")
        return rec
    busy = None
    root_id = None
    t0 = time.monotonic()
    while time.monotonic() - t0 < 75:
        st = await L.snap(cdp)
        nodes = st.get("nodes") or []
        root = next((x for x in nodes
                     if x.get("role") == "root" or x.get("solver") == "true"
                     or str(x.get("depth")) == "0"), None)
        root_id = (root or {}).get("id")
        cand = [x for x in nodes
                if x.get("id") and x.get("id") != root_id
                and str(x.get("terminated")).lower() != "true"
                and (str(x.get("state") or "").lower() in BUSY_STATES
                     or str(x.get("activity") or "").lower() in BUSY_STATES)]
        rec["node_probe"] = {"n": len(nodes), "root": root_id,
                             "waited_ms": round((time.monotonic() - t0) * 1000, 1),
                             "states": [(x.get("id"), x.get("role"), x.get("depth"),
                                         x.get("state"), x.get("activity")) for x in nodes][:8]}
        if root_id and cand:
            busy = cand[0]
            break
        await asyncio.sleep(0.8)
    if not busy:
        rec.update(verdict="BLOCKED", reason="no_busy_child")
        return rec
    nid = busy["id"]
    rec["target"] = busy
    st = await L.snap(cdp)
    if not (st.get("panel") or {}).get("open"):
        rec["panel_open"] = await L.click_real(cdp, "[data-cluster-tree-trigger]", "open cluster panel")
        await L.wait_until(cdp, lambda s: bool((s.get("panel") or {}).get("open")), budget_s=12.0)
    await L.ptr_install(cdp)
    flow = {}
    g = await cdp.eval(NODE_JS + "(%s)" % json.dumps(nid), timeout=8) or {}
    flow["step1_anchor"] = {"ownRect": g.get("ownRect"), "zero": g.get("zero"),
                            "hit": g.get("hit"), "hitInAnchor": g.get("hitInAnchor")}
    if not (g.get("ok") and not g.get("zero") and g.get("hitInAnchor")):
        rec["flow"] = flow
        rec.update(verdict="FAIL", reason="anchor_not_hittable")
        return rec
    cx = float((g.get("ownRect") or {}).get("cx") or 0)
    cy = float((g.get("ownRect") or {}).get("cy") or 0)
    flow["step1_click"] = await click_xy(cdp, cx, cy)
    await asyncio.sleep(0.9)
    s1 = await L.snap(cdp)
    card_el = next((c for c in (s1.get("cards") or []) if c.get("id") == nid), None)
    act = next((a for a in (s1.get("actions") or [])
                if a.get("kind") == "terminate" and a.get("target") == nid), None)
    flow["step1_readback"] = {"card": bool(card_el), "action": bool(act),
                              "action_disabled": (act or {}).get("disabled")}
    flow["step1_ok"] = bool(card_el or act)
    if act:
        flow["step2_action"] = await L.click_real(cdp, action_selector(nid), "terminate (real pointer)")
    else:
        flow["step2_action"] = {"ok": False, "reason": "terminate_action_absent"}
    mw = await L.wait_until(cdp, lambda s: bool((s.get("modal") or {}).get("open")),
                            budget_s=9.0, interval=0.12)
    s2 = mw.get("snap") or {}
    flow["step3_modal"] = {"open": bool((s2.get("modal") or {}).get("open")),
                           "text": (s2.get("modal") or {}).get("text")}
    if (s2.get("modal") or {}).get("open"):
        flow["step4_confirm"] = await L.click_real(cdp, '[data-terminate-entry="true"]', "confirm (real pointer)")
    else:
        flow["step4_confirm"] = {"ok": False, "reason": "modal_not_open"}
    t_decide = (flow["step4_confirm"] or {}).get("t_after")
    ev = await L.ptr_read(cdp)
    rec["pointer_events"] = ev
    trusted = [e for e in (ev.get("items") or []) if e.get("isTrusted")]
    rec["pointer_trusted_n"] = len(trusted)
    row = L.cherry_row(nid)
    kid = (row or {}).get("kernel")
    rec["target_mapping"] = {"cherry": nid, "kernel": kid}

    def term_gate(s):
        n2 = next((x for x in (s.get("nodes") or []) if x.get("id") == nid), None)
        if n2 and str(n2.get("terminated")).lower() == "true":
            return True
        return bool((s.get("detail") or {}).get("termination"))

    tw = await L.wait_until(cdp, term_gate, budget_s=20.0, interval=0.2)
    kt = L.kernel_terminal(kid) if kid else {}
    term = kt.get("terminal") or {}
    rec["termination"] = {
        "dom_terminated": bool(tw.get("ok")),
        "kernel_terminal": term or None,
        "kernel_terminal_after_decide": bool(term.get("appended_at_ms") and t_decide
                                            and term.get("appended_at_ms") >= t_decide - 1500)
    }
    rec["flow"] = flow
    steps_ok = bool(flow.get("step1_ok") and (flow.get("step2_action") or {}).get("ok")
                    and (flow.get("step3_modal") or {}).get("open")
                    and (flow.get("step4_confirm") or {}).get("ok"))
    if not steps_ok:
        rec.update(verdict="BLOCKED", reason="flow_step_missing")
    elif not rec["termination"]["kernel_terminal_after_decide"]:
        rec.update(verdict="UNDECIDABLE", reason="kernel_terminal_not_observed")
    elif len(trusted) < 1:
        rec.update(verdict="UNDECIDABLE", reason="pointer_trusted_evidence_missing")
    else:
        rec.update(verdict="PASS", reason="four_steps_live_anchor_ownrect")
    return rec


async def _hb():
    while True:
        try:
            L.progress("hb")
        except Exception:  # noqa: BLE001
            pass
        await asyncio.sleep(5)


async def _run(args, rec):
    asyncio.create_task(_hb())
    async with L.C.Cdp() as cdp:
        pf = await p0(cdp, args.group, args.case_id)
        rec["preflight"] = pf
        L.phase("P0", "PASS" if pf.get("ok") else "BLOCKED", pf.get("checks"))
        if not pf.get("ok"):
            failed = [k for k, v in (pf.get("checks") or {}).items() if not v]
            rec.update(verdict="BLOCKED", reason="preflight:" + ",".join(failed))
            return rec
        if args.group == "diag":
            await run_diag(cdp, rec, args.n)
        elif args.group == "stop":
            await run_stop(cdp, rec, args.n)
        elif args.group == "node":
            await run_node(cdp, rec, args.target, args.dom_click)
        elif args.group == "four":
            await run_four(cdp, rec, args.n)
        else:
            rec.update(verdict="UNDECIDABLE", reason="unknown_group")
        return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", required=True, choices=["diag", "stop", "node", "four"])
    ap.add_argument("--case-id", default="f701a")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--target", default="")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--dom-click", action="store_true")
    args = ap.parse_args()
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    os.environ.setdefault("R17F_EVIDENCE_DIR", out_dir)
    rec = {"schema": "f701a.ui_case.v1", "case_id": args.case_id, "group": args.group,
           "pointer_mode": "dom" if args.dom_click else "real",
           "recipe": {"recipe_id": "f701a_ui_fix", "version": "1.0.0", "gate": "warn",
                      "note": "diagnostic/verification for F701-a; real pointer primary, "
                              "DOM click contrast only; recipe_unknown recorded"},
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "verdict": None, "reason": ""}
    try:
        asyncio.run(_run(args, rec))
    except Exception:  # noqa: BLE001
        rec["exception"] = traceback.format_exc()[-4000:]
        if not rec.get("verdict"):
            rec.update(verdict="UNDECIDABLE", reason="exception")
    out = os.path.join(out_dir, "case_result.json")
    L.write_json(out, rec)
    env_path = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if env_path and os.path.abspath(env_path) != os.path.abspath(out):
        L.write_json(env_path, rec)
    print(json.dumps({"case_id": rec.get("case_id"), "group": rec.get("group"),
                      "verdict": rec.get("verdict"), "reason": rec.get("reason")}))


if __name__ == "__main__":
    main()
