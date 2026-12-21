"""
M1 · RPO-faithful loss metric recompute (read-only leaf).
New metric L(pi): for each disaster (a recorded write step), roll back to the nearest
available checkpoint under placement pi (same session, strictly earlier seq), and measure
the work actually lost:
  (a) lost write-steps   = #tool_event records in (safe_seq, disaster_seq]
  (b) lost logical bytes = sum bytes_logical of those records
Outputs distribution (p50/p90/p95/max) and P(L <= RPO) for RPO in window-equivalent units.
No bench, no injection, no processes. Only reads step_trace/arm_step_summary.
"""
import json, glob, os, statistics, random, collections

ROOT = r"D:\eureka_agent\test_reports\f38"
OUT = os.path.dirname(os.path.abspath(__file__))
RNG_SEED = 20261127
N_RESAMPLE = 500
rng = random.Random(RNG_SEED)

# ---------- dataset selection: dense S2 k=1 traces, contiguous tool_event windows ----------
def load_sessions():
    files = sorted(glob.glob(os.path.join(ROOT, "*", "*", "step_trace.jsonl")))
    sessions = []
    dropped = []
    for f in files:
        case_dir = os.path.dirname(f)
        summ_path = os.path.join(case_dir, "arm_step_summary.json")
        if not os.path.exists(summ_path):
            continue
        try:
            summ = json.load(open(summ_path, encoding="utf-8"))
        except Exception:
            continue
        if summ.get("arm") != "S2" or summ.get("k") != 1:
            continue
        rows = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
        if not rows:
            continue
        by = collections.defaultdict(list)
        for r in rows:
            by[r["session_id"]].append(r)
        run = os.path.basename(os.path.dirname(case_dir))
        for sid, recs in by.items():
            recs = [r for r in recs if r.get("decision_event") == "tool_event"]
            if not recs:
                continue
            recs.sort(key=lambda r: r["step.seq"])
            wins = sorted({r["window_index"] for r in recs})
            contig = (wins == list(range(min(wins), max(wins) + 1)))
            entry = {
                "run": run, "case": os.path.basename(case_dir), "sid": sid,
                "recs": recs, "windows": wins,
                "n_tool_event": len(recs),
                "window_contiguous": contig,
            }
            if contig:
                sessions.append(entry)
            else:
                dropped.append(entry)
    return sessions, dropped

# ---------- placement generators: return list of checkpoint seqs ----------
def placement_S0(s):
    """window-end: max seq per window (mirrors old winmax)."""
    cps = []
    for w in s["windows"]:
        cps.append(max(r["step.seq"] for r in s["recs"] if r["window_index"] == w))
    return sorted(set(cps))

def placement_FIRST(s):
    cps = []
    for w in s["windows"]:
        cps.append(min(r["step.seq"] for r in s["recs"] if r["window_index"] == w))
    return sorted(set(cps))

def placement_RANDOM(s):
    cps = []
    for w in s["windows"]:
        seqs = [r["step.seq"] for r in s["recs"] if r["window_index"] == w]
        cps.append(rng.choice(seqs))
    return sorted(set(cps))

def placement_ALL(s):
    """full density: checkpoint at every write step (density ceiling)."""
    return sorted({r["step.seq"] for r in s["recs"]})

def placement_even_k(s, k):
    """evenly spaced k checkpoints within each window (both ends included)."""
    cps = []
    for w in s["windows"]:
        seqs = [r["step.seq"] for r in s["recs"] if r["window_index"] == w]
        n = len(seqs)
        if k >= n:
            cps.extend(seqs)
            continue
        if k == 1:
            idxs = [0]
        else:
            idxs = sorted({int(round(i * (n - 1) / (k - 1))) for i in range(k)})
        cps.extend(seqs[i] for i in idxs)
    return sorted(set(cps))

def placement_front_k(s, k):
    cps = []
    for w in s["windows"]:
        seqs = sorted(r["step.seq"] for r in s["recs"] if r["window_index"] == w)
        cps.extend(seqs[:k])
    return sorted(set(cps))

# ---------- loss computation ----------
def losses(s, cps, implicit_start=False):
    """return list of (disaster_seq, window, safe_seq_or_None, lost_writes, lost_bytes).
    implicit_start=True: fall back to session start (seq 0) when no placed checkpoint is earlier."""
    cps = sorted(cps)
    recs = s["recs"]
    out = []
    for d in recs:
        dseq = d["step.seq"]
        safe = None
        for c in cps:
            if c < dseq:
                safe = c
            else:
                break
        if safe is None:
            if implicit_start:
                between = [r for r in recs if r["step.seq"] <= dseq]
                lb = sum(r.get("bytes_logical", 0) or 0 for r in between)
                out.append((dseq, d["window_index"], 0, len(between), lb))
            else:
                out.append((dseq, d["window_index"], None, None, None))
        else:
            between = [r for r in recs if safe < r["step.seq"] <= dseq]
            lw = len(between)
            lb = sum(r.get("bytes_logical", 0) or 0 for r in between)
            out.append((dseq, d["window_index"], safe, lw, lb))
    return out

def summary_stats(vals):
    v = sorted(vals)
    if not v:
        return {}
    def q(p):
        if len(v) == 1:
            return v[0]
        pos = (len(v) - 1) * p
        lo = int(pos); hi = min(lo + 1, len(v) - 1)
        return v[lo] + (v[hi] - v[lo]) * (pos - lo)
    return {"n": len(v), "p50": q(.5), "p90": q(.9), "p95": q(.95), "max": max(v),
            "mean": statistics.fmean(v)}

def p_le(losses_list, threshold):
    """P(L <= threshold); None (uncovered) counts as NOT satisfied."""
    if not losses_list:
        return None
    ok = sum(1 for x in losses_list if x[3] is not None and x[3] <= threshold)
    return ok / len(losses_list)

def p_le_bytes(losses_list, threshold):
    if not losses_list:
        return None
    ok = sum(1 for x in losses_list if x[4] is not None and x[4] <= threshold)
    return ok / len(losses_list)

def evaluate_placement(sessions, placement_fn, label, k=None):
    all_lw, all_lb = [], []
    uncovered = 0
    for s in sessions:
        cps = placement_fn(s)
        L = losses(s, cps)
        for x in L:
            if x[3] is None:
                uncovered += 1
            else:
                all_lw.append(x[3]); all_lb.append(x[4])
    n = sum(len(s["recs"]) for s in sessions)
    return {
        "label": label, "k": k, "n_disasters": n,
        "uncovered": uncovered,
        "covered": n - uncovered,
        "lw_stats": summary_stats(all_lw),
        "lb_stats": summary_stats(all_lb),
        "lw_all_incl_inf": all_lw,
        "lb_all": all_lb,
    }

def evaluate_random(sessions, label, n_resample=N_RESAMPLE, k=1):
    # returns pooled metrics over resamples
    per_res = []
    for _ in range(n_resample):
        all_lw, all_lb = [], []
        unc = 0
        for s in sessions:
            cps = placement_RANDOM(s) if k == 1 else placement_even_k(s, k)
            L = losses(s, cps)
            for x in L:
                if x[3] is None:
                    unc += 1
                else:
                    all_lw.append(x[3]); all_lb.append(x[4])
        all_lw.sort(); all_lb.sort()
        per_res.append({
            "lw_stats": summary_stats(all_lw),
            "lb_stats": summary_stats(all_lb),
            "uncovered": unc,
            "n": sum(len(s["recs"]) for s in sessions),
        })
    def agg(key):
        vals = [r[key] for r in per_res]
        return {"mean": statistics.fmean(vals), "min": min(vals), "max": max(vals),
                "p2.5": sorted(vals)[int(.025 * (len(vals) - 1))],
                "p97.5": sorted(vals)[min(int(.975 * (len(vals) - 1)), len(vals) - 1)]}
    out = {"label": label, "k": k, "n_resample": n_resample, "per_resample": per_res}
    for pname in ["p50", "p90", "p95", "max", "mean"]:
        out[pname] = agg2(per_res, pname, "lw_stats")
    return out, per_res

def agg2(per_res, stat, field):
    vals = [r[field][stat] for r in per_res if stat in r[field]]
    vals_sorted = sorted(vals)
    return {"mean": statistics.fmean(vals), "min": min(vals), "max": max(vals)}

def rpo_table(sessions, placement_fn, rpo_windows, wbar, bytes_wbar=None, label="", implicit_start=False):
    all = []
    for s in sessions:
        all.extend(losses(s, placement_fn(s), implicit_start=implicit_start))
    rows = {}
    for rw in rpo_windows:
        thr = int(round(rw * wbar))
        rows[rw] = {"rpo_windows": rw, "rpo_writes": thr,
                    "P_L_le": p_le(all, thr)}
        if bytes_wbar is not None:
            bthr = int(round(rw * bytes_wbar))
            rows[rw]["rpo_bytes"] = bthr
            rows[rw]["P_Lbytes_le"] = p_le_bytes(all, bthr)
    return rows

def main():
    sessions, dropped = load_sessions()
    print("== dataset ==")
    print("included sessions:", len(sessions), " (dense S2 k=1, contiguous windows)")
    print("dropped (non-contiguous):", len(dropped))
    for d in dropped:
        print("  DROP", d["run"], d["case"], d["sid"][:20], "windows", d["windows"])
    print("records:", sum(s["n_tool_event"] for s in sessions))
    print("windows:", sum(len(s["windows"]) for s in sessions))
    runs = collections.Counter(s["run"] for s in sessions)
    for r, c in sorted(runs.items()):
        print("  ", r, "sessions=", c)

    # wbar: writes per non-empty window
    wpw = [len([r for r in s["recs"] if r["window_index"] == w]) for s in sessions for w in s["windows"]]
    wbar_med = statistics.median(wpw)
    wbar_mean = statistics.fmean(wpw)
    b_per_step = statistics.fmean([r.get("bytes_logical", 0) or 0 for s in sessions for r in s["recs"]])
    print("writes/window: median=", wbar_med, "mean=", round(wbar_mean, 3),
          "min=", min(wpw), "max=", max(wpw))
    print("mean bytes/step=", round(b_per_step, 1))

    results = {}
    # deterministic
    for fn, lab in [(placement_S0, "S0_window_end"), (placement_FIRST, "FIRST_write")]:
        results[lab] = evaluate_placement(sessions, fn, lab)
    # random (500)
    rnd, rnd_per = evaluate_random(sessions, "RANDOM_1perwin")
    results["RANDOM_1perwin"] = rnd
    # density ceiling: every write is a checkpoint
    results["ALL_every_write"] = evaluate_placement(sessions, placement_ALL, "ALL_every_write")

    # optional density: even-k and front-k for k in {1,2,4}
    density = {}
    for k in [1, 2, 4]:
        density[f"even_k{k}"] = evaluate_placement(sessions, lambda s, k=k: placement_even_k(s, k), f"even_k{k}", k)
        density[f"front_k{k}"] = evaluate_placement(sessions, lambda s, k=k: placement_front_k(s, k), f"front_k{k}", k)
        rke, _ = evaluate_random(sessions, f"random_k{k}", k=k)
        density[f"random_k{k}"] = rke

    rpo_windows = [1, 2, 5, 10]
    tables = {}
    for lab, fn in [("S0_window_end", placement_S0), ("FIRST_write", placement_FIRST)]:
        tables[lab] = rpo_table(sessions, fn, rpo_windows, wbar_med, b_per_step * wbar_med, lab)

    # random RPO: average P over resamples
    def random_rpo(k=1):
        rows = {rw: [] for rw in rpo_windows}
        rows_b = {rw: [] for rw in rpo_windows}
        for _ in range(N_RESAMPLE):
            all = []
            for s in sessions:
                cps = placement_RANDOM(s) if k == 1 else placement_even_k(s, k)
                all.extend(losses(s, cps))
            for rw in rpo_windows:
                rows[rw].append(p_le(all, int(round(rw * wbar_med))))
                rows_b[rw].append(p_le_bytes(all, int(round(rw * b_per_step * wbar_med))))
        return ({rw: {"rpo_windows": rw, "rpo_writes": int(round(rw * wbar_med)),
                      "P_L_le_mean": statistics.fmean(rows[rw]),
                      "P_L_le_min": min(rows[rw]), "P_L_le_max": max(rows[rw]),
                      "rpo_bytes": int(round(rw * b_per_step * wbar_med)),
                      "P_Lbytes_le_mean": statistics.fmean(rows_b[rw])}
                 for rw in rpo_windows})
    tables["RANDOM_1perwin"] = random_rpo(1)

    print("\n== placement summary (loss in write-steps) ==")
    for lab in ["S0_window_end", "FIRST_write", "RANDOM_1perwin", "ALL_every_write"]:
        r = results[lab]
        if lab == "RANDOM_1perwin":
            print(lab, "uncovered~", r["per_resample"][0]["uncovered"],
                  "p50 mean/min/max", r["p50"]["mean"], r["p50"]["min"], r["p50"]["max"],
                  "p90 mean/min/max", r["p90"]["mean"], r["p90"]["min"], r["p90"]["max"],
                  "p95 mean/min/max", r["p95"]["mean"], r["p95"]["min"], r["p95"]["max"],
                  "max mean", r["max"]["mean"])
        else:
            print(lab, "n=", r["n_disasters"], "uncovered=", r["uncovered"],
                  "lw p50/p90/p95/max=", r["lw_stats"]["p50"], r["lw_stats"]["p90"],
                  r["lw_stats"]["p95"], r["lw_stats"]["max"],
                  "| bytes p50/p95/max=", r["lb_stats"]["p50"], r["lb_stats"]["p95"], r["lb_stats"]["max"])

    print("\n== VARIANT: implicit session-start checkpoint (L finite for all) ==")
    for fn, lab in [(placement_S0, "S0_window_end"), (placement_FIRST, "FIRST_write"),
                    (placement_ALL, "ALL_every_write")]:
        all = []
        for s in sessions:
            all.extend(losses(s, fn(s), implicit_start=True))
        st = summary_stats([x[3] for x in all])
        print(f"{lab:16} n={len(all)} p50/p90/p95/max={st['p50']}/{st['p90']}/{st['p95']}/{st['max']} "
              f"P(L<=1)={p_le(all,1):.3f} P(L<=3)={p_le(all,3):.3f} P(L<=6)={p_le(all,6):.3f}")
    # random implicit-start
    rnd_imp = {t: [] for t in [1, 2, 3, 5, 6, 8]}
    for _ in range(N_RESAMPLE):
        all = []
        for s in sessions:
            all.extend(losses(s, placement_RANDOM(s), implicit_start=True))
        for t in rnd_imp:
            rnd_imp[t].append(p_le(all, t))
    print("RANDOM_1perwin   implicit-start P:", {t: round(statistics.fmean(v), 3) for t, v in rnd_imp.items()})

    print("\n== P(L<=RPO), RPO in window-equivalents (median wbar=%.2f) ==" % wbar_med)
    print("label\t" + "\t".join(f"RPO={w}w" for w in rpo_windows))
    for lab in ["S0_window_end", "FIRST_write", "RANDOM_1perwin"]:
        row = tables[lab]
        cells = []
        for w in rpo_windows:
            rr = row[w]
            if "P_L_le" in rr:
                cells.append(f"{rr['rpo_writes']}w:{rr['P_L_le']:.3f}")
            else:
                cells.append(f"{rr['rpo_writes']}w:{rr['P_L_le_mean']:.3f}")
        print(lab + "\t" + "\t".join(cells))

    # implicit-start RPO table (session-start fallback; all L finite)
    print("\n== P(L<=RPO) WITH implicit session-start checkpoint (median wbar=%.2f) ==" % wbar_med)
    imp_tables = {}
    for lab, fn in [("S0_window_end", placement_S0), ("FIRST_write", placement_FIRST)]:
        imp_tables[lab] = rpo_table(sessions, fn, rpo_windows, wbar_med, None, lab, implicit_start=True)
    # random implicit RPO
    imp_rnd = {rw: [] for rw in rpo_windows}
    for _ in range(N_RESAMPLE):
        all = []
        for s in sessions:
            all.extend(losses(s, placement_RANDOM(s), implicit_start=True))
        for rw in rpo_windows:
            imp_rnd[rw].append(p_le(all, int(round(rw * wbar_med))))
    print("label\t" + "\t".join(f"RPO={w}w" for w in rpo_windows))
    for lab in ["S0_window_end", "FIRST_write"]:
        row = imp_tables[lab]
        print(lab + "\t" + "\t".join(f"{row[w]['rpo_writes']}w:{row[w]['P_L_le']:.3f}" for w in rpo_windows))
    print("RANDOM_1perwin\t" + "\t".join(
        f"{int(round(w*wbar_med))}w:{statistics.fmean(imp_rnd[w]):.3f}" for w in rpo_windows))

    print("\n== fine-grid P(L<=t write-steps) ==")
    grid = [0, 1, 2, 3, 5, 8, 10, 12, 15, 20, 30, 50]
    det = {}
    for lab, fn in [("S0_window_end", placement_S0), ("FIRST_write", placement_FIRST)]:
        all = []
        for s in sessions:
            all.extend(losses(s, fn(s)))
        det[lab] = {t: p_le(all, t) for t in grid}
    # random fine grid
    rnd_grid = {t: [] for t in grid}
    for _ in range(N_RESAMPLE):
        all = []
        for s in sessions:
            all.extend(losses(s, placement_RANDOM(s)))
        for t in grid:
            rnd_grid[t].append(p_le(all, t))
    print("t\t" + "\t".join(str(t) for t in grid))
    print("S0\t" + "\t".join(f"{det['S0_window_end'][t]:.3f}" for t in grid))
    print("FIRST\t" + "\t".join(f"{det['FIRST_write'][t]:.3f}" for t in grid))
    print("RANDOM\t" + "\t".join(f"{statistics.fmean(rnd_grid[t]):.3f}" for t in grid))

    print("\n== density response (even-k / front-k), write-step loss ==")
    for lab, r in density.items():
        if "lw_stats" in r:
            print(f"{lab:12} n={r['n_disasters']} unc={r['uncovered']} p50={r['lw_stats']['p50']} p95={r['lw_stats']['p95']} max={r['lw_stats']['max']}")
        else:
            p95 = [x["lw_stats"]["p95"] for x in r["per_resample"]]
            print(f"{lab:12} n={r['per_resample'][0]['n']} unc~{r['per_resample'][0]['uncovered']} p95mean={statistics.fmean(p95):.2f}")

    # density P(L<=1 window) for k
    print("\n== density: P(L <= 1 window = %d writes) by k ==" % int(round(wbar_med)))
    thr1 = int(round(wbar_med))
    for lab in [f"even_k{k}" for k in [1,2,4]] + [f"front_k{k}" for k in [1,2,4]]:
        r = density[lab]
        all = []
        # recompute from sessions deterministically for even/front
        k = int(lab[-1])
        fn = placement_even_k if lab.startswith("even") else placement_front_k
        for s in sessions:
            all.extend(losses(s, fn(s, k)))
        print(f"{lab:10} P(L<={thr1})={p_le(all, thr1):.3f}  P(L<=1)={p_le(all,1):.3f}  P(L<=3)={p_le(all,3):.3f}")

    # old metric on the SAME canvas
    print("\n== OLD metric coverage@d on same dense canvas (sanity vs published) ==")
    all_dis = []
    for s in sessions:
        for d in s["recs"]:
            all_dis.append((s, d))
    def old_cov(placement_fn, d):
        k = 0
        for s, dis in all_dis:
            cps = placement_fn(s)
            safe = [c for c in cps if c < dis["step.seq"]]
            # old d_w = window distance; sim: nearest prior checkpoint, check window distance <= d
            if not safe:
                continue
            best = max(safe)
            wd = dis["window_index"] - (next(r["window_index"] for r in s["recs"] if r["step.seq"] == best))
            if wd <= d:
                k += 1
        return k / len(all_dis)
    for lab, fn in [("S0", placement_S0), ("FIRST", placement_FIRST)]:
        print(lab, {d: round(old_cov(fn, d), 4) for d in [0, 1, 2, 5, 10]})

    # save json
    out = {
        "dataset": {
            "included_sessions": len(sessions),
            "dropped_noncontiguous": len(dropped),
            "records": sum(s["n_tool_event"] for s in sessions),
            "windows": sum(len(s["windows"]) for s in sessions),
            "files": sorted({f'{s["run"]}/{s["case"]}' for s in sessions}),
            "runs": {r: c for r, c in sorted(runs.items())},
            "writes_per_window_median": wbar_med,
            "writes_per_window_mean": wbar_mean,
            "mean_bytes_per_step": b_per_step,
            "dropped_detail": [{"run": d["run"], "case": d["case"], "sid": d["sid"], "windows": d["windows"]} for d in dropped],
        },
        "placement_summary": {lab: {k: v for k, v in r.items() if not k.startswith("lw_all") and not k.startswith("lb_all")}
                              for lab, r in results.items() if lab != "RANDOM_1perwin"},
        "rpo_tables": tables,
        "fine_grid": {"grid": grid, "deterministic": det,
                      "random_mean": {t: statistics.fmean(rnd_grid[t]) for t in grid}},
        "density_even_front": {lab: ({k: v for k, v in r.items() if k not in ("lw_all_incl_inf", "lb_all")}
                                     if "lw_stats" in r else
                                     {"p95_mean": statistics.fmean([x["lw_stats"]["p95"] for x in r["per_resample"]])})
                               for lab, r in density.items()},
    }
    json.dump(out, open(os.path.join(OUT, "M1_rpo_results.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("\nwrote M1_rpo_results.json")

if __name__ == "__main__":
    main()