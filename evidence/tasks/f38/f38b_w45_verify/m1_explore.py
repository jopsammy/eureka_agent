import json, glob, os, collections

ROOT = r"D:\eureka_agent\test_reports\f38\f38b_w40b_arms_20261126T143105Z"
files = sorted(glob.glob(os.path.join(ROOT, "*", "step_trace.jsonl")))
for f in files:
    rows = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    by = collections.defaultdict(list)
    for r in rows:
        by[r["session_id"]].append(r)
    print("=" * 70)
    print(os.path.basename(os.path.dirname(f)), "records=", len(rows), "sessions=", len(by))
    for sid, recs in by.items():
        recs = sorted(recs, key=lambda r: r["step.seq"])
        arms = sorted({r.get("arm_id") for r in recs})
        ev = collections.Counter(r["decision_event"] for r in recs)
        w_all = sorted({r["window_index"] for r in recs})
        w_wr = sorted({r["window_index"] for r in recs if r["decision_event"] == "tool_event"})
        bytes_te = sum(r.get("bytes_logical", 0) for r in recs if r["decision_event"] == "tool_event")
        n_seqs = [r["step.seq"] for r in recs]
        print(f"  {sid[:24]}.. arms={arms} n={len(recs)} ev={dict(ev)}")
        print(f"     seq {min(n_seqs)}..{max(n_seqs)} w_all={w_all} w_write={w_wr}")
        print(f"     bytes_tool_event={bytes_te} w_wr_contig={w_wr==list(range(min(w_wr),max(w_wr)+1)) if w_wr else None}")
