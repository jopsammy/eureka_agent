"""F1 exploration (read-only leaf). Sweep all step_trace.jsonl under f38 for arm_id==S2.
Reports per-file and per-session structure so the baseline canvas can be defined honestly.
No writes outside this file; no bench/injection/processes."""
import json, glob, os, collections, sys

ROOT = r"D:\eureka_agent\test_reports\f38"

def summary_for(case_dir):
    for name in ("arm_step_summary.json",):
        p = os.path.join(case_dir, name)
        if os.path.exists(p):
            try:
                return json.load(open(p, encoding="utf-8"))
            except Exception:
                return None
    return None

def main():
    files = sorted(glob.glob(os.path.join(ROOT, "*", "*", "step_trace.jsonl")))
    print("files:", len(files))
    arm_ids = collections.Counter()
    evs = collections.Counter()
    per_file = []
    sid_to_files = collections.defaultdict(set)
    # per (file, sid) structural summary
    for f in files:
        case_dir = os.path.dirname(f)
        rows = []
        with open(f, encoding="utf-8") as fh:
            for l in fh:
                l = l.strip()
                if not l:
                    continue
                try:
                    rows.append(json.loads(l))
                except Exception:
                    pass
        if not rows:
            continue
        summ = summary_for(case_dir)
        for r in rows:
            arm_ids[r.get("arm_id")] += 1
            evs[r.get("decision_event")] += 1
        by = collections.defaultdict(list)
        for r in rows:
            by[r.get("session_id")].append(r)
        for sid, recs in by.items():
            seqs = sorted(r.get("step.seq") for r in recs)
            wins = sorted({r.get("window_index") for r in recs})
            contig_seq = (seqs == list(range(min(seqs), max(seqs) + 1)))
            sid_to_files[sid].add(f)
            per_file.append({
                "file": os.path.relpath(f, ROOT),
                "sid": sid,
                "arm_id": recs[0].get("arm_id"),
                "n": len(recs),
                "seq_min": min(seqs), "seq_max": max(seqs),
                "seq_contiguous": contig_seq,
                "windows": wins,
                "n_windows": len(wins),
                "events": sorted({r.get("decision_event") for r in recs}),
                "summary_k": (summ or {}).get("k"),
                "summary_arm": (summ or {}).get("arm"),
                "summary_step_records": (summ or {}).get("step_records"),
                "summary_tools_per_window": (summ or {}).get("sessions_detail", [{}])[0].get("tools_per_window") if summ and summ.get("sessions_detail") else None,
                "summary_write_ok_per_window": (summ or {}).get("sessions_detail", [{}])[0].get("write_ok_per_window") if summ and summ.get("sessions_detail") else None,
            })

    print("\n== arm_id counts (row-level) ==")
    for k, v in arm_ids.most_common():
        print(f"  {k}: {v}")
    print("== decision_event counts ==")
    for k, v in evs.most_common():
        print(f"  {k}: {v}")

    # sessions appearing in multiple files
    multi = {sid: fs for sid, fs in sid_to_files.items() if len(fs) > 1}
    print("\n== distinct sessions:", len(sid_to_files), "| sessions in >1 file:", len(multi))
    for sid, fs in list(multi.items())[:20]:
        print("  MULTI", sid, "->", [os.path.relpath(x, ROOT) for x in sorted(fs)])

    # S2 only
    s2 = [x for x in per_file if x["arm_id"] == "S2"]
    print("\n== S2 (file,session) blocks:", len(s2))
    print("   S2 distinct sessions:", len({x['sid'] for x in s2}))
    dist_n = collections.Counter(x["n"] for x in s2)
    print("   distribution of n rows/block:", dict(sorted(dist_n.items())))
    nw = collections.Counter(x["n_windows"] for x in s2)
    print("   distribution of n_windows/block:", dict(sorted(nw.items())))
    print("   seq_contiguous False blocks:", sum(1 for x in s2 if not x["seq_contiguous"]))
    print("   summary_k values:", collections.Counter(x["summary_k"] for x in s2))

    print("\n== sample S2 blocks with n_windows>=2 (show structure) ==")
    shown = 0
    for x in s2:
        if x["n_windows"] >= 2 and x["seq_contiguous"]:
            print(f"  {x['file']} sid={x['sid']} n={x['n']} seq={x['seq_min']}..{x['seq_max']} wins={x['windows']} k={x['summary_k']} sr={x['summary_step_records']} tools={x['summary_tools_per_window']}")
            shown += 1
            if shown >= 12:
                break

    print("\n== all non-contiguous seq S2 blocks (detail) ==")
    for x in s2:
        if not x["seq_contiguous"]:
            print(f"  {x['file']} sid={x['sid']} n={x['n']} seq={x['seq_min']}..{x['seq_max']} wins={x['windows']} k={x['summary_k']}")
            shown += 1

    # dump json of everything for the compute stage
    outp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "f1_explore_dump.json")
    json.dump(per_file, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nwrote", outp)

if __name__ == "__main__":
    main()
