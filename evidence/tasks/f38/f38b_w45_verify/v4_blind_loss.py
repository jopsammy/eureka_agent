# -*- coding: utf-8 -*-
"""V4 blind recompute -- implemented from the product definition only.
Does NOT import/call bench/f38b/consistency.py.

Semantics (blind reading):
  - A session = ordered write steps (tool_event), ordered by step.seq (contiguous 1..N).
  - Windows are contiguous runs of steps sharing window_index; window order = window_index.
  - Checkpoint placements (one per window):
      S0      : the window's last write step (max seq)
      FIRST   : the window's first write step (min seq)
      RANDOM  : uniformly one of the window's steps; >=200 resamples, fixed seed
      FULL    : every write step (reference ceiling)
  - Crash point = every write step (uniform over steps = disaster points).
  - Recovery: nearest checkpoint in the SAME session with seq STRICTLY < crash seq.
    If none -> roll back to session start (position 0).
  - Loss L = (crash seq) - (checkpoint seq), i.e. number of write steps crossed,
    including the crashing step. Session start counts as seq 0 so L = crash seq.
  - Metric P(L <= RPO) over crash points; RPO in write steps.
"""
import json, os, math, random, statistics

RUN = r"D:\eureka_agent\test_reports\f38\f38b_w40b_arms_20261126T143105Z"
ARMS = ["c2b", "c2c", "tB1b", "tB2b"]
RPOS = [1, 3, 6, 12]
RESAMPLES = 2000
SEED = 20261127


def load():
    sessions = {}   # sid -> {"steps": {seq: rec}, "arms": set}
    discarded = []
    used_files = []
    total_rows = 0
    for arm in ARMS:
        p = os.path.join(RUN, arm, "step_trace.jsonl")
        used_files.append(p)
        with open(p, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                total_rows += 1
                o = json.loads(line)
                # only tool_event write steps that are emitted+counted belong to the metric
                if o.get("decision_event") != "tool_event":
                    discarded.append((arm, o.get("trigger_id"), "not_tool_event"))
                    continue
                if o.get("counted") is not True or o.get("emitted") is not True:
                    discarded.append((arm, o.get("trigger_id"), "not_counted_or_emitted"))
                    continue
                sid = o["session_id"]
                seq = int(o["step.seq"])
                wi = int(o["window_index"])
                s = sessions.setdefault(sid, {"steps": {}, "arms": set()})
                s["arms"].add(o.get("arm_id"))
                if seq in s["steps"]:
                    discarded.append((arm, o.get("trigger_id"), "dup_seq"))
                s["steps"][seq] = wi
    return sessions, discarded, used_files, total_rows


def windows_of(steps):
    """return list of window step-lists sorted by window_index; each list sorted by seq"""
    by_wi = {}
    for seq, wi in steps.items():
        by_wi.setdefault(wi, []).append(seq)
    return [(wi, sorted(by_wi[wi])) for wi in sorted(by_wi)]


def checkpoints_s0(wins):
    cp = set()
    for wi, seqs in wins:
        cp.add(seqs[-1])
    return cp


def checkpoints_first(wins):
    cp = set()
    for wi, seqs in wins:
        cp.add(seqs[0])
    return cp


def checkpoints_full(steps):
    return set(steps.keys())


def checkpoints_random(wins, rng):
    cp = set()
    for wi, seqs in wins:
        cp.add(rng.choice(seqs))
    return cp


def loss_distribution(steps, cp):
    """crash at every step; L = c - (max cp seq < c, else 0)"""
    out = []
    for c in sorted(steps.keys()):
        earlier = [s for s in cp if s < c]
        s = max(earlier) if earlier else 0
        out.append(c - s)
    return out


def p_le(losses, rpo):
    n = len(losses)
    k = sum(1 for L in losses if L <= rpo)
    return k, n


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"), float("nan"))
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (p, max(0.0, center - hw), min(1.0, center + hw))


def pct(sorted_vals, q):
    """q in [0,100], linear interpolation percentile"""
    if not sorted_vals:
        return float("nan")
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    idx = (len(sorted_vals) - 1) * q / 100.0
    lo = math.floor(idx); hi = math.ceil(idx)
    if lo == hi:
        return sorted_vals[int(idx)]
    return sorted_vals[lo] * (hi - idx) + sorted_vals[hi] * (idx - lo)


def main():
    sessions, discarded, used_files, total_rows = load()

    reported = {"used_files": used_files, "arms": ARMS,
                "total_rows_read": total_rows,
                "sessions": len(sessions),
                "discarded_rows": discarded}

    # availability details
    sess_detail = []
    pooled_steps = {}
    total_windows = 0
    for sid, s in sessions.items():
        wins = windows_of(s["steps"])
        total_windows += len(wins)
        n_steps = len(s["steps"])
        sess_detail.append({"session_id": sid, "arm": sorted(x for x in s["arms"] if x),
                            "windows": len(wins), "write_steps": n_steps,
                            "window_shapes": {str(wi): len(seqs) for wi, seqs in wins}})
        # pooled: seq is per-session; keep session separation by offsetting keys
        pass
    reported["sessions_detail"] = sess_detail
    reported["total_windows"] = total_windows
    reported["total_write_steps"] = sum(len(s["steps"]) for s in sessions.values())

    # ---------- deterministic placements pooled ----------
    def pooled_cp(placement_fn):
        """returns dict sid->cp set and pooled loss list"""
        per = {}
        pooled = []
        for sid, s in sessions.items():
            wins = windows_of(s["steps"])
            cp = placement_fn(s, wins)
            per[sid] = cp
            pooled.extend(loss_distribution(s["steps"], cp))
        return per, pooled

    s0_per, s0_loss = pooled_cp(lambda s, w: checkpoints_s0(w))
    fi_per, fi_loss = pooled_cp(lambda s, w: checkpoints_first(w))
    fu_per, fu_loss = pooled_cp(lambda s, w: checkpoints_full(s["steps"]))

    def table_row(losses):
        row = {}
        for r in RPOS:
            k, n = p_le(losses, r)
            p, lo, hi = wilson(k, n)
            row[str(r)] = {"k": k, "n": n, "p": round(p, 4),
                           "ci_lo": round(lo, 4), "ci_hi": round(hi, 4)}
        return row

    results = {}
    results["S0"] = table_row(s0_loss)
    results["FIRST"] = table_row(fi_loss)
    results["FULL"] = table_row(fu_loss)

    # ---------- random placement MC ----------
    rng = random.Random(SEED)
    per_rpo_samples = {str(r): [] for r in RPOS}
    for _ in range(RESAMPLES):
        pooled = []
        for sid, s in sessions.items():
            wins = windows_of(s["steps"])
            cp = checkpoints_random(wins, rng)
            pooled.extend(loss_distribution(s["steps"], cp))
        for r in RPOS:
            k, n = p_le(pooled, r)
            per_rpo_samples[str(r)].append(k / n)
    rand_row = {}
    rand_samples_sorted = {}
    for r in RPOS:
        vals = sorted(per_rpo_samples[str(r)])
        rand_samples_sorted[str(r)] = vals
        rand_row[str(r)] = {
            "mean": round(statistics.fmean(vals), 4),
            "mc_lo_2.5": round(pct(vals, 2.5), 4),
            "mc_hi_97.5": round(pct(vals, 97.5), 4),
            "min": round(vals[0], 4),
            "max": round(vals[-1], 4),
        }
    results["RANDOM"] = rand_row

    # also: mean loss and loss histograms per placement (diagnostic)
    def loss_summary(losses):
        c = {}
        for L in losses:
            c[L] = c.get(L, 0) + 1
        return {"mean": round(statistics.fmean(losses), 4),
                "min": min(losses), "max": max(losses),
                "hist": dict(sorted(c.items()))}
    diagnostics = {"S0": loss_summary(s0_loss),
                   "FIRST": loss_summary(fi_loss),
                   "FULL": loss_summary(fu_loss)}

    reported["results"] = results
    reported["diagnostics"] = diagnostics
    reported["seed"] = SEED
    reported["resamples"] = RESAMPLES

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "v4_blind_loss_results.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(reported, f, ensure_ascii=False, indent=2)
    print(json.dumps(reported, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
