# -*- coding: utf-8 -*-
"""V2 blind recompute — data exploration (read-only). Does NOT read prior V1 outputs."""
import json, os, glob

BASE = r"D:\eureka_agent\test_reports\f38"

# candidate arms dirs (w3*/w4*, exclude w45)
cands = sorted(glob.glob(os.path.join(BASE, "f38b_w3*")) + glob.glob(os.path.join(BASE, "f38b_w4*")))
cands = [c for c in cands if os.path.isdir(c) and "w45" not in os.path.basename(c)]

def summarize_arms_dir(d):
    # a dataset dir either has s2e1/... subdirs with step_trace.jsonl, or nested
    traces = glob.glob(os.path.join(d, "*", "step_trace.jsonl"))
    if not traces:
        traces = glob.glob(os.path.join(d, "**", "step_trace.jsonl"), recursive=True)
    if not traces:
        return None
    sessions = set()
    windows = set()
    steps = 0
    per_sess_windows = {}
    for tp in traces:
        for line in open(tp, encoding="utf-8"):
            line = line.strip()
            if not line: continue
            r = json.loads(line)
            sid = r.get("session_id")
            w = int(r.get("window_index"))
            seq = r.get("step.seq")
            sessions.add(sid)
            windows.add((sid, w))
            steps += 1
            per_sess_windows.setdefault(sid, set()).add(w)
    return {
        "dir": os.path.basename(d),
        "n_trace_files": len(traces),
        "n_sessions": len(sessions),
        "n_nonempty_windows": len(windows),
        "n_steps_disaster_points": steps,
        "windows_per_session": {k: sorted(v) for k, v in per_sess_windows.items()},
    }

if __name__ == "__main__":
    for c in cands:
        s = summarize_arms_dir(c)
        if s and s["n_steps_disaster_points"] >= 10:
            print("=" * 70)
            print(s["dir"])
            print("  trace_files=%d sessions=%d nonempty_windows=%d steps=%d"
                  % (s["n_trace_files"], s["n_sessions"],
                     s["n_nonempty_windows"], s["n_steps_disaster_points"]))
            for k, v in list(s["windows_per_session"].items())[:8]:
                print("    %s windows=%s" % (k, v))
