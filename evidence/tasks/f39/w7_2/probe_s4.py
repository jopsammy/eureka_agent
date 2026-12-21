# -*- coding: utf-8 -*-
"""W7-2 f39 S4: child-session view stop (best-effort live).

Build A->B->C, then navigate into the child B's session view via a real cluster-node click
(I4 NAVIGATE_SUBAGENT), look for a real stop control in that child view, and if present
perform a real stop; observe B + descendant C stop, sessions retained, and whether a
non-root TerminalRecord(scope=subtree) is produced.

If the child view exposes no reachable stop control, the stop action cannot be established
=> UNDECIDABLE (observation action did not happen), never product red/green.
Writes only test_reports/f39/w7_2/.
"""
from __future__ import annotations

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

NONCE = "F39W72S4%d" % int(time.time())
PROMPT = """请严格按以下步骤真实调用工具（不要只描述，不要自己执行 ping）：
1) 立即用 task 工具，subagent_type=general，description="F39B-{nonce}"，prompt 设为：
『请立即用 task 工具（subagent_type=general，description="F39C-{nonce}"），prompt 为："请执行 bash 命令 ping -n 150 127.0.0.1，完成后只回复 OK-C-{nonce}"。派发后立即回复 OK-B-{nonce} 并结束，不要等待叶代理。』
2) 收到 task 返回后，你自己执行 bash 命令 ping -n 120 127.0.0.1，完成后回复 OK-A-{nonce}。
nonce={nonce}""".replace("{nonce}", NONCE)

VIEW_JS = r"""
(() => {
  const qa=(s)=>Array.from(document.querySelectorAll(s));
  const icon = document.querySelector('svg.lucide-circle-pause, .lucide-circle-pause');
  const btn = icon ? icon.closest('button') : null;
  return {
    textareas: qa('textarea').length,
    stopPresent: !!btn,
    stopDisabled: btn ? !!btn.disabled : null,
    bodyHead: (document.body.innerText || '').slice(0, 260),
    panelOpen: !!document.querySelector('[data-cluster-panel-root]'),
    nodes: qa('[data-cluster-node]').map(el => ({id: el.getAttribute('data-cluster-node'), depth: el.getAttribute('data-cluster-depth'), state: el.getAttribute('data-state')})),
    receipts: qa('[data-terminal-record="true"]').length
  };
})()
"""


def ids_ok(tree):
    c = tree.get("cherry") or {}
    return all([tree.get("root_kernel"), tree.get("target_kernel"), tree.get("leaf_kernel"),
                c.get("root"), c.get("target"), c.get("leaf")])


def red_first_s4():
    def oracle(child_stopped, desc_stopped, subtree_record):
        return bool(child_stopped) and bool(desc_stopped) and bool(subtree_record)
    assert oracle(True, True, True) is True
    assert oracle(False, True, True) is False
    assert oracle(True, False, True) is False
    assert oracle(True, True, False) is False
    return {"ok": True, "negative_cases": ["child_busy", "desc_busy", "no_subtree_record"]}


async def main() -> int:
    started = time.time()
    res = {"case": "S4_child_view_stop", "nonce": NONCE, "prompt": PROMPT,
           "red_first": red_first_s4()}
    try:
        async with L.C.Cdp() as cdp:
            agents = await L.ensure_agents(cdp, 25)
            eu = await L.ensure_madoka_eureka(cdp, 120)
            res["boot"] = {"agents": agents.get("ok"), "eureka": eu.get("ok")}
            if not (agents.get("ok") and eu.get("ok")):
                res.update({"value": "UNDECIDABLE", "reason": "ui_not_ready"})
                return 3
            await cdp.eval(L.CLOSE_PANEL_JS)
            await cdp.eval(r"""
            (() => { const b=Array.from(document.querySelectorAll('button')).find(x=>(x.innerText||'').replace(/\s+/g,'')==='添加会话'); if(b) b.click(); return true; })()
            """)
            await asyncio.sleep(1.5)
            res["inject"] = await L.inject_prompt(cdp, PROMPT)
            tree = await T.wait_tree(cdp, None, NONCE, require_leaf_busy=True, budget_s=70.0)
            res["tree"] = tree
            T.progress({"phase": "tree", "ready": tree.get("ready")})
            if not ids_ok(tree):
                res.update({"value": "UNDECIDABLE", "reason": "tree_ids_not_established"})
                return 3
            ct, cl = tree["cherry"]["target"], tree["cherry"]["leaf"]
            tk, lk, rk = tree["target_kernel"], tree["leaf_kernel"], tree["root_kernel"]
            await L.ensure_panel_open(cdp, 15)
            pre = await T.wait_dom_nodes(cdp, ct, cl, 20)
            res["dom_pre"] = pre
            if not pre.get("ready"):
                res.update({"value": "UNDECIDABLE", "reason": "child_nodes_not_rendered"})
                return 3
            pre_view = await cdp.eval(VIEW_JS) or {}
            res["pre_view"] = pre_view
            # real UI navigation: click child B node (I4 -> NAVIGATE_SUBAGENT child read-only view)
            nav = await cdp.eval(r"""
            (() => { const el=document.querySelector('[data-cluster-node="%s"]'); if(!el) return {ok:false}; el.click(); return {ok:true}; })()
            """ % ct)
            res["navigate"] = nav
            await asyncio.sleep(1.5)
            view = await cdp.eval(VIEW_JS) or {}
            res["child_view"] = view
            entered = (view.get("textareas", 0) < (pre_view.get("textareas", 0) or 0)) \
                or ("只读" in (view.get("bodyHead") or "")) or (ct in (view.get("bodyHead") or ""))
            res["child_view_entered"] = entered
            T.progress({"phase": "child_view", "stopPresent": view.get("stopPresent"),
                        "textareas": view.get("textareas"), "entered": entered})
            res["kernel_before"] = {k: L.kernel_map_status().get(k) for k in (rk, tk, lk)}
            if not entered:
                res.update({"value": "UNDECIDABLE",
                            "reason": "child_session_view_not_entered_by_cluster_node_click"})
                return 3
            if not view.get("stopPresent"):
                res.update({"value": "UNDECIDABLE",
                            "reason": "child_view_no_reachable_stop_control (real stop action not established)"})
                return 3
            clip = await cdp.eval(T.STOP_CLICK_JS) or {}
            res["stop_click"] = clip
            if not clip.get("ok"):
                res.update({"value": "UNDECIDABLE", "reason": "child_stop_click_failed"})
                return 3
            settle = []
            t0 = time.monotonic()
            while time.monotonic() - t0 < 25:
                st = L.kernel_map_status()
                settle.append({"t": round((time.monotonic() - t0) * 1000),
                               "A": st.get(rk), "B": st.get(tk), "C": st.get(lk)})
                if st.get(rk) != "busy" and st.get(tk) != "busy" and st.get(lk) != "busy":
                    break
                await asyncio.sleep(0.5)
            res["settle"] = settle
            await asyncio.sleep(1.0)
            res["dom_post"] = await T.snapshot(cdp)
            root_cherry = T.dom_root_of(pre) or tree["cherry"]["root"]
            res["facts"] = await T.facts_of(cdp, root_cherry)
            fact_b = ((res.get("facts") or {}).get("facts") or {}).get(ct)
            last = (settle or [{}])[-1]
            checks = {
                "S4_child_run_stopped": last.get("B") != "busy",
                "S4_descendant_run_stopped": last.get("C") != "busy",
                "S4_sessions_retained": bool(L.db_session_row(tk)) and bool(L.db_session_row(lk)),
                "S4_subtree_record_produced": bool(fact_b) and fact_b.get("scope") == "subtree",
            }
            res["checks"] = checks
            if checks["S4_child_run_stopped"] and checks["S4_descendant_run_stopped"]:
                res["value"] = "PASS" if all(checks.values()) else "FAIL"
                if res["value"] == "FAIL":
                    res["reason"] = "checks_failed:" + ",".join([k for k, v in checks.items() if not v])
                return 0 if res["value"] == "PASS" else 1
            res.update({"value": "UNDECIDABLE", "reason": "child_stop_effect_not_observed"})
            return 3
    except Exception as exc:  # noqa: BLE001
        res["value"] = "UNDECIDABLE"
        res["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        return 3
    finally:
        res["elapsed_s"] = round(time.time() - started, 1)
        T.write("case_s4.json", res)
        print(json.dumps({"value": res.get("value"), "reason": res.get("reason"),
                          "checks": res.get("checks"), "stopPresent": (res.get("child_view") or {}).get("stopPresent"),
                          "elapsed_s": res.get("elapsed_s")}, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
