# -*- coding: utf-8 -*-
"""F702 feasibility smoke: does deepseek-flash actually call the `task` tool and spawn a
real child session (parentID chain + session_kind) under full-stack prompt injection?

This is a GROUP-LEVEL feasibility gate (not a final evidence run). Correct oracle:
truth DB events only.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "_fs_harness"))
import drive_common as dc  # noqa: E402

MARKER = "TASKSMOKE_CHILD_OK_%d" % int(time.time())


def main():
    run_dir = os.path.join(HERE, "smoke", "task-%s" % time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    dc.ensure_dir(run_dir)
    out = {"case": "TASK-SMOKE", "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with dc.Watchdog(115.0) as wd:
        pf = dc.preflight()
        out["preflight"] = pf
        if not pf["pass"]:
            print(json.dumps({"verdict": "BLOCKED", "preflight": pf}))
            return 2
        st, sid, frame = dc.create_session("f702-tasksmoke-%s" % MARKER)
        out["session_id"] = sid
        if not sid:
            print(json.dumps({"verdict": "BLOCKED", "no_session": frame}))
            return 2
        prompt = ("请调用 task 工具委派一个子代理：subagent_type 必须是 general，"
                  "description 设为 'smoke-child'，prompt 设为『请调用 bash 工具执行这条命令：echo %s』。"
                  "委派后请简要说明。" % MARKER)
        out["prompt"] = {"text": prompt, "resp": dc.prompt(sid, prompt)}
        term = dc.wait_terminal(sid, timeout=100)
        out["terminal"] = term

        evs = dc.dump_ledger(run_dir, "parent", sid)
        tcs = dc.tool_calls(evs, "task")
        trs = dc.tool_results(evs, "task")
        kids = dc.children_of(sid)
        child_info = []
        for k in kids:
            d = k["created"]
            meta = (d.get("info") or {}).get("metadata") or d.get("metadata") or {}
            child_info.append({
                "child_sid": k["child_sid"],
                "parentID_top": d.get("parentID"),
                "parentID_info": (d.get("info") or {}).get("parentID"),
                "session_kind_meta": meta.get("session_kind"),
                "task_depth_meta": meta.get("task_depth"),
                "subagent_type_meta": meta.get("subagent_type"),
                "title": d.get("title"),
            })
            # dump child ledger too
            cevs = dc.dump_ledger(run_dir, "child", k["child_sid"])
            child_bash = dc.tool_results(cevs, "bash")
            child_hit = any(isinstance(dc.tool_result_stdout(t), str) and MARKER in dc.tool_result_stdout(t)
                            for t in child_bash)
            child_info[-1]["child_ledger_types"] = [e["type"] for e in cevs]
            child_info[-1]["child_bash_marker_hit"] = child_hit
        out.update({
            "parent_task_tool_calls": [{"seq": e["seq"], "arguments": (e["data"] or {}).get("arguments")} for e in tcs],
            "parent_task_tool_results": [{"seq": e["seq"], "ok": (e["data"] or {}).get("ok"),
                                          "content": (e["data"] or {}).get("content"),
                                          "error_code": (e["data"] or {}).get("error_code")} for e in trs],
            "children": child_info,
            "state": (term or {}).get("state"),
            "watchdog": wd.triggered,
        })
        feat_task = bool(tcs and kids)
        ok = feat_task
        out["verdict"] = "FEASIBLE" if ok else ("UNDECIDABLE" if (term or {}).get("state") != "terminal" else "NO_TASK_CALL")
        out["note"] = ("model called task and spawned real child with parentID" if ok
                       else "model did not issue task tool call")
    out["cleanup"] = dc.cleanup(sid, *[c["child_sid"] for c in out.get("children", [])])
    dc.write_json(os.path.join(run_dir, "task_smoke.json"), out)
    dc.write_text(os.path.join(run_dir, "recompute.txt"), "python %s\n" % os.path.abspath(__file__))
    print(json.dumps({"verdict": out["verdict"], "session_id": sid,
                      "n_task_tool_call": len(out.get("parent_task_tool_calls", [])),
                      "n_children": len(out.get("children", [])),
                      "children": out.get("children"),
                      "run_dir": run_dir}, ensure_ascii=False, indent=2))
    return 0 if out["verdict"] == "FEASIBLE" else 1


if __name__ == "__main__":
    sys.exit(main())
