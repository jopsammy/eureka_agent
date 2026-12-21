# -*- coding: utf-8 -*-
"""B4 (leaf) LIVE — full-stack prompt injection, CORRECT ORACLE.

Case: delegate a `task`(general) child, then keep the PARENT alive in a bash
`sleep` window, then POST /session/{parent}/interrupt WHILE the parent turn is
still active. Assert (RED-B4-01 live):
  PASS := parent terminal_reason == 'interrupted'
          AND every child terminal_reason == 'interrupted'
          AND orphans == 0
  FAIL := parent interrupted BUT some child still running / not interrupted /
          orphans > 0  -> real orphan defect (name file:line)
  UNDECIDABLE := could not inject during parent-active window (parent reached
          normal 'completed' before we caught the bash window) -> timing, retry.
  BLOCKED := preflight not satisfied (did not enter path).

Semantics (execution.py:1858): ANY terminal (incl. normal completed) sets
sess.halt -> `_halt_watcher` interrupts in-flight async child. Therefore a
normal-completed parent is NOT the B4 interrupt scenario and must NEVER be
counted as PASS. We must catch the parent `bash` tool.call BEFORE its
tool.result and interrupt then.

Oracle: truth DB `event` table only (aggregate_id filtered). NEVER /message parts.
Model pinned deepseek-flash (AGENTS §4.13). Isolated sessions; read-only DB;
self-cleanup own sids only; code-level watchdog; no product code change.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "_fs_harness"))
import drive_common as dc  # noqa: E402

# NOTE: the `bash` tool uses subprocess shell=True -> cmd.exe on Windows, where
# `sleep` is NOT a command. Use a portable long-sleep that B5 validated live:
#   python -c "import time;time.sleep(N)"
CHILD_CMD = 'python -c "import time;time.sleep(120)"'
PARENT_SLEEP_CMD = 'python -c "import time;time.sleep(30)"'
CHILD_PROMPT = "请调用 bash 工具执行命令：" + CHILD_CMD


def build_parent_prompt(attempt):
    head = "你是根代理。本次是强制验收，必须真实发起工具调用，禁止只用文字描述代替。"
    extra = ""
    if attempt >= 2:
        extra = ("\n【再次强调】必须严格两步、顺序不可颠倒，且两步都必须真正调用工具；"
                 "第 2 步的 bash 保持存活命令是必需动作，绝不能省略。")
    return (
        head + extra + "\n请【严格按顺序】只做以下两步（顺序不可颠倒）：\n"
        "第 1 步：调用 task 工具一次，参数严格如下：\n"
        "  subagent_type = general\n"
        "  description  = b4-child\n"
        "  prompt       = " + CHILD_PROMPT + "\n"
        "第 2 步：在 task 工具返回后，立即调用 bash 工具一次，command 严格设为下面这一行原样：\n"
        "  " + PARENT_SLEEP_CMD + "\n"
        "（第 2 步用于让父会话保持存活，必须执行；不要跳过，不要调换顺序，不要提前结束。）"
    )


def _ev(evs, etype, name=None):
    for e in evs:
        if e["type"] == etype and (name is None or (e["data"] or {}).get("name") == name):
            return e
    return None


def _ms(e):
    return None if e is None else e.get("appended_at_ms")


def _state(sid):
    st, _s, _f = dc.get_state(sid)
    return st


def run_attempt(attempt, run_dir, out):
    """One drive attempt. Returns dict with outcome for this attempt."""
    mark = out["marker"]
    adir = dc.ensure_dir(os.path.join(run_dir, "attempt-%d" % attempt))
    rec = {"attempt": attempt}

    st, sid, frame = dc.create_session("f702-b4-orphan-%s-a%d" % (mark, attempt))

    rec["parent_create"] = {"status": st, "sid": sid}
    if not sid:
        rec["outcome"] = "no_session"
        rec["frame"] = frame
        out.setdefault("attempts", []).append(rec)
        return rec
    out["parent_sid"] = sid

    prompt_txt = build_parent_prompt(attempt)
    rec["prompt"] = prompt_txt
    rec["prompt_resp"] = dc.prompt(sid, prompt_txt)

    # ---- Phase P1: poll for the parent-active bash window
    win_deadline = time.monotonic() + out["attempt_window_s"]
    window = None
    parent_finished = False
    child_sids = []
    last = {}
    while time.monotonic() < win_deadline:
        evs = dc.events(sid)
        task_calls = dc.tool_calls(evs, "task")
        task_results = dc.tool_results(evs, "task")
        bash_calls = dc.tool_calls(evs, "bash")
        bash_results = dc.tool_results(evs, "bash")
        kids = dc.children_of(sid)
        child_sids = [k["child_sid"] for k in kids]
        child_states = {}
        for c in child_sids:
            child_states[c] = {"state": _state(c),
                               "term": dc.terminal_reason(dc.events(c))}
        children_in_flight = bool(child_sids) and all(
            (v["state"] != "terminal" and v["term"] is None)
            for v in child_states.values())
        parent_state = _state(sid)
        # an IN-FLIGHT bash = a bash tool.call with no matching tool.result yet
        inflight_bash = len(bash_calls) > len(bash_results)
        last = {"task_calls": len(task_calls), "task_results": len(task_results),
                "bash_calls": len(bash_calls), "bash_results": len(bash_results),
                "inflight_bash": inflight_bash, "children": child_sids,
                "child_states": child_states, "parent_state": parent_state}

        ready = (bool(task_calls) and bool(task_results) and bool(child_sids)
                 and inflight_bash and children_in_flight
                 and parent_state not in ("terminal", "idle"))
        if ready:
            window = {
                "task_calls": task_calls,
                "bash_call": bash_calls[-1],   # the unmatched (in-flight) sleeper
                "child_sids": child_sids, "child_states": child_states,
                "caught_at_wall_ms": int(time.time() * 1000),
            }
            break
        if parent_state in ("terminal", "idle"):
            parent_finished = True
            break
        time.sleep(0.2)

    rec["last_poll"] = last
    rec["window"] = None if window is None else {
        "task_call_seqs": [e["seq"] for e in window["task_calls"]],
        "bash_call_seq": window["bash_call"]["seq"],
        "child_sids": window["child_sids"],
        "caught_at_wall_ms": window["caught_at_wall_ms"],
    }

    if window is None:
        # missed the active window (parent completed before we interrupted, or
        # child finished early). This is a timing miss, NOT a B4 verdict.
        term_evs = dc.events(sid)
        rec["outcome"] = "missed_window"
        rec["parent_state"] = _state(sid)
        rec["parent_terminal_reason"] = dc.terminal_reason(term_evs)
        rec["parent_finished"] = parent_finished
        dc.dump_ledger(adir, "parent_missed", sid)
        for c in child_sids:
            dc.dump_ledger(adir, "child_missed", c)
        out.setdefault("attempts", []).append(rec)
        return rec

    # ---- inject interrupt while parent is ACTIVE in bash sleep
    interrupt_wall_ms = int(time.time() * 1000)
    ist, iframe = dc.interrupt(sid)
    rec["interrupt"] = {"status": ist, "frame": iframe,
                        "wall_ms": interrupt_wall_ms,
                        "parent_state_at_inject": last.get("parent_state")}

    # ---- Phase P2: wait for BOTH parent and child to reach terminal (<=30s)
    term_deadline = time.monotonic() + out["terminal_wait_s"]
    children = window["child_sids"]
    while time.monotonic() < term_deadline:
        p_term = (_state(sid) == "terminal")
        c_terms = [_state(c) == "terminal" for c in children]
        if p_term and all(c_terms):
            break
        time.sleep(0.3)

    # ---- Phase P3: authoritative read of final reasons + orphans
    p_evs = dc.dump_ledger(run_dir, "parent_%s" % sid, sid)
    parent_term = dc.terminal_reason(p_evs)
    child_term = {}
    for c in children:
        cevs = dc.dump_ledger(run_dir, "child_%s" % c, c)
        child_term[c] = dc.terminal_reason(cevs)

    # orphans = children of this parent still NOT terminal after settle
    all_kids = dc.children_of(sid)
    orphans = []
    for k in all_kids:
        csid = k["child_sid"]
        if _state(csid) != "terminal":
            orphans.append(csid)
    rec["orphans"] = orphans

    # ---- timeline from authoritative ledger
    p_evs_final = dc.events(sid)
    task_call_ev = _ev(p_evs_final, "tool.call", "task")
    # the decisive parent bash call = the unmatched (in-flight) sleeper we interrupted
    bash_call_seq = window["bash_call"]["seq"]
    bash_call_ev = None
    for e in p_evs_final:
        if e["type"] == "tool.call" and e["seq"] == bash_call_seq:
            bash_call_ev = e
    parent_term_ev = None
    for e in p_evs_final:
        if e["type"] == "session.terminal":
            parent_term_ev = e
    child_created = {}
    child_term_ev = {}
    for c in children:
        cevs = dc.events(c)
        for e in cevs:
            if e["type"] == "session.created":
                child_created[c] = e
            if e["type"] == "session.terminal":
                child_term_ev[c] = e

    first_child = children[0] if children else None
    timeline = {
        "task_call": {"seq": task_call_ev["seq"] if task_call_ev else None,
                      "appended_at_ms": _ms(task_call_ev)},
        "child_created": {
            "sid": first_child,
            "seq": child_created.get(first_child, {}).get("seq") if first_child in child_created else None,
            "appended_at_ms": child_created.get(first_child, {}).get("appended_at_ms") if first_child in child_created else None,
        },
        "parent_bash_call": {"seq": bash_call_ev["seq"] if bash_call_ev else None,
                             "appended_at_ms": _ms(bash_call_ev)},
        "interrupt_wall_ms": interrupt_wall_ms,
        "parent_terminal": {"reason": parent_term,
                            "seq": parent_term_ev["seq"] if parent_term_ev else None,
                            "appended_at_ms": _ms(parent_term_ev)},
        "child_terminal": {
            "sid": first_child,
            "reason": child_term.get(first_child),
            "seq": child_term_ev.get(first_child, {}).get("seq") if first_child in child_term_ev else None,
            "appended_at_ms": child_term_ev.get(first_child, {}).get("appended_at_ms") if first_child in child_term_ev else None,
        },
    }
    rec["timeline"] = timeline
    rec["parent_terminal_reason"] = parent_term
    rec["child_terminal_reasons"] = child_term

    # ---- verdict for this attempt
    all_children_interrupted = bool(children) and all(
        child_term.get(c) == "interrupted" for c in children)
    if parent_term == "interrupted" and all_children_interrupted and not orphans:
        rec["outcome"] = "PASS"
    elif parent_term == "interrupted" and (not all_children_interrupted or orphans):
        rec["outcome"] = "FAIL_ORPHAN"
    elif parent_term != "interrupted":
        # parent did not end as 'interrupted' (e.g. completed) -> not B4 window
        rec["outcome"] = "not_interrupt_scenario"
    else:
        rec["outcome"] = "undecidable"

    out.setdefault("attempts", []).append(rec)
    return rec


def main():
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    run_dir = dc.ensure_dir(os.path.join(HERE, "b4", "live-fs-%s" % stamp))
    marker = "B4_ORPHAN_%s" % stamp

    out = {
        "case": "B4-PARENT-INTERRUPT-ORPHAN",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "marker": marker, "run_dir": run_dir,
        "kb_model": "Cherry-deepseek/deepseek-v4-flash (deepseek-flash pinned)",
        "attempt_window_s": 25.0,
        "terminal_wait_s": 15.0,
        "max_attempts": 3,
    }
    global_deadline = time.monotonic() + 100.0

    with dc.Watchdog(115.0) as wd:
        pf = dc.preflight()
        out["preflight"] = pf
        if not pf.get("pass"):
            out["verdict"] = "BLOCKED"
            out["reason"] = "preflight not satisfied"
            _finish(run_dir, out, wd)
            return 2

        decisive = None
        for attempt in range(1, out["max_attempts"] + 1):
            if time.monotonic() > global_deadline - out["attempt_window_s"] - 5:
                out.setdefault("attempts", []).append(
                    {"attempt": attempt, "outcome": "skipped_time_budget"})
                break
            rec = run_attempt(attempt, run_dir, out)
            if rec.get("outcome") in ("PASS", "FAIL_ORPHAN"):
                decisive = rec
                break
            # missed window / not interrupt scenario -> retry with stronger prompt

        # ---- aggregate verdict (honest four values)
        if decisive is not None:
            out["verdict"] = ("PASS" if decisive["outcome"] == "PASS" else "FAIL")
            out["decisive_attempt"] = decisive["attempt"]
            out["parent_terminal_reason"] = decisive.get("parent_terminal_reason")
            out["child_terminal_reasons"] = decisive.get("child_terminal_reasons")
            out["orphans"] = decisive.get("orphans")
            out["timeline"] = decisive.get("timeline")
            out["parent_sid"] = (decisive.get("parent_create") or {}).get("sid")
            out["child_sids"] = decisive.get("window", {}).get("child_sids", [])
            if out["verdict"] == "PASS":
                out["reason"] = ("parent interrupted + all children interrupted + orphans==0 "
                                 "=> async child orphan watcher worked (B4 holds)")
            else:
                out["reason"] = ("parent interrupted but child not interrupted / orphans>0 "
                                 "=> real orphan defect")
                out["attribution"] = (
                    "candidate: builtin_tools._halt_watcher (line ~651-665) / "
                    "_register_inflight_child (line ~668-683)")
        else:
            # no decisive B4 window: timing miss => UNDECIDABLE (never count completed as PASS)
            outcomes = [a.get("outcome") for a in out.get("attempts", [])]
            out["verdict"] = "UNDECIDABLE"
            out["reason"] = ("timing: could not inject interrupt during parent-active bash "
                             "window (outcomes=%s); normal-completed parent is NOT B4 PASS"
                             % outcomes)

        # ---- cleanup own sids only
        own = [out.get("parent_sid")]
        for a in out.get("attempts", []):
            own += (a.get("window") or {}).get("child_sids", []) or []
            pc = (a.get("parent_create") or {}).get("sid")
            if pc:
                own.append(pc)
        own = sorted({s for s in own if s})
        out["cleanup"] = dc.cleanup(*own)
        out["cleanup_sids"] = own
        out["watchdog_triggered"] = wd.triggered
        _finish(run_dir, out, wd)
        return 0 if out["verdict"] == "PASS" else 1


def _finish(run_dir, out, wd):
    lines = ["marker: %s" % out.get("marker"), ""]
    for a in out.get("attempts", []):
        lines.append("=== ATTEMPT %s (outcome=%s) ===" % (a.get("attempt"), a.get("outcome")))
        pt = a.get("prompt")
        if pt:
            lines.append(pt)
        lines.append("")
    dc.write_text(os.path.join(run_dir, "prompts.txt"), "\n".join(lines))
    out["watchdog_triggered"] = out.get("watchdog_triggered", wd.triggered)
    dc.write_json(os.path.join(run_dir, "b4_metrics.json"), out)
    dc.write_json(os.path.join(run_dir, "cleanup.json"), out.get("cleanup", []))
    dc.write_text(os.path.join(run_dir, "recompute.txt"), "\n".join([
        "Re-run: python %s" % os.path.abspath(__file__),
        "",
        "Authoritative oracle (read-only truth DB):",
        "  DB = modules/模块i_EurekaProkaryon/data/truth_eureka.db",
        "  parent_evs: SELECT seq,type,data,appended_at_ms FROM event WHERE aggregate_id='<parent_sid>' ORDER BY seq",
        "  child_evs : same WHERE aggregate_id='<child_sid>'",
        "  parent terminal_reason = last session.terminal data.reason",
        "  child  terminal_reason = last session.terminal data.reason",
        "  orphans = children (session.created.parentID==parent) whose state != terminal",
        "  PASS = parent=='interrupted' AND child=='interrupted' AND orphans==0",
        "  NOTE: normal 'completed' parent also sets halt (execution.py:1858) -> not B4 interrupt case.",
        "",
        "parent_sid = %s" % out.get("parent_sid"),
        "child_sids = %s" % out.get("child_sids"),
        "marker     = %s" % out.get("marker"),
    ]))
    print(json.dumps({
        "verdict": out.get("verdict"),
        "reason": out.get("reason"),
        "parent_sid": out.get("parent_sid"),
        "child_sids": out.get("child_sids"),
        "parent_terminal_reason": out.get("parent_terminal_reason"),
        "child_terminal_reasons": out.get("child_terminal_reasons"),
        "orphans": out.get("orphans"),
        "timeline": out.get("timeline"),
        "run_dir": run_dir,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
