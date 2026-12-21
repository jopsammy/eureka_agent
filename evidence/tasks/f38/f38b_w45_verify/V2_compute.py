# -*- coding: utf-8 -*-
"""V2 BLIND recompute of coverage@loss for three per-window placements.

Implementations are written from scratch by this leaf; NOT imported from and
NOT calling any project coverage estimator. Reads raw step_trace.jsonl only.

Contract source (read only §4.1 + §4.4.4 of GROUP_CONTRACT.md):
  d-usable safe point r for disaster f=(s,w_f,seq_f) iff
     r.session==s AND r.counted AND r.verified AND
     (r.w,r.seq) < (w_f,seq_f)   [strictly earlier, lexicographic] AND
     d_w <= d, where d_w = w_f - r.w  if r.w < w_f  else 0
  coverage@loss = fraction of disaster points having a d-usable safe point.
  d unit = #lost complete windows (window-unit). We also run an event-unit
  sensitivity (distance = step.seq gap) as the task requests.
"""
import json, glob, os, random, math
from collections import defaultdict

RUN = r"D:\eureka_agent\test_reports\f38\f38b_w40b_arms_20261126T143105Z"
DGRID = [1, 2, 5, 10]
RNG_SEED = 20261127
N_RESAMPLE = 500

# ---------------------------------------------------------------- load
def load_records():
    recs = []
    dropped = []
    for tp in sorted(glob.glob(os.path.join(RUN, "*", "step_trace.jsonl"))):
        for line in open(tp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            need = ("session_id", "window_index", "step.seq", "counted", "verified")
            if any(k not in r for k in need):
                dropped.append(("missing_field", os.path.basename(tp)))
                continue
            recs.append({
                "sid": r["session_id"],
                "w": int(r["window_index"]),
                "seq": int(r["step.seq"]),
                "arm": r.get("arm_id"),
                "counted": bool(r["counted"]),
                "verified": bool(r["verified"]),
            })
    return recs, dropped

def windows_of(recs):
    """sid -> {w: sorted unique seqs}. Only counted&verified steps count (all here)."""
    by = defaultdict(lambda: defaultdict(set))
    for r in recs:
        if r["counted"] and r["verified"]:
            by[r["sid"]][r["w"]].add(r["seq"])
    return {sid: {w: sorted(s) for w, s in ws.items()} for sid, ws in by.items()}

# ------------------------------------------------------------- placement
def make_placement(windows, kind, rng=None):
    """Return sid -> list of (w, seq) checkpoint positions, exactly 1 per window."""
    cps = defaultdict(list)
    for sid, ws in windows.items():
        for w, seqs in ws.items():
            if kind == "S0":          # window close / last position
                ch = max(seqs)
            elif kind == "FIRST":     # first write step in window
                ch = min(seqs)
            elif kind == "RANDOM":    # uniform random step in window
                ch = rng.choice(seqs)
            else:
                raise ValueError(kind)
            cps[sid].append((w, ch))
    return cps

# -------------------------------------------------------------- coverage
def is_covered_window(f, cps_sess, d):
    """d_w in window units <= d (contract §4.1 literal)."""
    sid, wf, seqf = f
    for (wr, seqr) in cps_sess.get(sid, ()):  # noqa
        if (wr, seqr) < (wf, seqf):
            dw = (wf - wr) if wr < wf else 0
            if dw <= d:
                return True
    return False

def is_covered_event(f, cps_sess, d):
    """Sensitivity: distance in event/step order (seq gap) <= d."""
    sid, wf, seqf = f
    for (wr, seqr) in cps_sess.get(sid, ()):  # noqa
        if (wr, seqr) < (wf, seqf):
            de = seqf - seqr
            if de <= d:
                return True
    return False

def covered_count(disasters, cps, d, mode):
    fn = is_covered_window if mode == "window" else is_covered_event
    return sum(1 for f in disasters if fn(f, cps, d))

# ------------------------------------------------------------------ stats
def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt(p * (1 - p) / n + z * z / (4.0 * n * n))) / denom
    return (max(0.0, center - half), min(1.0, center + half))

# ------------------------------------------------------------------ driver
def analyze(canvas_name, recs):
    windows = windows_of(recs)
    disasters = [(r["sid"], r["w"], r["seq"]) for r in recs
                 if r["counted"] and r["verified"]]
    n = len(disasters)
    n_sess = len(windows)
    n_win = sum(len(ws) for ws in windows.values())

    # first-window (session min) disaster count, for transparency
    first_w = {sid: min(ws) for sid, ws in windows.items()}
    n_first = sum(1 for (sid, w, _s) in disasters if w == first_w[sid])

    out = {
        "canvas": canvas_name,
        "n_disaster": n,
        "n_sessions": n_sess,
        "n_windows": n_win,
        "n_first_window_disasters": n_first,
        "n_nonfirst_window_disasters": n - n_first,
        "results": {},
    }

    for mode in ("window", "event"):
        for kind in ("S0", "FIRST", "RANDOM"):
            row = {}
            for d in DGRID:
                if kind in ("S0", "FIRST"):
                    cps = make_placement(windows, kind)
                    k = covered_count(disasters, cps, d, mode)
                    lo, hi = wilson(k, n)
                    row[d] = {"k": k, "n": n, "p": k / n,
                              "wilson": [lo, hi], "method": "deterministic"}
                else:
                    rng = random.Random(RNG_SEED)
                    covs = []
                    pooled_k = 0
                    for _ in range(N_RESAMPLE):
                        cps = make_placement(windows, "RANDOM", rng)
                        k = covered_count(disasters, cps, d, mode)
                        covs.append(k / n)
                        pooled_k += k
                    mean = sum(covs) / len(covs)
                    var = sum((c - mean) ** 2 for c in covs) / (len(covs) - 1)
                    sd = math.sqrt(var)
                    srt = sorted(covs)
                    p_lo = srt[int(0.025 * len(srt))]
                    p_hi = srt[int(0.975 * len(srt)) - 1]
                    lo_p, hi_p = wilson(pooled_k, n * N_RESAMPLE)
                    row[d] = {"p": mean, "resamples": N_RESAMPLE,
                              "wilson_pooled": [lo_p, hi_p],
                              "mean_ci_normal": [mean - 1.96 * sd / math.sqrt(len(covs)),
                                                 mean + 1.96 * sd / math.sqrt(len(covs))],
                              "pct_2.5_97.5": [p_lo, p_hi],
                              "sd": sd,
                              "method": "resample"}
            out["results"]["%s|%s" % (mode, kind)] = row
    return out

def main():
    recs, dropped = load_records()
    s2 = [r for r in recs if r["arm"] == "S2"]
    report = {
        "label": "V2 BLIND recompute (independent leaf; not product conclusion)",
        "run": RUN,
        "rng_seed": RNG_SEED,
        "n_resample": N_RESAMPLE,
        "dropped": dropped,
        "raw_record_count": len(recs),
        "primary_S2_canvas": analyze("S2-write-steps (contract §4.4.4)", s2),
        "robustness_all_arms_canvas": analyze("ALL-write-steps (S2∪S3)", recs),
    }
    outp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "V2_results.json")
    with open(outp, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    # console summary
    for cname in ("primary_S2_canvas", "robustness_all_arms_canvas"):
        c = report[cname]
        print("\n#####", c["canvas"], "| n=%d sess=%d win=%d firstWin=%d nonFirst=%d"
              % (c["n_disaster"], c["n_sessions"], c["n_windows"],
                 c["n_first_window_disasters"], c["n_nonfirst_window_disasters"]))
        for mode in ("window", "event"):
            print(" -- interp=%s --" % mode)
            print("   %-6s %s" % ("place", "  ".join("d=%-2d" % d for d in DGRID)))
            for kind in ("S0", "FIRST", "RANDOM"):
                row = c["results"]["%s|%s" % (mode, kind)]
                cells = []
                for d in DGRID:
                    v = row[d]
                    if v["method"] == "deterministic":
                        lo, hi = v["wilson"]
                    else:
                        lo, hi = v["wilson_pooled"]
                    cells.append("%.4f[%.3f,%.3f]" % (v["p"], lo, hi))
                print("   %-6s %s" % (kind, "  ".join(cells)))
    print("\nwrote", outp)

if __name__ == "__main__":
    main()
