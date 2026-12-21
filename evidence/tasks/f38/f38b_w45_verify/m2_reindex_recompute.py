# -*- coding: utf-8 -*-
"""W48 / M2 独立只读复算：断档（window_index gap）修掉后重算旧 coverage@loss 度量。

只读消费既有证据（pooled_windows.jsonl + 各 case/step_trace.jsonl），不跑 bench、
不注入、不起进程/端口、不碰核桥/Cherry、不改夹具/契约/阈值/产品代码。

复算口径逐字镜像 consistency.py / consistency_snapshot.py：
  - canvas = decision_event=='tool_event'  (w31_density.py:41; consistency.py:3007-3008)
  - S0    = 每窗 window_close=max(seq)     (w31_density.py:47)
  - first = 每窗 min(seq)
  - oracle= set(canvas)                    (w31_density.py:46)
  - _w16_ind / _w16_cov / _w16_wilson       (consistency_snapshot.py:2891-2922)
唯一改动：把 (sid, window_index) 的 window_index 换成「本会话有写步的窗」的连续序号 1..W
（重索引/断档折算），其余 metric 逐字不动。

三值纪律：本脚本只算数，不宣称闭合；所有数值即算即打印，含原始口径自检。
"""
import json
import os
import math
import random

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
POOL = os.path.join(ROOT, "test_reports/f38/f38b_w15_calib_20261125T101155Z",
                    "pooled_windows.jsonl")

DSE = (1, 2, 5, 10)
ADSE = (0, 1, 2, 5, 10)
B_MC = 300          # >= 200 resamples
SEED_BASE = 20261127


# ---------------- metric (verbatim mirror of snapshot) ----------------
def _wilson_lb(k, n, z=1.96):
    if n == 0:
        return 0.0
    phat = k / n
    denom = 1 + z * z / n
    centre = phat + z * z / (2 * n)
    margin = z * math.sqrt((phat * (1 - phat) + z * z / (4 * n)) / n)
    return max(0.0, (centre - margin) / denom)


def _wilson_ub(k, n, z=1.96):
    if n == 0:
        return 1.0
    phat = k / n
    denom = 1 + z * z / n
    centre = phat + z * z / (2 * n)
    margin = z * math.sqrt((phat * (1 - phat) + z * z / (4 * n)) / n)
    return min(1.0, (centre + margin) / denom)


def _ind(safe, dis, d):
    """Per-disaster covered indicator. pts = (sid, w_used, seq)."""
    out = []
    for (sid, wi, seq) in dis:
        f = False
        for (s2, w2, q2) in safe:
            if s2 != sid:
                continue
            if not ((w2, q2) < (wi, seq)):
                continue
            dw = 0 if w2 == wi else (wi - w2)
            if dw <= d:
                f = True
                break
        out.append(1 if f else 0)
    return out


def _cov(safe, dis, d):
    ind = _ind(safe, dis, d)
    k, n = sum(ind), len(ind)
    return k, n, (k / n if n else 0.0), _wilson_lb(k, n), _wilson_ub(k, n)


# ---------------- raw data / canvas ----------------
def build_canvas():
    pool = [json.loads(l) for l in open(POOL, encoding="utf-8") if l.strip()]
    cache = {}

    def steps(sr, case):
        k = (sr, case)
        if k not in cache:
            p = os.path.join(ROOT, "test_reports", "f38", sr, case, "step_trace.jsonl")
            cache[k] = ([json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
                        if os.path.isfile(p) else [])
        return cache[k]

    pts = []          # (sid, wi, seq, case)
    matched, missing = 0, []
    for w in pool:
        if w["arm"] != "S2":
            continue
        recs = steps(w["source_run"], w["case"])
        sel = [r for r in recs
               if r.get("session_id") == w["session"]
               and int(r.get("window_index", -1)) == int(w["window"])]
        if not sel:
            missing.append((w["session"], int(w["window"]), w["case"]))
            continue
        matched += 1
        for r in sel:
            if r.get("decision_event") == "tool_event":
                pts.append((r["session_id"], int(r["window_index"]),
                            int(r["step.seq"]), w["case"]))
    return pts, {"pool_s2_windows": sum(1 for w in pool if w["arm"] == "S2"),
                 "matched_windows": matched, "missing_windows": len(missing),
                 "missing_sample": missing[:8]}


def sessions_layout(pts):
    by = {}
    for (sid, wi, seq, _c) in pts:
        by.setdefault(sid, {}).setdefault(wi, []).append(seq)
    out = {}
    for sid, wins in by.items():
        ws = sorted(wins)
        out[sid] = {"windows": ws,
                    "n_points": sum(len(wins[w]) for w in ws),
                    "pts_per_window": {w: len(wins[w]) for w in ws}}
    return out


def case_mix(pts):
    d = {}
    for (_s, _w, _q, c) in pts:
        d[c] = d.get(c, 0) + 1
    return d


def build_reindex(pts):
    """per-session: data windows sorted -> consecutive rank 1..W. map[(sid,wi)]=rank."""
    by = {}
    for (sid, wi, seq, _c) in pts:
        by.setdefault(sid, set()).add(wi)
    mp = {}
    for sid, ws in by.items():
        for r, wi in enumerate(sorted(ws), start=1):
            mp[(sid, wi)] = r
    return mp


def remap(pts, mp):
    return [(sid, mp[(sid, wi)], seq) for (sid, wi, seq, _c) in pts]


def orig_coords(pts):
    return [(sid, wi, seq) for (sid, wi, seq, _c) in pts]


def window_seq(coord_pts):
    by = {}
    for (sid, wi, seq) in coord_pts:
        by.setdefault((sid, wi), set()).add(seq)
    return by


# ---------------- specific safe sets ----------------
def s0_safe(coord_pts):
    by = window_seq(coord_pts)
    return {(sid, wi, max(ss)) for (sid, wi), ss in by.items() if ss}


def first_safe(coord_pts):
    by = window_seq(coord_pts)
    return {(sid, wi, min(ss)) for (sid, wi), ss in by.items() if ss}


def oracle_safe(coord_pts):
    return set(coord_pts)


def random_safe(coord_pts, k, seed):
    rng = random.Random(seed)
    by = window_seq(coord_pts)
    safe = set()
    for (sid, wi), ss in by.items():
        sl = sorted(ss)
        for s in rng.sample(sl, min(k, len(sl))):
            safe.add((sid, wi, s))
    return safe


def mc_random(coord_pts, dis, k, seed_base, B=B_MC):
    """Monte-Carlo over B placements. Return per-d summary (mean k, point, Wilson LB/UB)."""
    by = window_seq(coord_pts)
    per_d = {d: [] for d in ADSE}
    for i in range(B):
        safe = random_safe(coord_pts, k, seed_base + i)
        for d in ADSE:
            kk, _n, _p, _lb, _ub = _cov(safe, dis, d)
            per_d[d].append(kk)
    res = {}
    for d in ADSE:
        ks = per_d[d]
        n = len(dis)
        mean_k = sum(ks) / len(ks)
        p = mean_k / n if n else 0.0
        res[d] = {"mean_k": mean_k, "n": n, "point": p,
                  "wilson_lb": _wilson_lb(mean_k, n), "wilson_ub": _wilson_ub(mean_k, n),
                  "min_k": min(ks), "max_k": max(ks)}
    return res


# ---------------- report helpers ----------------
def cov_table(safe, dis):
    return {d: _cov(safe, dis, d) for d in ADSE}


def fmt(k, n, p, lb):
    return "%.4f [LB %.4f] (%d/%d)" % (p, lb, k, n)


def block_all(pts, label):
    """Return dict with original + reindexed numbers for one canvas."""
    mp = build_reindex(pts)
    oc = orig_coords(pts)
    rc = remap(pts, mp)
    out = {"label": label, "n": len(pts),
           "n_windows": len(set((s, w) for (s, w, _q) in oc)),
           "n_sessions": len(set(s for (s, _w, _q) in oc)),
           "oracle_mean_per_window": len(pts) / max(1, len(set((s, w) for (s, w, _q) in oc))),
           "reindex_map": {"%s|%d" % (s, w): r for (s, w), r in mp.items()},
           "orig": {}, "reindex": {}}

    for tag, coord, dis in (("orig", oc, oc), ("reindex", rc, rc)):
        out[tag]["S0"] = cov_table(s0_safe(coord), dis)
        out[tag]["first"] = cov_table(first_safe(coord), dis)
        out[tag]["oracle"] = cov_table(oracle_safe(coord), dis)

    # random: MC, both orig and reindex, k=1 and k=2 (same density as S0/first = 1)
    for tag, coord, dis in (("orig", oc, oc), ("reindex", rc, rc)):
        out[tag]["random_k1"] = mc_random(coord, dis, 1, SEED_BASE)
        out[tag]["random_k2"] = mc_random(coord, dis, 2, SEED_BASE)

    # W31 seed7 single-shot random@2 parity check (original only)
    r2 = random_safe(oc, 2, 7)
    out["W31_parity_random2_seed7_orig"] = {d: _cov(r2, oc, d) for d in ADSE}

    # density response: random k in {1,2,3,4,6}, both orig & reindex
    for tag, coord, dis in (("orig", oc, oc), ("reindex", rc, rc)):
        curve = {}
        for k in (1, 2, 3, 4, 6):
            m = mc_random(coord, dis, k, SEED_BASE)
            curve[k] = {"density_ratio_vs_oracle": k / out["oracle_mean_per_window"],
                        "d1": m[1], "d2": m[2]}
        out[tag]["density_response"] = curve

    # oracle d1 thresholds and need90/95 under reindex (k tiers 1,2,3,4,6)
    o1 = out["reindex"]["oracle"][1][2]
    for frac in (0.90, 0.95):
        thr = frac * o1
        hit = None
        for k in (1, 2, 3, 4, 6):
            if out["reindex"]["density_response"][k]["d1"]["point"] >= thr:
                hit = {"k": k, "point": out["reindex"]["density_response"][k]["d1"]["point"],
                       "density_ratio": out["reindex"]["density_response"][k]["density_ratio_vs_oracle"]}
                break
        out.setdefault("need", {})["reindex_%d" % int(frac * 100)] = {
            "threshold": thr, "hit": hit}
    o1o = out["orig"]["oracle"][1][2]
    for frac in (0.90, 0.95):
        thr = frac * o1o
        hit = None
        for k in (1, 2, 3, 4, 6):
            if out["orig"]["density_response"][k]["d1"]["point"] >= thr:
                hit = {"k": k, "point": out["orig"]["density_response"][k]["d1"]["point"],
                       "density_ratio": out["orig"]["density_response"][k]["density_ratio_vs_oracle"]}
                break
        out.setdefault("need", {})["orig_%d" % int(frac * 100)] = {
            "threshold": thr, "hit": hit}
    return out


def emit_block(b, p):
    p("")
    p("================ %s ================" % b["label"])
    p("n=%d  windows=%d  sessions=%d  oracle_mean/window=%.4f"
      % (b["n"], b["n_windows"], b["n_sessions"], b["oracle_mean_per_window"]))
    for tag, name in (("orig", "修正前（原 window_index）"), ("reindex", "修正后（连续重索引）")):
        p("")
        p("--- %s ---" % name)
        p("| placement | " + " | ".join("d=%d" % d for d in DSE) + " |")
        p("|---|---|---|---|---|")
        for arm, disp in (("S0", "S0 窗末(max)"), ("first", "窗内首写(min)"),
                          ("oracle", "oracle 满密度")):
            row = []
            for d in DSE:
                k, n, pt, lb, _ub = b[tag][arm][d]
                row.append(fmt(k, n, pt, lb))
            p("| %s | %s |" % (disp, " | ".join(row)))
        for arm, disp in (("random_k1", "窗内随机 k=1(MC%d)" % B_MC),
                          ("random_k2", "窗内随机 k=2(MC%d)" % B_MC)):
            row = []
            for d in DSE:
                m = b[tag][arm][d]
                row.append("%.4f [LB %.4f] (mean_k=%.3f/%d)"
                           % (m["point"], m["wilson_lb"], m["mean_k"], m["n"]))
            p("| %s | %s |" % (disp, " | ".join(row)))

    p("")
    p("--- W31 parity: random@2 seed7 (orig) ---")
    for d in DSE:
        k, n, pt, lb, _ub = b["W31_parity_random2_seed7_orig"][d]
        p("  d=%d: %s" % (d, fmt(k, n, pt, lb)))

    p("")
    p("--- density response (k/win -> density ratio vs oracle ; d1 / d2 point) ---")
    p("| k | ratio | ORIG d1 | REIDX d1 | ORIG d2 | REIDX d2 |")
    p("|---|---|---|---|---|---|")
    for k in (1, 2, 3, 4, 6):
        oc = b["orig"]["density_response"][k]
        rc = b["reindex"]["density_response"][k]
        p("| %d | %.3f | %.4f | %.4f | %.4f | %.4f |"
          % (k, rc["density_ratio_vs_oracle"],
             oc["d1"]["point"], rc["d1"]["point"],
             oc["d2"]["point"], rc["d2"]["point"]))

    p("")
    p("--- need 90%%/95%% of oracle@d1 (within k tiers 1,2,3,4,6) ---")
    for key in ("orig_90", "orig_95", "reindex_90", "reindex_95"):
        nfo = b["need"][key]
        p("  %s: thr=%.4f -> %s" % (key, nfo["threshold"], nfo["hit"]))


def main():
    pts, meta = build_canvas()
    mp = build_reindex(pts)
    lines = []
    p = lines.append

    p("# M2 reindex recompute (raw stdout)")
    p("meta=%s" % json.dumps(meta, ensure_ascii=False))
    p("n_canvas=%d  n_windows=%d  n_sessions=%d"
      % (len(pts), len(set((s, w) for (s, w, _q, _c) in pts)),
         len(set(s for (s, _w, _q, _c) in pts))))
    p("case_mix=%s" % json.dumps(case_mix(pts), ensure_ascii=False))
    lay = sessions_layout(pts)
    p("")
    p("## per-session layout (original window_index)")
    for sid in sorted(lay):
        d = lay[sid]
        gaps = [b - a for a, b in zip(d["windows"], d["windows"][1:])]
        p("  %s windows=%s points=%s gaps=%s"
          % (sid[-12:], d["windows"], d["pts_per_window"], gaps))
    p("")
    p("## reindex map (session|origWi -> rank)")
    for kk in sorted(mp, key=lambda t: (t[0], t[1])):
        p("  %s|%d -> %d" % (kk[0][-12:], kk[1], mp[kk]))

    allp = block_all(pts, "ALL (94 pts, incl s2k3)")
    dense = [r for r in pts if r[3].startswith("s2k1")]
    densp = block_all(dense, "DENSE-ONLY (s2k1*, excl s2k3)")

    emit_block(allp, p)
    emit_block(densp, p)

    p("")
    p("## s2k3 exclusion delta (reindexed d1/d2, and orig d1)")
    for d in DSE:
        ka, na, pa, la, _ = _cov(s0_safe(remap(pts, mp)), remap(pts, mp), d)
        _ = ka, na, pa, la
    for arm in ("S0", "first", "oracle"):
        p("  %s reindex d1: ALL %.4f vs DENSE %.4f"
          % (arm, allp["reindex"][arm][1][2], densp["reindex"][arm][1][2]))
    p("  random_k1 reindex d1: ALL %.4f vs DENSE %.4f"
      % (allp["reindex"]["random_k1"][1]["point"], densp["reindex"]["random_k1"][1]["point"]))

    text = "\n".join(lines)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
