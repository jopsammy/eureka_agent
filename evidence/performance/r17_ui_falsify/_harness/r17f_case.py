# -*- coding: utf-8 -*-
"""R17-UI-FALSIFY case driver (MDLT channel B, diagnostic / falsification).

Groups:
  setup : inject the 3-child tree prompt, freeze the tree identity (root + busy children)
  A     : normal UI (no cluster-tree ops): send prompt -> streaming -> real-pointer stop
  B     : cluster-tree full flow: real pointer node -> terminate -> modal -> confirm
  C     : root / node detail read face (read-failure attribution across 5 layers)
  D     : one terminal event across kernel / bridge / agents.db / renderer-DOM

Primary path is trusted CDP pointer (Input.dispatchMouseEvent); DOM .click() is a
contrast arm only. No product / kernel / bridge / start_dev writes.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r17f_lib as L  # noqa: E402

STATE_DIR = os.path.join(L.OUTROOT, "_state")
TREE_STATE = os.path.join(STATE_DIR, "tree_state.json")
MACH = r"D:\eureka_agent\.opencode\skills\mdlt-machinery\scripts"
if MACH not in sys.path:
    sys.path.insert(0, MACH)

WALL = float(os.environ.get("R17F_CASE_WALL", "110"))
TERMINAL_STATES = ("terminated", "completed", "succeeded", "failed", "cancelled", "canceled", "done")
BUSY_STATES = ("running", "busy", "writing", "working", "streaming")


def load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def provider_gate():
    try:
        import mdlt_lib as M
        cfg = load_json(os.path.join(L.ROOT, "test_reports", "r17", "arms", "clean",
                                     "userData-77", "api-server-config-cache.json")) or {}
        r = M.ensure_provider_binding({"offset": L.OFFSET, "provider": "deepseek",
                                       "api_key": cfg.get("apiKey")})
        b = r.get("binding") or {}
        return {"ok": bool(r.get("ok")), "action": r.get("action"),
                "blocked_code": r.get("blocked_code"),
                "agent_model_bound": b.get("agent_model_bound"),
                "model_id": b.get("model_id"), "l2_source": b.get("l2_source")}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:200])}


def page_url_ok(cdp) -> bool:
    try:
        return str(((cdp.page or {}).get("url")) or "").startswith("http://127.0.0.1:%d" % L.VITE_PORT)
    except Exception:  # noqa: BLE001
        return False


async def ensure_eureka(cdp, rec) -> dict:
    st = await L.snap(cdp)
    m = st.get("madoka") or {}
    out = {"before": {k: m.get(k) for k in ("present", "state", "phase")}, "clicked": False}
    if not m.get("present"):
        out.update(ok=False, reason="madoka_switch_absent")
        return out
    if m.get("state") == "eureka" and m.get("phase") == "idle":
        out.update(ok=True, after=m)
        return out
    c = await L.click_real(cdp, "[data-madoka-switch] [role=switch]", "madoka->eureka")
    out["clicked"] = c
    w = await L.wait_until(cdp, lambda s: (s.get("madoka") or {}).get("state") == "eureka"
                           and (s.get("madoka") or {}).get("phase") == "idle", budget_s=25.0)
    out.update(ok=bool(w.get("ok")), after=(w.get("snap") or {}).get("madoka"),
               waited_ms=w.get("waited_ms"))
    return out


async def ensure_panel(cdp, rec) -> dict:
    st = await L.snap(cdp)
    if (st.get("panel") or {}).get("open"):
        return {"ok": True, "already": True}
    c = await L.click_real(cdp, "[data-cluster-tree-trigger]", "open cluster panel")
    w = await L.wait_until(cdp, lambda s: bool((s.get("panel") or {}).get("open")), budget_s=12.0)
    return {"ok": bool(w.get("ok")), "click": c, "waited_ms": w.get("waited_ms")}


async def p0(cdp, group, case_id) -> dict:
    ports = L.PORTS
    kh = L.kernel_health()
    bh = L.bridge_health()
    prov = provider_gate()
    avail = L.free_mb()
    st = await L.snap(cdp)
    checks = {
        "page_url_ok": page_url_ok(cdp),
        "kernel_healthy": kh.get("code") == 200 and bool(kh.get("healthy") or kh.get("ready")),
        "bridge_up": bh.get("code") == 200 and bh.get("kernelChannel") == "up",
        "bridge_kernel_matches": str(bh.get("kernelBaseUrl") or "").endswith(":%d" % L.KERNEL_PORT),
        "provider_model_bound": bool(prov.get("ok")),
        "model_is_deepseek_flash": "deepseek-flash" in str(prov.get("model_id") or ""),
        "textarea_present": bool((st.get("textarea") or {}).get("present")),
        "textarea_enabled": (st.get("textarea") or {}).get("disabled") is False,
        "avail_ge_6144": avail >= 6144,
        "rss_lt_1024": L.rss_mb() < 1024,
    }
    eur = {"ok": (st.get("madoka") or {}).get("state") == "eureka"}
    if not eur["ok"] and checks["page_url_ok"]:
        eur = await ensure_eureka(cdp, None)
        checks["eureka_state"] = bool(eur.get("ok"))
    else:
        checks["eureka_state"] = bool(eur.get("ok"))
    checks["eureka_idle"] = (eur.get("after") or (st.get("madoka") or {})).get("phase") == "idle"
    blocking = ("page_url_ok", "kernel_healthy", "bridge_up", "provider_model_bound",
                "model_is_deepseek_flash", "textarea_present", "textarea_enabled",
                "eureka_state", "avail_ge_6144", "rss_lt_1024")
    ok = all(bool(checks.get(k)) for k in blocking)
    return {"schema": "r17f.preflight.v1", "group": group, "case_id": case_id,
            "ok": ok, "checks": checks,
            "ports": ports, "kernel": kh, "bridge": {k: bh.get(k) for k in
                                                     ("code", "kernelChannel", "kernelBaseUrl", "pid")},
            "provider": prov, "avail_mb": avail, "rss_mb": L.rss_mb(),
            "madoka": st.get("madoka"), "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}


def build_tree_prompt(nonce: str, ping_n: int = 240) -> str:
    def child(i):
        return ("执行 bash: ping -n %d 127.0.0.1；完成后只回 OK-C%d-%s。"
                % (ping_n, i, nonce))
    parts = [
        "nonce=%s。立刻真实调用 task 工具（subagent_type=general）。禁止只回复计划、禁止解释、禁止自己先执行 bash。\n"
        "第一步：在同一条 assistant 消息里一次性并发发出 3 个 task 调用（c1/c2/c3 的 tool_calls 同时输出，"
        "不要等上一个返回）：\n" % nonce]
    for i in (1, 2, 3):
        parts.append("%d) description=TREE-R17F-C%d-%s, subagent_type=general, prompt 逐字为『%s』\n"
                     % (i, i, nonce, child(i)))
    parts.append(
        "第二步：三个 task 返回后，你必须立刻自己执行一条 bash 命令：`ping -n %d 127.0.0.1`"
        "（真实执行并等待完成，不要跳过）。\n"
        "第三步：该 bash 完成后只回一行 OK-ROOT-%s。"
        % (ping_n, nonce))
    return "".join(parts)


def pick_root(st) -> dict | None:
    for n in st.get("nodes") or []:
        if n.get("role") == "root" or n.get("solver") == "true" or str(n.get("depth")) == "0":
            return n
    return (st.get("nodes") or [None])[0]


def pick_busy_children(st, root_id=None) -> list:
    out = []
    for n in st.get("nodes") or []:
        if root_id and n.get("id") == root_id:
            continue
        state = str(n.get("state") or "").lower()
        act = str(n.get("activity") or "").lower()
        if n.get("terminated") == "true":
            continue
        if state in BUSY_STATES or act in BUSY_STATES:
            out.append(n)
    return out


def node_selector(node_id: str) -> str:
    return '[data-cluster-node="%s"]' % node_id


def render_selector(node_id: str) -> str:
    return '[data-cluster-render-node="%s"]' % node_id


def action_selector(node_id: str, kind: str = "terminate") -> str:
    return '[data-cluster-action="%s"][data-cluster-action-target="%s"]' % (kind, node_id)


async def click_node_real(cdp, node_id, note):
    c = await L.click_node_real(cdp, node_id, note)
    return c


# ------------------------------------------------------------------ setup
async def run_setup(cdp, rec) -> dict:
    fresh = await L.new_session(cdp)
    rec["new_session"] = fresh
    if not fresh.get("ok"):
        rec.update(verdict="BLOCKED", reason="new_session_failed")
        return rec
    nonce = "R17F-%d" % L.now_ms()
    prompt = build_tree_prompt(nonce)
    rec["nonce"] = nonce
    before = await L.snap(cdp)
    root_before = pick_root(before) or {}
    t_send = before.get("now")
    inj = await L.type_and_enter(cdp, prompt)
    rec["injection"] = inj
    if not inj.get("ok"):
        rec.update(verdict="UNDECIDABLE", reason="prompt_injection_failed")
        return rec

    def gate(s):
        root = pick_root(s)
        busy = pick_busy_children(s, (root or {}).get("id"))
        return bool(root) and len(busy) >= 1

    w = await L.wait_until(cdp, gate, budget_s=min(92.0, WALL - 12), interval=0.35)
    st = w.get("snap") or {}
    root = pick_root(st) or {}
    busy = pick_busy_children(st, root.get("id"))
    # resolve cherry -> kernel
    root_cherry = root.get("id") or ((st.get("selectedSidebar") or [""])[0].replace("session-item-", ""))
    row = L.cherry_row(root_cherry) if root_cherry else None
    first = L.kernel_first_session(int((t_send or L.now_ms()) - 3000))
    root_kernel = (first or {}).get("kernel") or (row or {}).get("kernel")
    tree = {
        "nonce": nonce, "t_send": t_send, "root_cherry": root_cherry,
        "root_kernel": root_kernel,
        "root": root,
        "nodes": st.get("nodes") or [],
        "busy_ids": [n.get("id") for n in busy],
        "gate_waited_ms": w.get("waited_ms"),
        "kernel_counts_at_setup": {k: (L.kernel_terminal(root_kernel) or {}).get(k)
                                   for k in ("session_created", "user_msgs", "assistant_msgs")},
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    os.makedirs(STATE_DIR, exist_ok=True)
    L.write_json(TREE_STATE, tree)
    rec["tree"] = tree
    rec["gate"] = {"reached": bool(w.get("ok")), "node_count": st.get("nodeCount"),
                   "busy_n": len(busy), "waited_ms": w.get("waited_ms")}
    if not w.get("ok"):
        rec.update(verdict="FAIL" if busy or (st.get("nodeCount") or 0) > 0 else "UNDECIDABLE",
                   reason="tree_gate_not_reached")
        return rec
    rec.update(verdict="PASS", reason="tree_ready")
    return rec


# ------------------------------------------------------------------ A
def latest_session_from_snap(st) -> dict | None:
    ids = st.get("selectedSidebar") or []
    for tid in ids:
        if isinstance(tid, str) and tid.startswith("session-item-"):
            cherry = tid[len("session-item-"):]
            row = L.cherry_row(cherry)
            if row:
                return row
    return None


async def run_a(cdp, rec, n: int) -> dict:
    fresh = await L.new_session(cdp)
    rec["new_session"] = fresh
    if not fresh.get("ok"):
        rec.update(verdict="BLOCKED", reason="new_session_failed")
        return rec
    base = await L.snap(cdp)
    row = latest_session_from_snap(base)
    if not row:
        newest = L.newest_cherry_row(L.now_ms() - 3600_000)
        row = newest
    rec["session_before"] = row
    base_body_len = int(base.get("bodyLen") or 0)

    nonce = "R17FA%d-%d" % (n, L.now_ms())
    prompt = ("nonce=%s。立刻真实执行一条 bash 命令：`ping -n 30 127.0.0.1`，"
              "完成后只回 OK-A-%s。不要解释、不要先回复计划。" % (nonce, nonce))
    rec["nonce"] = nonce
    t_send = (await L.snap(cdp)).get("now")
    inj = await L.type_and_enter(cdp, prompt)
    rec["injection"] = {k: inj.get(k) for k in ("ok", "before", "after")}
    if not inj.get("ok"):
        rec.update(verdict="UNDECIDABLE", reason="prompt_injection_failed")
        return rec

    # kernel session for THIS turn: the newest session.created after send (truth DB)
    ks = None
    for _ in range(30):
        ks = L.kernel_latest_session(int((t_send or L.now_ms()) - 1500))
        if ks:
            break
        await asyncio.sleep(0.3)
    kid = (ks or {}).get("kernel")
    if not kid and row:
        kid = row.get("kernel")
    rec["kernel_session"] = {"kernel": kid, "created_at_ms": (ks or {}).get("created_at_ms"),
                             "source": "kernel.event.session.created" if ks else "agents_db"}
    before = L.kernel_terminal(kid) if kid else {"user_msgs": 0}

    # Wait for the model to actually start answering (kernel `message.assistant` event),
    # NOT just for a rendered pause during the pre-token "preparing" phase — abort is
    # ignored there (observed on dev-77 2026-11-21: click at t+1s left the pause on).
    gate_start = time.monotonic()
    gate_budget = min(70.0, WALL - 30)
    progressed = False
    tool_started = False
    while time.monotonic() - gate_start < gate_budget:
        cur = L.kernel_terminal(kid) if kid else {"assistant_msgs": 0, "tool_calls": 0}
        if (cur.get("assistant_msgs") or 0) > 0:
            progressed = True
            break
        if (cur.get("tool_calls") or 0) > 0:
            tool_started = True
            break
        await asyncio.sleep(0.4)
    # fixed mid-response window: the provider stream / tool burst makes event-based gating
    # ambiguous; a fixed 10s post-first-assistant window is the reproducible stop point.
    if progressed and not tool_started:
        await asyncio.sleep(float(os.environ.get("R17F_A_DELAY", "10")))
        cur = L.kernel_terminal(kid) if kid else {}
        tool_started = (cur.get("tool_calls") or 0) > 0
    rec["progress_gate"] = {"assistant_started": progressed, "tool_started": tool_started,
                            "waited_ms": round((time.monotonic() - gate_start) * 1000, 1)}
    w = await L.wait_until(cdp, lambda s: bool((s.get("pause") or {}).get("present")
                                               and (s.get("pause") or {}).get("enabled") is not False),
                           budget_s=15.0, interval=0.2)
    st_stream = w.get("snap") or {}
    rec["streaming"] = {"seen": bool(w.get("ok") and progressed), "waited_ms": w.get("waited_ms"),
                        "pause": st_stream.get("pause"),
                        "textarea": st_stream.get("textarea")}
    after_inj = L.kernel_terminal(kid) if kid else {"user_msgs": 0}
    rec["kernel_after_send"] = {k: after_inj.get(k) for k in
                                ("user_msgs", "assistant_msgs", "session_created", "last_event_at_ms")}
    rec["injection_verified"] = bool(kid) and (
        (after_inj.get("user_msgs") or 0) > 0
        or (after_inj.get("last_event_at_ms") or 0) >= (t_send or 0))
    if not w.get("ok"):
        rec.update(verdict=("FAIL" if rec["injection_verified"] else "UNDECIDABLE"),
                   reason="streaming_not_observed")
        return rec

    await L.ptr_install(cdp)
    clk = await L.click_real(cdp, "svg.lucide-circle-pause", "composer pause (real pointer)")
    ev = await L.ptr_read(cdp)
    rec["stop_click"] = clk
    rec["pointer_events"] = ev
    trusted = [e for e in (ev.get("items") or []) if e.get("isTrusted")]
    rec["pointer_trusted_n"] = len(trusted)
    t_stop = clk.get("t_after")
    # strict stop semantics: PAUSE-MUST-DISAPPEAR is not enough (a turn can finish on its own).
    # Abort evidence = a kernel `session.terminal` whose interrupt_id is set, or whose reason
    # is not `completed`, appended after the click.
    async def abort_watch(seconds: float):
        t0 = time.monotonic()
        last = {}
        while time.monotonic() - t0 < seconds:
            last = L.kernel_terminal(kid) if kid else {}
            term = last.get("terminal") or {}
            if term and (term.get("appended_at_ms") or 0) >= (t_stop or 0) - 1500:
                return {"hit": True, "terminal": term, "waited_ms": round((time.monotonic() - t0) * 1000, 1)}
            await asyncio.sleep(0.4)
        return {"hit": False, "terminal": (last.get("terminal") or None),
                "waited_ms": round((time.monotonic() - t0) * 1000, 1)}

    real_watch = await abort_watch(float(os.environ.get("R17F_ABORT_WATCH", "26")))
    rec["stop_effect"] = {"real_pointer_terminal": real_watch}
    if not real_watch.get("hit"):
        # contrast arm: does the legacy DOM .click() path abort at all?
        dom = await L.click_dom(cdp, "svg.lucide-circle-pause", "composer pause (DOM contrast)")
        if not (dom.get("dom_click") or {}).get("ok"):
            dom = await cdp.eval(
                "(()=>{const s=document.querySelector('svg.lucide-circle-pause');"
                "const b=s?(s.closest('button')||s.parentElement):null;"
                "if(!b||typeof b.click!=='function')return{ok:false,reason:'no_clickable'};"
                "b.click();return{ok:true,t:performance.timeOrigin+performance.now()};})()", timeout=6)
        rec["stop_dom_contrast_click"] = dom
        dom_watch = await abort_watch(12.0)
        rec["stop_effect"]["dom_click_terminal"] = dom_watch
    term = (real_watch.get("terminal") or {})
    inter = term.get("interrupt_id")
    reason = str(term.get("reason") or "")
    abort_by_pointer = bool(real_watch.get("hit")) and (bool(inter) or (reason not in ("", "completed")))
    rec["abort_evidence"] = {"real_pointer_abort": abort_by_pointer,
                             "terminal_reason": reason, "interrupt_id": inter}
    kt = L.kernel_terminal(kid) if kid else {}
    bs = L.bridge_state(kid) if kid else {}
    rec["kernel_after_stop"] = {"terminal": kt.get("terminal"),
                                "user_msgs": kt.get("user_msgs"),
                                "assistant_msgs": kt.get("assistant_msgs"),
                                "tool_calls": kt.get("tool_calls")}
    rec["bridge_after_stop"] = {"code": bs.get("code"),
                                "state": (bs.get("json") or {}).get("state") if isinstance(bs.get("json"), dict) else None,
                                "terminal": (bs.get("json") or {}).get("terminal") if isinstance(bs.get("json"), dict) else None}
    final = await L.snap(cdp)
    rec["final_dom"] = {"pause": final.get("pause"), "textarea": final.get("textarea"),
                        "detail_error": final.get("detail", {}).get("errorNote"),
                        "bodyHasReadFail": final.get("bodyHasReadFail")}
    if not rec["injection_verified"]:
        rec.update(verdict="UNDECIDABLE", reason="injection_not_verified")
    elif not (clk.get("ok") and len(trusted) >= 1):
        rec.update(verdict="UNDECIDABLE", reason="pointer_trusted_evidence_missing")
    elif abort_by_pointer:
        rec.update(verdict="PASS", reason="normal_ui_stop_effective(interrupt)")
    else:
        rec.update(verdict="FAIL", reason="stop_not_effective:%s" % (reason or "no_terminal"))
    return rec


# ------------------------------------------------------------------ B
async def run_b(cdp, rec, target: str, dom_mode: bool) -> dict:
    tree = load_json(TREE_STATE) or {}
    rec["tree_ref"] = {"root_cherry": tree.get("root_cherry"), "root_kernel": tree.get("root_kernel"),
                       "nonce": tree.get("nonce")}
    panel = await ensure_panel(cdp, rec)
    rec["panel"] = panel
    st = await L.snap(cdp)
    root = pick_root(st) or {}
    rec["root_now"] = root
    if target in ("", "auto"):
        busy = pick_busy_children(st, root.get("id"))
        if not busy:
            rec.update(verdict="BLOCKED", reason="no_busy_child",
                       nodes=st.get("nodes"))
            return rec
        node = busy[-1]
    else:
        node = next((n for n in st.get("nodes") or [] if n.get("id") == target), None)
        if not node:
            rec.update(verdict="BLOCKED", reason="target_node_absent")
            return rec
    nid = node.get("id")
    rec["target"] = node
    rec["busy_at_click"] = str(node.get("state") or "").lower() in BUSY_STATES or \
        str(node.get("activity") or "").lower() in BUSY_STATES
    if not rec["busy_at_click"]:
        rec.update(verdict="FAIL", reason="target_not_busy_at_click")
        return rec

    await L.ptr_install(cdp)
    flow = {}
    # step 1 — node selection
    if dom_mode:
        flow["step1_node"] = await L.click_dom(cdp, node_selector(nid), "select node (DOM)")
    else:
        flow["step1_node"] = await click_node_real(cdp, nid, "select node (real pointer)")
    await asyncio.sleep(0.9)
    s1 = await L.snap(cdp)
    card_el = next((c for c in (s1.get("cards") or []) if c.get("id") == nid), None)
    act = next((a for a in (s1.get("actions") or [])
                if a.get("kind") == "terminate" and a.get("target") == nid), None)
    flow["step1_readback"] = {"card": bool(card_el), "card_mode": (card_el or {}).get("mode"),
                              "action": bool(act), "action_disabled": (act or {}).get("disabled"),
                              "action_blocked": (act or {}).get("blocked")}
    flow["step1_ok"] = bool(card_el or act)

    # step 2 — terminate action
    if dom_mode:
        flow["step2_action"] = await L.click_dom(cdp, action_selector(nid), "terminate (DOM)")
    else:
        flow["step2_action"] = await L.click_real(cdp, action_selector(nid), "terminate (real pointer)")
    modal_w = await L.wait_until(cdp, lambda s: bool((s.get("modal") or {}).get("open")),
                                 budget_s=9.0, interval=0.12)
    s2 = modal_w.get("snap") or {}
    flow["step2_ok"] = bool(flow["step2_action"].get("ok"))
    flow["step3_modal"] = {"open": bool((s2.get("modal") or {}).get("open")),
                           "text": (s2.get("modal") or {}).get("text"),
                           "waited_ms": modal_w.get("waited_ms")}
    # step 4 — confirm
    if (s2.get("modal") or {}).get("open"):
        if dom_mode:
            flow["step4_confirm"] = await L.click_dom(cdp, '[data-terminate-entry="true"]', "confirm (DOM)")
        else:
            flow["step4_confirm"] = await L.click_real(cdp, '[data-terminate-entry="true"]', "confirm (real pointer)")
    else:
        flow["step4_confirm"] = {"ok": False, "reason": "modal_not_open"}
    t_decide = (flow["step4_confirm"] or {}).get("t_after")
    ev = await L.ptr_read(cdp)
    rec["pointer_events"] = ev
    trusted = [e for e in (ev.get("items") or []) if e.get("isTrusted")]
    rec["pointer_trusted_n"] = len(trusted)
    rec["pointer_mode"] = "dom" if dom_mode else "real"

    # terminal read-back: DOM + kernel
    row = L.cherry_row(nid)
    kid = (row or {}).get("kernel")
    def term_gate(s):
        n2 = next((x for x in (s.get("nodes") or []) if x.get("id") == nid), None)
        if n2 and str(n2.get("terminated")).lower() == "true":
            return True
        d = s.get("detail") or {}
        return bool(d.get("termination")) or bool(s.get("modal") is not None and False)
    tw = await L.wait_until(cdp, term_gate, budget_s=20.0, interval=0.2)
    st_after = tw.get("snap") or await L.snap(cdp)
    kt = L.kernel_terminal(kid) if kid else {}
    rec["target_mapping"] = {"cherry": nid, "kernel": kid}
    rec["kernel_terminal"] = kt
    rec["termination"] = {
        "dom_terminated": bool(tw.get("ok")),
        "dom_waited_ms": tw.get("waited_ms"),
        "kernel_terminal": kt.get("terminal"),
        "kernel_terminal_after_decide": bool((kt.get("terminal") or {}).get("appended_at_ms")
                                            and t_decide
                                            and (kt.get("terminal") or {}).get("appended_at_ms") >= t_decide - 1500),
        "bridge_state": L.bridge_state(kid) if kid else None,
    }
    rec["flow"] = flow
    steps_ok = bool(flow.get("step1_ok") and flow.get("step2_ok")
                    and (flow.get("step3_modal") or {}).get("open")
                    and (flow.get("step4_confirm") or {}).get("ok"))
    if not steps_ok:
        rec.update(verdict="BLOCKED", reason="flow_step_missing")
        return rec
    if not rec["termination"]["kernel_terminal_after_decide"]:
        # DOM flipped but kernel truth absent -> UNDECIDABLE (cannot confirm product effect)
        rec.update(verdict="UNDECIDABLE", reason="kernel_terminal_not_observed")
        return rec
    if not dom_mode and len(trusted) < 1:
        rec.update(verdict="UNDECIDABLE", reason="pointer_trusted_evidence_missing")
        return rec
    rec.update(verdict="PASS", reason="four_steps_live_and_terminal_observed")
    return rec


# ------------------------------------------------------------------ C
DEV79 = None


def parse_iso_ms(v):
    if not isinstance(v, str) or not v:
        return None
    s = v.replace("Z", "+00:00")
    try:
        import datetime
        return int(datetime.datetime.fromisoformat(s).timestamp() * 1000)
    except Exception:  # noqa: BLE001
        return None


async def run_c(cdp, rec, target: str) -> dict:
    st0 = await L.snap(cdp)
    if (st0.get("modal") or {}).get("open"):
        await cdp.cmd("Input.dispatchKeyEvent",
                      {"type": "rawKeyDown", "key": "Escape", "code": "Escape",
                       "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27}, timeout=6)
        await cdp.cmd("Input.dispatchKeyEvent",
                      {"type": "keyUp", "key": "Escape", "code": "Escape",
                       "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27}, timeout=6)
        await asyncio.sleep(0.5)
    panel = await ensure_panel(cdp, rec)
    rec["panel"] = panel
    st = await L.snap(cdp)
    root = pick_root(st) or {}
    nodes = st.get("nodes") or []
    if target == "child":
        cand = [n for n in nodes if n.get("id") != root.get("id")]
        node = cand[0] if cand else None
    elif target in ("", "auto", "root"):
        node = root
    else:
        node = next((n for n in nodes if n.get("id") == target), None)
    if not node:
        rec.update(verdict="BLOCKED", reason="target_node_absent", nodes=nodes)
        return rec
    nid = node.get("id")
    rec["target"] = node
    clk = await click_node_real(cdp, nid, "open node detail (real pointer)")
    rec["node_click"] = clk
    if not clk.get("ok"):
        rec.update(verdict="BLOCKED", reason="node_click_failed")
        return rec
    await asyncio.sleep(3.2)
    st2 = await L.snap(cdp)
    detail = st2.get("detail") or {}
    cards = st2.get("cards") or []
    card = next((c for c in cards if c.get("id") == nid), None)
    rec["detail"] = detail
    rec["card"] = card
    rec["dom_text_has_read_fail"] = bool(st2.get("bodyHasReadFail"))

    row = L.cherry_row(nid)
    kid = (row or {}).get("kernel")
    mapping_pointer_empty = bool(row) and not kid
    if not kid:
        tree = load_json(TREE_STATE) or {}
        if tree.get("root_cherry") == nid and tree.get("root_kernel"):
            kid = tree.get("root_kernel")
    kt = L.kernel_terminal(kid) if kid else {}
    bs = L.bridge_state(kid) if kid else {}
    bm = L.bridge_messages(kid) if kid else {}
    kr = L.kernel_runtime_session(kid) if kid else {"code": None, "exists": None}
    rec["layers"] = {
        "agents_db": row,
        "kernel_truth_db": {"session_created": kt.get("session_created"),
                            "user_msgs": kt.get("user_msgs"),
                            "assistant_msgs": kt.get("assistant_msgs"),
                            "terminal": kt.get("terminal"),
                            "last_event_at_ms": kt.get("last_event_at_ms")},
        "kernel_runtime": kr,
        "bridge_state": {"code": bs.get("code"),
                         "state": (bs.get("json") or {}).get("state") if isinstance(bs.get("json"), dict) else None,
                         "terminal": (bs.get("json") or {}).get("terminal") if isinstance(bs.get("json"), dict) else None,
                         "error": bs.get("error"), "body": bs.get("body")},
        "bridge_messages": bm,
        "renderer_dom": {"card_present": bool(card), "card_mode": (card or {}).get("mode"),
                         "error_note": detail.get("errorNote"), "error_text": detail.get("errorText"),
                         "task_empty": detail.get("taskEmpty"), "task_empty_text": detail.get("taskEmptyText"),
                         "out_placeholder_text": detail.get("outPlaceholderText"),
                         "task_text": detail.get("taskText"), "out_text": detail.get("outText"),
                         "node_state": node.get("state"), "node_terminated": node.get("terminated")},
    }
    err = detail.get("errorText") or ""
    read_fail = bool(detail.get("errorNote")) or "读取失败" in (err or "")
    kernel_has_data = bool((kt.get("user_msgs") or 0) > 0 or (kt.get("assistant_msgs") or 0) > 0
                           or (bm.get("n") or 0) > 0)
    rec["read_fail"] = {"shown": read_fail, "text": err,
                        "kernel_has_data": kernel_has_data,
                        "kernel_session_exists": (kt.get("session_created") or 0) > 0,
                        "kernel_runtime_exists": kr.get("exists"),
                        "agents_db_mapping_pointer_empty": mapping_pointer_empty,
                        "kernel_id_basis": "agents.db" if (row or {}).get("kernel") else "tree_state.root_kernel"}
    if read_fail:
        low = err.lower()
        if "mapping-missing" in low:
            if not row:
                cause = "agents.db（无 sessions 行）"
            elif not kid:
                cause = "agents.db（映射指针空）"
            elif not (kt.get("session_created") or 0):
                cause = "核（会话不存在；agents.db 陈旧映射）"
            else:
                cause = "投影/映射（核有会话但映射/读取失败）"
        elif "kernel-unreachable" in low or "fetch-error" in low:
            if kr.get("exists") is False:
                cause = "核（当前核进程无该会话；agents.db 历史映射仍在）→ bridge 404 → UI fetch-error"
            elif not (kt.get("session_created") or 0):
                cause = "核（历史真值也无会话）"
            else:
                cause = "核/桥（fetch 失败）"
        elif "ipc" in low:
            cause = "主进程/UI（IPC）"
        else:
            cause = "不确定（错误文本未分类）"
        rec["root_cause"] = cause
        rec["ui_honest"] = bool(kr.get("exists") is False)
        rec["verdict"] = "FAIL"
        rec["reason"] = "root_detail_read_failure"
        return rec
    rec["root_cause"] = "none（未出现读取失败）"
    rec.update(verdict="PASS", reason="detail_read_ok")
    return rec


# ------------------------------------------------------------------ D
def first(d, *keys):
    if not isinstance(d, dict):
        return None
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return None


async def run_d(cdp, rec, target: str) -> dict:
    tree = load_json(TREE_STATE) or {}
    panel = await ensure_panel(cdp, rec)
    rec["panel"] = panel
    st = await L.snap(cdp)
    nodes = st.get("nodes") or []
    node = None
    if target and target not in ("auto", ""):
        node = next((n for n in nodes if n.get("id") == target), None)
        if node is None:
            w = await L.wait_until(cdp,
                                   lambda s: any(n.get("id") == target for n in (s.get("nodes") or [])),
                                   budget_s=10.0, interval=0.3)
            st = w.get("snap") or st
            nodes = st.get("nodes") or []
            node = next((n for n in nodes if n.get("id") == target), None)
    if node is None:
        term = [n for n in nodes if str(n.get("terminated")).lower() == "true"]
        node = term[-1] if term else None
    if node is None:
        rec.update(verdict="BLOCKED", reason="no_terminated_node", nodes=nodes)
        return rec
    nid = node.get("id")
    row = L.cherry_row(nid)
    kid = (row or {}).get("kernel")
    kt = L.kernel_terminal(kid) if kid else {}
    bs = L.bridge_state(kid) if kid else {}
    bj = bs.get("json") if isinstance(bs.get("json"), dict) else {}
    kstate = L.kernel_state(kid) if kid else {"code": None, "json": None}
    kj = kstate.get("json") if isinstance(kstate.get("json"), dict) else {}
    bterm = bj.get("terminal") if isinstance(bj.get("terminal"), dict) else None
    b_run_start = first(bj, "run_start_seq")
    k_run = kt.get("run_terminal") or {}
    k_term = kt.get("terminal") or {}

    # read the node + card fresh
    await click_node_real(cdp, nid, "open detail for D")
    await asyncio.sleep(1.6)
    st2 = await L.snap(cdp)
    node2 = next((n for n in (st2.get("nodes") or []) if n.get("id") == nid), None) or node
    card = next((c for c in (st2.get("cards") or []) if c.get("id") == nid), None)
    det = st2.get("detail") or {}
    ran = str(node2.get("role") or "")

    bridge_event_id = first(bterm or {}, "eventId", "event_id", "terminal_event_id")
    bridge_terminal_seq = first(bterm or {}, "terminal_seq", "seq")
    bridge_confirmed = parse_iso_ms(first(bterm or {}, "confirmedAt", "confirmed_at"))
    ui_run_id = node2.get("runId")
    ui_term = str(node2.get("terminated")).lower() == "true"
    checks = {
        "kernel_terminal_exists": bool(k_term),
        "kernel_state_200": kstate.get("code") == 200,
        "kernel_state_event_matches": bool(kj.get("terminal_event_id") and k_term.get("event_id")
                                           and str(kj.get("terminal_event_id")) == str(k_term.get("event_id"))),
        "kernel_state_seq_matches": bool(kj.get("seq") is not None and k_term.get("seq") is not None
                                         and int(kj.get("seq")) == int(k_term.get("seq"))),
        "bridge_state_200": bs.get("code") == 200,
        "bridge_terminal_exists": bool(bterm),
        "agents_db_row_exists": bool(row),
        "agents_db_kernel_matches": bool(row and kid and row.get("kernel") == kid),
        "terminal_event_id_equal": bool(bridge_event_id and k_term.get("event_id")
                                        and str(bridge_event_id) == str(k_term.get("event_id"))),
        "terminal_seq_equal": bool(bridge_terminal_seq is not None
                                   and k_term.get("terminal_seq") is not None
                                   and int(bridge_terminal_seq) == int(k_term.get("terminal_seq"))),
        "confirmed_at_within_3s": bool(bridge_confirmed and k_term.get("appended_at_ms")
                                       and abs(int(bridge_confirmed) - int(k_term.get("appended_at_ms"))) <= 3000),
        "run_start_seq_equal": bool(b_run_start is not None and k_run.get("run_start_seq") is not None
                                    and int(b_run_start) == int(k_run.get("run_start_seq"))),
        "ui_node_terminated": bool(ui_term),
        "ui_node_terminal_state": bool(ui_term or str(node2.get("state") or "").lower() in TERMINAL_STATES),
        "ui_run_id_matches_bridge": (str(ui_run_id) == "rs%d" % int(b_run_start))
                                     if (ui_run_id and b_run_start is not None) else None,
        "ui_detail_termination_text": bool(det.get("termination")),
    }
    rec["target"] = {"cherry": nid, "kernel": kid, "role": ran}
    rec["layers"] = {
        "kernel": {"terminal": k_term, "run_terminal": k_run,
                   "session_created": kt.get("session_created"),
                   "user_msgs": kt.get("user_msgs"), "assistant_msgs": kt.get("assistant_msgs")},
        "bridge": {"code": bs.get("code"), "state": bj.get("state"),
                   "terminal": bterm, "run_start_seq": b_run_start,
                   "error": bs.get("error"), "body": bs.get("body")},
        "kernel_direct_state": {"code": kstate.get("code"),
                                "state": kj.get("state"), "seq": kj.get("seq"),
                                "terminal_reason": kj.get("terminal_reason"),
                                "terminal_event_id": kj.get("terminal_event_id"),
                                "run_start_seq": kj.get("run_start_seq"),
                                "updated_at_ms": kj.get("updated_at_ms"),
                                "error": kstate.get("error")},
        "agents_db": row,
        "renderer_dom": {"state": node2.get("state"), "activity": node2.get("activity"),
                         "terminated": node2.get("terminated"), "runId": ui_run_id,
                         "card_present": bool(card), "card_text": (card or {}).get("text"),
                         "termination_text": det.get("termination")},
    }
    rec["checks"] = checks
    critical = ("kernel_terminal_exists", "agents_db_row_exists",
                "agents_db_kernel_matches", "ui_node_terminal_state")
    optional = ("terminal_event_id_equal", "terminal_seq_equal", "confirmed_at_within_3s",
                "run_start_seq_equal")
    if not all(checks.get(k) for k in critical):
        rec["root_cause"] = "层缺失（核真值/agents.db/DOM 之一不可读）"
        rec.update(verdict="UNDECIDABLE", reason="layer_missing")
        return rec
    if not checks.get("bridge_state_200"):
        if checks.get("kernel_state_200"):
            rec["root_cause"] = "核桥适配（核 /session/:id/state=200，桥 /api/session/:id/state 不可用）"
            rec.update(verdict="FAIL", reason="bridge_state_unavailable")
        else:
            rec["root_cause"] = "核（直接 /state 亦不可用；会话可能已随核重启消失）+ 桥"
            rec.update(verdict="UNDECIDABLE", reason="bridge_and_kernel_state_unavailable")
        return rec
    bad = [k for k in optional if checks.get(k) is False]
    if bad:
        if not checks.get("bridge_state_200"):
            rec["root_cause"] = "核桥适配（核 /state 200 可用，桥 /api/session/:id/state 不可用）"
            rec.update(verdict="FAIL", reason="bridge_state_unavailable:" + ",".join(bad))
            return rec
        if any(k in ("terminal_event_id_equal", "terminal_seq_equal", "confirmed_at_within_3s") for k in bad):
            rec["root_cause"] = "核桥适配（terminal 身份/时间不一致）"
        elif "run_start_seq_equal" in bad:
            rec["root_cause"] = "核桥适配（run_start_seq 不一致）"
        else:
            rec["root_cause"] = "不确定"
        rec.update(verdict="FAIL", reason="layer_mismatch:" + ",".join(bad))
        return rec
    if checks.get("ui_run_id_matches_bridge") is False:
        rec["root_cause"] = "UI 投影（runId 与桥 run_start_seq 不一致）"
        rec.update(verdict="FAIL", reason="ui_runid_mismatch")
        return rec
    rec["root_cause"] = "一致（四层适配无失配）"
    rec.update(verdict="PASS", reason="four_layers_consistent")
    return rec


# ------------------------------------------------------------------ main
def finish(args, rec, out_dir):
    rec["wall_s"] = round(rec.pop("_wall", 0.0), 2)
    rec["case_verdict"] = rec.get("verdict")
    path = os.path.join(out_dir, "result.json")
    L.write_json(path, rec)
    env_path = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if env_path:
        try:
            L.write_json(env_path, rec)
        except OSError:
            pass
    verdict = rec.get("verdict")
    print(json.dumps({"case_id": rec.get("case_id"), "group": rec.get("group"),
                      "verdict": verdict, "reason": rec.get("reason"),
                      "root_cause": rec.get("root_cause"),
                      "out": path}, ensure_ascii=False))
    return 0 if verdict == "PASS" else (4 if verdict == "UNDECIDABLE" else 1)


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
        if args.group == "setup":
            await run_setup(cdp, rec)
        elif args.group == "A":
            await run_a(cdp, rec, args.n)
        elif args.group == "B":
            await run_b(cdp, rec, args.target, args.dom_click)
        elif args.group == "C":
            if args.switch_root:
                rec["switch_root"] = await L.select_session(cdp, args.switch_root)
            await run_c(cdp, rec, args.target)
        elif args.group == "D":
            if args.switch_root:
                rec["switch_root"] = await L.select_session(cdp, args.switch_root)
            await run_d(cdp, rec, args.target)
        else:
            rec.update(verdict="UNDECIDABLE", reason="unknown_group")
        return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", required=True,
                    choices=["setup", "A", "B", "C", "D"])
    ap.add_argument("--case-id", default="r17f-case")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--target", default="auto")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--dom-click", action="store_true")
    ap.add_argument("--switch-root", default="")
    args = ap.parse_args()
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    os.environ.setdefault("R17F_EVIDENCE_DIR", out_dir)
    rec = {"schema": "r17f.ui_case.v1", "case_id": args.case_id,
           "group": args.group, "target_arg": args.target,
           "pointer_mode": "dom" if args.dom_click else "real",
           "recipe": {"recipe_id": "r17_ui_falsify", "version": "1.0.0",
                      "gate": "warn",
                      "note": "diagnostic/falsification; no registered KPI recipe covers it; "
                              "structure gate kept, human-visible downgrade recorded"},
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "verdict": None, "reason": ""}
    t0 = time.monotonic()
    try:
        rec = asyncio.run(asyncio.wait_for(_run(args, rec), timeout=WALL))
    except asyncio.TimeoutError:
        rec.update(verdict="UNDECIDABLE", reason="case_wall_exceeded")
    except Exception as exc:  # noqa: BLE001
        rec.update(verdict="UNDECIDABLE",
                   reason="%s:%s" % (type(exc).__name__, str(exc)[:300]),
                   traceback=traceback.format_exc()[-1600:])
    rec["_wall"] = time.monotonic() - t0
    return finish(args, rec, out_dir)


if __name__ == "__main__":
    raise SystemExit(main())
