# -*- coding: utf-8 -*-
"""F702 B2 full-stack live (CORRECT ORACLE). Decisive PASS only via event ledger.

PASS = state terminal AND tool.call(name=bash) exists AND some bash tool.result.stdout
       contains the unique marker (real execution). Plus: no approval-gate deny/ask event.
NEVER reads /message parts.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "_fs_harness"))
import drive_common as dc  # noqa: E402

MARKER = "B2_FS_LIVE_OK_%d" % int(time.time())
MARKER2 = "B2_SHELL_OPEN_%d" % int(time.time())


def main():
    run_dir = os.path.join(HERE, "b2", "live-fs-%s" % time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    dc.ensure_dir(run_dir)
    out = {"case": "B2", "marker": MARKER, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "oracle": "truth-events (tool.call + tool.result.stdout); NOT /message parts"}
    with dc.Watchdog(115.0) as wd:
        pf = dc.preflight()
        out["preflight"] = pf
        if not pf["pass"]:
            out["verdict"] = "BLOCKED"
            out["reason"] = "preflight_failed"
            dc.write_json(os.path.join(run_dir, "b2_metrics.json"), out)
            print(json.dumps({"verdict": "BLOCKED", "preflight": pf}))
            return 2

        st, sid, frame = dc.create_session("f702-b2-fs-%s" % MARKER)
        out["create"] = {"status": st, "session_id": sid, "frame": frame}
        if not sid:
            out["verdict"] = "BLOCKED"
            out["reason"] = "no_session_id"
            dc.write_json(os.path.join(run_dir, "b2_metrics.json"), out)
            print(json.dumps({"verdict": "BLOCKED"}))
            return 2

        p1 = "请调用 bash 工具执行这条命令：echo %s" % MARKER
        out["prompt1"] = {"text": p1, "resp": dc.prompt(sid, p1)}
        term1 = dc.wait_terminal(sid, timeout=90)
        out["terminal1"] = term1

        # second turn: prove open shell + no approval gate with a harmless command
        p2 = "再调用 bash 工具执行这条命令：echo %s && echo SHELL_OPEN" % MARKER2
        out["prompt2"] = {"text": p2, "resp": dc.prompt(sid, p2)}
        term2 = dc.wait_terminal(sid, timeout=90)
        out["terminal2"] = term2

        evs = dc.dump_ledger(run_dir, "b2", sid)
        bcs = dc.tool_calls(evs, "bash")
        brs = dc.tool_results(evs, "bash")
        hits = []
        for tr in brs:
            s = dc.tool_result_stdout(tr)
            if isinstance(s, str) and MARKER in s:
                hits.append({"seq": tr["seq"], "stdout": s})
        hits2 = []
        for tr in brs:
            s = dc.tool_result_stdout(tr)
            if isinstance(s, str) and MARKER2 in s:
                hits2.append({"seq": tr["seq"], "stdout": s})
        ev_types = sorted(set(e["type"] for e in evs))
        # approval-gate deny/ask: no permission event type in ledger; check any tool.result error
        gate_signals = [e for e in evs if e["type"] in ("permission", "permission.ask", "permission.reply")
                        or (e["type"] == "tool.result" and (e["data"] or {}).get("error_code")
                            and "permission" in str((e["data"] or {}).get("error_code")).lower())]
        state = (term2 or {}).get("state")
        out.update({
            "event_types": ev_types,
            "bash_tool_calls": [{"seq": e["seq"], "arguments": (e["data"] or {}).get("arguments")} for e in bcs],
            "bash_tool_results": [{"seq": e["seq"], "ok": (e["data"] or {}).get("ok"),
                                   "stdout": dc.tool_result_stdout(e),
                                   "exit_code": ((e["data"] or {}).get("content") or {}).get("exit_code")
                                   if isinstance((e["data"] or {}).get("content"), dict) else None}
                                  for e in brs],
            "marker_stdout_hits": hits,
            "marker2_stdout_hits": hits2,
            "approval_gate_signals": gate_signals,
            "state": state,
            "watchdog": wd.triggered,
        })
        executable = bool(bcs and hits)
        pass_ok = (state == "terminal" and executable and not gate_signals)
        out["verdict"] = "PASS" if pass_ok else ("UNDECIDABLE" if state != "terminal" else "FAIL")
        out["note"] = ("bash tool.call + tool.result.stdout hit marker (real exec); no approval-gate "
                       "deny/ask event" if pass_ok else "see metrics")

    out["cleanup"] = dc.cleanup(sid)
    dc.write_json(os.path.join(run_dir, "b2_metrics.json"), out)
    dc.write_text(os.path.join(run_dir, "prompts.txt"),
                  "prompt1: %s\nprompt2: %s\n" % (p1, p2))
    dc.write_text(os.path.join(run_dir, "recompute.txt"),
                  "python %s\n# oracle: truth DB event WHERE aggregate_id=%s; type in tool.call/tool.result\n"
                  % (os.path.abspath(__file__), sid))
    print(json.dumps({"verdict": out["verdict"], "session_id": sid, "state": state,
                      "n_bash_tool_call": len(bcs), "n_bash_tool_result": len(brs),
                      "marker_hits": len(hits), "marker2_hits": len(hits2),
                      "approval_gate_signals": len(gate_signals),
                      "run_dir": run_dir}, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
