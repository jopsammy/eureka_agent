# -*- coding: utf-8 -*-
"""B7 (parentID structured identity / session_kind four-kind / cluster tree) LIVE probe.

F702 face-C leaf. Correct oracle = authoritative event ledger (truth DB `event` table,
aggregate_id == session_id). NEVER judge tool/identity from GET /message parts.

Drives a real isolated parent session that must call the `task` tool
(subagent_type=general); the child runs `bash echo <marker>` then ends.
To keep the async child from being interrupted by the parent's own terminal
(orphan-halt cascade), the parent is told to keep itself alive with a short bash
sleep AFTER the task call, so the child can actually execute its bash. The
misattribution metric is scoped to child-owned events (mentions child_sid or the
child's unique marker) so a legitimate parent keepalive bash is NOT miscounted.

PASS = parent `task` tool.call exists
     + child `session.created` parentID(top & info) == parent sid
     + child `session.created` session_kind(top & info) == "spawn"
     + depth_of(child) == 1
     + misattributed_entry_count == 0  (child-owned events under parent aggregate = 0)
Also registers the four-kind enum and which kinds have a producer in product code.

Model pinned deepseek-flash (AGENTS §4.13). Read-only DB; self-cleanup own sids only.
"""
import io
import os
import re
import sys
import json
import time
import datetime
import glob

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f702\b\_fs_harness")
import drive_common as dc  # noqa: E402

MODULES_ROOT = r"D:\eureka_agent\modules"
RUN_TS = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
RUN_DIR = r"D:\eureka_agent\test_reports\f702\b\b7\live-fs-%s" % RUN_TS
WATCHDOG_S = 115.0
CASE_START = time.monotonic()


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def remaining():
    return WATCHDOG_S - (time.monotonic() - CASE_START)


def scan_four_kind_producers():
    """Static (read-only) scan: which session_kind values are produced by product code."""
    kinds = ("fork", "branch", "compact", "spawn")
    pats = {k: re.compile(r"session_kind\W{0,6}[\"']?%s[\"']?" % k) for k in kinds}
    producers = {k: [] for k in kinds}
    for dp, dns, fns in os.walk(MODULES_ROOT):
        dns[:] = [d for d in dns if d != "_freeze"]
        for f in fns:
            if not f.endswith(".py") or f.startswith("test_") or f == "test.py":
                continue
            fp = os.path.join(dp, f)
            try:
                text = open(fp, encoding="utf-8").read()
            except Exception:
                continue
            for ln, line in enumerate(text.splitlines(), 1):
                if line.strip().startswith("#"):
                    continue
                for k, pat in pats.items():
                    if pat.search(line):
                        producers[k].append("%s:%d" % (os.path.relpath(fp, MODULES_ROOT), ln))
    out = {}
    for k in kinds:
        out[k] = {
            "producer_hits": producers[k],
            "has_producer": bool(producers[k]),
            "status": "produced" if producers[k] else "no_producer",
        }
    return out


def find_created_event(sid):
    for e in dc.events(sid):
        if e["type"] == "session.created":
            return e
    return None


def build_parent_prompt(attempt, marker, sleep_s=20):
    return (
        "你是派发测试。必须通过调用工具完成任务，严禁用文字代替工具调用。请严格执行两步：\n"
        "第一步：立即调用一次 task 工具，参数严格如下：\n"
        "  subagent_type = \"general\"\n"
        "  description   = \"B7-probe-child-A%d\"\n"
        "  prompt        = \"请调用 bash 工具执行这条命令：echo %s\\n执行后立即结束，不要做其它事情，不要解释。\"\n"
        "第二步：task 工具返回后，立即再调用一次 bash 工具执行命令：sleep %d （用于让父会话保持存活，等待子代理完成）。\n"
        "sleep 结束后用一句话说明已完成。现在立刻开始第一步，不要输出其它内容。"
        % (attempt, marker, sleep_s)
    )


def poll_parent_task_call(psid, deadline):
    """Poll parent ledger until a `task` tool.call appears; return (evs, task_calls)."""
    evs = dc.events(psid)
    tc = dc.tool_calls(evs, "task")
    while not tc and time.monotonic() < deadline:
        time.sleep(1.0)
        evs = dc.events(psid)
        tc = dc.tool_calls(evs, "task")
        if not tc:
            st, _ = dc.get_state(psid)
            if st == "terminal":
                break
    return evs, dc.tool_calls(evs, "task")


def event_mentions(ev, tokens):
    blob = json.dumps(ev.get("data") or {}, ensure_ascii=False, default=str)
    return any(t and t in blob for t in tokens)


def main():
    result = {
        "run_dir": RUN_DIR,
        "ts": utcnow(),
        "watchdog_s": WATCHDOG_S,
        "preflight": None,
        "four_kind": None,
        "attempts": [],
        "verdict": None,
        "reasons": [],
        "decision": {},
        "cleanup": [],
    }
    dc.ensure_dir(RUN_DIR)

    pf = dc.preflight()
    result["preflight"] = pf
    if not pf.get("pass"):
        result["verdict"] = "BLOCKED"
        result["reasons"].append("preflight failed: healthz/ready/avail(>=6144MB) gate not satisfied")
        dc.write_json(os.path.join(RUN_DIR, "b7_metrics.json"), result)
        print("VERDICT", result["verdict"])
        return result

    result["four_kind"] = scan_four_kind_producers()

    prompts_log = []
    parent_sids, child_sids = [], []
    chosen = None

    for attempt in (1, 2, 3):
        if remaining() < 45:
            result["reasons"].append("attempt %d skipped: time budget low" % attempt)
            break
        marker = "B7_CHILD_%s_A%d" % (RUN_TS, attempt)
        ptext = build_parent_prompt(attempt, marker)
        st, psid, frame = dc.create_session("B7-probe-parent-A%d" % attempt)
        if not psid:
            result["attempts"].append({"attempt": attempt, "error": "create_session failed",
                                       "status": st, "frame": frame})
            continue
        parent_sids.append(psid)
        prompts_log.append({"attempt": attempt, "parent_sid": psid, "role": "parent", "text": ptext})
        pst, _ = dc.prompt(psid, ptext)

        # poll for the parent's task tool.call (do not require parent terminal yet)
        pc_deadline = time.monotonic() + min(55.0, max(10.0, remaining() - 40))
        pevs, task_calls = poll_parent_task_call(psid, pc_deadline)
        task_results = dc.tool_results(pevs, "task")
        att = {
            "attempt": attempt,
            "parent_sid": psid,
            "prompt_status": pst,
            "marker": marker,
            "parent_task_tool_calls": [c["seq"] for c in task_calls],
            "parent_task_tool_results": [r["seq"] for r in task_results],
        }

        if not task_calls:
            att["parent_state"] = dc.get_state(psid)[0]
            att["assistant_texts"] = [
                (e["data"] or {}).get("text") for e in pevs
                if e["type"] == "message.assistant" and (e["data"] or {}).get("text")
            ][:3]
            att["outcome"] = "no_task_tool_call (model did not invoke task)"
            result["attempts"].append(att)
            continue

        # discover child structurally
        child_from_result = None
        for r in reversed(task_results):
            c = (r["data"] or {}).get("content")
            if isinstance(c, dict) and c.get("child_session_id"):
                child_from_result = c["child_session_id"]
                break
        dd = time.monotonic() + min(15.0, max(5.0, remaining() - 25))
        ch = dc.children_of(psid)
        while not ch and time.monotonic() < dd and remaining() > 15:
            time.sleep(0.4)
            ch = dc.children_of(psid)
        att["children_of_parent"] = [{
            "child_sid": x["child_sid"],
            "top_parent": x["created"].get("parentID"),
            "info_parent": (x["created"].get("info") or {}).get("parentID"),
            "top_sk": x["created"].get("session_kind"),
            "info_sk": (x["created"].get("info") or {}).get("session_kind"),
        } for x in ch]
        att["child_from_result"] = child_from_result

        csid = child_from_result or (ch[0]["child_sid"] if ch else None)
        if not csid:
            tr = task_results[-1]["data"] if task_results else {}
            att["outcome"] = "task called but no child session discovered"
            att["task_result_data"] = {"ok": tr.get("ok"), "error_code": tr.get("error_code"),
                                       "content": tr.get("content")}
            result["attempts"].append(att)
            break

        child_sids.append(csid)
        # wait child terminal (child runs bash echo; kept alive by parent sleep)
        cw = dc.wait_terminal(csid, timeout=min(45.0, max(10.0, remaining() - 10)))
        att["child_state"] = (cw or {}).get("state")
        att["child_terminal_reason"] = dc.terminal_reason(dc.events(csid))
        att["outcome"] = "child discovered"
        result["attempts"].append(att)
        chosen = {"parent_sid": psid, "child_sid": csid, "marker": marker, "attempt": attempt}
        break

    # ------------------------------------------------------------- judgment
    if chosen:
        psid = chosen["parent_sid"]
        csid = chosen["child_sid"]
        marker = chosen["marker"]
        pevs = dc.events(psid)
        cevs = dc.events(csid)
        task_calls = dc.tool_calls(pevs, "task")
        task_results = dc.tool_results(pevs, "task")
        created = find_created_event(csid)

        # misattributed = child-owned tool events found under the PARENT aggregate.
        # child-owned = mentions the child sid or the child's unique marker (parent's
        # legitimate keepalive bash does not mention either -> not counted).
        child_tokens = (csid, marker)
        mis_parent = [e for e in pevs
                      if e["type"] in ("tool.call", "tool.result")
                      and (e["data"] or {}).get("name") != "task"
                      and event_mentions(e, child_tokens)]
        parent_nontask_tool = [e for e in pevs
                               if e["type"] in ("tool.call", "tool.result")
                               and (e["data"] or {}).get("name") != "task"]

        cdata = created["data"] if created else {}
        cinfo = cdata.get("info") or {}
        top_parent = cdata.get("parentID")
        info_parent = cinfo.get("parentID")
        top_sk = cdata.get("session_kind")
        info_sk = cinfo.get("session_kind")
        depth = dc.depth_of(csid)

        child_bash_calls = dc.tool_calls(cevs, "bash")
        child_bash_results = dc.tool_results(cevs, "bash")
        child_bash_stdout = dc.tool_result_stdout(child_bash_results[-1]) if child_bash_results else None
        child_bash_args = [(c["data"] or {}).get("arguments") for c in child_bash_calls]

        crit = {
            "parent_task_tool_call_exists": bool(task_calls),
            "parent_task_tool_call_seq": [c["seq"] for c in task_calls],
            "parent_task_tool_result_exists": bool(task_results),
            "parent_task_tool_result_seq": [r["seq"] for r in task_results],
            "parent_task_tool_result_ok": [(r["data"] or {}).get("ok") for r in task_results],
            "child_created_event_seq": created["seq"] if created else None,
            "parentID_top": top_parent,
            "parentID_info": info_parent,
            "parentID_both_match_parent": (top_parent == psid and info_parent == psid),
            "session_kind_top": top_sk,
            "session_kind_info": info_sk,
            "session_kind_both_spawn": (top_sk == "spawn" and info_sk == "spawn"),
            "depth_of_child": depth,
            "depth_is_1": depth == 1,
            "misattributed_entry_count": len(mis_parent),
            "misattributed_is_0": len(mis_parent) == 0,
            "parent_own_nontask_tool_events": [
                {"seq": e["seq"], "type": e["type"], "name": (e["data"] or {}).get("name")}
                for e in parent_nontask_tool],
            "child_bash_tool_call_seq": [c["seq"] for c in child_bash_calls],
            "child_bash_tool_result_seq": [r["seq"] for r in child_bash_results],
            "child_bash_arguments": child_bash_args,
            "child_bash_stdout": child_bash_stdout,
            "child_own_aggregate_event_types": [e["type"] for e in cevs],
            "marker": marker,
            "marker_in_child_stdout": (child_bash_stdout is not None
                                       and marker in str(child_bash_stdout)),
            "parent_sid": psid,
            "child_sid": csid,
        }
        result["decision"] = crit

        selfcheck_ok = (created is not None and task_calls and task_results
                        and crit["parent_task_tool_call_seq"] and crit["parent_task_tool_result_seq"])
        if not selfcheck_ok:
            result["verdict"] = "UNDECIDABLE"
            result["reasons"].append("instrument self-check failed: missing created/tool seqs")
        else:
            all_pass = (crit["parent_task_tool_call_exists"]
                        and crit["parentID_both_match_parent"]
                        and crit["session_kind_both_spawn"]
                        and crit["depth_is_1"]
                        and crit["misattributed_is_0"])
            if all_pass:
                result["verdict"] = "PASS"
            else:
                result["verdict"] = "FAIL"
                for k in ("parent_task_tool_call_exists", "parentID_both_match_parent",
                          "session_kind_both_spawn", "depth_is_1", "misattributed_is_0"):
                    if not crit.get(k):
                        result["reasons"].append("criterion failed: %s" % k)
    else:
        triggered = any(a.get("parent_task_tool_calls") for a in result["attempts"])
        if not triggered:
            result["verdict"] = "UNDECIDABLE"
            result["reasons"].append("model did not invoke task tool in up to 3 attempts (honest: not forged)")
        else:
            result["verdict"] = "UNDECIDABLE"
            result["reasons"].append("task tool called but child session not discovered within budget")

    # ------------------------------------------------------------- evidence io
    dc.write_text(os.path.join(RUN_DIR, "prompts.txt"),
                  "\n\n".join("=== attempt %d [%s] sid=%s ===\n%s" %
                              (p["attempt"], p["role"], p.get("parent_sid"), p["text"])
                              for p in prompts_log) + "\n")
    for a in result["attempts"]:
        if a.get("parent_sid"):
            dc.dump_ledger(RUN_DIR, "parent_a%d" % a["attempt"], a["parent_sid"])
    for i, csid in enumerate(child_sids, 1):
        dc.dump_ledger(RUN_DIR, "child_%d" % i, csid)
    if chosen:
        dc.dump_ledger(RUN_DIR, "DECISIVE_parent", chosen["parent_sid"])
        dc.dump_ledger(RUN_DIR, "DECISIVE_child", chosen["child_sid"])

    result["cleanup"] = dc.cleanup(*(parent_sids + child_sids))
    dc.write_json(os.path.join(RUN_DIR, "b7_metrics.json"), result)

    # ------------------------------------------------------------- recompute.txt
    L = []
    L.append("B7 LIVE probe recompute")
    L.append("run_dir: %s" % RUN_DIR)
    L.append("verdict: %s" % result["verdict"])
    L.append("command: python %s" % os.path.abspath(__file__))
    L.append("")
    L.append("four_kind (product-code producers, read-only scan):")
    for k, v in (result.get("four_kind") or {}).items():
        L.append("  %-8s %-12s hits=%s" % (k, v["status"], v["producer_hits"]))
    L.append("")
    if chosen:
        d = result["decision"]
        L.append("decisive parent_sid: %s" % d["parent_sid"])
        L.append("decisive child_sid : %s" % d["child_sid"])
        L.append("parent task tool.call seq : %s" % d["parent_task_tool_call_seq"])
        L.append("parent task tool.result seq: %s (ok=%s)" %
                 (d["parent_task_tool_result_seq"], d["parent_task_tool_result_ok"]))
        L.append("child session.created seq: %s" % d["child_created_event_seq"])
        L.append("parentID top=%r info=%r" % (d["parentID_top"], d["parentID_info"]))
        L.append("session_kind top=%r info=%r" % (d["session_kind_top"], d["session_kind_info"]))
        L.append("depth_of(child)=%s" % d["depth_of_child"])
        L.append("misattributed_entry_count=%s (parent non-task tool events: %s)" %
                 (d["misattributed_entry_count"], d["parent_own_nontask_tool_events"]))
        L.append("child own aggregate event types: %s" % d["child_own_aggregate_event_types"])
        L.append("child bash tool.call seq=%s tool.result seq=%s" %
                 (d["child_bash_tool_call_seq"], d["child_bash_tool_result_seq"]))
        L.append("child bash args=%s" % (d["child_bash_arguments"],))
        L.append("child bash stdout=%r" % (d["child_bash_stdout"],))
        L.append("marker=%s marker_in_child_stdout=%s" %
                 (d["marker"], d["marker_in_child_stdout"]))
    else:
        L.append("no decisive pair; attempts summary:")
        for a in result["attempts"]:
            L.append("  attempt %s: %s" % (a.get("attempt"), a.get("outcome")))
    L.append("")
    L.append("judge oracle: truth DB event ledger, aggregate_id==session_id;")
    L.append("DB = modules/模块i_EurekaProkaryon/data/truth_eureka.db (mode=ro)")
    dc.write_text(os.path.join(RUN_DIR, "recompute.txt"), "\n".join(L) + "\n")

    print("VERDICT", result["verdict"])
    print("RUN_DIR", RUN_DIR)
    print("REASONS", result["reasons"])
    if chosen:
        print("DECISION", json.dumps(result["decision"], ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    with dc.Watchdog(WATCHDOG_S):
        main()
