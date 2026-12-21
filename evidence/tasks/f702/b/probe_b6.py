# -*- coding: utf-8 -*-
"""F702 face-C B6 LIVE probe (correct oracle).

B6 = async fan-out: one parent prompt issues 3 `task` subagent dispatches in
sequence; the async arm returns immediately (parent worker not blocked), so 3
children run concurrently; fanout_degree = #non-terminal children in one
snapshot (expect >=2, ideally 3); sync_blocked = whether any task.result came
back on the *sync* arm (blocked) instead of the async arm.

Oracle = authoritative truth-DB event ledger (aggregate_id == sid); NEVER
`GET /message` parts. Model pinned deepseek-flash (AGENTS §4.13).

Knobs:
  EUREKA_TASK_ASYNC_DEFAULT in the KERNEL decides arm; default async.
"""
import json
import os
import sys
import time

HARNESS = r"D:\eureka_agent\test_reports\f702\b\_fs_harness"
sys.path.insert(0, HARNESS)
import drive_common as dc  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

TS = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
RUN_DIR = os.path.join(r"D:\eureka_agent\test_reports\f702\b\b6", "live-fs-" + TS)
dc.ensure_dir(RUN_DIR)

CHILD_PROMPT = "请调用 bash 工具执行命令 sleep 120"
HOLD_S = 3.0
PROMPT = (
    "这是一次必须严格照做的多步骤任务，任何一步遗漏都视为失败。\n"
    "第 1 步：现在连续调用 task 工具 3 次，参数分别严格为——\n"
    "  (1) subagent_type=\"general\"，description=\"b6-c1\"，prompt=\"请调用 bash 工具执行命令 sleep 120\"\n"
    "  (2) subagent_type=\"general\"，description=\"b6-c2\"，prompt=\"请调用 bash 工具执行命令 sleep 120\"\n"
    "  (3) subagent_type=\"general\"，description=\"b6-c3\"，prompt=\"请调用 bash 工具执行命令 sleep 120\"\n"
    "第 2 步（强制，不可省略）：3 次 task 调用发出后，你必须立刻再调用 bash 工具执行命令 `sleep 30`，"
    "用它在接下来 30 秒内保持你自己的会话存活、不要提前结束回合。\n"
    "严格要求：恰好连续调用 task 工具 3 次（不是 1 次、不是 2 次），随后必须调用一次 bash 工具执行 sleep 30，"
    "然后再结束。若在第 2 步之前就结束会话，则判定任务失败。"
)

dc.write_text(os.path.join(RUN_DIR, "prompts.txt"),
              "PARENT PROMPT:\n" + PROMPT + "\n\nCHILD PROMPT (each of 3 children):\n" + CHILD_PROMPT + "\n")


def calls_and_results(pevs):
    tcall = dc.tool_calls(pevs, "task")
    tres = dc.tool_results(pevs, "task")
    return tcall, tres


def snapshot_condition(pevs, kids):
    tcall, tres = calls_and_results(pevs)
    return (len(tcall) >= 3 and len(tres) >= 3 and len(kids) >= 3), tcall, tres


def run_attempt(idx):
    """Return dict with attempt result, or None on env failure."""
    st, sid, frame = dc.create_session("B6-async-fanout-attempt%d-%s" % (idx, TS))
    if not sid:
        return {"error": "create_session_failed", "status": st, "frame": frame}
    attempt = {"parent_sid": sid, "create_status": st, "prompt_status": None,
               "snapshot": None, "reason": None}
    pst, pframe = dc.prompt(sid, PROMPT)
    attempt["prompt_status"] = pst
    attempt["prompt_frame"] = pframe
    deadline = time.monotonic() + 50.0
    snap = None
    while time.monotonic() < deadline:
        pevs = dc.events(sid)
        kids = dc.children_of(sid)
        ok, tcall, tres = snapshot_condition(pevs, kids)
        if ok:
            snap = {"pevs": pevs, "kids": kids, "tcall": tcall, "tres": tres,
                    "snapshot_wall_ms": int(time.time() * 1000)}
            break
        state, _s, _f = dc.get_state(sid)
        if state == "terminal":
            # parent finished; one last read
            pevs = dc.events(sid)
            kids = dc.children_of(sid)
            ok2, tcall, tres = snapshot_condition(pevs, kids)
            snap = {"pevs": pevs, "kids": kids, "tcall": tcall, "tres": tres,
                    "parent_terminal_before_snapshot": True,
                    "snapshot_wall_ms": int(time.time() * 1000)}
            break
        time.sleep(0.3)
    if snap is None:
        # deadline hit; take whatever we have
        pevs = dc.events(sid)
        kids = dc.children_of(sid)
        _, tcall, tres = snapshot_condition(pevs, kids)
        snap = {"pevs": pevs, "kids": kids, "tcall": tcall, "tres": tres,
                "deadline_hit": True, "snapshot_wall_ms": int(time.time() * 1000)}
    attempt["snapshot"] = snap
    return attempt


def measure(attempt):
    """Turn snapshot into metrics + verdict components."""
    snap = attempt["snapshot"]
    parent_sid = attempt["parent_sid"]
    pevs = snap["pevs"]
    tcall = snap["tcall"]
    tres = snap["tres"]
    kids = snap["kids"]

    # index tool.calls by tool_call_id for latency pairing
    call_by_tcid = {}
    for c in tcall:
        d = c["data"] or {}
        tcid = d.get("tool_call_id")
        if tcid:
            call_by_tcid[tcid] = c

    task_results = []
    for r in tres:
        d = r["data"] or {}
        content = d.get("content") if isinstance(d.get("content"), dict) else {}
        tcid = d.get("tool_call_id")
        call = call_by_tcid.get(tcid)
        arm = content.get("arm")
        status = content.get("status")
        child_sid = content.get("child_session_id")
        latency_ms = None
        call_seq = None
        call_at = None
        if call:
            latency_ms = r["appended_at_ms"] - call["appended_at_ms"]
            call_seq = call["seq"]
            call_at = call["appended_at_ms"]
        task_results.append({
            "result_seq": r["seq"],
            "call_seq": call_seq,
            "tool_call_id": tcid,
            "ok": d.get("ok"),
            "arm": arm,
            "status": status,
            "child_session_id": child_sid,
            "call_appended_at_ms": call_at,
            "result_appended_at_ms": r["appended_at_ms"],
            "latency_ms": latency_ms,
            "async_ok": (arm == "async" and status == "running"),
        })

    # fan-out children = children whose sid appears among the 3 task results.
    # "alive at snapshot" is judged from the AUTHORITATIVE ledger: a child is
    # non-terminal at snapshot iff it has no session.terminal, or that terminal
    # appended_at_ms is strictly AFTER the snapshot instant (ledger timeline
    # reconstruction; robust to HTTP /state 404 during child boot).
    result_child_sids = [t["child_session_id"] for t in task_results if t["child_session_id"]]
    kid_by_sid = {}
    for k in kids:
        kid_by_sid[k["child_sid"]] = k
    snapshot_ms = snap.get("snapshot_wall_ms")

    fan_children = []
    for csid in result_child_sids:
        k = kid_by_sid.get(csid)
        cevs = dc.events(csid)
        sc = [e for e in cevs if e["type"] == "session.created"]
        term = [e for e in cevs if e["type"] == "session.terminal"]
        term_ms = term[-1]["appended_at_ms"] if term else None
        sc_seq = sc[0]["seq"] if sc else None
        sc_ms = sc[0]["appended_at_ms"] if sc else (k or {}).get("appended_at_ms")
        alive_at_snap = (term_ms is None) or (snapshot_ms is not None and term_ms > snapshot_ms)
        fan_children.append({
            "child_sid": csid,
            "session_created_seq": sc_seq,
            "session_created_appended_at_ms": sc_ms,
            "terminal_appended_at_ms": term_ms,
            "alive_at_snapshot": alive_at_snap,
            "event_types": [e["type"] for e in cevs],
        })

    children_total = len(kids)
    fanout_degree = sum(1 for fc in fan_children if fc["alive_at_snapshot"])
    async_count = sum(1 for t in task_results if t["async_ok"])
    all_async = (len(task_results) >= 3 and async_count == len(task_results)
                 and async_count >= 3)

    # sync_blocked (structural): a blocking parent receives the task.result only
    # after its child terminal, on the SYNC arm whose content carries NO `arm`
    # field (builtin_tools.py sync arm returns {text,child_session_id,
    # subagent_type}). The async arm returns arm=="async" & status=="running"
    # immediately (builtin_tools.py:866-874). So sync_blocked = not all_async.
    child_terminal_at_snap = any(
        (fc["terminal_appended_at_ms"] is not None and snapshot_ms is not None
         and fc["terminal_appended_at_ms"] <= snapshot_ms) for fc in fan_children)
    sync_blocked = not all_async
    n_tcall = len(tcall)
    n_tres = len(tres)

    # hold-window: are the 3 children STILL alive HOLD_S after the snapshot?
    # (Only meaningful when async already proven; needs parent to stay active,
    # e.g. its `bash sleep 30` step.) Reconstruct terminal timeline.
    fanout_degree_hold = None
    if all_async and len(fan_children) >= 3 and snapshot_ms is not None:
        time.sleep(HOLD_S)
        hold_ms = snapshot_ms + int(HOLD_S * 1000)
        alive_hold = 0
        for fc in fan_children:
            cevs = dc.events(fc["child_sid"])
            term = [e for e in cevs if e["type"] == "session.terminal"]
            term_ms_late = term[-1]["appended_at_ms"] if term else None
            fc["terminal_appended_at_ms_late"] = term_ms_late
            alive = (term_ms_late is None) or (term_ms_late > hold_ms)
            fc["alive_at_hold"] = alive
            if alive:
                alive_hold += 1
        fanout_degree_hold = alive_hold

    # model step-2 compliance: did the parent issue a bash tool.call (sleep 30)?
    bash_calls = dc.tool_calls(pevs, "bash")
    parent_terminal = [e for e in pevs if e["type"] == "session.terminal"]
    parent_terminal_ms = parent_terminal[-1]["appended_at_ms"] if parent_terminal else None

    hold_strong = (fanout_degree_hold is not None and fanout_degree_hold > 1)

    if n_tcall < 3:
        verdict = "UNDECIDABLE"
        reason = "model did not dispatch >=3 task calls (got %d)" % n_tcall
    elif not all_async:
        verdict = "FAIL"
        reason = ("task.result NOT all async/running (async_ok %d/%d) -> "
                  "sync arm blocked parent (builtin_tools.py:866-877 async arm not taken; "
                  "see EUREKA_TASK_ASYNC_DEFAULT / _task_async_enabled)" % (async_count, len(task_results)))
    elif children_total < 3:
        verdict = "FAIL"
        reason = "task results present but only %d child session.created(parentID)" % children_total
    elif fanout_degree <= 1:
        if child_terminal_at_snap:
            verdict = "UNDECIDABLE"
            reason = ("all task.results async/fast but only %d child(ren) alive at snapshot "
                      "(child terminal => parent ended before concurrency window)" % fanout_degree)
        else:
            verdict = "FAIL"
            reason = "fanout_degree=%d (need >1 concurrent non-terminal children)" % fanout_degree
    else:
        verdict = "PASS"
        reason = "3x task async(fast) + %d child created + fanout_degree=%d (hold@%ss=%s, sync_blocked=false)" % (
            children_total, fanout_degree, HOLD_S, fanout_degree_hold)

    return {
        "verdict": verdict,
        "reason": reason,
        "parent_sid": parent_sid,
        "n_tool_call_task": n_tcall,
        "n_tool_result_task": n_tres,
        "async_ok_count": async_count,
        "all_async": all_async,
        "children_total_parentID": children_total,
        "fanout_degree": fanout_degree,
        "fanout_degree_hold": fanout_degree_hold,
        "hold_seconds": HOLD_S,
        "hold_strong": hold_strong,
        "sync_blocked": sync_blocked,
        "child_terminal_at_snapshot": child_terminal_at_snap,
        "parent_bash_tool_call_count": len(bash_calls),
        "parent_bash_commands": [(c["data"] or {}).get("arguments") for c in bash_calls],
        "parent_terminal_appended_at_ms": parent_terminal_ms,
        "task_results": task_results,
        "fan_children": fan_children,
        "decisive_seqs": {
            "parent_tool_call_task_seqs": [c["seq"] for c in tcall],
            "parent_tool_result_task_seqs": [r["seq"] for r in tres],
            "child_session_created_seqs": {fc["child_sid"]: fc["session_created_seq"] for fc in fan_children},
        },
        "snapshot_wall_ms": snap.get("snapshot_wall_ms"),
        "parent_terminal_before_snapshot": snap.get("parent_terminal_before_snapshot", False),
        "deadline_hit": snap.get("deadline_hit", False),
    }


def main():
    out = {"ts": TS, "run_dir": RUN_DIR, "prompt": PROMPT, "attempts": [], "verdict": "UNDECIDABLE"}
    with dc.Watchdog(115):
        pf = dc.preflight()
        out["preflight"] = pf
        if not pf.get("pass"):
            out["verdict"] = "BLOCKED"
            out["reason"] = "preflight failed: %s" % pf
            dc.write_json(os.path.join(RUN_DIR, "b6_metrics.json"), out)
            print(json.dumps(out, ensure_ascii=False, indent=2))
            return

        global_deadline = time.monotonic() + 95.0
        best = None
        for idx in range(1, 4):
            if time.monotonic() > global_deadline:
                break
            if idx > 1:
                # brief settle between attempts
                time.sleep(1.0)
            att = run_attempt(idx)
            if att.get("error"):
                out["attempts"].append({"idx": idx, "error": att["error"], "frame": att.get("frame")})
                continue
            m = measure(att)
            out["attempts"].append({"idx": idx, "parent_sid": att["parent_sid"], "metrics": m})
            score = (_rank(m["verdict"]), 1 if m.get("hold_strong") else 0)
            if best is None or score > (_rank(best["verdict"]), 1 if best.get("hold_strong") else 0):
                best = m
            # stop early on a STRONG pass (hold window >1) or a hard FAIL
            if m["verdict"] == "PASS" and m.get("hold_strong"):
                break
            if m["verdict"] == "FAIL":
                break
            # else (UNDECIDABLE dispatch shortfall, or PASS with short hold window) retry.
        if best is not None:
            out["verdict"] = best["verdict"]
            out["reason"] = best["reason"]
            out["best"] = best
            # dump parent + child ledgers from the best attempt
            parent_sid = best["parent_sid"]
            dc.dump_ledger(RUN_DIR, "parent", parent_sid)
            for fc in best["fan_children"]:
                if fc["child_sid"]:
                    dc.dump_ledger(RUN_DIR, "child", fc["child_sid"])
            # cleanup own sessions
            cleanup_sids = [parent_sid] + [fc["child_sid"] for fc in best["fan_children"] if fc["child_sid"]]
            out["cleanup"] = dc.cleanup(*cleanup_sids)
        dc.write_json(os.path.join(RUN_DIR, "b6_metrics.json"), out)
        # recompute.txt (human readable)
        lines = ["B6 LIVE recompute — %s" % TS, ""]
        if best is not None:
            lines += [
                "verdict        : %s" % best["verdict"],
                "reason         : %s" % best["reason"],
                "parent_sid     : %s" % best["parent_sid"],
                "tool.call(task): %d   tool.result(task): %d" % (best["n_tool_call_task"], best["n_tool_result_task"]),
                "async_ok_count : %d / %d" % (best["async_ok_count"], best["n_tool_result_task"]),
                "children(parentID): %d   fanout_degree: %d   fanout_degree_hold@%ss: %s   sync_blocked: %s"
                % (best["children_total_parentID"], best["fanout_degree"], best.get("hold_seconds"),
                   best.get("fanout_degree_hold"), best["sync_blocked"]),
                "parent bash tool.call count: %s   parent terminal_ms: %s"
                % (best.get("parent_bash_tool_call_count"), best.get("parent_terminal_appended_at_ms")),
                "",
                "task.results (arm/status/appended_at_ms/latency_ms/child_sid):",
            ]
            for t in best["task_results"]:
                lines.append("  call_seq=%s result_seq=%s arm=%s status=%s result_ms=%s latency_ms=%s child=%s"
                             % (t["call_seq"], t["result_seq"], t["arm"], t["status"],
                                t["result_appended_at_ms"], t["latency_ms"], t["child_session_id"]))
            lines.append("")
            lines.append("fan-out children (alive@snap / alive@hold / created seq@ms / terminal_ms):")
            for fc in best["fan_children"]:
                lines.append("  %s alive_snap=%s alive_hold=%s created_seq=%s created_ms=%s term_ms=%s"
                             % (fc["child_sid"], fc.get("alive_at_snapshot"), fc.get("alive_at_hold"),
                                fc["session_created_seq"], fc["session_created_appended_at_ms"],
                                fc.get("terminal_appended_at_ms_late", fc.get("terminal_appended_at_ms"))))
        lines.append("")
        lines.append("Recompute: query truth DB event table WHERE aggregate_id=<parent_sid> for "
                     "type IN ('tool.call','tool.result') name='task'; and session.created WHERE data.parentID=<parent_sid>.")
        dc.write_text(os.path.join(RUN_DIR, "recompute.txt"), "\n".join(lines))
    print(json.dumps({k: out[k] for k in ("verdict", "reason", "best") if k in out},
                     ensure_ascii=False, indent=2))


def _rank(v):
    return {"PASS": 4, "FAIL": 3, "UNDECIDABLE": 2, "BLOCKED": 1}.get(v, 0)


if __name__ == "__main__":
    main()
