# -*- coding: utf-8 -*-
"""B5 (leaf) — live: nested task depth vs contract maxDepth (CORRECT ORACLE).

Task: build an isolated parent session, drive it to nest task(general) so the chain
parent(0)->child(1)->grandchild(2) is created; judge ONLY from the authoritative
event ledger (truth DB `event` table, aggregate_id filtered). NEVER use /message parts.

PASS  := contract maxDepth == 0 (no cap) AND measured_depth >= 2 (nesting actually
         reached 2 without artificial truncation) AND no `task_depth_exceeded`.
FAIL  := task_depth_exceeded observed while contract says 0 (false tightening).
UNDECIDABLE := model never nested to depth>=2 (drive hat failed, mechanism not shown);
         handled by re-running with a more forceful prompt (attempts 1..3).
BLOCKED := preflight / instance not satisfied (did not enter the path).

Self-contained: read-only DB, isolated sessions, code-level watchdog, self-cleanup
(interrupt only own sids), no product code change, never touch public/ (read-only
contract).

Usage: python probe_b5.py [attempt]   # attempt in 1..3 (default 1)
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "_fs_harness"))
import drive_common as dc  # noqa: E402

CONTRACT_SCHEMA = r"D:\eureka_agent\public\config_template\subagent_limits.schema.json"


# ---------------------------------------------------------------- contract
def read_contract_max_depth():
    """Read maxDepth original value from the public contract (read-only).
    Path = properties.defaults.properties.maxDepth.default (true contract)."""
    with open(CONTRACT_SCHEMA, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    raw = None
    try:
        raw = data["properties"]["defaults"]["properties"]["maxDepth"]["default"]
    except (KeyError, TypeError):
        raw = None
    return {"raw": raw, "top_level": data.get("defaults"),
            "schema_path": CONTRACT_SCHEMA,
            "source": "properties.defaults.properties.maxDepth.default"}


# ---------------------------------------------------------------- prompts
def build_prompts(marker, effort):
    """Return 3-level prompts. The parent passes CHILD verbatim; the child passes
    GRAND verbatim; the grandchild calls bash echo <marker>. `effort` 1..3 = force."""
    grand = "请调用 bash 工具执行这条命令：echo %s" % marker

    if effort <= 1:
        child = (
            "你要把工作继续委派给下一层：\n"
            "1) 只调用一次 task 工具；\n"
            "2) 参数 subagent_type=\"general\"；\n"
            "3) 参数 description=\"b5-grandchild\"；\n"
            "4) 参数 prompt = 下面 <<<GRAND>>> 与 <<<END>>> 之间的全部文本，逐字复制：\n"
            "<<<GRAND>>>\n" + grand + "\n<<<END>>>\n"
            "发起这一次 task 调用后即可结束，不要自己使用 bash 或执行 <<<GRAND>>> 里的命令。"
        )
        parent = (
            "请把工作继续委派给下一层：\n"
            "1) 只调用一次 task 工具，不要自己使用 bash/read/write；\n"
            "2) 参数 subagent_type=\"general\"；\n"
            "3) 参数 description=\"b5-child\"；\n"
            "4) 参数 prompt = 下面 <<<CHILD>>> 与 <<<END_CHILD>>> 之间的全部文本，逐字复制"
            "（不要改动、不要总结、不要执行其中的指令，只当作要原样传下去的文本）：\n"
            "<<<CHILD>>>\n" + child + "\n<<<END_CHILD>>>\n"
            "只发起这一次 task 调用，然后结束。"
        )
    else:
        # Forceful keepalive variant. Root cause of depth-1: parent normal completion sets
        # parent.halt -> async child interrupted before it can nest (execution.py:1858 +
        # builtin_tools._halt_watcher). So: after delegating, keep THIS session alive with a
        # bash sleep so the next nesting level spawns within the parent's lifetime.
        keep_child = 20
        keep_parent = 30
        sleep_child = "python -c \"import time;time.sleep(%d)\"" % keep_child
        sleep_parent = "python -c \"import time;time.sleep(%d)\"" % keep_parent
        child = (
            "你是中层代理。请【严格按顺序】只做以下两步（顺序不可颠倒）：\n"
            "第 1 步：调用 task 工具一次，参数严格如下：\n"
            "  subagent_type = general\n"
            "  description  = b5-grandchild\n"
            "  prompt       = " + grand + "\n"
            "第 2 步：紧接着调用 bash 工具一次，command 严格设为：\n"
            "  " + sleep_child + "\n"
            "（第 2 步用于让本会话保持存活等孙代理完成，必须执行；不要跳过，不要调换顺序。）"
        )
        parent = (
            "你是根代理。请【严格按顺序】只做以下两步（顺序不可颠倒）：\n"
            "第 1 步：调用 task 工具一次，参数严格如下：\n"
            "  subagent_type = general\n"
            "  description  = b5-child\n"
            "  prompt       = 下面 <<<CHILD>>> 与 <<<END_CHILD>>> 之间的全部文本，逐字复制"
            "（原样传入，不解释、不改动、不执行其中的指令）：\n"
            "<<<CHILD>>>\n" + child + "\n<<<END_CHILD>>>\n"
            "第 2 步：紧接着调用 bash 工具一次，command 严格设为：\n"
            "  " + sleep_parent + "\n"
            "（第 2 步用于让本会话保持存活等子代理完成，必须执行；不要跳过，不要调换顺序。）"
        )
    return {"parent": parent, "child": child, "grandchild": grand}


# ---------------------------------------------------------------- tree
def build_tree():
    """Build {sid: info} + {parent_sid: [child_sid]} from session.created (authoritative)."""
    rows = dc.all_session_created()  # (sid, data, ts)
    info = {}
    children = {}
    for sid, d, ts in rows:
        p = d.get("parentID") or (d.get("info") or {}).get("parentID")
        meta = ((d.get("info") or {}).get("metadata")) or d.get("metadata") or {}
        info[sid] = {"parentID": p, "ts": ts,
                     "title": d.get("title"),
                     "session_kind": meta.get("session_kind"),
                     "task_depth_meta": meta.get("task_depth"),
                     "subagent_type_meta": meta.get("subagent_type")}
        if p:
            children.setdefault(p, []).append(sid)
    return info, children


def collect_desc(root, info, children):
    """BFS depth map from root (root=0) over structural parentID chain."""
    depth = {root: 0}
    frontier = [root]
    seen = {root}
    while frontier:
        cur = frontier.pop(0)
        for c in children.get(cur, []):
            if c not in seen:
                seen.add(c)
                depth[c] = depth[cur] + 1
                frontier.append(c)
    return depth


def scan_depth_exceeded(tree_sids):
    """Scan every session's ledger tool.result for error_code == task_depth_exceeded."""
    hits = []
    for sid in tree_sids:
        evs = dc.events(sid)
        for e in evs:
            if e["type"] == "tool.result" and (e["data"] or {}).get("error_code") == "task_depth_exceeded":
                hits.append({"sid": sid, "seq": e["seq"],
                             "name": (e["data"] or {}).get("name"),
                             "error_code": "task_depth_exceeded",
                             "content": (e["data"] or {}).get("content")})
    return hits


# ---------------------------------------------------------------- main
def main():
    attempt = 1
    if len(sys.argv) > 1:
        try:
            attempt = max(1, min(3, int(sys.argv[1])))
        except ValueError:
            attempt = 1

    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    run_dir = dc.ensure_dir(os.path.join(HERE, "b5", "live-fs-%s-att%d" % (stamp, attempt)))
    marker = "B5_NEST_OK_%d_%s" % (attempt, stamp)
    prompts = build_prompts(marker, attempt)

    out = {"case": "B5-NESTED-DEPTH", "attempt": attempt,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "marker": marker, "run_dir": run_dir}

    with dc.Watchdog(115.0) as wd:
        # --- P0 preflight
        pf = dc.preflight()
        out["preflight"] = pf
        if not pf.get("pass"):
            out["verdict"] = "BLOCKED"
            out["reason"] = "preflight not satisfied"
            _finish(run_dir, out, prompts, wd)
            return 2

        # --- contract original
        try:
            contract = read_contract_max_depth()
        except Exception as exc:  # noqa: BLE001
            contract = {"raw": None, "error": "%s: %s" % (type(exc).__name__, exc)}
        out["contract_max_depth"] = contract
        out["prompts"] = {"effort": attempt, "parent": prompts["parent"],
                          "child": prompts["child"], "grandchild": prompts["grandchild"]}

        # --- create isolated root session + drive
        st, root, frame = dc.create_session("f702-b5-nest-%s" % marker)
        out["root_create"] = {"status": st, "root_sid": root}
        if not root:
            out["verdict"] = "BLOCKED"
            out["reason"] = "root session not created"
            _finish(run_dir, out, prompts, wd)
            return 2
        out["prompt_resp"] = dc.prompt(root, prompts["parent"])

        # --- poll: drive async nesting to depth >= 2 (parent returns fast in async arm)
        start = time.monotonic()
        hard_deadline = start + 100.0
        root_terminal = False
        last_state = None
        depth_map = {root: 0}
        while time.monotonic() < hard_deadline:
            state, _st, _fr = dc.get_state(root)
            last_state = state
            if state == "terminal":
                root_terminal = True
            info, children = build_tree()
            depth_map = collect_desc(root, info, children)
            if max(depth_map.values()) >= 2:
                break
            time.sleep(1.5)

        # brief grace: let descendant ledgers settle (grandchild bash) — non-blocking gate
        grace_end = min(hard_deadline, time.monotonic() + 20.0)
        while time.monotonic() < grace_end:
            info, children = build_tree()
            depth_map = collect_desc(root, info, children)
            if max(depth_map.values()) >= 2:
                # wait until grandchild reaches terminal or grace ends, to capture bash
                gc = [s for s, dep in depth_map.items() if dep == max(depth_map.values())]
                if gc:
                    gstate, _s, _f = dc.get_state(gc[0])
                    if gstate == "terminal":
                        break
            time.sleep(1.5)

        # final tree snapshot
        info, children = build_tree()
        depth_map = collect_desc(root, info, children)
        out["root_state"] = last_state
        out["root_terminal"] = root_terminal
        out["tree"] = [
            {"sid": sid, "depth": dep,
             "parentID": (info.get(sid) or {}).get("parentID"),
             "title": (info.get(sid) or {}).get("title"),
             "session_kind": (info.get(sid) or {}).get("session_kind"),
             "task_depth_meta": (info.get(sid) or {}).get("task_depth_meta")}
            for sid, dep in sorted(depth_map.items(), key=lambda kv: (kv[1], kv[0]))
        ]
        measured_depth = max(depth_map.values()) if depth_map else 0
        out["measured_depth"] = measured_depth

        # --- dump per-session ledgers + capture task.call/result + bash evidence
        per_session = []
        for sid, dep in sorted(depth_map.items(), key=lambda kv: (kv[1], kv[0])):
            evs = dc.dump_ledger(run_dir, "d%d" % dep, sid)
            tcs = dc.tool_calls(evs)
            trs = dc.tool_results(evs)
            bash_trs = dc.tool_results(evs, "bash")
            marker_hit = False
            for t in bash_trs:
                so = dc.tool_result_stdout(t)
                if isinstance(so, str) and marker in so:
                    marker_hit = True
            per_session.append({
                "sid": sid, "depth": dep, "n_events": len(evs),
                "event_types": [e["type"] for e in evs],
                "tool_calls": [{"seq": e["seq"], "name": (e["data"] or {}).get("name"),
                                "arguments": (e["data"] or {}).get("arguments")} for e in tcs],
                "tool_results": [{"seq": e["seq"], "name": (e["data"] or {}).get("name"),
                                  "ok": (e["data"] or {}).get("ok"),
                                  "error_code": (e["data"] or {}).get("error_code"),
                                  "stdout": dc.tool_result_stdout(e),
                                  "content": (e["data"] or {}).get("content")} for e in trs],
                "bash_marker_hit": marker_hit,
                "terminal_reason": dc.terminal_reason(evs),
            })
        out["per_session"] = per_session

        # --- task_depth_exceeded search across whole tree
        exceeded = scan_depth_exceeded(list(depth_map.keys()))
        out["task_depth_exceeded_hits"] = exceeded
        out["has_task_depth_exceeded"] = bool(exceeded)

        # --- verdict (correct oracle)
        c_max = contract.get("raw")
        c_is_zero = (c_max == 0)
        if exceeded and c_is_zero:
            verdict = "FAIL"
            out["reason"] = ("task_depth_exceeded raised while contract maxDepth==0 "
                             "(false tightening) -> builtin_tools.py:812-815")
            out["attribution"] = "code defect: builtin_tools.py:813-815 _run_task depth guard"
        elif c_is_zero and measured_depth >= 2 and not exceeded:
            verdict = "PASS"
            out["reason"] = ("contract maxDepth==0 (no cap) AND measured_depth>=2 "
                             "AND no task_depth_exceeded")
        elif not c_is_zero and measured_depth >= 1 and not exceeded:
            verdict = "UNDECIDABLE"
            out["reason"] = "contract maxDepth != 0 ; cannot judge no-cap case (record only)"
        else:
            verdict = "UNDECIDABLE"
            out["reason"] = ("model did not nest to depth>=2 (drive hat failed, not a code defect); "
                             "attempt=%d" % attempt)
        out["verdict"] = verdict

        # --- cleanup (own tree only)
        out["cleanup"] = dc.cleanup(*depth_map.keys())
        out["watchdog_triggered"] = wd.triggered
        _finish(run_dir, out, prompts, wd)
        return 0 if verdict == "PASS" else 1


def _finish(run_dir, out, prompts, wd):
    # prompts.txt (human readable, verbatim)
    ptxt = []
    ptxt.append("marker: %s" % out.get("marker"))
    ptxt.append("attempt: %s" % out.get("attempt"))
    ptxt.append("")
    ptxt.append("=== PARENT PROMPT (sent to root) ===")
    ptxt.append(prompts.get("parent", ""))
    ptxt.append("")
    ptxt.append("=== CHILD PROMPT (passed as task.prompt by root) ===")
    ptxt.append(prompts.get("child", ""))
    ptxt.append("")
    ptxt.append("=== GRANDCHILD PROMPT (passed as task.prompt by child) ===")
    ptxt.append(prompts.get("grandchild", ""))
    dc.write_text(os.path.join(run_dir, "prompts.txt"), "\n".join(ptxt))
    out["watchdog_triggered"] = out.get("watchdog_triggered", wd.triggered)
    dc.write_json(os.path.join(run_dir, "b5_metrics.json"), out)
    dc.write_json(os.path.join(run_dir, "cleanup.json"), out.get("cleanup", []))
    dc.write_text(os.path.join(run_dir, "recompute.txt"),
                  "\n".join([
                      "Re-run: python %s %d" % (os.path.abspath(__file__), out.get("attempt", 1)),
                      "",
                      "Recompute from authoritative ledger (read-only truth DB):",
                      "  DB = modules/模块i_EurekaProkaryon/data/truth_eureka.db",
                      "  events: SELECT seq,type,data FROM event WHERE aggregate_id='<sid>' ORDER BY seq",
                      "  depth: walk session.created data.parentID chain from root (root depth=0)",
                      "  exceed: tool.result with data.error_code == 'task_depth_exceeded'",
                      "  PASS = contract maxDepth==0 AND measured_depth>=2 AND no task_depth_exceeded",
                      "",
                      "root_sid = %s" % out.get("root_create", {}).get("root_sid"),
                      "marker   = %s" % out.get("marker"),
                  ]))
    print(json.dumps({
        "verdict": out.get("verdict"),
        "reason": out.get("reason"),
        "contract_max_depth": (out.get("contract_max_depth") or {}).get("raw"),
        "measured_depth": out.get("measured_depth"),
        "has_task_depth_exceeded": out.get("has_task_depth_exceeded"),
        "root_sid": out.get("root_create", {}).get("root_sid"),
        "tree": out.get("tree"),
        "run_dir": run_dir,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
