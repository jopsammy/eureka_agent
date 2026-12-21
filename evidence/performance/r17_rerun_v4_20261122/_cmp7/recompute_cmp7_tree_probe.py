# -*- coding: utf-8 -*-
"""CMP7 read-only tree probe v3 (event-schema truth DB).

truth_eureka.db event types: message.assistant / tool.call {name, message_id} / tool.result ...
Verify YIELD3 'root first-turn 4 task / child 2' for V15 tree_short mapped roots.
Read-only; writes only _cmp7/cmp7_tree_probe_v15.json.
"""
import json, os, sqlite3
from collections import OrderedDict

ROOT = r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122"
DB = r"D:\eureka_agent\test_reports\r17\arms\clean\kernel-data-70\truth_eureka.db"

TARGETS = {
    "R17ROOTV4-S1-04-20261123T050708Z": None,  # kernel never mapped (root_k_pending)
    "R17ROOTV4-S1-05-20261123T050839Z": "ses_lodz2wjr4jk7bya3sdlona3e",
    "R17ROOTV4-S1-06-20261123T051039Z": "ses_otxzemtsnljyssjrooqsy6o4",
    # smoke8 tree_short (slow-spawn claim)
    "SMOKE-R17ROOTV4-S1-02-20261123T043228Z": "ses_n5irju67x2nun7tcerqqs6ka",
    "SMOKE-R17ROOTV4-S2-01-20261123T044010Z": "ses_a7xfpfxed3kebmhaokbv6c2x",
}


def parse(d):
    try:
        return json.loads(d) if isinstance(d, str) else d
    except Exception:
        return None


def session_events(con, sid):
    return [(seq, typ, parse(data)) for seq, typ, data in con.execute(
        "select seq,type,data from event where aggregate_id=? order by seq", (sid,))]


def first_turn_task_calls(con, sid):
    rows = session_events(con, sid)
    if not rows:
        return {"error": "no events"}
    # first assistant message (by event seq order)
    first_asst = None
    asst_messages = []
    for seq, typ, d in rows:
        if typ == "message.assistant" and d:
            mid = d.get("message_id")
            asst_messages.append(mid)
            if first_asst is None:
                first_asst = mid
    # task tool calls grouped by message
    task_by_msg = OrderedDict()
    all_task = 0
    for seq, typ, d in rows:
        if typ == "tool.call" and d and d.get("name") == "task":
            mid = d.get("message_id")
            task_by_msg[mid] = task_by_msg.get(mid, 0) + 1
            all_task += 1
    first_task = task_by_msg.get(first_asst, 0) if first_asst else None
    # distinct descriptions dispatched (dedup of repeated descriptions)
    descs = []
    for seq, typ, d in rows:
        if typ == "tool.call" and d and d.get("name") == "task":
            try:
                args = json.loads(d.get("arguments") or "{}")
                descs.append(args.get("description"))
            except Exception:
                pass
    return {
        "first_assistant_message": first_asst,
        "n_assistant_messages": len(asst_messages),
        "first_turn_task_calls": first_task,
        "total_task_calls": all_task,
        "task_calls_by_message": dict(task_by_msg),
        "distinct_task_descriptions": sorted(set(x for x in descs if x)),
        "terminal": next((d for s, t, d in rows if t == "session.terminal"), None),
    }


def children_of(con, root_sid):
    kids = set()
    for (data,) in con.execute("select data from event where type='session.created'"):
        d = parse(data)
        if not d:
            continue
        info = d.get("info") or {}
        par = info.get("parentID") or d.get("parentID")
        sid = info.get("id") or d.get("id") or d.get("session_id")
        if par and sid and par == root_sid:
            kids.add(sid)
    return sorted(kids)


def main():
    con = sqlite3.connect("file:" + DB + "?immutable=1", uri=True)
    out = {"db": DB, "targets": {}, "root_first_turn_summary": {}}
    root_fc, child_fc = [], []
    for case, sid in TARGETS.items():
        rec = {"kernel_session": sid}
        child_grandkids = {}
        if sid is None:
            rec["probe"] = "kernel_unmapped(root_k_pending) -> model fanout not observable via mapped session"
            out["targets"][case] = rec
            continue
        root = first_turn_task_calls(con, sid)
        kids = children_of(con, sid)
        krec = {}
        for k in kids:
            krec[k] = first_turn_task_calls(con, k)
            gk = children_of(con, k)
            child_grandkids[k] = gk
        rec["root"] = root
        rec["n_children_sessions"] = len(kids)
        rec["children_summary"] = {
            "n": len(kids),
            "first_turn_task_calls": {k: v.get("first_turn_task_calls") for k, v in krec.items()},
            "total_task_calls": {k: v.get("total_task_calls") for k, v in krec.items()},
        }
        rec["children_detail"] = krec
        rec["grandchildren_counts"] = {k: len(v) for k, v in child_grandkids.items()}
        out["targets"][case] = rec
        if isinstance(root.get("first_turn_task_calls"), int):
            root_fc.append(root["first_turn_task_calls"])
        for k, v in krec.items():
            if isinstance(v.get("first_turn_task_calls"), int):
                child_fc.append(v["first_turn_task_calls"])
    out["root_first_turn_summary"] = {
        "root_first_turn_task_calls_observed": root_fc,
        "child_first_turn_task_calls_observed": child_fc,
        "claim_root_4_holds": bool(root_fc) and all(x == 4 for x in root_fc),
        "claim_child_2_holds": bool(child_fc) and all(x == 2 for x in child_fc),
        "note": "candidate/observational; task=frozen prompt 'parallel_v4' root->4 children, child->2 grandchildren",
    }
    outp = os.path.join(ROOT, "_cmp7", "cmp7_tree_probe_v15.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("WROTE", outp)
    print(json.dumps({
        "root_first_turn_summary": out["root_first_turn_summary"],
        "per_case": {c: {"root_first_task": (v.get("root") or {}).get("first_turn_task_calls"),
                         "root_total_task": (v.get("root") or {}).get("total_task_calls"),
                         "n_children": v.get("n_children_sessions"),
                         "children_first_task": (v.get("children_summary") or {}).get("first_turn_task_calls"),
                         "grandchildren": v.get("grandchildren_counts"),
                         "root_terminal": (v.get("root") or {}).get("terminal")}
                     for c, v in out["targets"].items()},
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
