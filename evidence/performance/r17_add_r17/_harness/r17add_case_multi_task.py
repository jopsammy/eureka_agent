# -*- coding: utf-8 -*-
"""F: 3 parallel `task` tool_calls — tool.call ordering / results / terminal / no stuck DOM.

Backend fix under test (2026-11-21): `tool.call` is written BEFORE dispatch, the
3/4/2 cap is lifted, lease heartbeat + terminal fallback exist. This case drives a
REAL UI session, lets the model emit three concurrent `task` calls, then judges
from kernel truth + DOM (never DB alone):

  G1  three `task` tool.call events exist
  G2  every task tool.call has a real tool.result (ok may be true/false)
  G3  all task calls are ordered before their results (call.seq < result.seq;
      batch-first: all call seq < min(result seq))
  G4  the root session has a final `session.terminal`
  G5  no cluster node is left stuck `running` after terminal; 添加会话 enabled

Four-value: BLOCKED (precondition / injection), UNDECIDABLE (terminal not observed
inside the window), FAIL (instrument valid + a judged ring不满足), PASS (all rings).

Real-pointer note: this case performs no click arm except the sidebar "添加会话"
button and the composer (keyboard). DOM `.click()` is never used as evidence.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import r17add_lib as L  # noqa: E402
import r17f_lib as F  # noqa: E402

RECIPE_ID = "r17add_multi_task_parallel"
VERSION = "1.1.0"

ADD_JS = r"""
(() => {
  const b = Array.from(document.querySelectorAll('button'))
    .find(x => String(x.innerText || '').includes('添加会话'));
  return b ? {ok: true, disabled: !!b.disabled} : {ok: false};
})()
"""


def build_prompt(nonce: str, leaf_ping: int = 8, root_ping: int = 5,
                 children: int = 3) -> str:
    n = max(1, min(int(children), 8))

    def child(i):
        return ("执行 bash: ping -n %d 127.0.0.1；完成后只回 OK-F%d-%s。"
                % (leaf_ping, i, nonce))
    parts = [
        "nonce=%s。立刻真实调用 task 工具（subagent_type=general）。禁止只回复计划、"
        "禁止解释、禁止自己先执行 bash。\n第一步：在同一条 assistant 消息里一次性并发发出 "
        "%d 个 task 调用（c1..c%d 的 tool_calls 同时输出，不要等上一个返回）：\n" % (nonce, n, n)]
    for i in range(1, n + 1):
        parts.append("%d) description=F701AF-C%d-%s, subagent_type=general, prompt 逐字为『%s』\n"
                     % (i, i, nonce, child(i)))
    parts.append(
        "第二步：全部 task 返回后，你必须立刻自己执行一条 bash 命令：`ping -n %d 127.0.0.1`"
        "（真实执行并等待完成，不要跳过）。\n第三步：该 bash 完成后只回一行 OK-FROOT-%s。"
        % (root_ping, nonce))
    return "".join(parts)


def read_events(kid: str) -> list:
    out = []
    if not kid or not os.path.isfile(L.KERNEL_DB):
        return out
    c = sqlite3.connect("file:%s?mode=ro" % L.KERNEL_DB.replace("\\", "/"), uri=True)
    try:
        rows = c.execute(
            "SELECT seq, type, appended_at_ms, data FROM event WHERE aggregate_id=? ORDER BY seq",
            (kid,)).fetchall()
    finally:
        c.close()
    for seq, typ, ts, data in rows:
        try:
            d = json.loads(data or "{}")
        except Exception:  # noqa: BLE001
            d = {}
        out.append({"seq": seq, "type": typ, "ts": ts, "data": d})
    return out


def judge_multi_task(facts: dict) -> dict:
    """Pure judgement over observed facts (no I/O)."""
    calls = facts.get("task_calls") or []
    results = facts.get("task_results") or []
    pairs = facts.get("pairs") or []
    terminal = facts.get("terminal")
    dom_nodes = facts.get("dom_nodes") or []
    stuck = [n for n in dom_nodes if str(n.get("state") or "").lower() == "running"]
    exp = int(facts.get("children") or 3)
    checks = {
        "task_calls_ge_n": len(calls) >= exp,
        "task_results_ge_n": len(results) >= exp,
        "every_call_has_result": bool(pairs) and all(p.get("result_seq") is not None for p in pairs),
        "call_before_result": bool(pairs) and all(
            p.get("call_seq") is not None and p.get("result_seq") is not None
            and p["call_seq"] < p["result_seq"] for p in pairs),
        "batch_first": bool(calls) and bool(results) and (
            max(c["seq"] for c in calls) < min(r["seq"] for r in results)),
        "session_terminal": bool(terminal),
        "no_dom_node_running": len(stuck) == 0,
        "add_button_enabled": facts.get("add_button_enabled") is True,
    }
    out = {"schema": "r17add.multi_task.verdict.v1", "expected_children": exp,
           "task_calls": calls, "task_results": results, "pairs": pairs,
           "terminal": terminal, "dom_nodes": dom_nodes,
           "stuck_nodes": stuck, "checks": checks}
    if not facts.get("injection_ok"):
        out.update(verdict="BLOCKED", reason="injection_not_observed")
        return out
    if not terminal:
        out.update(verdict="UNDECIDABLE", reason="session_terminal_not_observed")
        return out
    if not checks["task_calls_ge_n"]:
        out.update(verdict="FAIL", reason="task_calls_lt_n:%d<%d" % (len(calls), exp))
        return out
    if not checks["task_results_ge_n"] or not checks["every_call_has_result"]:
        out.update(verdict="FAIL", reason="task_results_missing:%d<%d" % (len(results), exp))
        return out
    if not checks["call_before_result"] or not checks["batch_first"]:
        out.update(verdict="FAIL", reason="tool_call_not_before_result")
        return out
    if not checks["no_dom_node_running"]:
        out.update(verdict="FAIL", reason="dom_node_stuck_running:%d" % len(stuck))
        return out
    if not checks["add_button_enabled"]:
        out.update(verdict="FAIL", reason="add_session_disabled_after_terminal")
        return out
    out.update(verdict="PASS", reason="n_calls_results_terminal_no_stuck")
    return out


async def _wait_progress(cdp, pred, budget_s: float, label: str, interval=0.4) -> dict:
    t0 = time.monotonic()
    last = {}
    while time.monotonic() - t0 < budget_s:
        try:
            last = await L.snap(cdp) or {}
        except Exception:  # noqa: BLE001
            last = {}
        L.progress(label, waited_ms=round((time.monotonic() - t0) * 1000, 1))
        try:
            if pred(last):
                return {"ok": True, "snap": last,
                        "waited_ms": round((time.monotonic() - t0) * 1000, 1)}
        except Exception:  # noqa: BLE001
            pass
        await asyncio.sleep(interval)
    return {"ok": False, "snap": last,
            "waited_ms": round((time.monotonic() - t0) * 1000, 1)}


def make_body(out_dir: str, args):
    async def body(cdp, rec):
        try:
            add0 = await cdp.eval(ADD_JS, timeout=8)
        except Exception:  # noqa: BLE001
            add0 = {"ok": False, "reason": "eval_timeout"}
        rec["add_button_before"] = add0
        if not (add0 or {}).get("ok") or (add0 or {}).get("disabled"):
            rec.update(verdict="BLOCKED", reason="add_session_unavailable_before_run")
            return

        try:
            await L.ensure_panel(cdp)
        except Exception:  # noqa: BLE001
            pass
        try:
            import r17add_case_child_stop as CS  # add-session recovery
            add_gate = await CS.ensure_add_session_enabled(cdp, rec)
            rec["add_session_gate"] = add_gate
        except Exception as exc:  # noqa: BLE001
            add_gate = {"ok": True, "error": "%s:%s" % (type(exc).__name__, str(exc)[:80])}
        if not add_gate.get("ok"):
            rec.update(verdict="BLOCKED", reason="add_session_disabled")
            return
        fresh = await F.new_session(cdp)
        rec["new_session"] = {k: fresh.get(k) for k in ("ok", "waited_ms")}
        if not fresh.get("ok"):
            rec.update(verdict="BLOCKED", reason="new_session_failed")
            return

        nonce = "F701AF-%d" % L.now_ms()
        rec["nonce"] = nonce
        try:
            st_now = await L.snap(cdp)
        except Exception:  # noqa: BLE001
            st_now = {}
        t_send = (st_now or {}).get("now") or L.now_ms()
        inj = await F.type_and_enter(cdp, build_prompt(
        nonce, leaf_ping=int(getattr(args, "leaf_ping_n", 8) or 8),
        children=int(getattr(args, "children", 3) or 3)))
        rec["injection"] = {k: inj.get(k) for k in ("ok", "before", "after")}
        if not inj.get("ok"):
            rec.update(verdict="BLOCKED", reason="prompt_injection_failed")
            return

        # root kernel session (truth DB)
        ks = None
        for _ in range(30):
            ks = F.kernel_latest_session(int(t_send) - 1500)
            if ks:
                break
            await asyncio.sleep(0.3)
        kid = (ks or {}).get("kernel")
        rec["root_kernel"] = kid
        rec["kernel_lookup"] = {k: (ks or {}).get(k) for k in
                                ("kernel", "created_at_ms", "agent")}
        if not kid:
            rec.update(verdict="UNDECIDABLE", reason="kernel_session_not_resolved")
            return

        # wait for the terminal (root waits children ping ~8s + own ping 5s)
        budget = max(20.0, min(85.0, float(getattr(args, "case_wall", 110)) - 25.0))
        tw = await _wait_progress(
            cdp,
            lambda s: bool((F.kernel_terminal(kid) or {}).get("terminal")),
            budget, "multi_task.wait_terminal")
        rec["terminal_wait_ms"] = tw.get("waited_ms")

        ev = read_events(kid)
        calls = [e for e in ev if e["type"] == "tool.call"
                 and str((e["data"] or {}).get("name") or "") == "task"]
        results = [e for e in ev if e["type"] == "tool.result"
                   and str((e["data"] or {}).get("name") or "") == "task"]
        by_call = {}
        for r in results:
            cid = (r["data"] or {}).get("tool_call_id")
            if cid and cid not in by_call:
                by_call[cid] = r
        pairs = []
        for c in calls:
            cid = (c["data"] or {}).get("tool_call_id")
            r = by_call.get(cid)
            pairs.append({"tool_call_id": cid, "call_seq": c["seq"],
                          "result_seq": (r or {}).get("seq"),
                          "ok": ((r or {}).get("data") or {}).get("ok")})
        kt = F.kernel_terminal(kid)

        # DOM after terminal: let the renderer settle, then read node states
        dw = await _wait_progress(
            cdp,
            lambda s: not any(str(n.get("state") or "").lower() == "running"
                              for n in (s.get("nodes") or [])),
            8.0, "multi_task.dom_settle")
        st = dw.get("snap") or {}
        if not st:
            try:
                st = await L.snap(cdp) or {}
            except Exception:  # noqa: BLE001
                st = {}
        dom_nodes = [{"id": n.get("id"), "role": n.get("role"),
                      "state": n.get("state"), "activity": n.get("activity")}
                     for n in (st.get("nodes") or [])]
        try:
            add1 = await cdp.eval(ADD_JS, timeout=8)
        except Exception:  # noqa: BLE001
            add1 = {"ok": False, "reason": "eval_timeout"}

        facts = {"injection_ok": bool(inj.get("ok")),
                 "children": int(getattr(args, "children", 3) or 3),
                 "task_calls": [{"seq": c["seq"],
                                 "tool_call_id": (c["data"] or {}).get("tool_call_id"),
                                 "args": str((c["data"] or {}).get("arguments"))[:160]}
                                for c in calls],
                 "task_results": [{"seq": r["seq"],
                                   "tool_call_id": (r["data"] or {}).get("tool_call_id"),
                                   "ok": (r["data"] or {}).get("ok"),
                                   "error_code": (r["data"] or {}).get("error_code")}
                                  for r in results],
                 "pairs": pairs,
                 "terminal": kt.get("terminal"),
                 "dom_nodes": dom_nodes,
                 "add_button_enabled": bool((add1 or {}).get("ok")
                                            and not (add1 or {}).get("disabled"))}
        v = judge_multi_task(facts)
        rec["judge"] = v
        rec["checks"] = v.get("checks")
        rec["task_calls"] = facts["task_calls"]
        rec["task_results"] = facts["task_results"]
        rec["pairs"] = pairs
        rec["kernel_terminal"] = kt.get("terminal")
        rec["dom_nodes"] = dom_nodes
        rec["add_button_after"] = add1
        rec["event_tail"] = [{"seq": e["seq"], "type": e["type"],
                              "name": (e["data"] or {}).get("name")}
                             for e in ev[-24:]]
        rec["real_pointer"] = None
        rec["dom_click"] = None
        rec["pointer_mode"] = "keyboard_ui"
        rec["basis"] = "kernel_truth_plus_dom"
        rec.update(verdict=v["verdict"], reason=v["reason"])

        selfcheck = {"schema": "r17add.selfcheck.v1", "kind": "multi_task_parallel",
                     "observation_occurred": bool(ev),
                     "kernel_events_n": len(ev),
                     "task_calls_n": len(calls), "task_results_n": len(results),
                     "terminal_observed": bool(kt.get("terminal")),
                     "dom_nodes_n": len(dom_nodes),
                     "add_button_enabled_after": facts["add_button_enabled"]}
        rec["selfcheck"] = selfcheck
        L.write_json(os.path.join(out_dir, "selfcheck.json"), selfcheck)
        L.write_json(os.path.join(out_dir, "multi_task.json"),
                     {"judge": v, "events": rec["event_tail"]})
        L.phase("P1", "PASS" if inj.get("ok") else "BLOCKED", {"nonce": nonce})
        L.phase("P2", v["verdict"], v.get("checks"))
    return body


def plan(args) -> dict:
    return {
        "dry_run": True, "recipe_id": RECIPE_ID, "version": VERSION,
        "connects_cdp": False, "case_id": args.case_id,
        "out_dir": os.path.abspath(args.out_dir),
        "prompt": build_prompt("<nonce>", int(args.leaf_ping_n), 5,
                               int(getattr(args, "children", 3) or 3)),
        "children": int(getattr(args, "children", 3) or 3),
        "steps": [
            "add_button enabled precondition (real UI read)",
            "ensure cluster panel; F.new_session (real pointer)",
            "type_and_enter(3 concurrent task calls + root ping)",
            "resolve root kernel via kernel_latest_session(t_send-1500)",
            "wait session.terminal (truth DB)",
            "read events: tool.call/task, tool.result/task, pairs by tool_call_id",
            "DOM settle: no node state=running; add button enabled",
        ],
        "checks": ["task_calls_ge_3", "task_results_ge_3", "every_call_has_result",
                   "call_before_result", "batch_first", "session_terminal",
                   "no_dom_node_running", "add_button_enabled"],
        "evidence": ["preflight.json", "result.json", "selfcheck.json",
                     "multi_task.json", "phases.jsonl", "time_wall.json"],
        "leaf_ping_n": int(args.leaf_ping_n),
    }


def main() -> int:
    def _extra(a):
        a.add_argument("--dry-run", action="store_true")
        a.add_argument("--leaf-ping-n", type=int, default=8,
                       help="child ping count (short so the root terminates in-window)")
        a.add_argument("--children", type=int, default=3,
                       help="concurrent task calls to request (3 default; 6 for F6)")
    ap = L.make_argparser(RECIPE_ID, VERSION, extra=_extra)
    args = ap.parse_args()
    if args.dry_run:
        print(json.dumps(plan(args), ensure_ascii=False, indent=1))
        return 0
    return L.main_envelope(RECIPE_ID, VERSION, args, make_body(args.out_dir, args))


if __name__ == "__main__":
    raise SystemExit(main())
