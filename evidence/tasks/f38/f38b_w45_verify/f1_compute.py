"""
F1 BASELINE compute (read-only leaf) — RPO-faithful loss over the FULL S2 canvas.

Semantics (per task spec):
  - Disaster = any recorded write step (S2 arm `tool_event` row).
  - Recovery = nearest checkpoint with strictly smaller position in the SAME session;
    if none, fall back to session start (position 0).
  - L = disaster_pos - checkpoint_pos, in WRITE-STEP units.
  - Because the stated invariant is "full density => L == 1", the position axis is the
    within-session recorded write-step ORDINAL (1..N, contiguous in seq order). This equals
    the raw `step.seq` difference whenever the trace starts at seq 1; for partial slices
    starting above 1 it only changes the first disaster's session-start fallback (raw seq
    would count phantom pre-slice steps). Full-density L==1 is asserted as a self-check.

Outputs: F1_results.json (+ this file only). No bench, no injection, no processes, no writes
outside f38b_w45_verify/.
"""
import json, glob, os, collections, statistics, random

ROOT = r"D:\eureka_agent\test_reports\f38"
OUT = os.path.dirname(os.path.abspath(__file__))
SEED = 20261127
N_MC = 500
rng = random.Random(SEED)
Z = 1.959963984540054

# ---------- load S2 canvas ----------
def case_k_map():
    """authoritative k per case dir from arm_step_summary.json."""
    files = sorted(glob.glob(os.path.join(ROOT, "*", "*", "step_trace.jsonl")))
    m = {}
    for f in files:
        cd = os.path.dirname(f)
        p = os.path.join(cd, "arm_step_summary.json")
        k = None
        if os.path.exists(p):
            try:
                k = json.load(open(p, encoding="utf-8")).get("k")
            except Exception:
                k = None
        m[cd] = k
    return m

def load():
    files = sorted(glob.glob(os.path.join(ROOT, "*", "*", "step_trace.jsonl")))
    ck = case_k_map()
    raw = collections.defaultdict(list)   # sid -> list of rows
    sid_case = {}
    seen = set()
    dedupe_discard = 0
    files_used = set()
    for f in files:
        for line in open(f, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if r.get("arm_id") != "S2":
                continue
            if r.get("decision_event") != "tool_event":
                continue
            sid = r.get("session_id")
            seq = r.get("step.seq")
            key = (sid, seq)
            if key in seen:
                dedupe_discard += 1
                continue
            seen.add(key)
            raw[sid].append(r)
            sid_case[sid] = os.path.dirname(f)
            files_used.add(os.path.relpath(f, ROOT))

    sessions = []
    for sid, recs in raw.items():
        recs.sort(key=lambda r: r["step.seq"])
        # ordinal = within-session write-step index (1-based), contiguous by construction
        for i, r in enumerate(recs, start=1):
            r["_ord"] = i
        wins = sorted({r["window_index"] for r in recs})
        K = len(wins)
        contiguous = (wins == list(range(min(wins), max(wins) + 1)))
        leading_empty = (min(wins) > 1)
        sessions.append({
            "sid": sid, "recs": recs, "n": len(recs), "K": K,
            "wins": wins, "contiguous": contiguous, "leading_empty": leading_empty,
            "seq_min": recs[0]["step.seq"], "seq_max": recs[-1]["step.seq"],
            "k": ck.get(sid_case.get(sid)),
            "case": os.path.relpath(sid_case.get(sid, "?"), ROOT),
        })
    return sessions, dedupe_discard, sorted(files_used)

# ---------- placements: return set of checkpoint ordinals for a session ----------
def cps_s0(s):      return {max(r["_ord"] for r in s["recs"] if r["window_index"] == w) for w in s["wins"]}
def cps_first(s):   return {min(r["_ord"] for r in s["recs"] if r["window_index"] == w) for w in s["wins"]}
def cps_random1(s): return {rng.choice([r["_ord"] for r in s["recs"] if r["window_index"] == w]) for w in s["wins"]}
def cps_all(s):     return {r["_ord"] for r in s["recs"]}

def cps_even_k(s, k):
    cps = set()
    for w in s["wins"]:
        ords = sorted(r["_ord"] for r in s["recs"] if r["window_index"] == w)
        n = len(ords)
        if k >= n:
            cps.update(ords); continue
        if k == 1:
            idxs = [0]
        else:
            idxs = sorted({int(round(i * (n - 1) / (k - 1))) for i in range(k)})
        cps.update(ords[i] for i in idxs)
    return cps

def cps_random_k(s, k):
    cps = set()
    for w in s["wins"]:
        ords = [r["_ord"] for r in s["recs"] if r["window_index"] == w]
        kk = min(k, len(ords))
        cps.update(rng.sample(ords, kk))
    return cps

# ---------- loss ----------
def losses(s, cps):
    """L per disaster under ordinal semantics; fallback anchor = 0 (one before first)."""
    cps = sorted(cps)
    out = []
    for d in s["recs"]:
        dd = d["_ord"]
        # nearest strictly earlier checkpoint
        cp = None
        # cps sorted asc; find max < dd
        lo, hi = 0, len(cps) - 1
        # simple linear: cps are small
        for c in cps:
            if c < dd:
                cp = c
            else:
                break
        L = dd - (cp if cp is not None else 0)
        out.append(L)
    return out

# ---------- stats ----------
def wilson(k, n):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    denom = 1 + Z * Z / n
    center = (p + Z * Z / (2 * n)) / denom
    half = Z * ((p * (1 - p) / n + Z * Z / (4 * n * n)) ** 0.5) / denom
    return (p, max(0.0, center - half), min(1.0, center + half))

def collect(sessions, cps_fn):
    Ls = []
    for s in sessions:
        Ls.extend(losses(s, cps_fn(s)))
    return Ls

def p_le_stats(Ls, rpo):
    n = len(Ls)
    k = sum(1 for x in Ls if x <= rpo)
    p, lo, hi = wilson(k, n)
    return {"P": p, "wilson_lo": lo, "wilson_hi": hi, "k": k, "n": n}

def random_stats(sessions, cps_fn, rpo_list, n_mc=N_MC):
    per = {r: [] for r in rpo_list}
    per_lo = {r: [] for r in rpo_list}
    for _ in range(n_mc):
        Ls = collect(sessions, cps_fn)
        for rpo in rpo_list:
            n = len(Ls); k = sum(1 for x in Ls if x <= rpo)
            p, lo, hi = wilson(k, n)
            per[rpo].append(p); per_lo[rpo].append(lo)
    out = {}
    for rpo in rpo_list:
        v = sorted(per[rpo]); vl = sorted(per_lo[rpo])
        out[rpo] = {
            "P_mean": statistics.fmean(v),
            "MC_2.5": v[int(.025 * (len(v) - 1))],
            "MC_97.5": v[int(.975 * (len(v) - 1))],
            "wilson_lo_mean": statistics.fmean(vl),
        }
    return out

# ---------- k required for P>=0.90 (Wilson lower) ----------
def k_requirement(sessions, dist, rpo_list, kmax=4, target=0.90):
    """dist in {'even','random'}. Returns per-rpo smallest k meeting wilson_lo>=target."""
    res = {}
    for rpo in rpo_list:
        row = {}
        chosen = None
        for k in range(1, kmax + 1):
            if dist == "even":
                Ls = collect(sessions, lambda s, k=k: cps_even_k(s, k))
                st = p_le_stats(Ls, rpo)
                lo = st["wilson_lo"]; pm = st["P"]; plo = st["wilson_lo"]; phi = st["wilson_hi"]
            else:
                rs = random_stats(sessions, lambda s, k=k: cps_random_k(s, k), [rpo])
                lo = rs[rpo]["wilson_lo_mean"]; pm = rs[rpo]["P_mean"]; plo = lo; phi = None
            row[f"k{k}"] = {"P": pm, "wilson_lo": lo, "wilson_hi": phi,
                            "meets_0.90": (lo >= target)}
            if chosen is None and lo >= target:
                chosen = k
        res[rpo] = {"by_k": row, "min_k_meets_0.90": chosen if chosen else "k<=4 NOT reached"}
    return res

def full_density_check(sessions):
    Ls = collect(sessions, cps_all)
    return {"max_L": max(Ls) if Ls else None, "all_one": all(x == 1 for x in Ls), "n": len(Ls)}

def main():
    sessions, dedupe_discard, files_used = load()
    n_sessions = len(sessions)
    n_windows = sum(s["K"] for s in sessions)
    n_writes = sum(s["n"] for s in sessions)

    canvas = {
        "sessions": n_sessions,
        "windows_with_writes": n_windows,
        "write_steps_disasters": n_writes,
        "dedupe_discarded": dedupe_discard,
        "files_used": len(files_used),
        "single_window_sessions": sum(1 for s in sessions if s["K"] == 1),
        "contiguous_window_sessions": sum(1 for s in sessions if s["contiguous"]),
        "sessions_starting_above_seq1": sum(1 for s in sessions if s["seq_min"] > 1),
        "leading_empty_sessions": sum(1 for s in sessions if s["leading_empty"]),
        "writes_per_window_median": statistics.median(
            [len([r for r in s["recs"] if r["window_index"] == w]) for s in sessions for w in s["wins"]]),
        "k1_sessions": sum(1 for s in sessions if s["k"] == 1),
        "k3_sessions": sum(1 for s in sessions if s["k"] == 3),
        "k_unknown_sessions": sum(1 for s in sessions if s["k"] not in (1, 3)),
        "k1_writes": sum(s["n"] for s in sessions if s["k"] == 1),
        "k3_writes": sum(s["n"] for s in sessions if s["k"] == 3),
    }

    rpo_main = [1, 3, 6, 12]
    rpo_k = [1, 3, 6]

    # ---- main 3 placements ----
    main_tbl = {}
    # S0
    Ls_s0 = collect(sessions, cps_s0)
    main_tbl["S0_window_end"] = {r: p_le_stats(Ls_s0, r) for r in rpo_main}
    # first
    Ls_f = collect(sessions, cps_first)
    main_tbl["FIRST_write"] = {r: p_le_stats(Ls_f, r) for r in rpo_main}
    # random 1/win
    main_tbl["RANDOM_1perwin"] = random_stats(sessions, cps_random1, rpo_main)

    # loss distribution sanity
    def dist_stats(Ls):
        v = sorted(Ls)
        def q(p):
            if len(v) == 1: return v[0]
            pos = (len(v) - 1) * p; lo = int(pos); hi = min(lo + 1, len(v) - 1)
            return v[lo] + (v[hi] - v[lo]) * (pos - lo)
        return {"n": len(v), "p50": q(.5), "p95": q(.95), "max": max(v), "mean": statistics.fmean(v)}
    loss_dist = {
        "S0": dist_stats(Ls_s0),
        "FIRST": dist_stats(Ls_f),
        "ALL_full": dist_stats(collect(sessions, cps_all)),
    }

    # ---- k-point analysis ----
    k_even = k_requirement(sessions, "even", rpo_k)
    k_rand = k_requirement(sessions, "random", rpo_k)
    # recommend k on the faithful (dense) canvas too
    dens = [s for s in sessions if s["k"] == 1]
    densc = [s for s in sessions if s["k"] == 1 and s["contiguous"]]
    k_even_dense = k_requirement(dens, "even", rpo_k)
    k_rand_dense = k_requirement(dens, "random", rpo_k)
    k_even_densec = k_requirement(densc, "even", rpo_k)
    k_rand_densec = k_requirement(densc, "random", rpo_k)

    # ---- sensitivities ----
    def recompute(subset):
        sub = [s for s in sessions if s in subset]
        s0 = collect(sub, cps_s0); fst = collect(sub, cps_first)
        rnd = random_stats(sub, cps_random1, rpo_main)
        return {
            "sessions": len(sub),
            "windows": sum(s["K"] for s in sub),
            "writes": sum(s["n"] for s in sub),
            "S0": {r: p_le_stats(s0, r) for r in rpo_main},
            "FIRST": {r: p_le_stats(fst, r) for r in rpo_main},
            "RANDOM": rnd,
        }
    sens1 = recompute([s for s in sessions if s["K"] > 1])          # drop single-window
    sens2 = recompute([s for s in sessions if s["contiguous"]])     # no window gaps
    # k decomposition (authoritative k from arm_step_summary.json)
    k1_only = recompute([s for s in sessions if s["k"] == 1])
    k3_only = recompute([s for s in sessions if s["k"] == 3])
    k1_contig = recompute([s for s in sessions if s["k"] == 1 and s["contiguous"]])
    # extra robustness: k=1-only traces (dense subset) — sid->k unknown at trace level,
    # so approximate by per-block: sessions whose windows' writes are "dense-ish" cannot be
    # inferred from trace alone; instead report by provenance dir name containing 'k1'.
    # We detect via summary is heavy; instead mark sessions from dirs whose basename starts s2k1.
    # (Handled below by re-walking files to tag provenance.)
    prov = provenance_k(sessions)

    results = {
        "canvas": canvas,
        "main_table": main_tbl,
        "loss_distribution": loss_dist,
        "k_requirement_even_uniform": k_even,
        "k_requirement_random": k_rand,
        "k_requirement_by_canvas": {
            "all_S2": {"even": k_even, "random": k_rand},
            "k1_dense": {"even": k_even_dense, "random": k_rand_dense},
            "k1_dense_contiguous": {"even": k_even_densec, "random": k_rand_densec},
        },
        "sensitivity_drop_single_window": sens1,
        "sensitivity_no_window_gap": sens2,
        "k_decomposition": {
            "k1_dense_only": k1_only,
            "k3_sparse_only": k3_only,
            "k1_dense_contiguous": k1_contig,
        },
        "full_density_selfcheck": full_density_check(sessions),
        "provenance": prov,
        "note_semantics": "L measured in within-session write-step ordinals; fallback anchor=0 (one before first); equals raw seq diff when trace starts at seq 1.",
        "seed": SEED, "n_mc": N_MC,
    }
    json.dump(results, open(os.path.join(OUT, "F1_results.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2, default=str)

    # ---- console digest ----
    print("== CANVAS ==")
    print(json.dumps(canvas, ensure_ascii=False, indent=1))
    print("\n== full-density selfcheck ==", results["full_density_selfcheck"])
    print("\n== main table: P(L<=RPO) ==")
    print(f"{'placement':16}" + "".join(f"RPO={r:<10}" for r in rpo_main))
    for lab in ["S0_window_end", "FIRST_write", "RANDOM_1perwin"]:
        cells = []
        for r in rpo_main:
            row = main_tbl[lab][r]
            if "P" in row:
                cells.append(f"{row['P']:.3f}[{row['wilson_lo']:.3f},{row['wilson_hi']:.3f}]")
            else:
                cells.append(f"{row['P_mean']:.3f} MC[{row['MC_2.5']:.3f},{row['MC_97.5']:.3f}] lo~{row['wilson_lo_mean']:.3f}")
        print(f"{lab:16}" + " | ".join(cells))
    print("\n== loss dist ==", json.dumps(loss_dist, ensure_ascii=False))

    print("\n== k requirement (EVEN/uniform) P>=0.90 by Wilson lower ==")
    for r in rpo_k:
        print(f" RPO={r}: min_k={k_even[r]['min_k_meets_0.90']}  " +
              "  ".join(f"k{k}:P={v['P']:.3f}/lo={v['wilson_lo']:.3f}" for k, v in k_even[r]['by_k'].items()))
    print("\n== k requirement (RANDOM) P>=0.90 by mean Wilson lower ==")
    for r in rpo_k:
        print(f" RPO={r}: min_k={k_rand[r]['min_k_meets_0.90']}  " +
              "  ".join(f"k{k}:Pm={v['P']:.3f}/lo={v['wilson_lo']:.3f}" for k, v in k_rand[r]['by_k'].items()))

    print("\n== sensitivity 1: drop single-window ==")
    print(json.dumps({k: sens1[k] for k in ['sessions','windows','writes']}, ensure_ascii=False))
    for lab in ["S0", "FIRST", "RANDOM"]:
        print(f"  {lab:6}", {r: (round(sens1[lab][r]['P'],3) if 'P' in sens1[lab][r] else round(sens1[lab][r]['P_mean'],3)) for r in rpo_main})
    print("\n== sensitivity 2: no window gap ==")
    print(json.dumps({k: sens2[k] for k in ['sessions','windows','writes']}, ensure_ascii=False))
    for lab in ["S0", "FIRST", "RANDOM"]:
        print(f"  {lab:6}", {r: (round(sens2[lab][r]['P'],3) if 'P' in sens2[lab][r] else round(sens2[lab][r]['P_mean'],3)) for r in rpo_main})

    print("\n== k decomposition: k=1 DENSE only ==")
    print(json.dumps({k: k1_only[k] for k in ['sessions','windows','writes']}, ensure_ascii=False))
    for lab in ["S0", "FIRST", "RANDOM"]:
        print(f"  {lab:6}", {r: (round(k1_only[lab][r]['P'],3) if 'P' in k1_only[lab][r] else round(k1_only[lab][r]['P_mean'],3)) for r in rpo_main})
    print("\n== k decomposition: k=3 SPARSE only ==")
    print(json.dumps({k: k3_only[k] for k in ['sessions','windows','writes']}, ensure_ascii=False))
    for lab in ["S0", "FIRST", "RANDOM"]:
        print(f"  {lab:6}", {r: (round(k3_only[lab][r]['P'],3) if 'P' in k3_only[lab][r] else round(k3_only[lab][r]['P_mean'],3)) for r in rpo_main})
    print("\n== k=1 DENSE + contiguous ==")
    print(json.dumps({k: k1_contig[k] for k in ['sessions','windows','writes']}, ensure_ascii=False))
    for lab in ["S0", "FIRST", "RANDOM"]:
        print(f"  {lab:6}", {r: (round(k1_contig[lab][r]['P'],3) if 'P' in k1_contig[lab][r] else round(k1_contig[lab][r]['P_mean'],3)) for r in rpo_main})

    print("\nwrote F1_results.json")

# provenance tag by source dir basename (s2k1* vs s2k3* etc.) — best-effort
def provenance_k(sessions):
    """Tag each session with its source case dir basename by re-walking traces."""
    files = sorted(glob.glob(os.path.join(ROOT, "*", "*", "step_trace.jsonl")))
    sid_dir = {}
    for f in files:
        case = os.path.basename(os.path.dirname(f))
        for line in open(f, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if r.get("arm_id") == "S2":
                sid_dir[r.get("session_id")] = case
    cnt = collections.Counter()
    k1 = []
    k3 = []
    other = []
    for s in sessions:
        case = sid_dir.get(s["sid"], "?")
        tag = "k1" if "k1" in case else ("k3" if "k3" in case else "other")
        cnt[tag] += 1
        (k1 if tag == "k1" else k3 if tag == "k3" else other).append(s)
    def tbl(sub):
        if not sub:
            return None
        s0 = collect(sub, cps_s0); fst = collect(sub, cps_first)
        return {"sessions": len(sub), "writes": sum(x["n"] for x in sub),
                "S0_P1": round(p_le_stats(s0, 1)["P"], 4), "S0_P3": round(p_le_stats(s0, 3)["P"], 4),
                "FIRST_P1": round(p_le_stats(fst, 1)["P"], 4), "FIRST_P3": round(p_le_stats(fst, 3)["P"], 4)}
    return {"count": dict(cnt), "k1_subset": tbl(k1), "k3_subset": tbl(k3)}

if __name__ == "__main__":
    main()
