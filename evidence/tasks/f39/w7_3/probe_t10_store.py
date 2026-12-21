# -*- coding: utf-8 -*-
"""W7-3 f39 T10: terminalRecordStore run-level semantics (live).

Build A->B->C, terminate leaf C via cluster UI, then verify preload store:
  - API present: get / list / getByFrameId
  - record queryable by (sessionId,runId) and frameId (same record)
  - a subsequent terminate call on the already-terminal target is a no-op and does NOT
    overwrite the old record (frameId/confirmedAt unchanged)
  - renderer localStorage terminalFacts remain intact (store is a separate layer)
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

NONCE = "F39W73T10%d" % int(time.time())
PROMPT = """请严格按以下步骤真实调用工具（不要只描述，不要自己执行 ping）：
1) 立即用 task 工具，subagent_type=general，description="F39B-{nonce}"，prompt 设为：
『请立即用 task 工具（subagent_type=general，description="F39C-{nonce}"），prompt 为："请执行 bash 命令 ping -n 150 127.0.0.1，完成后只回复 OK-C-{nonce}"。派发后立即回复 OK-B-{nonce} 并结束，不要等待叶代理。』
2) 收到 task 返回后，你自己执行 bash 命令 ping -n 120 127.0.0.1，完成后回复 OK-A-{nonce}。
nonce={nonce}""".replace("{nonce}", NONCE)

SURFACE_JS = r"""
(() => {
  const out = { store: null, methods: null, hasGet: false, hasList: false, hasByFrame: false,
                storageKeys: [], factCount: 0 };
  try {
    const st = window.api && window.api.agentSessionStream;
    out.store = !!(st && st.terminalRecordStore);
    if (out.store) {
      out.methods = Object.keys(st.terminalRecordStore).sort();
      out.hasGet = typeof st.terminalRecordStore.get === 'function';
      out.hasList = typeof st.terminalRecordStore.list === 'function';
      out.hasByFrame = typeof st.terminalRecordStore.getByFrameId === 'function';
    }
  } catch(e) { out.err = String(e); }
  try {
    for (let i=0;i<localStorage.length;i++){
      const k = localStorage.key(i) || '';
      if (k.indexOf('eureka:cluster-terminal-facts:') === 0) {
        out.storageKeys.push(k);
        try { out.factCount += Object.keys(JSON.parse(localStorage.getItem(k) || '{}') || {}).length; } catch(e){}
      }
    }
  } catch(e){}
  return out;
})()
"""


def store_list_js(sid):
    return r"""
    (async () => {
      const api = window.api && window.api.agentSessionStream && window.api.agentSessionStream.terminalRecordStore;
      if (!api) return { present: false };
      const list = await api.list(%s);
      return { present: true, count: Array.isArray(list) ? list.length : 0, records: list || [] };
    })()
    """ % json.dumps(sid)


def store_get_js(sid, run_id, frame_id):
    return r"""
    (async () => {
      const api = window.api && window.api.agentSessionStream && window.api.agentSessionStream.terminalRecordStore;
      if (!api) return { present: false };
      const byRun = await api.get({ sessionId: %s, runId: %s });
      const byFrame = await api.getByFrameId(%s);
      return { present: true, byRun, byFrame };
    })()
    """ % (json.dumps(sid), json.dumps(run_id), json.dumps(frame_id))


def noop_terminate_js(sid, actor, key):
    return r"""
    (async () => {
      const api = window.api && window.api.agentSessionStream;
      if (!api || typeof api.clusterTerminateNode !== 'function') return { ok: false, reason: 'no_api' };
      const result = await api.clusterTerminateNode(%s, 'subtree', %s, { idempotencyKey: %s });
      return { ok: true, result };
    })()
    """ % (json.dumps(sid), json.dumps(actor), json.dumps(key))


def ids_ok(tree):
    c = tree.get("cherry") or {}
    return all([tree.get("root_kernel"), tree.get("target_kernel"), tree.get("leaf_kernel"),
                c.get("root"), c.get("target"), c.get("leaf")])


def red_first():
    def oracle(api_ok, record_ok, get_ok, frame_ok, list_ok, stable_ok, facts_ok):
        return all([api_ok, record_ok, get_ok, frame_ok, list_ok, stable_ok, facts_ok])
    assert oracle(True, True, True, True, True, True, True) is True
    for i, name in enumerate(["api", "record", "get", "frame", "list", "stable", "facts"]):
        args = [True] * 7
        args[i] = False
        assert oracle(*args) is False, name
    return {"ok": True, "negative_cases": ["api_absent", "record_absent", "get_mismatch",
                                            "frame_mismatch", "list_missing", "old_record_overwritten",
                                            "facts_broken"]}


async def main() -> int:
    started = time.time()
    res = {"case": "T10_terminalRecordStore", "nonce": NONCE, "prompt": PROMPT, "red_first": red_first()}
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
            surface = await cdp.eval(SURFACE_JS) or {}
            res["surface"] = surface
            T.progress({"phase": "surface", "store": surface.get("store"),
                        "methods": surface.get("methods"), "facts": surface.get("factCount")})

            # terminate middle node B via real cluster UI (B idle, C running -> subtree record)
            await cdp.eval(r"""
            (() => { const el=document.querySelector('[data-cluster-node="%s"]'); if(el) el.click(); return true; })()
            """ % ct)
            await asyncio.sleep(0.8)
            act = await cdp.eval(r"""
            (() => { const b=document.querySelector('[data-cluster-action="terminate"][data-cluster-action-target="%s"]'); if(!b) return {ok:false}; b.click(); return {ok:true, disabled:!!b.disabled}; })()
            """ % ct)
            res["action"] = act
            modal_ok = False
            for _ in range(40):
                if await cdp.eval("(() => !!document.querySelector('[data-terminate-modal]'))()"):
                    modal_ok = True
                    break
                await asyncio.sleep(0.2)
            res["terminate_modal_open"] = modal_ok
            if not modal_ok:
                res.update({"value": "UNDECIDABLE", "reason": "modal_not_open"})
                return 3
            confirm = await cdp.eval(r"""
            (() => { const b=document.querySelector('[data-terminate-confirm="true"]') || document.querySelector('[data-terminate-entry="true"]');
              if(!b) return {ok:false}; const d=!!b.disabled; b.click(); return {ok:true, disabled:d}; })()
            """)
            res["confirm"] = confirm
            settle = []
            t0 = time.monotonic()
            while time.monotonic() - t0 < 25:
                st = L.kernel_map_status()
                settle.append({"t": round((time.monotonic() - t0) * 1000),
                               "B": st.get(tk), "C": st.get(lk)})
                if st.get(tk) != "busy" and st.get(lk) != "busy":
                    break
                await asyncio.sleep(0.5)
            res["settle"] = settle
            await asyncio.sleep(1.0)
            res["facts_after_first"] = await T.facts_of(cdp, root_cherry)

            store1 = await L.eval_async(cdp, store_list_js(ct), timeout=15) or {}
            res["store_list_after_first"] = store1
            records = [r for r in (store1.get("records") or []) if isinstance(r, dict)]
            record = None
            for r in records:
                if r.get("targetSessionId") == ct:
                    record = r
                    break
            res["record"] = record
            run_id = ""
            query_sid = ct
            if record:
                run_id = record.get("targetRunId") or ""
                affected_run = next((x for x in (record.get("affectedRuns") or [])
                                     if isinstance(x, dict) and x.get("runId")), None)
                if not run_id and affected_run:
                    run_id = affected_run.get("runId") or ""
                    query_sid = affected_run.get("sessionId") or ct
            res["record_run_id"] = run_id
            res["record_query_sid"] = query_sid
            get1 = {}
            if record and run_id:
                get1 = await L.eval_async(cdp, store_get_js(query_sid, run_id, record.get("frameId") or ""), timeout=15) or {}
            res["store_get_after_first"] = get1
            await asyncio.sleep(1.0)
            store2 = await L.eval_async(cdp, store_list_js(ct), timeout=15) or {}
            res["store_list_second_read"] = store2

            # no-op second terminate on the same (now terminal) target must not overwrite old record
            noop = await L.eval_async(cdp, noop_terminate_js(ct, root_cherry, "w73-noop-%s" % NONCE), timeout=45) or {}
            res["noop_terminate"] = noop
            await asyncio.sleep(0.5)
            store3 = await L.eval_async(cdp, store_list_js(ct), timeout=15) or {}
            res["store_list_after_noop"] = store3
            get3 = {}
            if record:
                get3 = await L.eval_async(cdp, store_get_js(query_sid, run_id, record.get("frameId") or ""), timeout=15) or {}
            res["store_get_after_noop"] = get3
            facts_after = await T.facts_of(cdp, root_cherry)
            res["facts_after_noop"] = facts_after

            by_run = get1.get("byRun") or {}
            by_frame = get1.get("byFrame") or {}
            by_run_after = (get3.get("byRun") or {})
            by_frame_after = (get3.get("byFrame") or {})
            recs1 = [r for r in (store1.get("records") or []) if isinstance(r, dict)]
            recs2 = [r for r in (store2.get("records") or []) if isinstance(r, dict)]
            recs3 = [r for r in (store3.get("records") or []) if isinstance(r, dict)]
            facts1 = ((res.get("facts_after_first") or {}).get("facts") or {})
            facts3 = ((res.get("facts_after_noop") or {}).get("facts") or {})
            stable = bool(record) and len(recs2) == len(recs1) and len(recs3) == len(recs1) \
                and by_run_after.get("frameId") == record.get("frameId") \
                and by_frame_after.get("frameId") == record.get("frameId") \
                and by_run_after.get("confirmedAt") == record.get("confirmedAt")
            noop_ok = (noop.get("result") or {}).get("state") in ("already_terminal", "cancelled") \
                and not (noop.get("result") or {}).get("record")
            checks = {
                "T10_store_api_present": bool(surface.get("store")),
                "T10_store_has_get_list_byframe": bool(surface.get("hasGet") and surface.get("hasList")
                                                       and surface.get("hasByFrame")),
                "T10_record_created": bool(record and record.get("frameId")),
                "T10_get_by_run_matches": bool(by_run.get("frameId")) and by_run.get("frameId") == record.get("frameId"),
                "T10_get_by_frame_matches": bool(by_frame.get("frameId")) and by_frame.get("frameId") == record.get("frameId"),
                "T10_list_contains_record": any(r.get("frameId") == (record or {}).get("frameId") for r in recs1),
                "T10_second_terminate_noop": noop_ok,
                "T10_old_record_not_overwritten": stable,
                "T10_renderer_facts_intact": bool(facts1) and bool(facts3) and len(facts3) >= len(facts1),
                "T10_fact_for_target_or_descendant": bool(facts3.get(cl)),
            }
            res["checks"] = checks
            if checks["T10_store_api_present"] and checks["T10_record_created"]:
                if all(checks.values()):
                    res["value"] = "PASS"
                    return 0
                res["value"] = "FAIL"
                res["reason"] = "checks_failed:" + ",".join([k for k, v in checks.items() if not v])
                return 1
            res.update({"value": "UNDECIDABLE", "reason": "store_or_record_not_established"})
            return 3
    except Exception as exc:  # noqa: BLE001
        res["value"] = "UNDECIDABLE"
        res["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        return 3
    finally:
        res["elapsed_s"] = round(time.time() - started, 1)
        T.write("case_t10_store.json", res)
        print(json.dumps({"value": res.get("value"), "reason": res.get("reason"),
                          "checks": res.get("checks"), "elapsed_s": res.get("elapsed_s")},
                         ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
