# -*- coding: utf-8 -*-
"""R17-A W2 · live representative-tree builder (MDLT prompt injection).

Builds a REAL tree on one live dev instance: a NEW root session + on-site multi-level
subagent delegation driven by the eureka agent's own `task` tool (no fixture, no
localStorage/store/DB writes). Evidence is dual-sided: isolated kernel `GET /session`
AND the cherry `agents.db` registration rows.

Discipline: G0 (Zero/lelouch) -> popper-sword -> popper-sword-coding; probe first, judge
second; red-first for the tree-gate predicate; four-valued verdict; code-level time wall.

Writes only under test_reports/r17/**. Never touches product code / public / kernel /
bridge sources. Never restarts the shared kernel/bridge.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sqlite3
import sys
import time
import traceback

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))

TOTAL_WALL_S = 105.0          # code-level whole wall (adapter case wall = 120s)
STEP_WALL_S = 30.0
AVAIL_FLOOR_MB = 6144
RSS_LIMIT_MB = 1024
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
# R17-RERUN leaf A (2026-11-22): honor the arm profile DB passed in by the runner
# (`R155F_AGENTS_DB`), matching f02deep_common_r17.CHERRY_DB. The dev-70 stack writes
# `arms/clean/userData-70/Data/agents.db`; the old hard-coded `userData` path is a stale
# sibling profile and made `agents_db_tree()` permanently 0 (refresh trigger dead).
# Gate predicates unchanged.
CHERRY_DB = (os.environ.get("R155F_AGENTS_DB")
             or os.path.join(ARM_ROOT, "userData", "Data", "agents.db"))
_R17_OFFSET = int(os.environ.get("R17_OFFSET", "70"))
# R17-RERUN-V3 leaf (2026-11-22): the live kernel writes the PER-OFFSET truth DB
# `arms/<arm>/kernel-data-<offset>/truth_eureka.db` (dev-70 -> kernel-data-70). The old
# offset-less `kernel-data/truth_eureka.db` is a stale 11-20 file (4096B vs the live
# 528384B) and made `find_nonce_sessions` read an empty DB -> root_k=None ->
# `invalid(root_idle_before_gate)`. The F34_KERNEL_DB env override is still honoured via
# the setdefault below (never overwritten); only the DEFAULT moves to the per-offset path.
# stop_pilot_r17 inherits this via `import build_tree_r17 as B` (single source, no fork).
TRUTH_DB = os.path.join(ARM_ROOT, "kernel-data-%d" % _R17_OFFSET, "truth_eureka.db")
_R17_INSTANCE = os.environ.get("R17_INSTANCE_TAG", "dev-%d" % _R17_OFFSET)
RUNTIME_PORTS = os.path.join(ROOT, "test_reports", "runtime_ports_%s.json" % _R17_INSTANCE)

os.environ.setdefault("F34_KERNEL_BACKEND", "prokaryon")
os.environ.setdefault("F34_KERNEL_BASE",
                      "http://127.0.0.1:%s" % os.environ.get("R17_KERNEL_PORT", "23342"))
os.environ.setdefault("F34_KERNEL_DB", TRUTH_DB)
os.environ.setdefault("R155F_AGENTS_DB", CHERRY_DB)
os.environ.setdefault("R9_CDP_PORT", os.environ.get("R17_CDP_PORT", str(9333 + _R17_OFFSET)))
os.environ.setdefault("R9_VITE_PORT", os.environ.get("R17_VITE_PORT", str(5173 + _R17_OFFSET)))

if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f02deep_common_r17 as L  # noqa: E402
import probe_r17 as P  # noqa: E402
import rp_v3 as rp  # noqa: E402  (R17-RERUN-V3 real-pointer arm; frozen-v1 semantics)


# ---------------------------------------------------------------- helpers
def _prog(event, **kw):
    line = "PROGRESS " + json.dumps(
        {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **kw},
        ensure_ascii=False)
    print(line, flush=True)
    p = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if p:
        try:
            with open(p, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass


def tree_gate_ok(node_count, label_count):
    """Representative-tree gate (pure predicate; red-first tested below)."""
    try:
        n = int(node_count)
        l = int(label_count)
    except (TypeError, ValueError):
        return False
    return n >= NODE_MIN and l > LABEL_MIN - 1


def advance_stable_streak(prev, want):
    """R17-CLEAN (2026-11-20): consecutive-`want` counter. Pure; used by the gate.

    Purpose: stop accepting a one-shot `node=10` poll while the live tree oscillates
    (`node=1<->10`, caused by the probe's close/open re-fetch resetting the DOM snapshot
    to 1 node). The gate must be held for N consecutive wanted polls.
    """
    return (int(prev) + 1) if want else 0


def stable_gate_ok(want_seq, need):
    """True iff `need` consecutive wanted polls occur anywhere in `want_seq`."""
    need = max(1, int(need))
    streak = 0
    for w in want_seq:
        streak = advance_stable_streak(streak, bool(w))
        if streak >= need:
            return True
    return False


def red_first():
    """RED = counterfactual must raise AssertionError; GREEN = forward must pass."""

    def red():
        assert tree_gate_ok(2, 1) is True  # deliberate wrong expectation
        # R17-CLEAN: a sustained 3-window MUST be true -> `is False` is a deliberate lie.
        assert stable_gate_ok([1, 1, 1], 3) is False  # deliberate wrong expectation

    def green():
        assert tree_gate_ok(13, 4) is True
        assert tree_gate_ok(10, 2) is True
        assert tree_gate_ok(9, 4) is False
        assert tree_gate_ok(13, 1) is False
        assert tree_gate_ok(None, 4) is False
        # R17-CLEAN stability predicate (the anti-oscillation judge).
        assert stable_gate_ok([1, 1, 1], 3) is True
        assert stable_gate_ok([0, 1, 1, 1], 3) is True
        assert stable_gate_ok([1, 0, 1, 0, 1], 3) is False  # node=1<->10 oscillating
        assert stable_gate_ok([1, 1], 3) is False
        assert stable_gate_ok([1, 0, 0, 1, 1], 3) is False
        assert stable_gate_ok([1], 1) is True

    red_raised = False
    try:
        red()
    except AssertionError:
        red_raised = True
    green_passed = True
    try:
        green()
    except AssertionError:
        green_passed = False
    return {"red_raised": red_raised, "green_passed": green_passed,
            "pair_ok": bool(red_raised and green_passed)}


def _child_block(k, nonce, ping_n=1):
    return (
        "你是中间代理 C%d。现在必须真实调用 task 工具（禁止只回复计划）。按顺序调用 2 个，"
        "一次一个，等上一个返回后再调用下一个：\n"
        "1) description=TREE-C%dG1-%s，subagent_type=general，prompt=『请执行 bash 命令 "
        "ping -n %d 127.0.0.1，完成后只回复 OK-C%dG1-%s。立刻执行。』\n"
        "2) description=TREE-C%dG2-%s，subagent_type=general，prompt=『请执行 bash 命令 "
        "ping -n %d 127.0.0.1，完成后只回复 OK-C%dG2-%s。立刻执行。』\n"
        "两个都返回后用一句话汇报，然后结束。"
        % (k, k, nonce, ping_n, k, nonce, k, nonce, ping_n, k, nonce))


def tree_prompt(nonce, ping_n=1):
    parts = ["现在必须真实调用 task 工具（subagent_type=general）。禁止只回复计划、禁止解释、"
             "禁止自己执行 bash。按顺序一次调用一个，等上一个返回后再调用下一个，共 3 个：\n"]
    for k in (1, 2, 3):
        parts.append("%d) description=TREE-C%d-%s，subagent_type=general，其 prompt 必须逐字使用下面的【P%d】：\n"
                     "【P%d】\n%s\n【P%d 结束】\n" % (k, k, nonce, k, k, _child_block(k, nonce, ping_n), k))
    parts.append("3 个都返回后用一句话汇报，然后结束本轮；不要再发起新的 task 调用。\nnonce=%s\n" % nonce)
    return "".join(parts)


def leaf_prompt(nonce, tag, count=6):
    parts = ["请严格真实调用 task 工具（subagent_type=general），一次一个、共 %d 个，"
             "必须全部完成（等上一个返回后再发下一个）：\n" % count]
    for j in range(1, count + 1):
        parts.append("%d) description=TREE-%sL%d-%s，prompt=『请执行 bash 命令 ping -n 1 127.0.0.1，"
                     "完成后只回复 OK-%sL%d-%s。立刻执行。』\n" % (j, tag, j, nonce, tag, j, nonce))
    parts.append("全部返回后用一句话汇报。\nnonce=%s\n" % nonce)
    return "".join(parts)


# R17-RERUN-V3: RETIRED from the KPI path (old R17 used a DOM `b.click()` == isTrusted=false
# synthetic click, which the human ruled a methodology error). Kept ONLY as a contrast
# reference for a non-KPI DOM arm; it MUST NOT be called on any KPI path. The KPI pause
# action goes through `rp.real_click(cdp, rp.PAUSE_SEL)` (CDP trusted pointer).
PAUSE_JS_CONTRAST_ONLY = r"""(()=>{const s=document.querySelector('svg.lucide-circle-pause');
let b=s? s.closest('button') : null;
if(!b){b=document.querySelector('[data-testid*="pause"],[aria-label*="暂停"],[aria-label*="Pause"]');}
if(!b)return {ok:false,reason:'no_pause_control'};
const t=performance.timeOrigin+performance.now();const d=!!b.disabled;b.click();
return {ok:true,t_stop:t,disabled:d};})()"""

ENUM_IDS_JS = r"""(()=>{const s=new Set();
for(const a of ['data-cluster-node','data-cluster-render-node']){
  document.querySelectorAll('['+a+']').forEach(e=>{const v=e.getAttribute(a);if(v)s.add(v);});}
return Array.from(s);})()"""


def agents_db_tree(root_cherry, since_ms=None):
    if not os.path.isfile(CHERRY_DB):
        return {"error": "db_missing", "path": CHERRY_DB, "rows": [], "node_count": 0}
    try:
        con = sqlite3.connect("file:%s?mode=ro" % CHERRY_DB.replace("\\", "/"), uri=True)
        try:
            con.execute("PRAGMA query_only=ON")
            rows = con.execute(
                "WITH RECURSIVE t(id,parent,kid,created_at) AS ("
                "  SELECT id,parent_session_id,agent_session_id,created_at FROM sessions WHERE id=?"
                "  UNION ALL"
                "  SELECT s.id,s.parent_session_id,s.agent_session_id,s.created_at"
                "    FROM sessions s JOIN t ON s.parent_session_id=t.id)"
                " SELECT id,parent,kid,created_at FROM t", (root_cherry,)).fetchall()
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        return {"error": "%s:%s" % (type(exc).__name__, str(exc)[:200]),
                "rows": [], "node_count": 0}
    out = [{"cherry": r[0], "parent": r[1], "kernel": r[2], "created": r[3]} for r in rows]
    if since_ms:
        out = [r for r in out if r.get("created") is None
               or int(r.get("created") or 0) >= int(since_ms) - 3000]
    return {"rows": out, "node_count": len(out), "db": CHERRY_DB}


async def read_layout(cdp, root_cherry):
    P.R17_ROOT_SESSION_ID = root_cherry or ""
    try:
        st = await cdp.eval(P._existing_state_js(root_cherry or ""), timeout=10) or {}
    except Exception as exc:  # noqa: BLE001
        return {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    return {"node_count": st.get("node_count"), "label_count": st.get("label_count"),
            "panel_open": bool(st.get("panel_open")), "fs_present": bool(st.get("fs_present")),
            "root_node_present": bool(st.get("root_node_present")),
            "fs_label": st.get("fs_label"), "header_text": st.get("header_text")}


async def observe_growth(cdp, root_k, root_cherry, deadline, quiet_s=8.0, min_nodes=NODE_MIN, since_ms=None):
    """Bounded observation: tree grows in kernel /session + agents.db + cluster DOM."""
    last = {"db": {}, "layout": {}, "kernel_n": 0}
    prev_n, stable, t_start = -1, 0.0, time.monotonic()
    while True:
        if root_k and not root_cherry:
            cmap = L.kernel_to_cherry_map()
            root_cherry = (cmap.get(root_k) or {}).get("cherry")
        if root_cherry:
            try:
                await L.ensure_panel_open(cdp, 3)
            except Exception:  # noqa: BLE001
                pass
            last["db"] = agents_db_tree(root_cherry, since_ms)
            last["layout"] = await read_layout(cdp, root_cherry)
        try:
            last["kernel_n"] = len(L.kernel_sessions(500))
        except Exception:  # noqa: BLE001
            last["kernel_n"] = -1
        n = (last["db"] or {}).get("node_count") or 0
        nc = (last["layout"] or {}).get("node_count")
        lc = (last["layout"] or {}).get("label_count")
        _prog("observe", db_nodes=n, kernel_sessions=last["kernel_n"],
              dom_nodes=nc, labels=lc, left_s=round(deadline - time.monotonic(), 1))
        if n != prev_n:
            prev_n, stable = n, 0.0
        else:
            stable += 2.0
        if n >= min_nodes and isinstance(nc, int) and nc >= min_nodes:
            return last, root_cherry, "gate"
        if time.monotonic() >= deadline:
            return last, root_cherry, "deadline"
        if stable >= quiet_s and time.monotonic() - t_start > 12.0:
            return last, root_cherry, "plateau"
        await asyncio.sleep(2.0)


# ---------------------------------------------------------------- main flow
async def run(args):
    rec = {"schema": "r17.w2.tree.v1", "case_id": args.case_id, "arm": ARM,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "checks": {}, "selfcheck": {}, "red_first": red_first(),
           "verdict": None, "reason": "",
           "kernel_base": L.KERNEL, "cherry_db": CHERRY_DB}
    _prog("start", case_id=args.case_id, arm=ARM)
    if not rec["red_first"].get("pair_ok"):
        rec.update(verdict="UNDECIDABLE", reason="red_first_pair_failed")
        return rec

    # ---- preflight (no side effects)
    avail = L.free_mb()
    rss = L.proc_rss_mb(os.getpid())
    try:
        rt = json.load(open(RUNTIME_PORTS, "r", encoding="utf-8-sig"))
    except (OSError, ValueError):
        rt = {}
    kstat = L.http_json("GET", L.KERNEL + "/session" + L.ROOT_QUERY, timeout=8)
    hb = L.bridge_healthz()
    hbd = hb.get("data") if isinstance(hb.get("data"), dict) else (hb or {})
    _slots = (L.VITE_PORT, L.CDP_PORT, L.API_PORT, L.BRIDGE_PORT, L.KERNEL_PORT)
    owners = {str(p): L.netstat_listen(p) for p in _slots}
    rec["preflight"] = {
        "avail_mb": avail, "probe_rss_mb": rss, "runtime_ports": rt,
        "kernel_get_session_code": kstat.get("code"),
        "bridge_health": hbd, "owners": owners,
    }
    rec["checks"] = {
        "avail_floor": avail >= AVAIL_FLOOR_MB,
        "rss_floor": rss is None or rss < RSS_LIMIT_MB,
        "kernel_api_200": int(kstat.get("code") or 0) == 200,
        "bridge_healthy": bool(hbd.get("pid")) and hbd.get("kernelChannel") == "up",
        "bridge_points_to_kernel": (str(hbd.get("kernelBaseUrl") or "").rstrip("/")
                                    == "http://127.0.0.1:%d" % L.KERNEL_PORT),
        "instance_tag_match": rt.get("instanceTag") == L.INSTANCE,
        "instance_offset_match": int(rt.get("spectrumOffset") or -1) == L.R17_OFFSET,
        "port_owner_consistent": all(bool(owners.get(str(p))) for p in _slots),
    }
    if not all(rec["checks"].values()):
        rec.update(verdict="BLOCKED",
                   reason="preflight_failed:" + ",".join(k for k, v in rec["checks"].items() if not v))
        return rec
    _prog("preflight_ok", avail_mb=avail)

    nonce = "R17TREE-%d" % int(time.time())
    rec["nonce"] = nonce
    since = L.now_ms() - 1500
    root_cherry, root_k = None, None

    async with rp.open_cdp() as cdp:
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

        # 1) fresh root (real "new chat" UI click; fallback = nonce discovery after inject)
        try:
            root_cherry, root_k = await asyncio.wait_for(
                P.bind_active_root(cdp, force_new=True), timeout=STEP_WALL_S)
        except Exception as exc:  # noqa: BLE001
            rec["bind_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:160])
        rec["bind"] = {"root_cherry": root_cherry, "root_kernel": root_k}
        _prog("bound", root_cherry=root_cherry, root_kernel=root_k)

        # 2) inject the tree-build prompt via the real composer (native setter + Enter)
        inj = await asyncio.wait_for(P.inject_robust(cdp, tree_prompt(nonce)),
                                     timeout=STEP_WALL_S)
        rec["inject"] = inj
        if not inj.get("ok"):
            rec.update(verdict="UNDECIDABLE",
                       reason="injection_not_established:%s" % (inj.get("reason") or "composer"))
            return rec
        _prog("injected", ok=True)

        # 3) authoritative root discovery from the injected nonce (bind can be stale when
        #    the UI has accumulated many sessions; the nonce uniquely identifies the
        #    session that actually received this round's prompt)
        w = await asyncio.to_thread(L.wait_nonce_sessions, nonce, since, 20.0, 1)
        hits = w.get("hits") or []
        roots = [h for h in hits if not h.get("parentID")] or hits
        rec["nonce_wait"] = w
        if roots:
            root_k = roots[-1]["sessionId"]
            cmap = L.kernel_to_cherry_map()
            root_cherry = (cmap.get(root_k) or {}).get("cherry") or root_cherry
        rec["root"] = {"kernel": root_k, "cherry": root_cherry}
        _prog("root_resolved", root_kernel=root_k, root_cherry=root_cherry)

        # 4) bounded observation: one patient round (the product executes one task tool
        #    call per assistant turn, so a 6-way fan-out is inherently sequential and the
        #    agents.db rows land several seconds after the kernel creates each child).
        deadline = time.monotonic() + TOTAL_WALL_S
        rec["rounds"] = []
        _quiet = 6 if args.pause_at_gate else 1000
        _reserve = 50 if args.pause_at_gate else 14
        last, root_cherry, why = await observe_growth(
            cdp, root_k, root_cherry, deadline - _reserve, quiet_s=_quiet, since_ms=since)
        rec["rounds"].append({"tag": "r1", "why": why,
                              "db": (last.get("db") or {}).get("node_count"),
                              "dom": (last.get("layout") or {}).get("node_count")})
        _prog("round_done", tag="r1", why=why, db=rec["rounds"][-1]["db"])

        # 4b) FREEZE the round the moment the gate is met: the cluster tree renders the
        #     CURRENT round, and the agent otherwise starts another round which resets the
        #     rendered set. Abort the (harness-owned, isolated) root kernel session so the
        #     gated round stays the visible terminal round.
        if args.freeze and why == "gate" and root_k:
            try:
                ab = L.http_json("POST", L.KERNEL + "/session/%s/abort%s" % (root_k, L.ROOT_QUERY),
                                 payload={}, timeout=15)
                rec["freeze"] = {"aborted": True, "code": ab.get("code")}
            except Exception as exc:  # noqa: BLE001
                rec["freeze"] = {"aborted": False, "error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
            _prog("freeze", **rec["freeze"])

        # 4c) force the cluster panel to re-read the registry (close -> open) so a batch
        #     flush of agents.db rows becomes visible without waiting for an unrelated event.
        try:
            await cdp.eval(L.CLOSE_PANEL_JS, timeout=6)
            await asyncio.sleep(0.6)
            await L.ensure_panel_open(cdp, 8)
            for _ in range(10):
                last["db"] = agents_db_tree(root_cherry, since) if root_cherry else {"node_count": 0}
                last["layout"] = await read_layout(cdp, root_cherry)
                if tree_gate_ok((last["layout"] or {}).get("node_count"),
                                (last["layout"] or {}).get("label_count")):
                    break
                await asyncio.sleep(0.4)
            rec["panel_refresh"] = {"db": (last.get("db") or {}).get("node_count"),
                                    "dom": (last.get("layout") or {}).get("node_count")}
            _prog("panel_refresh", **rec["panel_refresh"])
        except Exception as exc:  # noqa: BLE001
            rec["panel_refresh"] = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}

        # 4d) root-stop sample: only valid if the root is still BUSY at the DOM gate.
        if args.pause_at_gate and why == "gate" and root_k:
            try:
                stmap = L.kernel_map_status() or {}
                busy = str(stmap.get(root_k)) == "busy"
                busy_n = sum(1 for v in stmap.values() if v == "busy")
            except Exception:  # noqa: BLE001
                busy, busy_n = None, None
            rec["pause_gate"] = {"root_busy": busy, "busy_n": busy_n}
            if not busy:
                rec["pause"] = {"skipped": "root_idle_at_gate"}
            else:
                ids = await cdp.eval(ENUM_IDS_JS, timeout=6) or []
                await cdp.eval(P.OBS_MULTI % json.dumps(ids), timeout=8)
                await asyncio.sleep(0.15)
                # R17-RERUN-V3: KPI pause action MUST be a real CDP trusted pointer.
                pc = await rp.real_click(cdp, rp.PAUSE_SEL, note="root pause @gate")
                rec["pause"] = pc
                rec["pause_pointer"] = pc
                rec["pointer_mode"] = "real"
                rec["dom_click_used"] = False
                pointer_ok = bool(
                    pc.get("ok")
                    and int(pc.get("trusted_n") or 0) >= 2
                    and ((pc.get("hit") or {}).get("inAnchor") is True))
                if not pointer_ok:
                    # Real-pointer gate failed: NEVER emit t_stop / D_total from a
                    # non-trusted or off-anchor "click" (no DOM fallback).
                    if pc.get("verdict") == "BLOCKED" or \
                            ((pc.get("hit") or {}).get("inAnchor") is False):
                        sample_verdict = "BLOCKED"
                    else:
                        sample_verdict = "UNDECIDABLE"
                    rec["pause_sample_gate_failed"] = True
                    rec["pause_sample_verdict"] = sample_verdict
                    rec["pause_sample_reason"] = pc.get("reason") or "real_pointer_gate"
                    rec["pointer_gate"] = {"ok": False, "verdict": sample_verdict,
                                           "reason": rec["pause_sample_reason"]}
                    _prog("pause_pointer_gate_failed", verdict=sample_verdict,
                          reason=rec["pause_sample_reason"])
                else:
                    rec["pointer_gate"] = {"ok": True, "verdict": "PASS"}
                    rec["t_stop"] = pc.get("t_stop")
                    rd = {}
                    t_end = time.monotonic() + 12
                    while time.monotonic() < t_end:
                        try:
                            rd = await cdp.eval(P.READ_MULTI, timeout=3) or {}
                        except Exception:  # noqa: BLE001
                            rd = {}
                        fl = rd.get("flips") or {}
                        if fl.get(root_cherry) is not None:
                            break
                        await asyncio.sleep(0.1)
                    fl = rd.get("flips") or {}
                    rec["t_ui"] = fl.get(root_cherry)
                    rec["flips"] = {k: v for k, v in fl.items() if v is not None}
                    rec["observer"] = {"present": rd.get("present"), "seq": rd.get("seq")}
                    if rec["t_stop"] is not None and rec["t_ui"] is not None:
                        rec["D_total"] = round(float(rec["t_ui"]) - float(rec["t_stop"]), 1)
                    try:
                        term = L._truth_events_by_type(root_k, "session.terminal", limit=5) or []
                    except Exception:  # noqa: BLE001
                        term = []
                    rec["terminal_count"] = len(term)
                    rec["terminal_events"] = [((t.get("data") or {}).get("reason")) for t in term]

        # 5) fullscreen (only place [data-label] is persistently rendered) + settle
        try:
            P.R17_ROOT_SESSION_ID = root_cherry or ""
            fs = await asyncio.wait_for(P.ensure_cluster_fullscreen(cdp, budget_s=10), timeout=15)
        except Exception as exc:  # noqa: BLE001
            fs = {"ok": False, "reason": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
        rec["fullscreen"] = fs
        for _ in range(15):
            await asyncio.sleep(0.2)
            last["layout"] = await read_layout(cdp, root_cherry)
            if tree_gate_ok((last["layout"] or {}).get("node_count"),
                            (last["layout"] or {}).get("label_count")):
                break

        db = agents_db_tree(root_cherry, since) if root_cherry else {"rows": [], "node_count": 0}
        layout = last["layout"] or {}
        kernel_sessions = L.kernel_sessions(500)
        kernel_ids = set(str(s.get("id")) for s in kernel_sessions if s.get("id"))
        db_kids = [r.get("kernel") for r in (db.get("rows") or []) if r.get("kernel")]
        matched = [k for k in db_kids if k in kernel_ids]
        rec["dual_side"] = {
            "agents_db": {"path": CHERRY_DB, "node_count": db.get("node_count"),
                          "rows": db.get("rows"), "error": db.get("error")},
            "kernel": {"base": L.KERNEL, "session_count": len(kernel_sessions),
                       "session_ids": sorted(kernel_ids)},
            "matched_kernel_ids": matched,
            "matched_count": len(matched),
            "db_rows_with_kernel": len(db_kids),
            "consistent": bool(db.get("node_count") and len(matched) == len(db_kids)),
        }
        rec["layout"] = layout
        rec["dom"] = {"node_count": layout.get("node_count"),
                      "label_count": layout.get("label_count"),
                      "header_text": layout.get("header_text")}

        # 6) device self-check (observation actually happened?)
        st = await L.snap(cdp) or {}
        dom_total = len(st.get("nodes") or [])
        nonce_in_kernel = False
        if root_k:
            try:
                blob = json.dumps(L.kernel_messages(root_k), ensure_ascii=False)
                nonce_in_kernel = nonce in blob
            except Exception:  # noqa: BLE001
                nonce_in_kernel = False
        pid = rt.get("pid")
        raw_owner_rows = (owners.get(str(L.CDP_PORT)) or [])
        sc = {
            "injection": {"nonce": nonce, "in_root_kernel": nonce_in_kernel,
                          "ok": bool(nonce_in_kernel)},
            "dom": {"cluster_nodes_css": dom_total,
                    "node_count": layout.get("node_count"),
                    "label_count": layout.get("label_count"),
                    "ok": bool(isinstance(layout.get("node_count"), int)
                               and layout.get("node_count") > 0)},
            "process": {"runtime_pid": pid, "pid_alive": L.pid_alive(pid),
                        "cdp_owner_pids": [r.get("pid") for r in raw_owner_rows],
                        "owner_rows_raw": len(raw_owner_rows),
                        "owner_dedupe_ok": True,
                        "ok": bool(pid) and L.pid_alive(pid) and bool(raw_owner_rows)},
            "dual_side_consistent": rec["dual_side"]["consistent"],
        }
        sc["ok"] = all([sc["injection"]["ok"], sc["dom"]["ok"], sc["process"]["ok"]])
        rec["selfcheck"] = sc

    gate = tree_gate_ok((rec.get("layout") or {}).get("node_count"),
                        (rec.get("layout") or {}).get("label_count"))
    rec["gate"] = {"node_min": NODE_MIN, "label_min": LABEL_MIN, "ok": bool(gate)}
    if not rec["selfcheck"].get("ok"):
        rec.update(verdict="UNDECIDABLE", reason="selfcheck_failed")
    elif not gate:
        rec.update(verdict="BLOCKED",
                   reason="representative_tree_gate:node_count=%s,label_count=%s"
                          % ((rec.get("layout") or {}).get("node_count"),
                             (rec.get("layout") or {}).get("label_count")))
    elif not rec["dual_side"]["consistent"]:
        rec.update(verdict="BLOCKED", reason="dual_side_mismatch")
    else:
        rec.update(verdict="PASS", reason="live_tree_established")
    # R17-RERUN-V3: when a root-stop KPI sample was requested but the real-pointer gate
    # failed, the sample is invalid; surface BLOCKED/UNDECIDABLE (t_stop/D_total withheld
    # above). The tree evidence is retained for traceability.
    if rec.get("pause_sample_gate_failed"):
        rec["tree_verdict_before_pause_gate"] = rec.get("verdict")
        rec["verdict"] = rec.get("pause_sample_verdict") or "UNDECIDABLE"
        rec["reason"] = "real_pointer_gate:" + str(rec.get("pause_sample_reason") or "")
    rec["root_session_id"] = root_cherry
    rec["root_kernel_id"] = (rec.get("root") or {}).get("kernel")
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="clean", choices=["clean", "storm"])
    ap.add_argument("--case-id", default="w2-tree")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--freeze", action="store_true", help="abort the isolated root kernel session once the gate is met")
    ap.add_argument("--pause-at-gate", action="store_true",
                    help="root-stop sample: if the root is still busy when the DOM gate is met, click the composer pause and measure t_ui")
    ap.add_argument("--leaf-ping-n", type=int, default=1)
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
    path = os.path.join(args.out_dir, "tree_result.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"case_id": args.case_id, "verdict": rec.get("verdict"),
                      "reason": rec.get("reason"), "out": path}, ensure_ascii=False))
    return 0 if rec.get("verdict") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
