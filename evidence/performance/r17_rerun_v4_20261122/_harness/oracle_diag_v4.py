# -*- coding: utf-8 -*-
"""R17-RERUN-V4 / leaf ORACLE -- read-only root DOM oracle diagnostic.

Purpose: find out, from live evidence, what the cluster-tree ROOT node actually renders
after a real trusted-pointer composer pause (stop-all), so the root flip criterion can be
repaired on evidence instead of guesswork.

Strictly read-only w.r.t. product state:
  * the ONLY state-changing action is the composer pause (real CDP trusted pointer), which
    is the behaviour under test;
  * everything else is DOM reads + kernel truth-DB reads (second evidence source; never
    used as t_ui).

Per sample it records:
  * root element(s) attributes at +0.2/+0.5/+1/+2/+4/+8/+12s
  * every cluster element's terminal-relevant attributes at each of those points
  * observer (`window.__f02v4`) flips + attribute-change log (id/attr/from/to)
  * kernel session.terminal (second evidence source) + kernel status map
  * id alignment evidence (bind root vs DOM depth-0 ids vs elements carrying that id)

Four values only (never a fifth). No product claim: this probe produces candidates +
evidence, not a verdict on the product.

CLI (one sample per invocation; the F40 adapter owns the case wall):
  python oracle_diag_v4.py --case-id ORACLE-DIAG-01 --out-dir <dir> [--mode root_only|tree2]
                           [--deadline-s 100]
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
HARNESS = os.path.dirname(os.path.abspath(__file__))
R17_HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
for _p in (R17_HARNESS, HARNESS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import rp_v3 as rp  # noqa: E402
# IMPORT ORDER MATTERS: build_tree_r17 sets F34_KERNEL_BASE / F34_KERNEL_DB env defaults at
# import time; f02deep_common_r17 snapshots them into module constants. Import B first so
# L.KERNEL points at the dev-70 kernel (23342), not the shared 4096.
import build_tree_r17 as B  # noqa: E402
import f02deep_common_r17 as L  # noqa: E402
import probe_r17 as P  # noqa: E402

CASE_BUDGET_S = 100.0
STEP_WALL_S = 30.0
POLL_S = 0.2
SAMPLE_OFFSETS = (0.2, 0.5, 1.0, 2.0, 4.0, 8.0, 12.0)

ATTRS = ["data-cluster-node", "data-cluster-render-node", "data-cluster-label",
         "data-cluster-depth", "data-cluster-state", "data-state",
         "data-cluster-terminated", "data-node-activity", "data-cluster-node-terminal",
         "data-cluster-bucket", "data-terminal-record", "data-frame-id", "data-run-id"]

# Read-only full-tree snapshot (bounded: 100 elements max).
TREE_SNAP = r"""(()=>{const attrs=%s;const out=[];
 const els=Array.from(document.querySelectorAll('[data-cluster-node],[data-cluster-render-node],[data-cluster-label]')).slice(0,100);
 for(const e of els){const r={};
  for(const a of attrs){const v=e.getAttribute(a);if(v!==null)r[a]=v;}
  out.push(r);} return {n:els.length,rows:out};})()""" % json.dumps(ATTRS)

# Observer installed BEFORE the pause. Read-only. Detects *any* attribute change carrying a
# terminal-relevant name, plus the current flip view under a diagnostic policy evaluated in
# the page (timing is native). Diagnostic only -- not the product criterion.
OBS_V4 = r"""(() => {
 const ids=%s;
 const now=()=>performance.timeOrigin+performance.now();
 const ATTRS=%s;
 const snapOf=(el)=>{const o={};for(const a of ATTRS){const v=el.getAttribute(a);if(v!==null)o[a]=v;}return o;};
 const keyOf=(el)=>el.getAttribute('data-cluster-node')||el.getAttribute('data-cluster-render-node')||el.getAttribute('data-cluster-label')||'?';
 const scan=()=>{const rows=[];const els=Array.from(document.querySelectorAll('[data-cluster-node],[data-cluster-render-node],[data-cluster-label]')).slice(0,100);
   for(const e of els){const id=keyOf(e);const s=snapOf(e);s.id=id;s._k=(e.hasAttribute('data-cluster-node')?'node':(e.hasAttribute('data-cluster-render-node')?'render':'label'));rows.push(s);}return rows;};
 const t={installedAt:now(),ids:ids,flips:{},flip_basis:{},flip_attrs:{},hits:{},mut:0,
          prev:null,changes:[],change_n:0,scans:0,lastScan:-1e9,firstAt:null};
 for(const id of ids){t.hits[id]=document.querySelectorAll('[data-cluster-node="'+id+'"],[data-cluster-render-node="'+id+'"]').length;}
 t.prev=scan();t.scans=1;
 const scanDiff=()=>{const t2=window.__f02v4;if(!t2)return;t2.scans++;
   const cur=scan();const prev=t2.prev||[];
   const pmap={};for(const r of prev){pmap[r._k+'|'+r.id]=r;}
   const cmap={};for(const r of cur){cmap[r._k+'|'+r.id]=r;}
   for(const k in pmap){if(!cmap[k]){t2.change_n++;if(t2.changes.length<400){t2.changes.push({t:now(),id:pmap[k].id,k:pmap[k]._k,event:'removed',attr:null,from:null,to:null});}}}
   for(const k in cmap){if(!pmap[k]){t2.change_n++;if(t2.changes.length<400){t2.changes.push({t:now(),id:cmap[k].id,k:cmap[k]._k,event:'added',attr:null,from:null,to:null});}}}
   for(const r of cur){const k=r._k+'|'+r.id;const p=pmap[k];
     if(!p){continue;}
     for(const a of ATTRS){if(p[a]!==r[a]){
        t2.change_n++;
        if(t2.changes.length<400){t2.changes.push({t:now(),id:r.id,k:r._k,event:'attr',attr:a,from:(p[a]===undefined?null:p[a]),to:(r[a]===undefined?null:r[a])});}
     }}
   }
   t2.prev=cur;
 };
 const chk=()=>{const t2=window.__f02v4;if(!t2)return;t2.mut++;
   if(t2.firstAt==null)t2.firstAt=now();
   const tt=now();
   if(tt-t2.lastScan>=40){t2.lastScan=tt;scanDiff();}
   // all-node flip view (diagnostic policy in-page; covers child nodes too)
   const rows=t2.prev||[];
   for(const r of rows){
     const id=r.id; if(!id||t2.flips[id]!=null)continue;
     const st=r['data-cluster-state']||r['data-state']||'';
     const tr=r['data-cluster-terminated'];
     const act=r['data-node-activity'];
     const nt=r['data-cluster-node-terminal'];
     if(st==='cancelled'||st==='failed'||tr==='true'||act==='terminal'||nt==='cancelled'||nt==='failed'){
       t2.flips[id]=now();
       t2.flip_basis[id]='diag:'+JSON.stringify({k:r._k,state:st,term:tr,activity:act,node_terminal:nt});
       t2.flip_attrs[id]='';
     }
   }
 };
 const o=new MutationObserver(chk);
 o.observe(document.body,{subtree:true,attributes:true,childList:true,attributeFilter:%s});
 window.__f02v4=t;window.__f02v4o=o;chk();
 return {ids:ids,hits:t.hits,installedAt:t.installedAt,timeOrigin:performance.timeOrigin};
})()""" % (json.dumps(["__NONE__"]), json.dumps(ATTRS), json.dumps(ATTRS))

READ_V4 = r"""(()=>{const t=window.__f02v4||null;if(!t)return {present:false};
 return {present:true,installedAt:t.installedAt,timeOrigin:t.timeOrigin,hits:t.hits,
         flips:t.flips,flip_basis:t.flip_basis,flip_attrs:t.flip_attrs,firstAt:t.firstAt,
         mut:t.mut,scans:t.scans,change_n:t.change_n,changes:(t.changes||[]).slice(-300)};})()"""

# Root element reader: ALL elements carrying the root id (node + render-node) + the label
# chrome (terminal fact surface) if present.
ROOT_READ = r"""(()=>{const id=%s;const attrs=%s;
 const read=(e)=>{const o={};for(const a of attrs){const v=e.getAttribute(a);if(v!==null)o[a]=v;}
   return {anchor:(e.hasAttribute('data-cluster-node')?'node':(e.hasAttribute('data-cluster-render-node')?'render-node':'other')),attrs:o};};
 const els=Array.from(document.querySelectorAll('[data-cluster-node="'+id+'"],[data-cluster-render-node="'+id+'"]'));
 const label=document.querySelector('[data-cluster-label="'+id+'"]');
 return {present:els.length>0,n:els.length,els:els.map(read),
         label:label?read(label):null,
         t_page:performance.timeOrigin+performance.now()};})()"""

DEPTH0_JS = r"""(()=>{const out=[];for(const e of Array.from(document.querySelectorAll('[data-cluster-node]'))){
 const d=e.getAttribute('data-cluster-depth');if(d==='0'){out.push({id:e.getAttribute('data-cluster-node'),state:e.getAttribute('data-cluster-state')||e.getAttribute('data-state'),term:e.getAttribute('data-cluster-terminated'),activity:e.getAttribute('data-node-activity')});}}
 return {roots:out,all_nodes:document.querySelectorAll('[data-cluster-node]').length};})()"""

PAUSE_PROBE = r"""(()=>{const s=document.querySelector('svg.lucide-circle-pause');let b=s?s.closest('button'):null;
 if(!b){b=document.querySelector('[data-testid*="pause"],[aria-label*="\u6682\u505c"],[aria-label*="Pause"]');}
 return {present:!!b,disabled:b?!!b.disabled:null};})()"""

ENUM_IDS_JS = r"""(()=>{const s=new Set();
for(const a of ['data-cluster-node','data-cluster-render-node']){
  document.querySelectorAll('['+a+']').forEach(e=>{const v=e.getAttribute(a);if(v)s.add(v);});}
return Array.from(s);})()"""

NODE_COUNT_JS = r"""(()=>{const s=document.querySelector('svg.lucide-circle-pause');
 let b=s?s.closest('button'):null;
 if(!b){b=document.querySelector('[data-testid*="pause"],[aria-label*="\u6682\u505c"],[aria-label*="Pause"]');}
 return {nodes:document.querySelectorAll('[data-cluster-node]').length,
         labels:document.querySelectorAll('[data-cluster-label]').length,
         pause_present:!!b,pause_disabled:b?!!b.disabled:null};})()"""

# Prompts: ASCII-heavy by design (the Chinese literals live only here and are written as
# escapes-free UTF-8 text through the write tool, never round-tripped through PowerShell).
ROOT_ONLY_PROMPT = (
    "nonce={nonce}\n"
    "\u73b0\u5728\u5fc5\u987b\u771f\u5b9e\u6267\u884c\u4e00\u6b21 bash \u547d\u4ee4\uff1a"
    "ping -n 25 127.0.0.1\n"
    "\u6267\u884c\u5b8c\u6210\u540e\u53ea\u56de\u590d\u4e00\u884c OK-ROOT-{nonce}\u3002"
    "\u7981\u6b62\u53ea\u56de\u590d\u8ba1\u5212\u3002\n")

TREE2_PROMPT = (
    "nonce={nonce}\n"
    "\u4f60\u73b0\u5728\u5fc5\u987b\u771f\u5b9e\u8c03\u7528 task \u5de5\u5177"
    "\uff08subagent_type=general\uff09\uff0c\u6309\u987a\u5e8f\u4e00\u6b21\u4e00\u4e2a\uff0c\u5171 2 \u4e2a\uff1a\n"
    "1) description=TREE-C1-{nonce}\uff0csubagent_type=general\uff0cprompt=\u300e"
    "\u8bf7\u6267\u884c bash \u547d\u4ee4 ping -n 10 127.0.0.1\uff0c"
    "\u5b8c\u6210\u540e\u53ea\u56de\u590d OK-C1-{nonce}\u3002\u7acb\u523b\u6267\u884c\u3002\u300f\n"
    "2) description=TREE-C2-{nonce}\uff0csubagent_type=general\uff0cprompt=\u300e"
    "\u8bf7\u6267\u884c bash \u547d\u4ee4 ping -n 10 127.0.0.1\uff0c"
    "\u5b8c\u6210\u540e\u53ea\u56de\u590d OK-C2-{nonce}\u3002\u7acb\u523b\u6267\u884c\u3002\u300f\n"
    "\u4e24\u4e2a\u90fd\u8fd4\u56de\u540e\uff0c\u4f60\u5fc5\u987b\u5148\u81ea\u5df1\u771f\u5b9e\u6267\u884c\u4e00\u6b21 "
    "bash \u547d\u4ee4 ping -n 10 127.0.0.1\uff0c"
    "\u7136\u540e\u5206 3 \u6bb5\u5199\u6700\u7ec8\u6c47\u62a5\uff0c"
    "\u6bcf\u6bb5\u4e0d\u5c11\u4e8e 200 \u5b57\u7b26\uff0c"
    "\u9010\u6761\u590d\u8ff0 OK \u884c\u5e76\u52a0\u8bf4\u660e\u3002\n")


def _free_mb():
    try:
        return L.free_mb()
    except Exception:  # noqa: BLE001
        return None


async def _truth_terminal(root_k):
    try:
        rows = L._truth_events_by_type(root_k, "session.terminal", limit=10) or []
    except Exception as exc:  # noqa: BLE001
        return {"count": None, "null_reason": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    out = {"count": len(rows), "events": []}
    for r in rows:
        d = r.get("data") or {}
        out["events"].append({"reason": d.get("reason"), "terminal_id": d.get("terminal_id"),
                              "terminal_seq": d.get("terminal_seq"),
                              "error_code": d.get("error_code"),
                              "interrupt_id": d.get("interrupt_id")})
    return out


async def _truth_terminal_wait(root_k, want=1, budget_s=12.0):
    t0 = time.monotonic()
    last = await _truth_terminal(root_k)
    while time.monotonic() - t0 < budget_s and (last.get("count") or 0) < want:
        await asyncio.sleep(0.2)
        last = await _truth_terminal(root_k)
    last["waited_ms"] = round((time.monotonic() - t0) * 1000, 1)
    return last


async def _root_read(cdp, root_id):
    js = ROOT_READ % (json.dumps(root_id), json.dumps(ATTRS))
    try:
        return await cdp.eval(js, timeout=6) or {}
    except Exception as exc:  # noqa: BLE001
        return {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}


def _root_terminal_values(snap):
    vals = {"state": None, "terminated": None, "activity": None, "node_terminal": None}
    for e in (snap or {}).get("els") or []:
        a = e.get("attrs") or {}
        for k, key in (("state", "data-cluster-state"), ("terminated", "data-cluster-terminated"),
                       ("activity", "data-node-activity"),
                       ("node_terminal", "data-cluster-node-terminal")):
            if a.get(key) not in (None, ""):
                vals[k] = a.get(key)
    lab = (snap or {}).get("label") or {}
    la = lab.get("attrs") or {}
    if la.get("data-cluster-node-terminal"):
        vals["node_terminal"] = la.get("data-cluster-node-terminal")
    return vals


async def _heartbeat_loop():
    """The adapter's stall watchdog keys on stdout/progress growth; print flushes."""
    i = 0
    while True:
        i += 1
        print("PROGRESS " + json.dumps({"hb": i}), flush=True)
        await asyncio.sleep(4)


async def run(args, rec):
    deadline = time.monotonic() + float(args.deadline_s)
    asyncio.create_task(_heartbeat_loop())

    avail = _free_mb()
    rss = L.proc_rss_mb(os.getpid())
    kstat = L.http_json("GET", L.KERNEL + "/session" + L.ROOT_QUERY, timeout=8)
    hb = L.bridge_healthz()
    hbd = hb.get("data") if isinstance(hb.get("data"), dict) else (hb or {})
    rec["preflight"] = {"avail_mb": avail, "probe_rss_mb": rss,
                        "kernel_code": kstat.get("code"),
                        "kernel_base": L.KERNEL,
                        "bridge": {k: hbd.get(k) for k in ("pid", "kernelChannel",
                                                           "kernelBaseUrl")}}
    checks = {"avail_floor": (avail or 0) >= 6144,
              "rss_floor": (rss is None or rss < 1024),
              "kernel_api_200": int(kstat.get("code") or 0) == 200,
              "bridge_healthy": bool(hbd.get("pid")) and hbd.get("kernelChannel") == "up"}
    rec["preflight"]["checks"] = checks
    if not all(checks.values()):
        rec.update(verdict="BLOCKED",
                   reason="preflight_failed:" + ",".join(k for k, v in checks.items() if not v))
        return rec

    nonce = "ORACLE-%d" % int(time.time())
    rec["nonce"] = nonce

    async with rp.open_cdp() as cdp:
        await asyncio.wait_for(L.ensure_agents(cdp, 20), timeout=STEP_WALL_S)
        mad = await asyncio.wait_for(L.ensure_madoka_eureka(cdp, 35), timeout=STEP_WALL_S + 8)
        ui0 = await L.snap(cdp) or {}
        pre = {"route_agents": str(ui0.get("href") or "").endswith("#/agents"),
               "textarea_ready": (bool(ui0.get("textareaPresent"))
                                  and ui0.get("textareaDisabled") is False),
               "madoka_eureka": mad.get("ok") is True}
        rec["ui_preflight"] = pre
        if not all(pre.values()):
            rec.update(verdict="BLOCKED",
                       reason="ui_preflight_failed:" + ",".join(k for k, v in pre.items()
                                                                if not v))
            return rec

        rec["view_compact"] = await rp.ensure_cluster_compact(cdp)
        root_cherry, root_k = await asyncio.wait_for(
            P.bind_active_root(cdp, force_new=True), timeout=STEP_WALL_S)
        rec["bind"] = {"cherry": root_cherry, "kernel": root_k}

        prompt = (ROOT_ONLY_PROMPT if args.mode == "root_only" else TREE2_PROMPT).format(
            nonce=nonce)
        if args.mode == "tree4":
            # Same 13-session tree family the KPI root-stop flow builds (4 children x
            # 2 grandchildren + root self ping + 3 report segments), ping_n=1 so the tree
            # fills in tens of seconds and the composer pause appears while the root streams.
            import stop_pilot_r17 as S  # noqa: E402  (intact prompt builder)
            prompt = S.tree_prompt_v3(nonce, 1, children=4)
        inj = await asyncio.wait_for(P.inject_robust(cdp, prompt), timeout=STEP_WALL_S)
        rec["inject"] = {"ok": bool(inj.get("ok")), "detail": inj}
        if not inj.get("ok"):
            rec.update(verdict="UNDECIDABLE", reason="injection_not_established")
            return rec

        # resolve the rendered root (authoritative UI id) + id alignment evidence
        dom_root = None
        t0 = time.monotonic()
        while time.monotonic() < min(deadline - 40, t0 + 15):
            d0 = await cdp.eval(DEPTH0_JS, timeout=5) or {}
            roots = d0.get("roots") or []
            if roots:
                dom_root = sorted([r.get("id") for r in roots if r.get("id")])[-1]
                rec["depth0"] = d0
                break
            await asyncio.sleep(0.3)
        rec["root_id_alignment"] = {"bind_cherry": root_cherry, "dom_root": dom_root,
                                    "same": bool(dom_root and dom_root == root_cherry),
                                    "kernel": root_k}
        root_id = dom_root or root_cherry
        if not root_id:
            rec.update(verdict="UNDECIDABLE", reason="root_id_not_resolved")
            return rec
        rec["root_id_used"] = root_id
        rec["root_attrs_before"] = await _root_read(cdp, root_id)

        ids = await cdp.eval(ENUM_IDS_JS, timeout=6) or []
        for cand in (root_id, root_cherry):
            if cand and cand not in ids:
                ids.append(cand)
        rec["ids_at_install"] = ids
        obs = await cdp.eval(OBS_V4.replace('["__NONE__"]', json.dumps(ids)), timeout=8) or {}
        rec["observer_install"] = obs
        installed_at = obs.get("installedAt")

        # wait for the KPI-shaped condition (tree4: >=10 nodes) AND pause availability.
        pause = {}
        want_nodes = 10 if args.mode == "tree4" else 1
        trace = []
        while time.monotonic() < min(deadline - 22, t0 + 72):
            pause = await cdp.eval(NODE_COUNT_JS, timeout=4) or {}
            if len(trace) < 180:
                trace.append({"t_s": round(time.monotonic() - t0, 1),
                              "nodes": pause.get("nodes"), "labels": pause.get("labels"),
                              "pause": pause.get("pause_present")})
            if (int(pause.get("nodes") or 0) >= want_nodes
                    and pause.get("pause_present")
                    and pause.get("pause_disabled") is not True):
                break
            await asyncio.sleep(POLL_S)
        rec["gate_trace"] = trace
        rec["gate_reached"] = bool(int(pause.get("nodes") or 0) >= want_nodes
                                   and pause.get("pause_present")
                                   and pause.get("pause_disabled") is not True)
        rec["pause_probe"] = pause
        if not rec["gate_reached"]:
            rec.update(verdict="UNDECIDABLE",
                       reason="gate_not_reached(nodes=%s,pause=%s)" % (
                           pause.get("nodes"), pause.get("pause_present")))
            return rec

        rec["root_attrs_at_pause"] = await _root_read(cdp, root_id)
        rec["tree_at_pause"] = await cdp.eval(TREE_SNAP, timeout=6)

        pc = await rp.real_click(cdp, rp.PAUSE_SEL, note="oracle diag root-stop pause")
        if not (pc.get("ok") and int(pc.get("trusted_n") or 0) >= 2
                and ((pc.get("hit") or {}).get("inAnchor") is True)):
            fsx = await rp.ensure_cluster_compact(cdp)
            rec["fs_exit_retry"] = fsx
            await asyncio.sleep(0.15)
            pc = await rp.real_click(cdp, rp.PAUSE_SEL, note="oracle diag pause retry")
        rec["pause"] = pc
        if not (pc.get("ok") and int(pc.get("trusted_n") or 0) >= 2
                and ((pc.get("hit") or {}).get("inAnchor") is True)):
            rec.update(verdict="UNDECIDABLE", reason="pause_pointer_gate_failed")
            return rec
        t_stop = pc.get("t_stop")
        rec["t_stop"] = t_stop
        rec["observer_install_to_stop_ms"] = (
            round(float(t_stop) - float(installed_at), 1)
            if (t_stop is not None and installed_at is not None) else None)

        # timed sampling
        t_click = time.monotonic()
        samples = []
        for off in SAMPLE_OFFSETS:
            if time.monotonic() > deadline - 14:
                samples.append({"offset_s": off, "skipped": "deadline"})
                continue
            wait = t_click + off - time.monotonic()
            if wait > 0:
                await asyncio.sleep(wait)
            s = {"offset_s": off,
                 "at_monotonic_ms": round((time.monotonic() - t_click) * 1000, 1),
                 "root": await _root_read(cdp, root_id),
                 "tree": await cdp.eval(TREE_SNAP, timeout=6)}
            samples.append(s)
        rec["samples"] = samples

        rd = await cdp.eval(READ_V4, timeout=6) or {}
        rec["observer_read"] = rd
        rec["flips"] = {k: v for k, v in (rd.get("flips") or {}).items() if v is not None}
        rec["t_ui_naive"] = (rd.get("flips") or {}).get(root_id)

        # second evidence source (kernel) -- NOT t_ui
        rec["terminal"] = await _truth_terminal_wait(root_k)
        try:
            statuses = L.kernel_map_status() or {}
            rec["kernel_status"] = {"root": statuses.get(root_k),
                                    "busy_n": sum(1 for v in statuses.values() if v == "busy")}
        except Exception as exc:  # noqa: BLE001
            rec["kernel_status"] = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
        rec["root_attrs_final"] = await _root_read(cdp, root_id)
        rec["tree_final"] = await cdp.eval(TREE_SNAP, timeout=6)

        trail = [_root_terminal_values(s.get("root")) for s in samples if not s.get("skipped")]
        rec["root_terminal_trail"] = trail
        saw_terminal = any(
            v.get("state") in ("cancelled", "failed") or v.get("terminated") == "true"
            or v.get("activity") == "terminal"
            or v.get("node_terminal") in ("cancelled", "failed")
            for v in trail)
        rec["root_terminal_seen"] = saw_terminal
        rec["diagnosis_local"] = ("root_terminal_visible" if saw_terminal
                                  else "root_no_terminal_transition_observed")
        rec.update(verdict="PASS" if saw_terminal else "UNDECIDABLE",
                   reason=("root_terminal_visible" if saw_terminal
                           else "root_no_terminal_transition_observed"))
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case-id", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--mode", default="root_only", choices=["root_only", "tree2", "tree4"])
    ap.add_argument("--deadline-s", type=float, default=CASE_BUDGET_S)
    args = ap.parse_args()

    t0 = time.monotonic()
    rec = {"schema": "r17.oracle.diag.v4", "case_id": args.case_id, "mode": args.mode,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "verdict": None, "reason": "",
           "pointer_mode": "real", "dom_click_used": False}
    try:
        rec = asyncio.run(asyncio.wait_for(run(args, rec), timeout=float(args.deadline_s) + 8))
    except asyncio.TimeoutError:
        rec.update(verdict="UNDECIDABLE", reason="diag_deadline_exceeded")
    except Exception as exc:  # noqa: BLE001
        rec.update(verdict="UNDECIDABLE",
                   reason="%s:%s" % (type(exc).__name__, str(exc)[:300]),
                   traceback=traceback.format_exc()[-1500:])
    rec["wall_actual_s"] = round(time.monotonic() - t0, 2)
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "%s.oracle_diag.json" % args.case_id)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"case_id": args.case_id, "verdict": rec.get("verdict"),
                      "reason": rec.get("reason"),
                      "root_terminal_seen": rec.get("root_terminal_seen"),
                      "t_stop": rec.get("t_stop"),
                      "out": path}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
