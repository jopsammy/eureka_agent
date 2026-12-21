"""M2-c: rate-distortion frontier (sparse retention = lossy coding of the time axis)
and checkpoint value / optimal interval (storage side).

Rate  R = SA_extra (fraction of working set kept as history).
Distortion D = expected lost work (hours) at a recovery request = gap/2
            (D_worst = gap = RPO upper bound).

Two retention families on the same axes:
  A) uniform subsampling (keep every m-th checkpoint over horizon N): the
     R-D-optimal quantizer under a uniform age-prior of recovery requests.
  B) logarithmic thinning (M2-a near-dense/far-sparse, base=2): better under a
     recency prior; its operating points are the measured M2-a N=7/30/90 ones.

Calibrated on M2-a measured SA points. Deadline 120s. stdlib only.
"""
import json, os, math, time

T0 = time.time()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rd_checkpoint.json")
C = 24.0            # checkpoints/day = 1/hour (M2-a design parameter)
W_BYTES = 2.228e9   # working set (M2-a, dev-derived)
M2A = {7: (91, 0.00821), 30: (142, 0.01327), 90: (178, 0.01622), "all": (2160, 0.1588)}

# calibrate alpha = SA_fraction per kept checkpoint (least squares through origin)
xs = [M2A[7][0], M2A[30][0], M2A[90][0]]
ys = [M2A[7][1], M2A[30][1], M2A[90][1]]
ALPHA = sum(x*y for x, y in zip(xs, ys)) / sum(x*x for x in xs)

def kept_count_log(N, base):
    """M2-a rule: age<=1d keep all; in [b^k,b^(k+1)) keep every round(b^k)-th."""
    total = int(round(N * C)); keep = 0
    for j in range(total):
        age = j / C
        if age <= 1.0:
            keep += 1
        else:
            k = int(math.floor(math.log(age, base)))
            step = max(1, int(round(base ** k)))
            if j % step == 0:
                keep += 1
    return keep

def spacing_days(age, base):
    if age <= 1.0: return 1.0 / C
    k = int(math.floor(math.log(age, base)))
    return (base ** k) / C

def log_d(ages_h, base):
    """Expected lost work (h) under a given age prior (list of ages in hours)."""
    return sum(spacing_days(a/24.0, base) * 24.0 / 2.0 for a in ages_h) / len(ages_h)

def log_worst(N, base):
    return (base ** int(math.floor(math.log(N, base)))) / C * 24.0

def age_prior(N, kind):
    n = 3000
    ages = [(i + 0.5) * N * 24.0 / n for i in range(n)]
    if kind == "uniform":
        w = [1.0] * n
    else:
        tau = float(kind)              # recency prior exp(-age/tau), tau in hours
        w = [math.exp(-a / tau) for a in ages]
    s = sum(w)
    return ages, [x / s for x in w]

def weighted_d(ages, w, gap_fn):
    return sum(wi * gap_fn(a) for a, wi in zip(ages, w))

out = {"leaf": "M2-c", "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
       "params": {"C_per_day": C, "working_set_bytes": W_BYTES,
                  "alpha_SA_per_kept": ALPHA,
                  "alpha_units": "SA_fraction per kept checkpoint"},
       "retention_reproduction": {}, "rd_frontier_uniform": [], "marginal": [],
       "policy_compare": {}, "checkpoint_value": {}, "self_check": {}}

for N in (7, 30, 90):
    k = kept_count_log(N, 2.0)
    out["retention_reproduction"][f"N{N}"] = {
        "kept_model": k, "kept_m2a": M2A[N][0], "abs_diff": abs(k - M2A[N][0]),
        "SA_model": round(ALPHA*k, 6), "SA_m2a": M2A[N][1],
        "SA_rel_err": round(abs(ALPHA*k - M2A[N][1]) / M2A[N][1], 4)}
out["retention_reproduction"]["note"] = (
    "off-by-one (90/141/178 vs 91/142/178) = endpoint convention; diff <=1 (<1.1%), "
    "SA rel err <=2.5%")

# ---------- A) uniform-subsampling R-D frontier (horizon 90d) ----------
N0 = 90
TOTAL = int(N0 * C)
ms = [1, 2, 3, 4, 6, 8, 12, 16, 24, 48, 96, 192, 384, 768, 2160]
front = []
for m in ms:
    kept = int(math.ceil(TOTAL / m))
    D_exp = m / 2.0                       # hours (1 checkpoint = 1 hour)
    front.append({"m_cp": m, "spacing_h": m, "kept": kept,
                  "R_pct": round(ALPHA*kept*100, 4),
                  "D_exp_h": round(D_exp, 3), "D_worst_h": float(m)})
front.sort(key=lambda p: p["R_pct"])
out["rd_frontier_uniform"] = front
out["self_check"]["frontier_ge5"] = len(front) >= 5
out["self_check"]["R_monotone_increasing"] = all(
    front[i]["R_pct"] < front[i+1]["R_pct"] for i in range(len(front)-1))
out["self_check"]["D_monotone_decreasing"] = all(
    front[i]["D_exp_h"] > front[i+1]["D_exp_h"] for i in range(len(front)-1))

# marginal: hours of expected loss bought per +1% disk
marg = []
for i in range(len(front)-1):
    a, b = front[i], front[i+1]
    dR = b["R_pct"] - a["R_pct"]; dD = a["D_exp_h"] - b["D_exp_h"]
    marg.append({"R_from_pct": a["R_pct"], "R_to_pct": b["R_pct"],
                 "dR_pct": round(dR, 4), "dD_exp_h": round(dD, 4),
                 "hours_per_1pct_disk": round(dD/dR, 3)})
out["marginal"] = marg
out["self_check"]["marginal_nonincreasing"] = all(
    marg[i]["hours_per_1pct_disk"] >= marg[i+1]["hours_per_1pct_disk"] - 1e-6
    for i in range(len(marg)-1))
# collapse criterion (human-meaningful): adding 1% of the working set as history
# buys back less than 1 hour of recoverable time.
COLLAPSE_H_PER_PCT = 1.0
collapse = next((m for m in marg if m["hours_per_1pct_disk"] < COLLAPSE_H_PER_PCT), None)
out["marginal_collapse"] = collapse
out["marginal_collapse_criterion"] = "first step with < %.1f hour bought per +1%% disk" % COLLAPSE_H_PER_PCT
# how much disk the last doubling of temporal resolution would cost
a12 = next(p for p in front if p["m_cp"] == 12)
a1 = next(p for p in front if p["m_cp"] == 1)
out["hourly_dense_cost"] = {
    "from_spacing_h": 12, "to_spacing_h": 1,
    "dR_pct": round(a1["R_pct"] - a12["R_pct"], 4),
    "dD_exp_h": round(a12["D_exp_h"] - a1["D_exp_h"], 4),
    "hours_per_1pct_disk": round((a12["D_exp_h"] - a1["D_exp_h"]) / (a1["R_pct"] - a12["R_pct"]), 4)}

# ---------- B) policy comparison under different age priors ----------
policies = []
for m in (48, 24, 12, 8, 4, 2):
    kept = int(math.ceil(TOTAL / m))
    policies.append(("uniform_m%d" % m, kept, lambda a, m=m: m,
                     lambda a, m=m: m/2.0))
for N, base in ((7, 2.0), (30, 2.0), (90, 2.0)):
    kept = kept_count_log(N, base)
    policies.append(("log_N%d" % N, kept,
                     lambda a, N=N, b=base: (spacing_days(a/24.0, b) * 24.0) if a <= N*24 else None,
                     lambda a, N=N, b=base: spacing_days(a/24.0, b) * 24.0 / 2.0))
cmp_rows = []
for name, kept, gap_fn, d_fn in policies:
    row = {"policy": name, "kept": kept, "R_pct": round(ALPHA*kept*100, 4)}
    for prior in ("uniform", "24.0", "168.0"):   # tau = 1 day / 7 days
        ages, w = age_prior(N0, prior)
        # policies with a finite horizon only cover ages <= N*24; renormalize weight there
        pairs = [(a, wi) for a, wi in zip(ages, w) if gap_fn(a) is not None]
        s = sum(wi for _, wi in pairs)
        d = sum(wi * (gap_fn(a)/2.0) for a, wi in pairs) / s
        row[f"D_exp_h_{'uniform' if prior=='uniform' else 'tau'+prior+'h'}"] = round(d, 3)
    cmp_rows.append(row)
out["policy_compare"] = {"note": "R-D is prior-dependent: uniform wins on a uniform age prior; log-thinning wins when recovery requests concentrate on recent ages",
                         "rows": cmp_rows}

# ---------- checkpoint value / optimal interval (storage side) ----------
def E_min_Pareto(T, xm, a):
    if T <= xm: return T
    return xm + (xm**a) * (T**(1-a) - xm**(1-a)) / (1 - a)

def E_min_exp(T, mean):
    return mean * (1 - math.exp(-T / mean))

def cost_per_day(T, lam, c_lost, t_cp, c_cpu, s_fixed, p_disk_day, dist):
    E = E_min_Pareto(T, 3600.0, 1.2) if dist == "pareto" else E_min_exp(T, 3*3600.0)
    n_cp = 86400.0 / T
    lost = lam * (E/3600.0) * c_lost
    cpu = n_cp * (t_cp/3600.0) * c_cpu
    disk = n_cp * s_fixed * p_disk_day
    return {"T_s": T, "expected_lost_work_h": round(E/3600.0, 4),
            "lost_hours_per_day": round(lam*E/3600.0, 6),
            "lost_cost_per_day": round(lost, 6), "cpu_cost_per_day": round(cpu, 6),
            "disk_cost_per_day": round(disk, 9), "total_cost_per_day": round(lost+cpu+disk, 6)}

lam, c_lost, t_cp, c_cpu = 0.1, 10.0, 0.0216, 0.05
s_fixed = 1024.0
p_disk_day = 0.05 / (1024**3) / 30.0
grid = [10, 30, 60, 300, 1800, 3600]
table = [cost_per_day(T, lam, c_lost, t_cp, c_cpu, s_fixed, p_disk_day, "pareto") for T in grid]
base_1h = cost_per_day(3600, lam, c_lost, t_cp, c_cpu, s_fixed, p_disk_day, "pareto")
for row in table:
    row["value_vs_1h_per_day"] = round(base_1h["total_cost_per_day"] - row["total_cost_per_day"], 6)

best = None; T = 0.01
while T <= 7200:
    c = cost_per_day(T, lam, c_lost, t_cp, c_cpu, s_fixed, p_disk_day, "pareto")
    if best is None or c["total_cost_per_day"] < best["total_cost_per_day"]:
        best = c
    T *= 1.01
sens = {}
for l in (0.03, 0.1, 0.5, 1.0):
    for cl in (10.0, 100.0):
        bb = None; TT = 0.01
        while TT <= 7200:
            cc = cost_per_day(TT, l, cl, t_cp, c_cpu, s_fixed, p_disk_day, "pareto")
            if bb is None or cc["total_cost_per_day"] < bb["total_cost_per_day"]:
                bb = cc
            TT *= 1.01
        sens[f"lam{l}_clost{int(cl)}"] = round(bb["T_s"], 3)
out["checkpoint_value"] = {
    "model": "min_T [ lambda*E[min(W,T)]*c_lost + (86400/T)*(t_cp*c_cpu + s_fixed*p_disk) ]",
    "loss_dist": "W ~ Pareto(xm=3600s, alpha=1.2) heavy tail (B24 clusters)",
    "params": {"lambda_per_day": lam, "c_lost_per_work_hour": c_lost,
               "t_cp_s": t_cp, "c_cpu_per_hour": c_cpu,
               "s_fixed_bytes_per_cp": s_fixed, "p_disk_per_byte_day": p_disk_day},
    "table": table, "T_star_s": round(best["T_s"], 3),
    "T_star_cost_per_day": best["total_cost_per_day"],
    "baseline_1h_cost_per_day": base_1h["total_cost_per_day"],
    "sens_T_star_s": sens}
out["storage_invariance"] = {
    "changes_per_day": C * 6.86,
    "stored_change_bytes_per_day": C * 6.86 * (9.02 + 14.83) * 1024,
    "note": "delta+CAS stores each change once; cadence (T) does not change total stored bytes, only per-checkpoint fixed overhead 1/T"}

out["elapsed_s"] = round(time.time() - T0, 3)
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("OK", OUT, "elapsed", out["elapsed_s"], "alpha", ALPHA)
print("repro", {k: (v.get("kept_model"), v.get("kept_m2a")) for k, v in out["retention_reproduction"].items() if isinstance(v, dict)})
print("marginal collapse", out["marginal_collapse"])
print("T*", out["checkpoint_value"]["T_star_s"])
