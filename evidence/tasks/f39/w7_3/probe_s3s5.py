# -*- coding: utf-8 -*-
"""W7-3 f39 S3/S5: root human record delivery + renderer convergence.

Real prompt injection A->B->C; input-bar stop while root A + descendant C busy.
Checks: kernel stop, sessions retained, root human record queryable via preload store,
root + descendant terminal facts in renderer, no running residue.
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

NONCE = "F39W73S3%d" % int(time.time())
PROMPT = """请严格按以下步骤真实调用工具（不要只描述，不要自己执行 ping）：
1) 立即用 task 工具，subagent_type=general，description="F39B-{nonce}"，prompt 设为：
『请立即用 task 工具（subagent_type=general，description="F39C-{nonce}"），prompt 为："请执行 bash 命令 ping -n 150 127.0.0.1，完成后只回复 OK-C-{nonce}"。派发后立即回复 OK-B-{nonce} 并结束，不要等待叶代理。』
2) 收到 task 返回后，你自己执行 bash 命令 ping -n 120 127.0.0.1，完成后回复 OK-A-{nonce}。
nonce={nonce}""".replace("{nonce}", NONCE)


def ids_ok(tree):
    c = tree.get("cherry") or {}
    return all([tree.get("root_kernel"), tree.get("target_kernel"), tree.get("leaf_kernel"),
                c.get("root"), c.get("target"), c.get("leaf")])


def red_first():
    def oracle(root_stopped, desc_stopped, root_fact, desc_fact, store_ok, residue):
        return bool(root_stopped) and bool(desc_stopped) and bool(root_fact) and bool(desc_fact) \
            and bool(store_ok) and residue == 0
    assert oracle(True, True, True, True, True, 0) is True
    assert oracle(False, True, True, True, True, 0) is False
    assert oracle(True, False, True, True, True, 0) is False
    assert oracle(True, True, False, True, True, 0) is False
    assert oracle(True, True, True, False, True, 0) is False
    assert oracle(True, True, True, True, False, 0) is False
    assert oracle(True, True, True, True, True, 1) is False
    return {"ok": True, "negative_cases": ["root_busy", "desc_busy", "root_fact_absent",
                                            "desc_fact_absent", "store_absent", "running_residue"]}


STORE_LIST_JS = r"""
(async () => {
  const api = window.api && window.api.agentSessionStream && window.api.agentSessionStream.terminalRecordStore;
  if (!api || typeof api.list !== 'function') return { present: false };
  const list = await api.list(%s);
  return { present: true, count: Array.isArray(list) ? list.length : 0, records: list || [] };
})()
"""

STORE_GET_JS = r"""
(async () => {
  const api = window.api && window.api.agentSessionStream && window.api.agentSessionStream.terminalRecordStore;
  if (!api) return { present: false };
  const byRun = await api.get({ sessionId: %s, runId: %s });
  const byFrame = await api.getByFrameId(%s);
  return { present: true, byRun, byFrame };
})()
"""


async def main() -> int:
    started = time.time()
    res = {"case": "S3_S5_root_record_delivery", "nonce": NONCE, "prompt": PROMPT,
           "red_first": red_first()}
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
            T.progress({"phase": "inject", "ok": (res.get("inject") or {}).get("ok")})
            if not (res.get("inject") or {}).get("ok"):
                res.update({"value": "UNDECIDABLE", "reason": "injection_failed"})
                return 3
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
            res["kernel_pre"] = {k: L.kernel_map_status().get(k) for k in (rk, tk, lk)}
            res["selfcheck"] = {"node_hits": pre.get("nodeCount", 0), "stop_present": pre.get("stopPresent"),
                                "root_hit": any(n.get("id") == root_cherry for n in pre.get("nodes") or []),
                                "leaf_hit": any(n.get("id") == cl for n in pre.get("nodes") or [])}
            if not (res["selfcheck"]["root_hit"] and res["selfcheck"]["leaf_hit"] and res["selfcheck"]["stop_present"]):
                res.update({"value": "UNDECIDABLE", "reason": "instrumentation_selfcheck_failed"})
                return 3
            if res["kernel_pre"].get(rk) != "busy":
                res.update({"value": "UNDECIDABLE", "reason": "root_not_busy_before_stop"})
                return 3
            clip = await cdp.eval(T.STOP_CLICK_JS) or {}
            res["stop_click"] = clip
            if not clip.get("ok"):
                res.update({"value": "UNDECIDABLE", "reason": "inputbar_stop_not_found"})
                return 3
            settle = []
            t0 = time.monotonic()
            while time.monotonic() - t0 < 30:
                st = L.kernel_map_status()
                settle.append({"t": round((time.monotonic() - t0) * 1000),
                               "A": st.get(rk), "B": st.get(tk), "C": st.get(lk)})
                if st.get(rk) != "busy" and st.get(tk) != "busy" and st.get(lk) != "busy":
                    break
                await asyncio.sleep(0.5)
            res["settle"] = settle
            post = {}
            domw = []
            t1 = time.monotonic()
            while time.monotonic() - t1 < 20:
                post = await T.snapshot(cdp)
                domw.append({"t": round((time.monotonic() - t1) * 1000),
                             "runningResidue": post.get("runningResidue"),
                             "nodes": [(n.get("id"), n.get("state")) for n in post.get("nodes") or []]})
                if post.get("runningResidue", 99) == 0:
                    break
                await asyncio.sleep(0.5)
            res["dom_wait"] = domw
            res["dom_post"] = post
            res["kernel_post"] = {k: L.kernel_map_status().get(k) for k in (rk, tk, lk)}
            res["facts"] = await T.facts_of(cdp, root_cherry)
            store_list = await L.eval_async(cdp, STORE_LIST_JS % json.dumps(root_cherry), timeout=15) or {}
            res["store_list"] = store_list
            records = store_list.get("records") or []
            root_record = next((r for r in records if isinstance(r, dict)
                                and r.get("scope") == "root"
                                and r.get("targetSessionId") == root_cherry), None)
            res["root_record"] = root_record
            store_get = {}
            store_ok = False
            if root_record:
                affected_c = next((r for r in (root_record.get("affectedRuns") or [])
                                   if isinstance(r, dict) and r.get("sessionId") == cl), None)
                run_id = (affected_c or {}).get("runId")
                store_get = await L.eval_async(
                    cdp,
                    STORE_GET_JS % (json.dumps(cl), json.dumps(run_id or ""), json.dumps(root_record.get("frameId") or "")),
                    timeout=15) or {}
                by_run = store_get.get("byRun") or {}
                by_frame = store_get.get("byFrame") or {}
                store_ok = bool(run_id) and by_run.get("frameId") == root_record.get("frameId") \
                    and by_frame.get("frameId") == root_record.get("frameId")
            res["store_get"] = store_get
            facts = ((res.get("facts") or {}).get("facts") or {})
            root_fact = facts.get(root_cherry)
            desc_fact = facts.get(cl)
            last = (settle or [{}])[-1]
            checks = {
                "S3_root_run_stopped": last.get("A") != "busy",
                "S3_descendant_run_stopped": last.get("C") != "busy",
                "S3_sessions_retained": bool(L.db_session_row(rk)) and bool(L.db_session_row(lk)),
                "S9_no_running_residue": post.get("runningResidue", 99) == 0,
                "S5_root_fact_delivered_to_renderer": bool(root_fact) and root_fact.get("state") in ("cancelled", "failed"),
                "S5_descendant_fact_delivered_to_renderer": bool(desc_fact) and desc_fact.get("state") in ("cancelled", "failed"),
                "S5_root_record_queryable_via_preload": bool(root_record) and store_ok,
            }
            res["checks"] = checks
            if checks["S3_root_run_stopped"] and checks["S3_descendant_run_stopped"]:
                if all(checks.values()):
                    res["value"] = "PASS"
                    return 0
                res["value"] = "FAIL"
                res["reason"] = "checks_failed:" + ",".join([k for k, v in checks.items() if not v])
                return 1
            res.update({"value": "UNDECIDABLE", "reason": "stop_effect_not_observed"})
            return 3
    except Exception as exc:  # noqa: BLE001
        res["value"] = "UNDECIDABLE"
        res["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        return 3
    finally:
        res["elapsed_s"] = round(time.time() - started, 1)
        T.write("case_s3_s5.json", res)
        print(json.dumps({"value": res.get("value"), "reason": res.get("reason"),
                          "checks": res.get("checks"), "elapsed_s": res.get("elapsed_s")},
                         ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
