# -*- coding: utf-8 -*-
"""W50 GROUP-LEVEL independent recompute (group lead, NOT the leaves' code).

Independently re-derives the key W50 numbers with our OWN aggregation / DP /
placement / value-loss code. Reuses only *declared instrument inputs*
(trace_source loader, crash_model.generate_crashes + place_uniform, and the
deployed q-hat estimator via w48.equal_budget fit/predict). Everything else
(value units incl. gap-fill, DP-exact-C, q-weighted placement, event P, Wilson,
Cov, headroom H) is reimplemented here to cross-check the leaves.

Cross-checks:
  A) REPRO: q_weighted(v=const, S3 rc high k1 d1) event P(L<=1) ~= 0.5302 (W48).
  B) Budget counts S3 k1..4 == 8/12/14/16 (uniform == all arms).
  C) Cov: pooled Pearson(qhat, v=bytes) on S3 medium + per-session Pearson(h,v).
  D) Key cell S3 rc high k1 d1, each v-arm: value_oracle sU/sQ, full_oracle sQ,
     q_weighted event, spacing sU  ->  Delta_clean(sQ)=full_sQ-value_sQ, headroom H.
  E) DP-exact vs brute force on a tiny synthetic (optimality self-check).

Pure offline. Code-level deadline 120s. Deterministic (fixed seeds).
"""
import os
import sys
import math
import time
import itertools
import threading
import json

WS = r"D:\eureka_agent"
sys.path.insert(0, WS)
from modules.模块14_崔判官系统.bench.f38b.v2 import trace_source, crash_model  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2.w48 import equal_budget as EB  # noqa: E402

BASE = os.path.join(WS, "test_reports", "f38")
OUT = os.path.join(WS, "test_reports", "f38", "f38b_w50_group")
NEUTRAL = 1.0
T0 = time.monotonic()


class Watchdog:
    def __init__(self, s):
        self.s = s; self.t = None; self.fired = False
    def _fire(self):
        self.fired = True
        try:
            import _thread; _thread.interrupt_main()
        except Exception:
            pass
    def __enter__(self):
        self.t = threading.Timer(self.s, self._fire); self.t.daemon = True; self.t.start(); return self
    def __exit__(self, *a):
        if self.t: self.t.cancel()
        return False


# ---------- independent value engine (gap fill neutral 1.0) ----------
def arm_values(points, arm):
    pts = sorted(points, key=lambda p: (p.seq, p.window_index))
    n = len(pts)
    if arm == "const":
        return [1.0] * n
    if arm == "bytes":
        raw = [float(p.bytes_logical) for p in pts]
        m = (sum(raw) / n) if n else 1.0
        return [b / (m if m > 0 else 1.0) for b in raw]
    if arm == "graded":
        order = sorted(range(n), key=lambda i: (pts[i].bytes_logical, pts[i].seq))
        g = [0] * n
        for r, i in enumerate(order):
            g[i] = 1 if r < n // 3 else (2 if r < 2 * n // 3 else 3)
        mg = (sum(g) / n) if n else 1.0
        return [gg / (mg if mg > 0 else 1.0) for gg in g]
    raise ValueError(arm)


class VEng:
    def __init__(self, points, arm):
        pts = sorted(points, key=lambda p: (p.seq, p.window_index))
        self.pts = pts
        self.seqs = [int(p.seq) for p in pts]
        self.n = len(pts)
        vals = arm_values(pts, arm)
        self.step_v = vals
        if self.n == 0:
            self.min_seq = 0; self.max_seq = -1; self.cum = [0.0]; self.units = []
            return
        self.min_seq = min(self.seqs); self.max_seq = max(self.seqs)
        size = self.max_seq - self.min_seq + 1
        units = [NEUTRAL] * size
        for i, p in enumerate(pts):
            units[p.seq - self.min_seq] = vals[i]
        self.units = units
        cum = [0.0]
        for u in units:
            cum.append(cum[-1] + u)
        self.cum = cum

    def cum_le(self, x):
        if self.n == 0 or x < self.min_seq:
            return 0.0
        i = min(int(x), self.max_seq) - self.min_seq
        return self.cum[i + 1]

    def vlost(self, safe_seq, crash_seq):
        if safe_seq is None:
            return self.cum_le(crash_seq)
        return self.cum_le(crash_seq) - self.cum_le(safe_seq)


# ---------- independent exact-C DP over value-loss ----------
def dp_cover(step_cum, ew, n, C, d):
    """max sum_j ew[j]*1[step_cum[j]-base<=d]; exactly min(C,n) points.
    step_cum[j] = cumulative value through step j (0-based). base for segment
    starting after idx a-1 is step_cum[a-1] (a==0 -> 0)."""
    if n == 0:
        return 0.0, []
    ceff = min(int(C), n)
    if ceff <= 0:
        return float(sum(ew[j] for j in range(n) if step_cum[j] <= d)), []
    # cov[a][b]: coverage of steps a..b-1 with last checkpoint at a-1
    cov = [[0.0] * (n + 1) for _ in range(n + 1)]
    for a in range(n + 1):
        base = 0.0 if a == 0 else step_cum[a - 1]
        run = 0.0
        for b in range(a + 1, n + 1):
            j = b - 1
            if step_cum[j] - base <= d:
                run += float(ew[j])
            cov[a][b] = run
    NEG = -1e18
    f = [[NEG] * (n + 1) for _ in range(ceff + 1)]
    par = [[-1] * (n + 1) for _ in range(ceff + 1)]
    for b in range(1, n + 1):
        f[1][b] = cov[0][b]
    for m in range(2, ceff + 1):
        for b in range(m, n + 1):
            bv = NEG; ba = -1
            for a in range(m - 1, b):
                v = f[m - 1][a] + cov[a][b]
                if v > bv:
                    bv = v; ba = a
            f[m][b] = bv; par[m][b] = ba
    best = NEG; bestb = -1
    for b in range(ceff, n + 1):
        v = f[ceff][b] + cov[b][n]
        if v > best:
            best = v; bestb = b
    sel = []; m = ceff; b = bestb
    while m >= 1:
        sel.append(b - 1)
        if m == 1:
            break
        b = par[m][b]; m -= 1
    return float(best), sorted(sel)


def brute_cover(step_cum, ew, n, C, d):
    ceff = min(int(C), n)
    best = -1.0; bestsel = []
    for r in range(ceff + 1):
        for comb in itertools.combinations(range(n), r):
            base = 0.0
            tot = 0.0
            sel_sorted = sorted(comb)
            for j in range(n):
                prev = None
                for c in sel_sorted:
                    if c < j:
                        prev = c
                b = 0.0 if prev is None else step_cum[prev]
                if step_cum[j] - b <= d:
                    tot += float(ew[j])
            if tot > best:
                best = tot; bestsel = sel_sorted
    return float(best), bestsel


# ---------- q-weighted placement (rank q*v, pre-step, top-up to C) ----------
def place_qv(feats, qvals, vvals, C):
    by_win = {}
    for i, f in enumerate(feats):
        by_win.setdefault(f.window_index, []).append(i)
    for wi in by_win:
        by_win[wi].sort(key=lambda i: feats[i].seq)
    rank = sorted(range(len(feats)), key=lambda i: (float(qvals[i]) * float(vvals[i]), -feats[i].window_index, -feats[i].seq), reverse=True)
    chosen = {}
    for i in rank:
        f = feats[i]; win = by_win[f.window_index]; pos = win.index(i)
        tgt = feats[win[max(0, pos - 1)]]
        chosen.setdefault((tgt.window_index, tgt.seq), tgt)
        if len(chosen) >= C:
            return list(chosen.values())
    for i in rank:
        f = feats[i]; chosen.setdefault((f.window_index, f.seq), f)
        if len(chosen) >= C:
            break
    return list(chosen.values())


def wilson_lb(k, n, z=1.6448536269514722):
    if n <= 0: return 0.0
    p = k / n; den = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return max(0.0, (centre - margin) / den)


def pearson(a, b):
    n = len(a)
    ma = sum(a) / n; mb = sum(b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return cov / (sa * sb) if sa > 0 and sb > 0 else float("nan")


def main():
    res = {"experiment": "W50 group independent recompute", "t0": T0}
    with Watchdog(120):
        # ---- load + qhat (deployed estimator) ----
        calib = trace_source.load_w15_pooled(BASE, arm="S2")
        model, _ = EB.fit_calibration(calib, "W15S2")
        ds3 = trace_source.load_w40b(BASE, "S3")
        ds2 = trace_source.load_w40b(BASE, "S2k3")

        sess = {}
        for sid, s in sorted(ds3.sessions.items()):
            feats = s.features()
            if not feats:
                continue
            q = EB.predict_session_q(model, feats, "W40bS3")
            sess[sid] = {"feats": feats, "q": q, "sp": s.all_points()}

        # ---- A) REPRO q_weighted v=const (event P(L<=1)), S3 rc high k1 d1 ----
        def event_p(mode, tier, k, d, varm, strat, seeds=60):
            num = 0; den = 0
            for sid, info in sess.items():
                feats = info["feats"]; q = info["q"]
                veng = VEng(info["sp"], "const" if varm == "const" else varm)
                vvals = [veng.units[f.seq - veng.min_seq] for f in feats]
                C = EB.budget_count(feats, k)
                if strat == "q_weighted":
                    safe = place_qv(feats, q, (vvals if varm != "const" else [1.0] * len(feats)), C)
                    safe_seqs = sorted({f.seq for f in safe})
                elif strat == "uniform":
                    # average expectation: use deterministic ensemble of placement seeds
                    safe_seqs_list = [sorted({f.seq for f in crash_model.place_uniform(feats, k, seed * 1000 + 17)}) for seed in range(seeds)]
                    safe_seqs = None
                else:
                    raise ValueError(strat)
                for seed in range(seeds):
                    cs = crash_model.generate_crashes(feats, mode, tier, seed)
                    for f in cs.y_phys:
                        if strat == "uniform":
                            ss = safe_seqs_list[seed % len(safe_seqs_list)]
                        else:
                            ss = safe_seqs
                        import bisect
                        idx = bisect.bisect_left(ss, f.seq) - 1
                        safe_seq = ss[idx] if idx >= 0 else None
                        v = veng.vlost(safe_seq, f.seq)
                        den += 1
                        if v <= d:
                            num += 1
            return (num / den if den else 0.0), den

        repro_qw, n_qw = event_p("risk_conditioned", "high", 1, 1, "const", "q_weighted")
        # uniform reference for sanity
        res["A_repro_qweighted_const_S3_high_k1_d1"] = {
            "event_P_le_1": round(repro_qw, 4), "n": n_qw,
            "ref_W48": 0.5302, "delta": round(repro_qw - 0.5302, 4),
            "within_tol_0.02": bool(abs(repro_qw - 0.5302) <= 0.02)}

        # ---- B) budget counts S3 ----
        bud = {}
        for k in (1, 2, 3, 4):
            uni = sum(EB.budget_count(info["feats"], k) for info in sess.values())
            bud["k%d" % k] = {"uniform_C": uni}
        # value/full/spacing all forced exactly C by DP -> same by construction; assert q_weighted too
        qw_counts = {}
        for k in (1, 2, 3, 4):
            tot = 0
            for info in sess.values():
                C = EB.budget_count(info["feats"], k)
                veng = VEng(info["sp"], "bytes")
                vvals = [veng.units[f.seq - veng.min_seq] for f in info["feats"]]
                safe = place_qv(info["feats"], info["q"], vvals, C)
                tot += len(safe)
            qw_counts["k%d" % k] = tot
        res["B_budget"] = {"S3_uniform_C": {k: v["uniform_C"] for k, v in bud.items()},
                           "S3_qweighted_C": qw_counts,
                           "all_equal": all(qw_counts[k] == bud[k]["uniform_C"] for k in bud)}

        # ---- C) Cov ----
        # pooled Pearson(qhat, v=bytes) on S3 medium
        qv = []
        for sid, info in sess.items():
            veng = VEng(info["sp"], "bytes")
            for i, f in enumerate(info["feats"]):
                qv.append((float(info["q"][i]), veng.units[f.seq - veng.min_seq]))
        pooled_pearson = pearson([a for a, b in qv], [b for a, b in qv])
        # true hazard per-session Pearson(h,v) high
        per_hv = {}
        for sid, info in sess.items():
            veng = VEng(info["sp"], "bytes")
            h = [crash_model.hazard(f, "high") for f in info["feats"]]
            v = [veng.units[f.seq - veng.min_seq] for f in info["feats"]]
            per_hv[sid] = round(pearson(h, v), 3)
        res["C_cov"] = {"S3_pooled_pearson_qhat_bytes": round(pooled_pearson, 4),
                        "S3_per_session_pearson_hazard_bytes_high": per_hv}

        # ---- D) key cell S3 rc high k1 d1 per v-arm: sU/sQ/value/full/spacing/H ----
        def step_cov_and_headroom(varm, tier, k, d):
            """returns per-arm sU (step-uniform) and sQ (q-weighted) coverages,
            Delta_clean(sQ)=full_sQ-value_sQ, headroom H."""
            agg = {"value_sU": [0.0, 0.0], "value_sQ": [0.0, 0.0], "full_sQ": [0.0, 0.0],
                   "spacing_sU": [0.0, 0.0], "H": 0.0, "sumq": 0.0}
            for sid, info in sess.items():
                feats = info["feats"]; q = [crash_model.hazard(f, tier) for f in feats]
                veng = VEng(info["sp"], varm)
                step_cum = [veng.cum_le(f.seq) for f in feats]  # cumulative from min_seq through step
                # careful: cum_le returns value from min_seq..seq; but DP base must be
                # cumulative through step index; since neutral fill and all recorded
                # steps are within [min,max], cum_le(seq) is cumulative incl this step.
                n = len(feats); C = EB.budget_count(feats, k)
                # value-oracle: ew=1, value metric = v (step_cum)
                _, sel_v = dp_cover(step_cum, [1.0] * n, n, C, d)
                # spacing: ew=1, value metric = distance (seq-seq)
                #   distance cumulative = seq index units: step_cum_dist[j]=j+1 relative? use seq-based
                step_cum_dist = [veng.seqs[j] - veng.min_seq + 1 for j in range(n)]
                _, sel_s = dp_cover(step_cum_dist, [1.0] * n, n, C, d)
                # full-oracle: ew=q, value metric = v
                _, sel_f = dp_cover(step_cum, q, n, C, d)
                # evaluate sU / sQ for a selection
                def eval_sel(sel, weight_by_q):
                    num = 0.0; denu = 0.0; denq = 0.0
                    sel_seqs = sorted({feats[j].seq for j in sel})
                    import bisect
                    for j in range(n):
                        idx = bisect.bisect_left(sel_seqs, feats[j].seq) - 1
                        safe = sel_seqs[idx] if idx >= 0 else None
                        V = veng.vlost(safe, feats[j].seq)
                        cov = 1.0 if V <= d else 0.0
                        denu += 1.0
                        denq += q[j]
                        if weight_by_q:
                            num += q[j] * cov
                        else:
                            num += cov
                    return num, denu, denq
                nv, du, dq = eval_sel(sel_v, weight_by_q=False)  # value sU
                nvq, _, _ = eval_sel(sel_v, weight_by_q=True)
                nfq, _, _ = eval_sel(sel_f, weight_by_q=True)
                ns, dsu, _ = eval_sel(sel_s, weight_by_q=False)
                agg["value_sU"][0] += nv; agg["value_sU"][1] += du
                agg["value_sQ"][0] += nvq; agg["value_sQ"][1] += dq
                agg["full_sQ"][0] += nfq; agg["full_sQ"][1] += dq
                agg["spacing_sU"][0] += ns; agg["spacing_sU"][1] += dsu
                # headroom H: q-mass on recorded steps {v_j<=d and not covered by
                # value-oracle}. Map by SEQ to avoid any feats/veng positional drift.
                v_by_seq = {}
                for j in range(n):
                    v_by_seq[veng.seqs[j]] = veng.step_v[j]
                sel_seqs = sorted({feats[j].seq for j in sel_v})
                import bisect
                for j in range(n):
                    idx = bisect.bisect_left(sel_seqs, feats[j].seq) - 1
                    safe = sel_seqs[idx] if idx >= 0 else None
                    V = veng.vlost(safe, feats[j].seq)
                    vj = v_by_seq.get(feats[j].seq, NEUTRAL)
                    if vj <= d and V > d:
                        agg["H"] += q[j]
                    agg["sumq"] += q[j]
            value_sU = agg["value_sU"][0] / agg["value_sU"][1]
            value_sQ = agg["value_sQ"][0] / agg["value_sQ"][1]
            full_sQ = agg["full_sQ"][0] / agg["full_sQ"][1]
            spacing_sU = agg["spacing_sU"][0] / agg["spacing_sU"][1]
            H = agg["H"] / agg["sumq"] if agg["sumq"] else 0.0
            return {"value_sU": round(value_sU, 4), "value_sQ": round(value_sQ, 4),
                    "full_sQ": round(full_sQ, 4), "spacing_sU": round(spacing_sU, 4),
                    "Delta_clean_sQ_pp": round((full_sQ - value_sQ) * 100, 2),
                    "H_pp": round(H * 100, 2)}

        def resid_check(varm, tier, k, d):
            """Independent Delta_resid (caliber R): v-informed prior qhat=E[q|v]
            via per-session deg-3 poly fit of true hazard on v; DP with ew=qhat.
            Delta_resid = full_sQ - vinformed_sQ."""
            agg_v = [0.0, 0.0]; agg_f = [0.0, 0.0]
            for sid, info in sess.items():
                feats = info["feats"]; q = [crash_model.hazard(f, tier) for f in feats]
                veng = VEng(info["sp"], varm)
                step_cum = [veng.cum_le(f.seq) for f in feats]
                vv = [veng.cum_le(f.seq) - veng.cum_le(f.seq - 1) for f in feats]
                n = len(feats); C = EB.budget_count(feats, k)
                # least-squares deg<=3 poly of q ~ v (normal equations, tiny)
                deg = min(3, n - 1)
                A = [[vv[i] ** p for p in range(deg + 1)] for i in range(n)]
                # solve (A^T A) c = A^T q  via simple gaussian elimination
                m = deg + 1
                AtA = [[sum(A[r][i] * A[r][j] for r in range(n)) for j in range(m)] for i in range(m)]
                Atq = [sum(A[r][i] * q[r] for r in range(n)) for i in range(m)]
                # gaussian elim
                for c in range(m):
                    piv = max(range(c, m), key=lambda r: abs(AtA[r][c]))
                    if abs(AtA[piv][c]) < 1e-12:
                        continue
                    AtA[c], AtA[piv] = AtA[piv], AtA[c]; Atq[c], Atq[piv] = Atq[piv], Atq[c]
                    pv = AtA[c][c]
                    for j in range(c, m):
                        AtA[c][j] /= pv
                    Atq[c] /= pv
                    for r in range(m):
                        if r != c and AtA[r][c] != 0:
                            f_ = AtA[r][c]
                            for j in range(c, m):
                                AtA[r][j] -= f_ * AtA[c][j]
                            Atq[r] -= f_ * Atq[c]
                coef = Atq
                qhat = [sum(coef[p] * vv[i] ** p for p in range(m)) for i in range(n)]
                _, sel_f = dp_cover(step_cum, q, n, C, d)
                _, sel_vi = dp_cover(step_cum, qhat, n, C, d)

                def sQ(sel):
                    sel_seqs = sorted({feats[j].seq for j in sel}); num = 0.0; den = 0.0
                    import bisect as _b
                    for j in range(n):
                        idx = _b.bisect_left(sel_seqs, feats[j].seq) - 1
                        safe = sel_seqs[idx] if idx >= 0 else None
                        V = veng.vlost(safe, feats[j].seq)
                        den += q[j]
                        if V <= d:
                            num += q[j]
                    return num, den
                nf, df = sQ(sel_f); nv2, dv2 = sQ(sel_vi)
                agg_f[0] += nf; agg_f[1] += df; agg_v[0] += nv2; agg_v[1] += dv2
            full_sQ = agg_f[0] / agg_f[1]; vi_sQ = agg_v[0] / agg_v[1]
            return {"full_sQ": round(full_sQ, 4), "vinformed_sQ": round(vi_sQ, 4),
                    "Delta_resid_sQ_pp": round((full_sQ - vi_sQ) * 100, 2)}

        dcell = {}
        for varm in ("const", "bytes", "graded"):
            r = step_cov_and_headroom(varm, "high", 1, 1)
            r.update(resid_check(varm, "high", 1, 1))
            dcell[varm] = r
        res["D_key_cell_S3_rc_high_k1_d1"] = dcell

        # ---- E) DP vs brute (tiny synthetic) ----
        import random
        rng = random.Random(20261127)
        n = 6
        step_cum = []; acc = 0.0
        for _ in range(n):
            acc += rng.choice([0.8, 1.0, 1.5, 2.2]); step_cum.append(acc)
        ew = [rng.uniform(0.2, 1.0) for _ in range(n)]
        dpv, dpsel = dp_cover(step_cum, ew, n, 2, 3)
        bfv, bfsel = brute_cover(step_cum, ew, n, 2, 3)
        res["E_dp_vs_brute"] = {"dp": dpv, "brute": bfv, "abs_diff": abs(dpv - bfv),
                                "match": bool(abs(dpv - bfv) < 1e-9)}

        res["elapsed_s"] = round(time.monotonic() - T0, 3)
        res["wall_ok"] = True
    with open(os.path.join(OUT, "verify_w50.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
