#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
INDEPENDENT verification of W65 / F1 signal-tier key numbers.
Self-written: AUC (Mann-Whitney ranks), Brier, ECE (uniform bins), forward slope,
sparsity, and budget/structural dominance replay.
Reads ONLY: the W65 analysis artifacts + the opencode sqlite DB (read-only).
Does NOT import any cui.f1 evaluation/calibration/signal_tier/budget function.
Writes: indep_verify.json next to this script.
"""
import os, json, math, sqlite3, sys, time
from collections import defaultdict, Counter

BASE = os.path.dirname(os.path.abspath(__file__))
ANA = os.path.join(BASE, "analysis")
DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")

def load_json(name):
    with open(os.path.join(ANA, name), "r", encoding="utf-8") as f:
        return json.load(f)

def load_jsonl(name):
    rows = []
    with open(os.path.join(ANA, name), "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows

# ---------------- self-written metrics ----------------
def auc_mw(p, y):
    """AUC via Mann-Whitney U with average ranks for ties."""
    n = len(p)
    order = sorted(range(n), key=lambda i: p[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and p[order[j + 1]] == p[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0  # 1-based average rank
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    n_pos = sum(1 for v in y if v == 1)
    n_neg = n - n_pos
    if n_pos == 0 or n_neg == 0:
        return float("nan")
    sum_ranks_pos = sum(ranks[i] for i in range(n) if y[i] == 1)
    u = sum_ranks_pos - n_pos * (n_pos + 1) / 2.0
    return u / (n_pos * n_neg)

def brier(p, y):
    return sum((pi - yi) ** 2 for pi, yi in zip(p, y)) / len(p)

def ece_uniform(p, y, nbins=10):
    bins = [[] for _ in range(nbins)]
    for pi, yi in zip(p, y):
        b = int(pi * nbins)
        if b >= nbins:
            b = nbins - 1
        bins[b].append((pi, yi))
    N = len(p)
    ece = 0.0
    seen = 0
    for b in bins:
        if not b:
            continue
        seen += 1
        mp = sum(x[0] for x in b) / len(b)
        my = sum(x[1] for x in b) / len(b)
        ece += (len(b) / N) * abs(my - mp)
    return ece, seen

def slope(p, y):
    n = len(p)
    mp = sum(p) / n
    my = sum(y) / n
    cov = sum((p[i] - mp) * (y[i] - my) for i in range(n)) / n
    var = sum((p[i] - mp) ** 2 for i in range(n)) / n
    return cov / var if var > 0 else float("nan")

def summarize(p, y, nbins=10):
    ece, seen = ece_uniform(p, y, nbins)
    return {
        "n": len(p),
        "auc": auc_mw(p, y),
        "brier": brier(p, y),
        "ece_%dbin" % nbins: ece,
        "n_buckets_seen_%dbin" % nbins: seen,
        "forward_slope": slope(p, y),
        "E_p": sum(p) / len(p),
        "pos_rate": sum(y) / len(y),
    }

result = {"meta": {"script": "indep_verify_w65.py", "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "db": DB, "note": "self-written metrics; no cui.f1 imports"}}

# ============================================================
# 1. Tier-1 (W_win) metrics
# ============================================================
print("[1] Tier-1 W_win metrics ...")
t1 = load_jsonl("val_predictions_tier1_wwin.jsonl")
p1 = [r["p"] for r in t1]
y1 = [r["y_tier1"] for r in t1]
mine_t1 = summarize(p1, y1, 10)
mine_t1_50 = summarize(p1, y1, 50)
ev = load_json("eval_by_window.json")["W_win"]["labels"]["tier1"]

def cmp(a, b, tol):
    return {"mine": a, "audited": b, "diff": (a - b) if (a is not None and b is not None) else None, "within_tol": abs(a - b) <= tol if (a is not None and b is not None) else None}

result["item1_tier1_wwin"] = {
    "audited(eval_by_window.W_win.tier1)": {
        "auc": ev["auc"], "ece": ev["ece"], "brier": ev["brier"],
        "forward_slope": ev["forward_slope"], "E_p": ev["E_p"], "pos_rate_val": ev["pos_rate_val"],
        "n_val": ev["n_val"], "n_buckets_seen": ev["n_buckets_seen"]},
    "mine_10bin": mine_t1,
    "mine_50bin": mine_t1_50,
    "comparison_10bin": {
        "auc": cmp(mine_t1["auc"], ev["auc"], 0.005),
        "brier": cmp(mine_t1["brier"], ev["brier"], 0.005),
        "ece": cmp(mine_t1["ece_10bin"], ev["ece"], 0.005),
        "forward_slope": cmp(mine_t1["forward_slope"], ev["forward_slope"], 0.01),
        "E_p": cmp(mine_t1["E_p"], ev["E_p"], 0.002),
        "pos_rate": cmp(mine_t1["pos_rate"], ev["pos_rate_val"], 0.002),
    },
}

# ============================================================
# 2. Union replay vs W_win.union + W63 report
# ============================================================
print("[2] Union replay ...")
un = load_jsonl("val_predictions_union_wwin.jsonl")
pu = [r["p"] for r in un]
yu = [r["y_union"] for r in un]
mine_u = summarize(pu, yu, 10)
mine_u_50 = summarize(pu, yu, 50)
evu = load_json("eval_by_window.json")["W_win"]["labels"]["union"]
W63 = {"auc": 0.6428, "brier": 0.2261, "ece": 0.0188, "forward_slope": 1.124, "E_p": 0.4760, "pos_rate": 0.4636}
result["item2_union_wwin"] = {
    "audited(eval_by_window.W_win.union)": {
        "auc": evu["auc"], "ece": evu["ece"], "brier": evu["brier"],
        "forward_slope": evu["forward_slope"], "E_p": evu["E_p"], "pos_rate_val": evu["pos_rate_val"]},
    "mine_10bin": mine_u,
    "mine_50bin": mine_u_50,
    "vs_eval_by_window_10bin": {
        "auc": cmp(mine_u["auc"], evu["auc"], 0.005),
        "brier": cmp(mine_u["brier"], evu["brier"], 0.005),
        "ece": cmp(mine_u["ece_10bin"], evu["ece"], 0.005),
        "forward_slope": cmp(mine_u["forward_slope"], evu["forward_slope"], 0.01),
        "E_p": cmp(mine_u["E_p"], evu["E_p"], 0.002),
        "pos_rate": cmp(mine_u["pos_rate"], evu["pos_rate_val"], 0.002),
    },
    "vs_W63_report_10bin(within_0.01)": {
        k: {"mine": mine_u[("ece_10bin" if k == "ece" else k)], "w63": v,
            "abs_diff": abs(mine_u[("ece_10bin" if k == "ece" else k)] - v),
            "reproduced(<0.01)": abs(mine_u[("ece_10bin" if k == "ece" else k)] - v) < 0.01}
        for k, v in W63.items()
    },
}

# ============================================================
# 3. Signal event counts directly from DB (read-only)
# ============================================================
print("[3] DB signal event counts (read-only)...")
c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)

def jloads(s):
    try:
        return json.loads(s)
    except Exception:
        return None

# --- tool parts ---
S2 = 0; S3_all_err = 0; S6 = 0
sess_s2 = set(); sess_s6 = set(); sess_s3 = set()
total_tool_parts = 0
total_err_status = 0
cur = c.execute("SELECT session_id, data FROM part")
for sid, data in cur:
    d = jloads(data)
    if not d or d.get("type") != "tool":
        continue
    total_tool_parts += 1
    st = d.get("state") or {}
    status = st.get("status")
    md = st.get("metadata") or {}
    err = st.get("error")
    inp = st.get("input") or {}
    if status != "error":
        ex = md.get("exit") if isinstance(md, dict) else None
        if ex is not None and ex != 0:
            S2 += 1
            sess_s2.add(sid)
    else:
        total_err_status += 1
        is_s6 = False
        if isinstance(err, str) and ("rule which prevents" in err):
            cmd = inp.get("command")
            if isinstance(cmd, str) and ("public" in cmd.lower()):
                is_s6 = True
        if is_s6:
            S6 += 1
            sess_s6.add(sid)
        else:
            sess_s3.add(sid)

S3 = total_err_status - S6  # error status excluding S6

# --- message aborts (raw) ---
S5_raw = 0
abort_msg_ids = []
cur = c.execute("SELECT id, data FROM message")
for mid, data in cur:
    d = jloads(data)
    if not d:
        continue
    err = d.get("error")
    if isinstance(err, dict) and err.get("name") == "MessageAbortedError":
        S5_raw += 1
        abort_msg_ids.append(mid)

# --- abort alignment analysis ---
# count parts per message_id (only for abort messages, via SQL IN chunks)
from collections import Counter as _C
part_per_msg = _C()
abort_set = set(abort_msg_ids)
# scan all parts once
cur = c.execute("SELECT message_id FROM part")
for (mid,) in cur:
    part_per_msg[mid] += 1

abort_with_part = sum(1 for mid in abort_msg_ids if part_per_msg.get(mid, 0) > 0)
abort_without_part = len(abort_msg_ids) - abort_with_part
sess_all = set(r[0] for r in c.execute("SELECT DISTINCT session_id FROM part"))
# abort sessions
abort_msg_sess = {}
cur = c.execute("SELECT id, session_id FROM message")
msgid_to_sess = {mid: sid for mid, sid in cur}
abort_sessions = set(msgid_to_sess.get(mid) for mid in abort_msg_ids if mid in msgid_to_sess)

result["item3_event_counts_db"] = {
    "S2_exit_nonzero": {"mine": S2, "audited": 174, "diff": S2 - 174},
    "S6_public_deny": {"mine": S6, "audited": 35, "diff": S6 - 35},
    "S3_tool_error_excl_s6": {"mine": S3, "audited": 6212, "diff": S3 - 6212},
    "total_err_status_parts": total_err_status,
    "total_tool_parts": total_tool_parts,
    "S5_raw_abort_messages": {"mine": S5_raw, "audited_note": "≈4621"},
    "S5_abort_aligned_audited": 4085,
    "abort_with_part": abort_with_part,
    "abort_without_part": abort_without_part,
    "abort_alignment_gap(raw - with_part)": S5_raw - abort_with_part,
    "sessions_with_s2": {"mine": len(sess_s2), "audited": 113, "diff": len(sess_s2) - 113},
    "sessions_with_s6": {"mine": len(sess_s6), "audited": 28, "diff": len(sess_s6) - 28},
    "sessions_with_tier1(S2 union S6)": {"mine": len(sess_s2 | sess_s6), "audited": 131,
                                          "diff": len(sess_s2 | sess_s6) - 131},
    "sessions_with_s3": {"mine": len(sess_s3), "audited": 4628, "diff": len(sess_s3) - 4628},
}
c.close()

# ============================================================
# 4. Sparsity
# ============================================================
print("[4] Sparsity ...")
Ep = mine_t1["E_p"]
spar = load_json("sparsity.json")
# session / step counts from val_predictions
sess_steps = defaultdict(int)
for r in t1:
    sess_steps[r["session_id"]] += 1
n_val_steps = len(t1)
n_sessions = len(sess_steps)
d_fix_low = n_sessions / n_val_steps
d_fix_high = 5 * n_sessions / n_val_steps
rows = []
all_hold = True
for d in (1, 2, 3, 5, 10):
    line = 1.0 / (d + 1)
    thr = 1.2 / (d + 1)
    holds = Ep < thr
    if not holds:
        all_hold = False
    rows.append({"d": d, "line_1/(d+1)": line, "thr_1.2x": thr, "E_p": Ep,
                 "E_p<1.2x": holds,
                 "E_p<1/(d+1)": Ep < line})
result["item4_sparsity"] = {
    "E_p_tier1": Ep,
    "n_val_steps": n_val_steps,
    "n_sessions": n_sessions,
    "d_fix_low": d_fix_low, "d_fix_high": d_fix_high,
    "total_density_low": d_fix_low + Ep,
    "total_density_high": d_fix_high + Ep,
    "audited": {
        "d_fix_low": spar["d_fix_low"], "d_fix_high": spar["d_fix_high"],
        "total_density_low": spar["total_density_low"], "total_density_high": spar["total_density_high"],
        "not_sparse_d": spar["not_sparse_d"], "verdict_not_sparse_holds": spar["verdict_not_sparse_holds"],
    },
    "rows": rows,
    "sparse_holds_for_all_d": all_hold,
    "not_sparse_d_mine": [r["d"] for r in rows if not r["E_p<1.2x"]],
}

# ============================================================
# 5. Budget / structural dominance replay
# ============================================================
print("[5] Budget/structural dominance replay ...")
crashes = load_json("crashes_val.json")
crash_list = []
for sid, steps in crashes.items():
    for st in steps:
        crash_list.append((sid, st))
n_crash_events = len(crash_list)
n_crash_sessions = len(crashes)

# per-session step sets & max step
sess_stepset = defaultdict(set)
for r in t1:
    sess_stepset[r["session_id"]].add(r["step"])

def structural_density(d):
    s = d + 1
    total = 0
    for sid, steps in sess_stepset.items():
        cnt = sum(1 for j in steps if j % s == 0)
        total += cnt
    return total, total / n_val_steps

def struct_P(d):
    s = d + 1
    ok = 0
    for sid, cstep in crash_list:
        # nearest structural point <= cstep
        pt = (cstep // s) * s
        L = cstep - pt
        if L <= d:
            ok += 1
    return ok / n_crash_events

# global top-q by p
order = sorted(range(len(t1)), key=lambda i: (-t1[i]["p"], t1[i]["session_id"], t1[i]["step"]))

def budget_P(d_fixed_rho, k, mode):
    sel = order[:k]
    # selected steps per session
    sel_steps = defaultdict(set)
    for i in sel:
        sel_steps[t1[i]["session_id"]].add(t1[i]["step"])
    ok = 0
    for sid, cstep in crash_list:
        pts = [x for x in sel_steps.get(sid, set()) if x <= cstep]
        if pts:
            L = cstep - max(pts)
        else:
            L = cstep - 0  # fallback session start 0
        if L <= d_fixed_rho:
            ok += 1
    return ok / n_crash_events, len(sel) / n_val_steps

budget_rows = []
for d in (1, 2, 3, 5, 10):
    sp, sdens = structural_density(d)
    sP = struct_P(d)
    # matched density: k = round(rho*d * n_val_steps), rho*d = structural density
    k_match = int(round(sdens * n_val_steps))
    bP_match, bdens_match = budget_P(d, k_match, "matched")
    # line density: rho = 1/(d+1)
    rho_line = 1.0 / (d + 1)
    k_line = int(round(rho_line * n_val_steps))
    bP_line, bdens_line = budget_P(d, k_line, "line")
    budget_rows.append({
        "d": d, "stride": d + 1,
        "structural": {"total_points": sp, "density": sdens, "P_L_le_d": sP},
        "budgeted_matched": {"k": k_match, "density": bdens_match, "P_L_le_d": bP_match},
        "budgeted_at_line": {"k": k_line, "density": bdens_line, "P_L_le_d": bP_line},
        "structural_strictly_better_than_budget_matched": sP > bP_match,
        "tie_structural_vs_budget_matched": abs(sP - bP_match) < 1e-12,
        "budget_strictly_better_than_structural": bP_match > sP,
    })

aud_b = load_json("budget.json")
aud_by_d = {row["d"]: row for row in aud_b["rows"]}
cmp_rows = []
for r in budget_rows:
    d = r["d"]
    a = aud_by_d[d]
    cmp_rows.append({
        "d": d,
        "structural_density": {"mine": r["structural"]["density"], "audited": a["structural"]["density"],
                               "diff": r["structural"]["density"] - a["structural"]["density"]},
        "structural_P": {"mine": r["structural"]["P_L_le_d"], "audited": a["structural"]["P_L_le_d"]},
        "budget_matched_density": {"mine": r["budgeted_matched"]["density"],
                                   "audited": a["budgeted_matched_density"]["density"],
                                   "diff": r["budgeted_matched"]["density"] - a["budgeted_matched_density"]["density"]},
        "budget_matched_P": {"mine": r["budgeted_matched"]["P_L_le_d"],
                             "audited": a["budgeted_matched_density"]["P_L_le_d"],
                             "diff": r["budgeted_matched"]["P_L_le_d"] - a["budgeted_matched_density"]["P_L_le_d"]},
        "budget_line_density": {"mine": r["budgeted_at_line"]["density"],
                                "audited": a["budgeted_at_line_density"]["density"],
                                "diff": r["budgeted_at_line"]["density"] - a["budgeted_at_line_density"]["density"]},
        "budget_line_P": {"mine": r["budgeted_at_line"]["P_L_le_d"],
                          "audited": a["budgeted_at_line_density"]["P_L_le_d"],
                          "diff": r["budgeted_at_line"]["P_L_le_d"] - a["budgeted_at_line_density"]["P_L_le_d"]},
        "direction_mine": ("structural_strictly_better" if r["structural_strictly_better_than_budget_matched"]
                           else ("tie" if r["tie_structural_vs_budget_matched"] else "budget_better")),
        "direction_audited": ("structural_strictly_better" if a["structural_strictly_better"]
                              else ("tie" if a["tie"] else "budget_better")),
    })

ever_budget_better = any(r["budget_strictly_better_than_structural"] for r in budget_rows)
result["item5_budget"] = {
    "n_val_steps": n_val_steps,
    "n_crash_events(mine)": n_crash_events,
    "n_crash_events(audited)": aud_b["n_crash_events_val"],
    "n_crash_sessions(mine)": n_crash_sessions,
    "n_crash_sessions(audited)": aud_b["n_crash_sessions_val"],
    "rows": budget_rows,
    "compare_to_audited": cmp_rows,
    "direction_summary": {
        "audited_strictly_worse_d": aud_b["strictly_worse_d"],
        "audited_tie_d": aud_b["tie_d"],
        "audited_budgeted_ever_strictly_better": aud_b["budgeted_ever_strictly_better"],
        "mine_budget_ever_strictly_better(matched density)": ever_budget_better,
        "mine_verdict_f1_dominated_by_structure": (not ever_budget_better),
    },
}

# ---- write ----
out = os.path.join(BASE, "indep_verify.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print("\n=== WROTE", out, "===")
print("\nSUMMARY")
print("1 tier1 auc mine %.6f aud %.6f | brier %.6f/%.6f | ece10 %.6f/%.6f | slope %.4f/%.4f | Ep %.5f/%.5f | pos %.5f/%.5f" % (
    mine_t1["auc"], ev["auc"], mine_t1["brier"], ev["brier"], mine_t1["ece_10bin"], ev["ece"],
    mine_t1["forward_slope"], ev["forward_slope"], mine_t1["E_p"], ev["E_p"], mine_t1["pos_rate"], ev["pos_rate_val"]))
print("2 union auc mine %.6f aud %.6f | brier %.6f/%.6f | ece10 %.6f/%.6f | slope %.4f/%.4f | Ep %.5f/%.5f | pos %.5f/%.5f" % (
    mine_u["auc"], evu["auc"], mine_u["brier"], evu["brier"], mine_u["ece_10bin"], evu["ece"],
    mine_u["forward_slope"], evu["forward_slope"], mine_u["E_p"], evu["E_p"], mine_u["pos_rate"], evu["pos_rate_val"]))
print("3 S2 %d/%d S6 %d/%d S3 %d/%d S5raw %d | abort_with_part %d abort_without_part %d | s2sess %d/%d s6sess %d/%d t1sess %d/%d s3sess %d/%d" % (
    S2, 174, S6, 35, S3, 6212, S5_raw, abort_with_part, abort_without_part,
    len(sess_s2), 113, len(sess_s6), 28, len(sess_s2 | sess_s6), 131, len(sess_s3), 4628))
print("4 sparsity Ep %.6f all_hold=%s d_fix %.4f/%.4f density_low %.4f/%.4f high %.4f/%.4f" % (
    Ep, all_hold, d_fix_low, spar["d_fix_low"], d_fix_low + Ep, spar["total_density_low"], d_fix_high + Ep, spar["total_density_high"]))
print("5 crashes %d/%d sess %d/%d ever_budget_better=%s dominate=%s" % (
    n_crash_events, aud_b["n_crash_events_val"], n_crash_sessions, aud_b["n_crash_sessions_val"], ever_budget_better, (not ever_budget_better)))
for cr in cmp_rows:
    print("   d=%2d struct_d %.4f/% .4f | budgetMatched_P %.4f/%.4f | budgetLine_P %.4f/%.4f | dir %s/%s" % (
        cr["d"], cr["structural_density"]["mine"], cr["structural_density"]["audited"],
        cr["budget_matched_P"]["mine"], cr["budget_matched_P"]["audited"],
        cr["budget_line_P"]["mine"], cr["budget_line_P"]["audited"],
        cr["direction_mine"], cr["direction_audited"]))
