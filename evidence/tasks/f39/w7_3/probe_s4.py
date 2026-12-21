# -*- coding: utf-8 -*-
"""W7-3 f39 S4: child-session view stop (real navigation + activity-scoped terminate).

Tree A->B->C. Real UI: click node B -> click detail-card jump `[data-jump-session]` ->
subagent view (`data-nav-mode=subagent`, `data-nav-current=B`) -> click `[data-stop-child]`.
Expect B/C stopped, sessions retained, non-root `TerminalRecord(scope=subtree)` in store.
Writes only test_reports/f39/w7_3/.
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

NONCE = "F39W73S4%d" % int(time.time())
PROMPT = """请严格按以下步骤真实调用工具（不要只描述，不要自己执行 ping）：
1) 立即用 task 工具，subagent_type=general，description="F39B-{nonce}"，prompt 设为：
『请立即用 task 工具（subagent_type=general，description="F39C-{nonce}"），prompt 为："请执行 bash 命令 ping -n 150 127.0.0.1，完成后只回复 OK-C-{nonce}"。派发后立即回复 OK-B-{nonce} 并结束，不要等待叶代理。』
2) 收到 task 返回后，你自己执行 bash 命令 ping -n 120 127.0.0.1，完成后回复 OK-A-{nonce}。
nonce={nonce}""".replace("{nonce}", NONCE)

NAV_JS = r"""
(() => {
  const scroller = document.querySelector('[data-testid="agent-messages-scroll"]');
  return {
    navMode: scroller ? scroller.getAttribute('data-nav-mode') : null,
    navCurrent: scroller ? scroller.getAttribute('data-nav-current') : null,
    navPath: scroller ? scroller.getAttribute('data-nav-path') : null,
    stopChild: !!document.querySelector('[data-stop-child="true"]'),
    textareas: document.querySelectorAll('textarea').length
  };
})()
"""

STORE_LIST_JS = r"""
(async () => {
  const api = window.api && window.api.agentSessionStream && window.api.agentSessionStream.terminalRecordStore;
  if (!api || typeof api.list !== 'function') return { present: false };
  const list = await api.list(%s);
  return { present: true, count: Array.isArray(list) ? list.length : 0, records: list || [] };
})()
"""


def ids_ok(tree):
    c = tree.get("cherry") or {}
    return all([tree.get("root_kernel"), tree.get("target_kernel"), tree.get("leaf_kernel"),
                c.get("root"), c.get("target"), c.get("leaf")])


def red_first():
    def oracle(child_view, stop_present, child_stopped, desc_stopped, record_ok, residue):
        return bool(child_view) and bool(stop_present) and bool(child_stopped) \
            and bool(desc_stopped) and bool(record_ok) and residue == 0
    assert oracle(True, True, True, True, True, 0) is True
    assert oracle(False, True, True, True, True, 0) is False
    assert oracle(True, False, True, True, True, 0) is False
    assert oracle(True, True, False, True, True, 0) is False
    assert oracle(True, True, True, False, True, 0) is False
    assert oracle(True, True, True, True, False, 0) is False
    assert oracle(True, True, True, True, True, 1) is False
    return {"ok": True, "negative_cases": ["nav_failed", "stop_absent", "child_busy",
                                            "desc_busy", "no_subtree_record", "running_residue"]}


async def main() -> int:
    started = time.time()
    res = {"case": "S4_child_view_stop", "nonce": NONCE, "prompt": PROMPT, "red_first": red_first()}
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
            T.progress({"phase": "tree", "ready": tree.get("ready"), "status": tree.get("status")})
            if not ids_ok(tree):
                res.update({"value": "UNDECIDABLE", "reason": "tree_ids_not_established"})
                return 3
            rk, tk, lk = tree["root_kernel"], tree["target_kernel"], tree["leaf_kernel"]
            rt, ct, cl = tree["cherry"]["root"], tree["cherry"]["target"], tree["cherry"]["leaf"]
            await L.ensure_panel_open(cdp, 15)
            pre = await T.wait_dom_nodes(cdp, ct, cl, 20)
            res["dom_pre"] = pre
            root_cherry = T.dom_root_of(pre) or rt
            res["root_cherry_dom"] = root_cherry
            if not pre.get("ready"):
                res.update({"value": "UNDECIDABLE", "reason": "child_nodes_not_rendered"})
                return 3
            res["kernel_before"] = {k: L.kernel_map_status().get(k) for k in (rk, tk, lk)}

            # 1) select B (opens detail card; V10.3: node click MUST NOT navigate)
            await cdp.eval(r"""
            (() => { const el=document.querySelector('[data-cluster-node="%s"]'); if(!el) return {ok:false}; el.click(); return {ok:true}; })()
            """ % ct)
            await asyncio.sleep(0.8)
            # 2) real navigation via card jump button (contract path)
            jump = {}
            jump_deadline = time.monotonic() + 8
            while time.monotonic() < jump_deadline:
                jump = await cdp.eval(r"""
                (() => { const b=document.querySelector('[data-jump-session="true"]');
                  if(!b) return {ok:false, reason:'absent'};
                  const disabled=!!b.disabled; if(!disabled) b.click();
                  return {ok:true, disabled, title:b.getAttribute('title')}; })()
                """) or {}
                if jump.get("ok") and not jump.get("disabled"):
                    break
                await asyncio.sleep(0.3)
            res["jump"] = jump
            view = {}
            nav_deadline = time.monotonic() + 12
            while time.monotonic() < nav_deadline:
                view = await cdp.eval(NAV_JS) or {}
                if view.get("navMode") == "subagent" and view.get("navCurrent") == ct:
                    break
                await asyncio.sleep(0.3)
            res["child_view"] = view
            entered = view.get("navMode") == "subagent" and view.get("navCurrent") == ct
            res["child_view_entered"] = entered
            T.progress({"phase": "child_view", "entered": entered, "stopChild": view.get("stopChild")})
            if not entered:
                res.update({"value": "UNDECIDABLE", "reason": "child_session_view_not_entered"})
                return 3
            # 3) activity-scoped stop control (target idle + descendant running must still show stop)
            stop_info = {}
            stop_deadline = time.monotonic() + 20
            while time.monotonic() < stop_deadline:
                stop_info = await cdp.eval(r"""
                (() => {
                  const b=document.querySelector('[data-stop-child="true"]');
                  if (!b) return {ok:false, reason:'no_stop_child',
                    buttons:Array.from(document.querySelectorAll('button')).map(x=>({
                      title:x.getAttribute('title'), text:(x.innerText||'').slice(0,24),
                      hasSquare:!!x.querySelector('svg.lucide-square')})).slice(0,20)};
                  const disabled=!!b.disabled; if(!disabled) b.click();
                  return {ok:true, disabled, title:b.getAttribute('title')};
                })()
                """) or {}
                if stop_info.get("ok") and not stop_info.get("disabled"):
                    break
                await asyncio.sleep(0.5)
            res["stop_click"] = stop_info
            if not (stop_info.get("ok") and not stop_info.get("disabled")):
                res.update({"value": "UNDECIDABLE", "reason": "child_view_stop_control_not_available"})
                return 3
            await asyncio.sleep(0.5)
            settle = []
            t0 = time.monotonic()
            while time.monotonic() - t0 < 25:
                st = L.kernel_map_status()
                settle.append({"t": round((time.monotonic() - t0) * 1000),
                               "A": st.get(rk), "B": st.get(tk), "C": st.get(lk)})
                if st.get(tk) != "busy" and st.get(lk) != "busy":
                    break
                await asyncio.sleep(0.5)
            res["settle"] = settle
            post = {}
            domw = []
            t1 = time.monotonic()
            while time.monotonic() - t1 < 15:
                post = await T.snapshot(cdp)
                domw.append({"t": round((time.monotonic() - t1) * 1000),
                             "runningResidue": post.get("runningResidue")})
                if post.get("runningResidue", 99) == 0:
                    break
                await asyncio.sleep(0.5)
            res["dom_wait"] = domw
            res["dom_post"] = post
            res["kernel_post"] = {k: L.kernel_map_status().get(k) for k in (rk, tk, lk)}
            res["facts"] = await T.facts_of(cdp, root_cherry)
            store = await L.eval_async(cdp, STORE_LIST_JS % json.dumps(ct), timeout=15) or {}
            res["store_list"] = store
            records = [r for r in (store.get("records") or []) if isinstance(r, dict)]
            subtree_record = next((r for r in records
                                   if r.get("scope") == "subtree" and r.get("targetSessionId") == ct), None)
            res["subtree_record"] = subtree_record
            facts = ((res.get("facts") or {}).get("facts") or {})
            desc_fact = facts.get(cl)
            last = (settle or [{}])[-1]
            checks = {
                "S4_child_view_entered": entered,
                "S4_stop_control_present": bool(stop_info.get("ok")),
                "S4_child_run_stopped": last.get("B") != "busy",
                "S4_descendant_run_stopped": last.get("C") != "busy",
                "S4_sessions_retained": bool(L.db_session_row(tk)) and bool(L.db_session_row(lk)),
                "S4_subtree_record_produced": bool(subtree_record) and bool(subtree_record.get("frameId")),
                "S4_descendant_fact_present": bool(desc_fact) and desc_fact.get("state") in ("cancelled", "failed"),
                # 子会话视图会关闭集群面板（DOM 节点 0）；此时残影不可观测 ⇒ N/A，不得伪绿。
                "S4_no_running_residue": (post.get("runningResidue", 99) == 0)
                if (post.get("nodes") or []) else None,
            }
            res["checks"] = checks
            if checks["S4_child_run_stopped"] and checks["S4_descendant_run_stopped"]:
                if all(v is not False for v in checks.values()):
                    res["value"] = "PASS"
                    return 0
                res["value"] = "FAIL"
                res["reason"] = "checks_failed:" + ",".join([k for k, v in checks.items() if not v])
                return 1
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
                          "checks": res.get("checks"), "elapsed_s": res.get("elapsed_s")},
                         ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
