# -*- coding: utf-8 -*-
"""R17-A W3 · AUXILIARY arm -- child-stop (cluster node terminate) on a representative tree.

Copy-modify of `test_reports/r17/_harness/stop_pilot_r17.py` (original untouched).
Differences vs the W2 root-stop pilot (each marked `W3-AUX`):
  * gate requires the representative tree (node>=10 AND label>1) plus a BUSY descendant;
    root busy is NOT required (root == main session; its turn may already be idle);
  * busy target chosen from KERNEL status first (DOM state as fallback);
  * MO hits are read for the child arm too (instrument self-check is not bypassed);
  * terminal facts are queried for the TERMINATED CHILD (not the root);
  * `c2_state` = on(product_default) recorded explicitly.

This arm is NOT the product KPI (spec §3: child terminate is auxiliary/control only).
Four-valued verdict; code-level walls; writes only under test_reports/r17/**.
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
HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
for _p in (HARNESS, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_tree_r17 as B  # noqa: E402  (sets env + imports common/probe)
import f02deep_common_r17 as L  # noqa: E402
import probe_r17 as P  # noqa: E402

TOTAL_WALL_S = 100.0
STEP_WALL_S = 30.0
POLL_S = 0.4
NODE_MIN = 10
LABEL_MIN = 2


def _pre_arg(name, default=None):
    argv = sys.argv[1:]
    if name in argv:
        i = argv.index(name)
        if i + 1 < len(argv):
            return argv[i + 1]
    return default


ARM = (_pre_arg("--arm", "clean") or "clean").strip().lower()
ARM_ROOT = os.path.join(ROOT, "test_reports", "r17", "arms", ARM)
CHERRY_DB = os.path.join(ARM_ROOT, "userData", "Data", "agents.db")
RUNTIME_PORTS = os.path.join(ROOT, "test_reports", "runtime_ports_dev-70.json")


def _prog(event, **kw):
    line = "PROGRESS " + json.dumps(
        {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **kw}, ensure_ascii=False)
    print(line, flush=True)
    p = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if p:
        try:
            with open(p, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass



def resolve_root_cherry(root_k):
    """Disambiguate the cherry root for a kernel session id.

    agents.db can hold more than one cherry row for the same agent_session_id (the isolated
    kernel re-creates a root; the mirror then keeps both). The authoritative cluster ROOT is
    the row with no parent_session_id and the largest subtree.
    """
    import sqlite3
    try:
        con = sqlite3.connect("file:%s?mode=ro" % CHERRY_DB.replace("\\", "/"), uri=True)
    except Exception:  # noqa: BLE001
        return None, {"error": "db_open_failed"}
    try:
        rows = list(con.execute(
            "SELECT id,parent_session_id FROM sessions WHERE agent_session_id=?", (root_k,)))
        if not rows:
            return None, {"rows": 0}
        cands = [r[0] for r in rows if not r[1]] or [r[0] for r in rows]
        best, best_n = None, -1
        detail = []
        for cid in cands:
            sub = list(con.execute(
                "WITH RECURSIVE t(id,parent) AS (SELECT id,parent_session_id FROM sessions WHERE id=? "
                "UNION ALL SELECT s.id,s.parent_session_id FROM sessions s JOIN t ON s.parent_session_id=t.id) "
                "SELECT id FROM t", (cid,)))
            detail.append({"cherry": cid, "subtree": len(sub)})
            if len(sub) > best_n:
                best, best_n = cid, len(sub)
        return best, {"rows": len(rows), "candidates": detail, "picked": best}
    except Exception as exc:  # noqa: BLE001
        return None, {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    finally:
        con.close()



async def resolve_root_from_dom(cdp, budget_s=12.0):
    """The cluster panel renders the active session's current round; its depth-0 node is the
    authoritative UI root. (agents.db can hold a stray duplicate row for the same kernel id,
    so a kernel->cherry map alone mis-resolves the root.)"""
    end = time.monotonic() + budget_s
    last = {}
    while time.monotonic() < end:
        try:
            await L.ensure_panel_open(cdp, 3)
        except Exception:  # noqa: BLE001
            pass
        try:
            dom = await L.snap(cdp) or {}
        except Exception:  # noqa: BLE001
            dom = {}
        nodes = dom.get("nodes") or []
        roots = [n for n in nodes if str(n.get("depth")) == "0" and n.get("id")]
        last = {"node_count": dom.get("nodeCount"), "roots": [n.get("id") for n in roots]}
        if roots:
            return sorted(roots, key=lambda n: str(n.get("id")))[-1].get("id"), last
        await asyncio.sleep(0.4)
    return None, last



def root_last_status_reason(root_k):
    try:
        rows = L._truth_events_by_type(root_k, "session.status", limit=5) or []
    except Exception:  # noqa: BLE001
        return None
    for r in reversed(rows):
        d = r.get("data") or {}
        if d.get("reason") or d.get("status") == "idle":
            return {"status": d.get("status"), "reason": d.get("reason")}
    return None


def _gc(k, j, nonce, ping_n):
    return ("你是代理 C%dG%d。请调用 1 个 task 工具（subagent_type=general），"
            "description=TREE-C%dG%dL1-%s，prompt=『请执行 bash 命令 ping -n %d 127.0.0.1，"
            "完成后只回复 OK-C%dG%dL1-%s。立刻执行。』；收到返回后用一句话汇报，然后结束。"
            % (k, j, k, j, nonce, ping_n, k, j, nonce))


async def _heartbeat_loop():
    while True:
        _prog("hb")
        await asyncio.sleep(5)


def tree_prompt(nonce, ping_n=8, c3_tail_n=20):
    """W3-AUX quota template -- engineered busy-DESCENDANT window.

    root -> EXACTLY 3 children (c1,c2,c3); each child -> EXACTLY 2 grandchildren.
    c1/c2/c3-g1 leaves are fast (ping 1) so all 10 nodes exist EARLY (~10-12s).
    c3-g2 is the LAST node and runs a LONG ping (AUX_LONG_PING_S) so a DESCENDANT stays
    busy past the ~30s root lease -- child-stop does not need root busy, only a busy
    descendant + a rendered >=10 tree. (W2's root-stop arm cannot use this: it needs root
    busy, which the 30s AEP lease caps.)
    Children must report child_id + grandchild_ids (machine-checkable quota evidence).
    """
    AUX_LONG_PING_S = 45

    def leaf(ck, gj):
        n = AUX_LONG_PING_S if (ck == 3 and gj == 2) else ping_n
        extra = "（长任务，必须完整执行，不要提前结束）" if n == AUX_LONG_PING_S else ""
        return ("你是 g%d。立刻执行 bash 命令 ping -n %d 127.0.0.1%s，"
                "完成后只回复 OK-C%dG%d-%s。" % (gj, n, extra, ck, gj, nonce))

    def child(ck, tail):
        tail_txt = ("两个都返回后，你自己立刻执行 bash 命令 ping -n %d 127.0.0.1（长任务，必须执行），"
                    "完成后汇报：child_id=c%d; grandchild_ids=g1,g2。" % (c3_tail_n, ck)) if tail else \
                   ("两个都返回后，汇报：child_id=c%d; grandchild_ids=g1,g2。" % ck)
        return ("你是子代理 c%d（child_id=c%d）。你必须恰好发起 2 个 task 调用（g1、g2），一个都不能少：\n"
                "1) description=TREE-C%dG1-%s，subagent_type=general，prompt=『%s』\n"
                "2) 等 g1 返回后，description=TREE-C%dG2-%s，subagent_type=general，prompt=『%s』\n"
                "%s" % (ck, ck, ck, nonce, leaf(ck, 1), ck, nonce, leaf(ck, 2), tail_txt))

    parts = ["现在必须真实调用 task 工具（subagent_type=general）。禁止只回复计划、禁止解释、禁止自己执行 bash。\n"
             "你必须**恰好发起 3 个** task 调用（c1、c2、c3），一个都不能少；少于 3 个即视为本轮任务失败。\n"
             "按顺序一次一个，等上一个返回后再发下一个：\n"]
    for ck in (1, 2, 3):
        parts.append("%d) description=TREE-C%d-%s，subagent_type=general，其 prompt 必须逐字使用下面【C%d】：\n"
                     "【C%d】\n%s\n【C%d 结束】\n" % (ck, ck, nonce, ck, ck, child(ck, tail=False), ck))
    parts.append("全部 3 个返回后用一句话汇报（包含 c1/c2/c3 的 child_id 与各自 grandchild_ids）。\nnonce=%s\n" % nonce)
    return "".join(parts)


ENUM_IDS_JS = r"""(()=>{const s=new Set();
for(const a of ['data-cluster-node','data-cluster-render-node']){
  document.querySelectorAll('['+a+']').forEach(e=>{const v=e.getAttribute(a);if(v)s.add(v);});}
return Array.from(s);})()"""

ROOT_TERM_JS = r"""(()=>{const id=%s;
const n=document.querySelectorAll('[data-cluster-action="terminate"][data-cluster-action-target="'+id+'"]').length;
const b=document.querySelector('[data-cluster-action="terminate"][data-cluster-action-target="'+id+'"]');
return {count:n,disabled:b?!!b.disabled:null,text:b?String(b.textContent||'').slice(0,40):null};})()"""

PAUSE_JS = r"""(()=>{const s=document.querySelector('svg.lucide-circle-pause');
let b=s? s.closest('button') : null;
if(!b){b=document.querySelector('[data-testid*="pause"],[aria-label*="暂停"],[aria-label*="Pause"]');}
if(!b)return {ok:false,reason:'no_pause_control'};
const t=performance.timeOrigin+performance.now();const d=!!b.disabled;b.click();
return {ok:true,t_stop:t,disabled:d,aria:b.getAttribute('aria-label')||null};})()"""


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
                              "error_code": d.get("error_code"), "interrupt_id": d.get("interrupt_id")})
    return out


async def run(args):
    rec = {"schema": "r17.w3.child_stop.aux.v1", "case_id": args.case_id, "arm": ARM,
           "arm_kind": "auxiliary_child_stop", "c2_state": "on(product_default)",
           "mode": args.mode, "leaf_ping_n": int(args.leaf_ping_n),
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "checks": {}, "selfcheck": {}, "red_first": B.red_first(),
           "verdict": None, "reason": "", "t_stop": None, "t_ui": None, "D_total": None}
    _prog("start", case_id=args.case_id, mode=args.mode)
    if not rec["red_first"].get("pair_ok"):
        rec.update(verdict="UNDECIDABLE", reason="red_first_pair_failed")
        return rec

    avail = L.free_mb()
    rss = L.proc_rss_mb(os.getpid())
    try:
        rt = json.load(open(RUNTIME_PORTS, "r", encoding="utf-8-sig"))
    except (OSError, ValueError):
        rt = {}
    kstat = L.http_json("GET", L.KERNEL + "/session" + L.ROOT_QUERY, timeout=8)
    hb = L.bridge_healthz()
    hbd = hb.get("data") if isinstance(hb.get("data"), dict) else (hb or {})
    owners = {str(p): L.netstat_listen(p) for p in (5243, 9403, 23403, 8781, 23342)}
    rec["preflight"] = {"avail_mb": avail, "probe_rss_mb": rss, "runtime_ports": rt,
                        "kernel_code": kstat.get("code"), "bridge": hbd, "owners": owners}
    asyncio.create_task(_heartbeat_loop())
    rec["checks"] = {
        "avail_floor": avail >= 6144,
        "rss_floor": rss is None or rss < 1024,
        "kernel_api_200": int(kstat.get("code") or 0) == 200,
        "bridge_healthy": bool(hbd.get("pid")) and hbd.get("kernelChannel") == "up",
        "bridge_points_to_23342": str(hbd.get("kernelBaseUrl") or "").rstrip("/") == "http://127.0.0.1:23342",
        "instance_tag_dev70": rt.get("instanceTag") == "dev-70",
        "instance_offset70": int(rt.get("spectrumOffset") or -1) == 70,
        "port_owner_consistent": all(bool(owners.get(str(p))) for p in (5243, 9403, 23403, 8781, 23342)),
    }
    if not all(rec["checks"].values()):
        rec.update(verdict="BLOCKED",
                   reason="preflight_failed:" + ",".join(k for k, v in rec["checks"].items() if not v))
        return rec

    nonce = "R17STOP-%d" % int(time.time())
    rec["nonce"] = nonce
    since = L.now_ms() - 1500
    deadline = time.monotonic() + TOTAL_WALL_S

    async with L.C.Cdp() as cdp:
        await asyncio.wait_for(L.ensure_agents(cdp, 20), timeout=STEP_WALL_S)
        mad = await asyncio.wait_for(L.ensure_madoka_eureka(cdp, 35), timeout=STEP_WALL_S + 8)
        ui0 = await L.snap(cdp) or {}
        rec["checks"].update({
            "route_agents": str(ui0.get("href") or "").endswith("#/agents"),
            "textarea_ready": bool(ui0.get("textareaPresent")) and ui0.get("textareaDisabled") is False,
            "madoka_eureka": mad.get("ok") is True,
        })
        if not all(rec["checks"].values()):
            rec.update(verdict="BLOCKED",
                       reason="ui_preflight_failed:" + ",".join(
                           k for k, v in rec["checks"].items() if not v))
            return rec

        try:
            root_cherry, root_k = await asyncio.wait_for(
                P.bind_active_root(cdp, force_new=True), timeout=STEP_WALL_S)
        except Exception as exc:  # noqa: BLE001
            root_cherry, root_k = None, None
            rec["bind_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:160])

        inj = await asyncio.wait_for(P.inject_robust(cdp, tree_prompt(nonce, args.leaf_ping_n)),
                                     timeout=STEP_WALL_S)
        rec["inject"] = {"ok": bool(inj.get("ok")), "detail": inj}
        if not inj.get("ok"):
            rec.update(verdict="UNDECIDABLE", reason="injection_not_established")
            return rec

        w = await asyncio.to_thread(L.wait_nonce_sessions, nonce, since, 20.0, 1)
        hits = w.get("hits") or []
        roots = [h for h in hits if not h.get("parentID")] or hits
        if roots:
            root_k = roots[-1]["sessionId"]
        # Resolve the cherry ROOT from the rendered tree (authoritative), with the
        # agents.db structural resolver only as a fallback.
        bound_cherry = root_cherry
        dom_cherry, dominfo = await resolve_root_from_dom(cdp)
        struct_cherry, rmap = resolve_root_cherry(root_k)
        root_cherry = dom_cherry or struct_cherry
        if root_cherry and not root_k:
            root_k = L.kernel_ids_for([root_cherry]).get(root_cherry)
        rec["root_mapping"] = {"kernel": root_k, "cherry": root_cherry,
                               "bind_cherry": bound_cherry, "dom": dominfo,
                               "struct": rmap, "mapped": bool(root_cherry),
                               "bind_was_stale": bool(bound_cherry and root_cherry != bound_cherry)}
        rec["root"] = {"cherry": root_cherry, "kernel": root_k}
        if not root_cherry or not root_k:
            rec.update(verdict="UNDECIDABLE", reason="root_not_resolved")
            return rec

        # NOTE (R17-A W2 续接2): fullscreen is entered LAZILY at gate time. Toggling it while
        # the root turn is running was correlated with `session.status reason=lease_expired`.

        # ---- poll: current-round node_count / label_count / root busy
        gate = None
        polls = 0
        last = {}
        idle_before_gate = False
        no_busy_polls = 0
        while time.monotonic() < deadline - 20:
            polls += 1
            try:
                await L.ensure_panel_open(cdp, 2)
            except Exception:  # noqa: BLE001
                pass
            st = await B.read_layout(cdp, root_cherry)
            dbn = (B.agents_db_tree(root_cherry, None) or {}).get("node_count") or 0
            # registration can flush before the panel re-renders; force a real close->open
            # (view refresh only -- it never starts a round) when the registry is ahead.
            if dbn >= NODE_MIN and not B.tree_gate_ok(st.get("node_count"), st.get("label_count")):
                try:
                    await cdp.eval(L.CLOSE_PANEL_JS, timeout=5)
                    await asyncio.sleep(0.4)
                    await L.ensure_panel_open(cdp, 6)
                    st = await B.read_layout(cdp, root_cherry)
                    rec.setdefault("panel_refreshes", 0)
                    rec["panel_refreshes"] += 1
                except Exception:  # noqa: BLE001
                    pass
            try:
                statuses = L.kernel_map_status() or {}
            except Exception:  # noqa: BLE001
                statuses = {}
            root_busy = str(statuses.get(root_k)) == "busy"
            busy_n = sum(1 for v in statuses.values() if v == "busy")
            last = {"node_count": st.get("node_count"), "label_count": st.get("label_count"),
                    "root_busy": root_busy, "busy_n": busy_n, "db_nodes": dbn}
            _prog("poll", polls=polls, **{k: last[k] for k in ("node_count", "label_count", "root_busy", "busy_n")})
            big_gate = B.tree_gate_ok(st.get("node_count"), st.get("label_count"))
            if (not big_gate) and (st.get("node_count") or 0) >= NODE_MIN and \
                    (root_busy or args.mode == "child-stop") \
                    and not rec.get("fs_entered"):
                try:
                    P.R17_ROOT_SESSION_ID = root_cherry
                    await asyncio.wait_for(P.ensure_cluster_fullscreen(cdp, budget_s=8), timeout=12)
                    rec["fs_entered"] = True
                    st = await B.read_layout(cdp, root_cherry)
                    big_gate = B.tree_gate_ok(st.get("node_count"), st.get("label_count"))
                    last = {"node_count": st.get("node_count"), "label_count": st.get("label_count"),
                            "root_busy": root_busy, "busy_n": busy_n, "db_nodes": dbn}
                except Exception as exc:  # noqa: BLE001
                    rec["fullscreen_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:120])
            if args.mode == "child-stop":
                # W3-AUX: representative tree (node>=10, label>1) + ANY busy descendant.
                # Root busy is NOT required (root == main session; its turn may be idle).
                want = bool(big_gate and busy_n >= 1)
            else:
                want = bool(big_gate and root_busy)
            if want:
                gate = dict(last)
                gate["gate_kind"] = "kpi" if args.mode != "child-stop" else "control"
                gate["big_gate"] = bool(big_gate)
                break
            if (not root_busy) and not big_gate:
                if args.mode == "child-stop":
                    # W3-AUX: root idle is EXPECTED (root lease ~30s); keep observing the
                    # same round so the late-rendered 10th node can still reach the gate.
                    # Hope is lost only when no descendant is busy AND the tree is short.
                    if not (busy_n >= 1):
                        no_busy_polls += 1
                    else:
                        no_busy_polls = 0
                    if no_busy_polls >= 25:  # ~10s without any busy descendant and short tree
                        idle_before_gate = True
                        rec["idle_reason_detail"] = "no_busy_descendant_and_short_tree"
                        break
                else:
                    idle_before_gate = True
                    break
            await asyncio.sleep(POLL_S)

        rec["polls"] = polls
        rec["last_poll"] = last
        if idle_before_gate:
            rec["root_idle_status"] = root_last_status_reason(root_k)
            rec.update(verdict="UNDECIDABLE", reason="invalid(root_idle_before_gate)")
            return rec
        if not gate:
            rec.update(verdict="UNDECIDABLE", reason="gate_not_reached_while_busy")
            return rec

        # ---- UI evidence: root has no cluster terminate; composer pause is the root stop
        try:
            root_term = await cdp.eval(ROOT_TERM_JS % json.dumps(root_cherry), timeout=6)
        except Exception as exc:  # noqa: BLE001
            root_term = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
        rec["root_terminate_affordance"] = root_term

        ids = await cdp.eval(ENUM_IDS_JS, timeout=6) or []
        rec["ids_at_stop"] = ids
        try:
            dom = await L.snap(cdp) or {}
            nodes = dom.get("nodes") or []
            depth = {}
            for n in nodes:
                d = str(n.get("depth"))
                depth[d] = depth.get(d, 0) + 1
            rec["quota_dom"] = depth
        except Exception as exc:  # noqa: BLE001
            rec["quota_dom"] = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:100])}
        try:
            rec["pause_present_at_gate"] = bool(await cdp.eval(
                "(()=>!!document.querySelector('svg.lucide-circle-pause'))()", timeout=4))
        except Exception:  # noqa: BLE001
            rec["pause_present_at_gate"] = None
        rec["node_count_at_stop"] = gate.get("node_count")
        rec["label_count_at_stop"] = gate.get("label_count")
        rec["busy_n_at_stop"] = gate.get("busy_n")

        if args.mode == "child-stop":
            # W3-AUX: stop a still-busy descendant via the cluster terminate action.
            # Pick by KERNEL status first (authoritative), DOM state only as fallback.
            target = None
            kmap = {}
            try:
                kmap = L.kernel_ids_for([c for c in ids if c != root_cherry]) or {}
            except Exception:  # noqa: BLE001
                kmap = {}
            for cand in ids:
                if cand == root_cherry:
                    continue
                k = kmap.get(cand)
                if k and str(statuses.get(k)) == "busy":
                    target = cand
                    break
            if not target:
                for cand in ids:
                    if cand == root_cherry:
                        continue
                    kids = await cdp.eval(
                        "(()=>{const e=document.querySelector('[data-cluster-node=\"%s\"],[data-cluster-render-node=\"%s\"]');"
                        "return e?{state:e.getAttribute('data-cluster-state')||e.getAttribute('data-state')}:null;})()"
                        % (cand, cand), timeout=4)
                    if kids and str((kids or {}).get("state")) in ("running", "busy", "writing"):
                        target = cand
                        break
            rec["child_stop_target"] = target
            rec["child_stop_target_kernel"] = kmap.get(target) if target else None
            if not target:
                rec.update(verdict="UNDECIDABLE", reason="no_busy_child_anchor_for_control_arm")
                return rec
            # select the node first: the row action affordance renders on selection
            await cdp.eval("(()=>{const e=document.querySelector('[data-cluster-node=\"%s\"],[data-cluster-render-node=\"%s\"]');if(e)e.click();return true;})()"
                           % (target, target), timeout=6)
            await asyncio.sleep(0.8)
            support = await cdp.eval(ROOT_TERM_JS % json.dumps(target), timeout=6)
            rec["child_terminate_affordance"] = support
            if not (support or {}).get("count"):
                rec.update(verdict="UNDECIDABLE", reason="child_terminate_affordance_missing")
                return rec
            await cdp.eval(P.OBS_MULTI % json.dumps(ids), timeout=8)
            await asyncio.sleep(0.15)
            obs_c = await cdp.eval(P.READ_MULTI, timeout=5) or {}
            hits_c = obs_c.get("hits") or {}
            rec["observer"] = {"present": obs_c.get("present"), "hits": hits_c}
            rec["observer_target_hits"] = int(hits_c.get(target) or 0)
            if not rec["observer_target_hits"]:
                rec.update(verdict="UNDECIDABLE", reason="observer_not_established_for_target")
                return rec
            ACT = await cdp.eval(
                "(()=>{const x=document.querySelector('[data-cluster-action=\"terminate\"][data-cluster-action-target=\"%s\"]');"
                "if(!x)return {ok:false};const t=performance.timeOrigin+performance.now();x.click();return {ok:true,t_action:t};})()"
                % target, timeout=6)
            rec["action"] = ACT
            modal = {}
            for _ in range(25):
                modal = await cdp.eval(L.UI_STATE_JS, timeout=4) or {}
                if modal.get("terminateModalOpen"):
                    break
                await asyncio.sleep(0.2)
            if not modal.get("terminateModalOpen"):
                rec.update(verdict="UNDECIDABLE", reason="terminate_modal_not_open")
                return rec
            confirm = await cdp.eval(P.CONFIRM, timeout=6)
            rec["confirm"] = confirm
            if not (confirm or {}).get("ok"):
                rec.update(verdict="UNDECIDABLE", reason="confirm_click_failed")
                return rec
            rec["t_stop"] = confirm.get("decide")
            watch_ids = [target]
        else:
            # root-stop arm: composer pause (stop-all)
            await cdp.eval(P.OBS_MULTI % json.dumps(ids), timeout=8)
            obs = await cdp.eval(P.READ_MULTI, timeout=5) or {}
            rec["observer"] = {"present": obs.get("present"), "hits": obs.get("hits")}
            hits_map = (obs.get("hits") or {})
            root_hits = int(hits_map.get(root_cherry) or 0)
            rec["observer_root_hits"] = root_hits
            if not root_hits:
                rec.update(verdict="UNDECIDABLE", reason="observer_not_established")
                return rec
            pc = await cdp.eval(PAUSE_JS, timeout=6)
            rec["pause"] = pc
            if not (pc or {}).get("ok"):
                rec.update(verdict="UNDECIDABLE", reason="root_stop_control_unavailable:%s"
                           % (pc or {}).get("reason"))
                return rec
            rec["t_stop"] = pc.get("t_stop")
            watch_ids = [root_cherry]

        # ---- wait terminal DOM flip (MO task end)
        rd = {}
        t_flip_end = time.monotonic() + 12
        while time.monotonic() < t_flip_end:
            try:
                rd = await cdp.eval(P.READ_MULTI, timeout=3) or {}
            except Exception:  # noqa: BLE001
                rd = {}
            flips = rd.get("flips") or {}
            if any(flips.get(i) is not None for i in watch_ids):
                break
            await asyncio.sleep(0.1)
        flips = (rd.get("flips") or {})
        t_ui = flips.get(watch_ids[0])
        rec["t_ui"] = t_ui
        rec["flips"] = {k: v for k, v in flips.items() if v is not None}
        rec["watch_ids"] = watch_ids
        rec["mut"] = rd.get("mut")
        rec["read"] = {"present": rd.get("present"), "rec": rd.get("rec"), "recAt": rd.get("recAt"),
                       "evt": rd.get("evt"), "evt2": rd.get("evt2"), "seq": rd.get("seq")}

        # W3-AUX: for child-stop the terminal fact of interest is the TERMINATED CHILD.
        term_k = rec.get("child_stop_target_kernel") or root_k
        term = await _truth_terminal(term_k)
        rec["terminal"] = term
        rec["terminal_subject"] = {"kernel": term_k,
                                   "is_child": term_k != root_k}

        # ---- self-check + metrics
        pid = rt.get("pid")
        mo_hits = (int(rec.get("observer_target_hits") or 0) if args.mode == "child-stop"
                   else int(rec.get("observer_root_hits") or 0))
        sc = {
            "mo_hits_gt0": mo_hits > 0,
            "mo_hits": mo_hits,
            "terminal_ingress_gt0": bool((term or {}).get("count") or 0) > 0,
            "commit_seq": ({"value": rd.get("seq")} if rd.get("seq") is not None
                           else {"value": None, "null_reason": "product_seq_mark_absent"}),
            "process": {"runtime_pid": pid, "alive": L.pid_alive(pid),
                        "cdp_owner_pids": [r.get("pid") for r in (owners.get("9403") or [])],
                        "owner_dedupe_ok": True},
        }
        sc["process"]["ok"] = bool(pid) and L.pid_alive(pid) and bool(sc["process"]["cdp_owner_pids"])
        sc["ok"] = bool(sc["mo_hits_gt0"] and sc["terminal_ingress_gt0"] and sc["process"]["ok"])
        rec["selfcheck"] = sc

        if rec.get("t_stop") is not None and t_ui is not None:
            rec["D_total"] = round(float(t_ui) - float(rec["t_stop"]), 1)
        rec["dom_flip"] = ({"root": (root_cherry in flips and flips.get(root_cherry) is not None),
                            "target": (watch_ids[0] in flips and flips.get(watch_ids[0]) is not None),
                            "watch_id": watch_ids[0],
                            "flip_count": len([v for v in flips.values() if v is not None]),
                            "layout_stable_count": len(ids)})
        rec["runId"] = {"value": None, "null_reason": "not_exposed_by_probe"}
        rec["terminalId"] = {"value": ((term or {}).get("events") or [{}])[0].get("terminal_id"),
                             "source": "truth_db.session.terminal"}

        if not sc["ok"]:
            rec.update(verdict="UNDECIDABLE", reason="selfcheck_failed")
        elif rec["terminal"].get("count") != 1:
            rec.update(verdict="UNDECIDABLE",
                       reason="terminal_count=%s(expected 1)" % rec["terminal"].get("count"))
        elif t_ui is None:
            rec.update(verdict="UNDECIDABLE", reason="no_terminal_dom_flip_observed")
        else:
            rec.update(verdict="PASS", reason="same_round_stop_measured")
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="clean", choices=["clean", "storm"])
    ap.add_argument("--case-id", default="stop-pilot")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--mode", default="root-stop", choices=["root-stop", "child-stop"])
    ap.add_argument("--leaf-ping-n", type=int, default=25)
    args = ap.parse_args()
    t0 = time.monotonic()
    try:
        rec = asyncio.run(asyncio.wait_for(run(args), timeout=TOTAL_WALL_S))
    except asyncio.TimeoutError:
        rec = {"case_id": args.case_id, "verdict": "UNDECIDABLE",
               "reason": "probe_total_wall_exceeded_%ss" % TOTAL_WALL_S}
    except Exception as exc:  # noqa: BLE001
        rec = {"case_id": args.case_id, "verdict": "UNDECIDABLE",
               "reason": "%s:%s" % (type(exc).__name__, str(exc)[:300]),
               "traceback": traceback.format_exc()[-1500:]}
    rec["wall_actual_s"] = round(time.monotonic() - t0, 3)
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "child_stop.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"case_id": args.case_id, "verdict": rec.get("verdict"),
                      "reason": rec.get("reason"), "t_ui": rec.get("t_ui"),
                      "D_total": rec.get("D_total"), "out": path}, ensure_ascii=True))
    return 0 if rec.get("verdict") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
