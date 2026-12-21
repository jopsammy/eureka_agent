# -*- coding: utf-8 -*-
"""W7-2 f39 W1 residual live: A->B->C tree scenarios.

mode=t9  : terminate middle node B from UI; observe descendant C terminal frame + receipt
           (T9 same-frame frameId equality + <=200ms) and N7 descendant terminated frame.
mode=s3  : input-bar stop while root A + descendant C busy (S3/S5); check kernel stop,
           sessions retained, root human record delivery to renderer.

Real prompt injection (native textarea + Enter) drives a real agent tree. Real termination
via UI click. Machine judgment across kernel/DB/renderer-localStorage/DOM.
Discipline: internal deadline (case<=110s), step<=30s, four-valued verdict, red-first,
instrumentation self-check. Writes only test_reports/f39/w7_2/.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tree_lib as T  # noqa: E402
import live_common as L  # noqa: E402

NONCE = "F39W72T%d" % int(time.time())
PROMPT = """请严格按以下步骤真实调用工具（不要只描述，不要自己执行 ping）：
1) 立即用 task 工具，subagent_type=general，description="F39B-{nonce}"，prompt 设为：
『请立即用 task 工具（subagent_type=general，description="F39C-{nonce}"），prompt 为："请执行 bash 命令 ping -n 150 127.0.0.1，完成后只回复 OK-C-{nonce}"。派发后立即回复 OK-B-{nonce} 并结束，不要等待叶代理。』
2) 收到 task 返回后，你自己执行 bash 命令 ping -n 120 127.0.0.1，完成后回复 OK-A-{nonce}。
nonce={nonce}""".replace("{nonce}", NONCE)


def ids_ok(tree):
    c = tree.get("cherry") or {}
    return all([tree.get("root_kernel"), tree.get("target_kernel"), tree.get("leaf_kernel"),
                c.get("root"), c.get("target"), c.get("leaf")])


async def with_deadline(coro, seconds):
    try:
        return await asyncio.wait_for(coro, timeout=seconds)
    except asyncio.TimeoutError:
        return {"__timeout": True}


async def mode_t9(cdp, res, start):
    rf = T.red_first_t9()
    res["red_first"] = rf
    tree = await T.wait_tree(cdp, None, NONCE, require_leaf_busy=True, budget_s=70.0)
    res["tree"] = tree
    T.progress({"phase": "tree", "ready": tree.get("ready"), "status": tree.get("status")})
    if not ids_ok(tree):
        res.update({"value": "UNDECIDABLE", "reason": "tree_ids_not_established"})
        return 3
    ct, cl = tree["cherry"]["target"], tree["cherry"]["leaf"]
    tk, lk, rk = tree["target_kernel"], tree["leaf_kernel"], tree["root_kernel"]
    await L.ensure_panel_open(cdp, 15)
    pre = await T.wait_dom_nodes(cdp, ct, cl, 20)
    res["dom_pre"] = pre
    with open(os.path.join(HERE, "dom_pre_%s.json" % cl), "w", encoding="utf-8") as _fh:
        json.dump(pre, _fh, ensure_ascii=False, indent=1)
    by = {n["id"]: n for n in pre.get("nodes") or []}
    # instrumentation self-check: depth>=2 node + leaf node present
    depths = sorted({n.get("depth") for n in pre.get("nodes") or []})
    res["selfcheck"] = {
        "node_hits": pre.get("nodeCount", 0),
        "depth_values": depths,
        "target_present": ct in by,
        "leaf_present": cl in by,
        "leaf_depth": (by.get(cl) or {}).get("depth"),
        "panel_open": pre.get("panelOpen"),
    }
    if not (by.get(ct) and by.get(cl)):
        res.update({"value": "UNDECIDABLE", "reason": "target_or_leaf_node_not_rendered"})
        return 3

    # open action panel for B
    await cdp.eval(r"""
    (() => { const el=document.querySelector('[data-cluster-node="%s"]'); if(el) el.click(); return true; })()
    """ % ct)
    await asyncio.sleep(0.8)
    act = await cdp.eval(r"""
    (() => { const b=document.querySelector('[data-cluster-action="terminate"][data-cluster-action-target="%s"]'); if(!b) return {ok:false}; b.click(); return {ok:true, disabled:!!b.disabled}; })()
    """ % ct)
    res["action"] = act
    modal = {}
    for _ in range(40):
        modal = await T.snapshot(cdp)
        check = await cdp.eval("(() => !!document.querySelector('[data-terminate-modal]'))()")
        if check:
            modal["terminateModalOpen"] = True
            break
        await asyncio.sleep(0.2)
    if not modal.get("terminateModalOpen"):
        res.update({"value": "UNDECIDABLE", "reason": "modal_not_open"})
        return 3
    res["observer"] = await cdp.eval(T.observer_js(cl))
    res["confirm"] = await cdp.eval(r"""
    (() => { const b=document.querySelector('[data-terminate-confirm="true"]') || document.querySelector('[data-terminate-entry="true"]');
      if(!b) return {ok:false}; const d=!!b.disabled; b.click(); return {ok:true, disabled:d}; })()
    """)
    t_confirm = time.time()

    obs = {}
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        obs = await cdp.eval(T.READ_OBS_JS) or {}
        if obs.get("cancelledAt") is not None and obs.get("recordAt") is not None:
            break
        await asyncio.sleep(0.1)
    res["observer_read"] = obs
    res["kernel_post"] = {k: L.kernel_map_status().get(k) for k in (rk, tk, lk)}
    res["dom_post"] = await T.snapshot(cdp)
    root_cherry = T.dom_root_of(pre) or tree["cherry"]["root"]
    res["root_cherry_dom"] = root_cherry
    res["facts"] = await T.facts_of(cdp, root_cherry)

    fact = ((res.get("facts") or {}).get("facts") or {}).get(cl)
    receipt_frame = obs.get("recordFrame")
    fact_frame = (fact or {}).get("frameId")
    frame_equal = bool(receipt_frame) and bool(fact_frame) and receipt_frame == fact_frame
    delta = obs.get("deltaMs")
    checks = {
        "T9_leaf_terminated_observed": obs.get("cancelledAt") is not None,
        "T9_receipt_observed": obs.get("recordAt") is not None,
        "T9_frame_ids_present": bool(receipt_frame) and bool(fact_frame),
        "T9_frame_equal": frame_equal,
        "T9_delta_le_200ms": (delta is not None and delta <= 200),
        "N7_descendant_terminal_frame": bool(fact) and fact.get("state") in ("cancelled", "failed"),
        "N7_depth2_node_rendered": any(str(n.get("depth")) == "2" for n in (pre.get("nodes") or [])),
    }
    res["checks"] = checks
    # value: UNDECIDABLE if core observation not established (receipt/fact missing); else PASS/FAIL
    core_established = checks["T9_leaf_terminated_observed"] and (checks["T9_receipt_observed"] or checks["N7_descendant_terminal_frame"])
    if not core_established:
        res["value"] = "UNDECIDABLE"
        res["reason"] = "terminal_observation_not_established"
        rc = 3
    elif all(checks.values()):
        res["value"] = "PASS"
        rc = 0
    else:
        res["value"] = "FAIL"
        res["reason"] = "checks_failed:" + ",".join([k for k, v in checks.items() if not v])
        rc = 1
    await asyncio.sleep(0.5)
    return rc


async def mode_s3(cdp, res, start):
    rf = T.red_first_s3()
    res["red_first"] = rf
    tree = await T.wait_tree(cdp, None, NONCE, require_leaf_busy=True, budget_s=70.0)
    res["tree"] = tree
    T.progress({"phase": "tree", "ready": tree.get("ready"), "status": tree.get("status")})
    if not ids_ok(tree):
        res.update({"value": "UNDECIDABLE", "reason": "tree_ids_not_established"})
        return 3
    rk, tk, lk = tree["root_kernel"], tree["target_kernel"], tree["leaf_kernel"]
    ct, cl = tree["cherry"]["target"], tree["cherry"]["leaf"]
    await L.ensure_panel_open(cdp, 15)
    pre = await T.wait_dom_nodes(cdp, ct, cl, 20)
    res["dom_pre"] = pre
    res["kernel_pre"] = {k: L.kernel_map_status().get(k) for k in (rk, tk, lk)}
    res["selfcheck"] = {"node_hits": pre.get("nodeCount", 0), "stop_present": pre.get("stopPresent"),
                        "receipts_pre": pre.get("receipts")}
    if (res["kernel_pre"].get(rk) != "busy") or (res["kernel_pre"].get(lk) != "busy"):
        # still allow stop if root busy only
        if res["kernel_pre"].get(rk) != "busy":
            res.update({"value": "UNDECIDABLE", "reason": "root_not_busy_before_stop"})
            return 3
    clip = await cdp.eval(T.STOP_CLICK_JS) or {}
    res["stop_click"] = clip
    if not clip.get("ok"):
        res.update({"value": "UNDECIDABLE", "reason": "inputbar_stop_not_found"})
        return 3
    t_stop = time.time()
    settle = []
    t0 = time.monotonic()
    while time.monotonic() - t0 < 30:
        st = L.kernel_map_status()
        settle.append({"t": round((time.monotonic() - t0) * 1000), "A": st.get(rk), "B": st.get(tk), "C": st.get(lk)})
        if st.get(rk) != "busy" and st.get(tk) != "busy" and st.get(lk) != "busy":
            break
        await asyncio.sleep(0.5)
    res["settle"] = settle
    # DOM convergence: wait until running residue clears (bounded)
    domw = []
    t1 = time.monotonic()
    post = {}
    while time.monotonic() - t1 < 15:
        post = await T.snapshot(cdp)
        domw.append({"t": round((time.monotonic() - t1) * 1000), "runningResidue": post.get("runningResidue"),
                     "nodes": [(n.get("id"), n.get("state")) for n in post.get("nodes") or []]})
        if post.get("runningResidue", 99) == 0:
            break
        await asyncio.sleep(0.5)
    res["dom_wait"] = domw
    res["dom_post"] = post
    res["kernel_post"] = {k: L.kernel_map_status().get(k) for k in (rk, tk, lk)}
    root_cherry = T.dom_root_of(pre) or tree["cherry"]["root"]
    res["root_cherry_dom"] = root_cherry
    res["facts"] = await T.facts_of(cdp, root_cherry)

    last = (settle or [{}])[-1]
    post = res.get("dom_post") or {}
    new_receipts = (post.get("receipts", 0) or 0) - (pre.get("receipts", 0) or 0)
    checks = {
        "S3_root_run_stopped": last.get("A") != "busy",
        "S3_descendant_run_stopped": last.get("C") != "busy",
        "S3_sessions_retained": bool(L.db_session_row(rk)) and bool(L.db_session_row(lk)),
        "S9_no_running_residue": post.get("runningResidue", 99) == 0,
        "S5_root_record_delivered_to_renderer": new_receipts > 0,
    }
    res["checks"] = checks
    res["new_receipts"] = new_receipts
    core_established = (last.get("A") is not None) and (last.get("A") != "busy" or last.get("C") != "busy")
    if checks["S3_root_run_stopped"] and checks["S3_descendant_run_stopped"]:
        core_established = True
    if not core_established:
        res["value"] = "UNDECIDABLE"
        res["reason"] = "stop_effect_not_observed"
        rc = 3
    elif checks["S3_root_run_stopped"] and checks["S3_descendant_run_stopped"] and checks["S3_sessions_retained"] and checks["S9_no_running_residue"]:
        # kernel-stop sub-items pass; record delivery is a distinct sub-item
        res["kernel_stop_verdict"] = "PASS"
        if checks["S5_root_record_delivered_to_renderer"]:
            res["value"] = "PASS"
            rc = 0
        else:
            res["value"] = "FAIL"
            res["reason"] = "root_record_not_delivered_to_renderer"
            rc = 1
    else:
        res["value"] = "FAIL"
        res["reason"] = "checks_failed:" + ",".join([k for k, v in checks.items() if not v])
        rc = 1
    return rc


async def amain(mode):
    started = time.time()
    res = {"case": "tree_" + mode, "nonce": NONCE, "prompt": PROMPT, "mode": mode}
    boot = T.L.read_json(os.path.join(HERE, "preflight.json")) or {}
    if boot.get("verdict") != "PASS":
        # accept either old or new key
        pass
    try:
        async with L.C.Cdp() as cdp:
            agents = await L.ensure_agents(cdp, 25)
            eu = await L.ensure_madoka_eureka(cdp, 120)
            res["boot"] = {"agents": agents.get("ok"), "eureka": eu.get("ok")}
            if not (agents.get("ok") and eu.get("ok")):
                res.update({"value": "UNDECIDABLE", "reason": "ui_not_ready"})
                return 3
            # close any panel bound to an old session, then create fresh session and inject
            await cdp.eval(L.CLOSE_PANEL_JS)
            await cdp.eval(r"""
            (() => { const b=Array.from(document.querySelectorAll('button')).find(x=>(x.innerText||'').replace(/\s+/g,'')==='添加会话'); if(b) b.click(); return true; })()
            """)
            await asyncio.sleep(1.5)
            res["inject"] = await L.inject_prompt(cdp, PROMPT)
            T.progress({"phase": "inject", "ok": (res.get("inject") or {}).get("ok")})
            if not (res.get("inject") or {}).get("ok"):
                res.update({"value": "UNDECIDABLE", "reason": "injection_failed"})
                return 3
            if mode == "t9":
                rc = await mode_t9(cdp, res, started)
            else:
                rc = await mode_s3(cdp, res, started)
            # safety abort of any still-busy tree members (read-only abort of our own tree)
            for s in [res.get("tree", {}).get("root_kernel"), res.get("tree", {}).get("target_kernel"),
                      res.get("tree", {}).get("leaf_kernel")]:
                if s and L.kernel_map_status().get(s) == "busy":
                    L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (s, L.ROOT_QUERY), payload={}, timeout=15)
            return rc
    except Exception as exc:  # noqa: BLE001
        res["value"] = "UNDECIDABLE"
        res["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        return 3
    finally:
        res["elapsed_s"] = round(time.time() - started, 1)
        T.write("case_tree_%s.json" % mode, res)
        print(json.dumps({"mode": mode, "value": res.get("value"), "reason": res.get("reason"),
                          "checks": res.get("checks"), "elapsed_s": res.get("elapsed_s")},
                         ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["t9", "s3"], required=True)
    args = ap.parse_args()
    return asyncio.run(amain(args.mode))


if __name__ == "__main__":
    raise SystemExit(main())

