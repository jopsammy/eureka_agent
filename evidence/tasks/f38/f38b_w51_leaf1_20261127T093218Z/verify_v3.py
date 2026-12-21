#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W51 leaf1 independent verifier for crash_model_v3 (read-only baseline).

Recomputes everything from the real S3 trace + the v3 model. Does NOT read the
group JSON's conclusions except for the explicit event-count reconciliation
(check 4, which is required to compare against the group's `n`).

Read-only: never imports/mutates execution/ or the model file; only writes into
this run's own evidence directory. std-lib + local bench module.

Checks:
  C1  rho=1 exactly reproduces v2 hazard (tol 1e-12) and identical crash draws.
  C2  rho=0 decoupling: pooled S3 Pearson(q(high,0), v_bytes) + permutation p.
  C3  event sparsity / Y_phys vs Y_proxy separation per (tier, rho).
  C4  event-count reconciliation vs group w51_results.json cells `n`.

Code-level deadline (<=120s), fixed seeds, three-valued outcomes only.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import math
import os
import random
import sys
import time
import threading
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BASE = os.path.join(WORKSPACE, "test_reports", "f38")
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

MODEL_FILE = os.path.join(
    WORKSPACE, "modules", "模块14_崔判官系统", "bench", "f38b", "v2", "crash_model_v3.py"
)
V2_FILE = os.path.join(
    WORKSPACE, "modules", "模块14_崔判官系统", "bench", "f38b", "v2", "crash_model.py"
)
GROUP_JSON = os.path.join(BASE, "f38b_w51_group_20261127T092923Z", "w51_results.json")

TIERS = ("low", "medium", "high")
RHOS = (0.0, 0.25, 0.5, 0.75, 1.0)
N_SEEDS = 60
REPRO_TOL = 1e-12
PERM_N = 5000
PERM_SEED = 20261127
DEADLINE_S = 120.0
CRASH_SEED_SAMPLE = list(range(10))
NORM_VSYM_TOL = 0.05


# ---------------------------------------------------------------------------
# pure-python stats
# ---------------------------------------------------------------------------
def pearson(a, b):
    n = len(a)
    if n < 2 or n != len(b):
        return None
    ma = sum(a) / n
    mb = sum(b) / n
    num = 0.0
    da = 0.0
    db = 0.0
    for x, y in zip(a, b):
        dx = x - ma
        dy = y - mb
        num += dx * dy
        da += dx * dx
        db += dy * dy
    if da <= 0.0 or db <= 0.0:
        return None
    return num / math.sqrt(da * db)


def pearson_perm_p(a, b, n_perm, seed):
    r = pearson(a, b)
    n = len(a)
    if r is None or n < 4:
        return {"r": r, "p": None, "n": n, "n_perm": n_perm, "seed": seed,
                "significant": False, "note": "degenerate (r undefined) -> treat as NOT significant"}
    rng = random.Random(seed)
    bb = list(b)
    ar = abs(r)
    hits = 0
    for _ in range(n_perm):
        rng.shuffle(bb)
        rp = pearson(a, bb)
        if rp is not None and abs(rp) >= ar:
            hits += 1
    p = (hits + 1) / float(n_perm + 1)
    return {"r": r, "p": p, "n": n, "n_perm": n_perm, "seed": seed,
            "significant": bool(p <= 0.05)}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# core work (run inside daemon worker thread so the deadline is code-level)
# ---------------------------------------------------------------------------
def do_work(result_holder):
    try:
        from modules.模块14_崔判官系统.bench.f38b.v2 import (
            crash_model,
            crash_model_v3,
            trace_source,
        )
        from modules.模块14_崔判官系统.bench.f38b.v2.w50.value_loss import SessionValue

        ds = trace_source.load_w40b(BASE, "S3")
        sessions = []
        for sid in sorted(ds.sessions):
            sess = ds.sessions[sid]
            feats = sess.features()
            points = sess.all_points()
            if not feats or not points:
                continue
            sessions.append({"sid": sid, "feats": feats, "points": points})

        n_feat = sum(len(s["feats"]) for s in sessions)

        # ---------------- C1: rho=1 reproduces v2 ----------------
        max_hz_diff = 0.0
        n_hz_pairs = 0
        for s in sessions:
            for tier in TIERS:
                for f in s["feats"]:
                    d = abs(crash_model_v3.hazard_v3(f, tier, 1.0)
                            - crash_model.hazard(f, tier))
                    n_hz_pairs += 1
                    if d > max_hz_diff:
                        max_hz_diff = d
        crash_equal = True
        c1_mismatches = []
        n_crash_pairs = 0
        for s in sessions:
            feats = s["feats"]
            for tier in TIERS:
                for sd in CRASH_SEED_SAMPLE:
                    a = crash_model_v3.generate_crashes_v3(
                        feats, "risk_conditioned", tier, 1.0, sd)
                    b = crash_model.generate_crashes(
                        feats, "risk_conditioned", tier, sd)
                    sa = [int(x.seq) for x in a.y_phys]
                    sb = [int(x.seq) for x in b.y_phys]
                    n_crash_pairs += 1
                    if sa != sb:
                        crash_equal = False
                        c1_mismatches.append({"sid": s["sid"], "tier": tier,
                                              "seed": sd, "v3": sa, "v2": sb})
        c1_pass = bool(max_hz_diff <= REPRO_TOL and crash_equal)

        # ---------------- C2: rho=0 decoupling ----------------
        qs, vs, vs_norm = [], [], []
        for s in sessions:
            sv = SessionValue(s["points"], "bytes")
            for f in s["feats"]:
                qs.append(crash_model_v3.hazard_v3(f, "high", 0.0))
                vs.append(sv.v_at(f.seq))
                vs_norm.append(f.bytes_norm)
        perm = pearson_perm_p(qs, vs, PERM_N, PERM_SEED)
        r_norm = pearson(qs, vs_norm)
        c2_pass = bool(perm.get("p") is not None and not perm.get("significant"))

        # ---------------- C3 + C4: sparsity / Y-sep / event reconcile ----------------
        group = None
        try:
            with open(GROUP_JSON, "r", encoding="utf-8") as fh:
                group = json.load(fh)
        except Exception:
            group = None
        gcells = (group or {}).get("cells", {}) if isinstance(group, dict) else {}

        c3_cells = {}
        c4_cells = {}
        c3_pass = True
        c4_pass = True
        for tier in TIERS:
            for rho in RHOS:
                key = "%s|rho%.2f" % (tier, rho)
                # mean hazard per step (over the 19 real features)
                sum_hz = 0.0
                for s in sessions:
                    for f in s["feats"]:
                        sum_hz += crash_model_v3.hazard_v3(f, tier, rho)
                mean_hazard = sum_hz / n_feat if n_feat else 0.0

                total_events = 0
                symdiff_total = 0
                symdiff_seed0 = 0
                for s in sessions:
                    feats = s["feats"]
                    # Y_proxy is seed-independent: compute once per (session,tier,rho)
                    proxy_seqs = set()
                    for f in feats:
                        if crash_model_v3.risk_score_v3(f, tier, rho) >= \
                                crash_model_v3.RISK_PARAMS[tier]["proxy_threshold"]:
                            proxy_seqs.add(int(f.seq))
                    for sd in range(N_SEEDS):
                        cs = crash_model_v3.generate_crashes_v3(
                            feats, "risk_conditioned", tier, rho, sd)
                        phys_seqs = set(int(x.seq) for x in cs.y_phys)
                        total_events += len(cs.y_phys)
                        sd_size = len(phys_seqs ^ proxy_seqs)
                        symdiff_total += sd_size
                        if sd == 0:
                            symdiff_seed0 += sd_size
                steps_drawn = n_feat * N_SEEDS
                emp_rate = (total_events / float(steps_drawn)) if steps_drawn else 0.0
                cell = {
                    "mean_hazard_per_step": mean_hazard,
                    "empirical_crash_rate": emp_rate,
                    "crash_events_total": total_events,
                    "steps_drawn": steps_drawn,
                    "n_features": n_feat,
                    "n_seeds": N_SEEDS,
                    "symdiff_phys_vs_proxy_total_allseeds": symdiff_total,
                    "symdiff_phys_vs_proxy_seed0": symdiff_seed0,
                }
                c3_cells[key] = cell
                # C3 pass criteria: rate < 1 (far below), and Y_phys != Y_proxy everywhere
                if not (emp_rate < 1.0 and symdiff_total > 0):
                    c3_pass = False

                # --- C4 reconcile ---
                cell_key = "S3|%s|rho%.2f|bytes|k1|d1" % (tier, rho)
                g_cell = gcells.get(cell_key)
                g_n = g_cell.get("n") if isinstance(g_cell, dict) else None
                # consistency across all arms/k/d cells sharing this (tier,rho)
                prefix = "S3|%s|rho%.2f|" % (tier, rho)
                ns = set()
                for ck, cv in gcells.items():
                    if ck.startswith(prefix) and isinstance(cv, dict) and "n" in cv:
                        ns.add(cv["n"])
                consistent = (len(ns) <= 1)
                if g_n is None:
                    diff = None
                    ok = False
                else:
                    diff = total_events - int(g_n)
                    ok = (diff == 0)
                if not ok:
                    c4_pass = False
                c4_cells[key] = {
                    "my_n": total_events, "group_n": g_n, "diff": diff,
                    "group_n_consistent_across_cells": consistent,
                    "group_distinct_n_values": sorted(ns),
                    "group_cell_key": cell_key,
                }

        result_holder["ok"] = True
        result_holder["data"] = {
            "dataset": {
                "name": "S3",
                "n_sessions": len(sessions),
                "n_working_windows": ds.n_working_windows(),
                "n_features": n_feat,
            },
            "checks": {
                "c1_repro_rho1": {
                    "pass": c1_pass,
                    "max_abs_hazard_diff": max_hz_diff,
                    "tol": REPRO_TOL,
                    "n_hazard_pairs": n_hz_pairs,
                    "crash_draw_equal": crash_equal,
                    "n_crash_pairs": n_crash_pairs,
                    "seed_sample": CRASH_SEED_SAMPLE,
                    "mismatches": c1_mismatches[:20],
                },
                "c2_decouple_rho0": {
                    "pass": c2_pass,
                    "pearson_q_v_bytes_arm": perm.get("r"),
                    "pearson_q_v_bytes_norm_secondary": r_norm,
                    "perm": perm,
                    "verdict": ("NOT_SIGNIFICANT" if c2_pass else "SIGNIFICANT"),
                    "criterion": "NOT_SIGNIFICANT iff two-sided permutation p > 0.05",
                },
                "c3_sparsity_ydiff": {
                    "pass": c3_pass,
                    "cells": c3_cells,
                },
                "c4_event_reconcile": {
                    "pass": c4_pass,
                    "cells": c4_cells,
                },
            },
        }
    except Exception as exc:  # noqa: BLE001
        result_holder["ok"] = False
        result_holder["error"] = "%s: %s" % (type(exc).__name__, exc)
        result_holder["traceback"] = traceback.format_exc()


def main():
    t0 = time.monotonic()
    utc = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    report = {
        "run_id": "f38b_w51_leaf1_%s" % utc,
        "role": "W51 leaf1 independent verifier",
        "recall": {
            "M4": "M4-ringofamphoreus (leaf; single-branch read-only verification)",
            "TSL": "cross-branch-coordination (read-only baseline; no shared kernel/bridge/Cherry/port)",
            "G0": "G0-zero-mask-meta-discipline-ritual / leaf.md",
        },
        "script": os.path.abspath(__file__),
        "model_file": MODEL_FILE,
        "model_sha256": None,
        "v2_file": V2_FILE,
        "v2_sha256": None,
        "group_json": GROUP_JSON,
        "workspace": WORKSPACE,
        "base": BASE,
        "utc_wall": utc,
        "config": {
            "tiers": list(TIERS), "rhos": list(RHOS), "n_seeds": N_SEEDS,
            "repro_tol": REPRO_TOL, "perm_n": PERM_N, "perm_seed": PERM_SEED,
            "crash_seed_sample": CRASH_SEED_SAMPLE, "deadline_s": DEADLINE_S,
        },
        "status": "UNDECIDABLE",
        "checks": {},
        "notes": {
            "readonly": "model files hashed only; never written. execution/ untouched.",
            "independence": ("all four checks recomputed from the real S3 trace + v3 model; "
                             "only check4 reads the group JSON, and only its `n` field for reconciliation."),
        },
    }
    try:
        report["model_sha256"] = sha256_file(MODEL_FILE)
        report["v2_sha256"] = sha256_file(V2_FILE)
    except Exception as exc:  # noqa: BLE001
        report["hash_error"] = "%s: %s" % (type(exc).__name__, exc)

    holder = {}
    worker = threading.Thread(target=do_work, args=(holder,), daemon=True)
    worker.start()
    worker.join(timeout=DEADLINE_S)

    elapsed = time.monotonic() - t0
    report["elapsed_s"] = round(elapsed, 3)
    report["wall_ok"] = bool(elapsed <= DEADLINE_S)

    if worker.is_alive():
        report["status"] = "UNDECIDABLE"
        report["timeout"] = True
        report["checks"] = {}
    elif not holder.get("ok"):
        report["status"] = "UNDECIDABLE"
        report["error"] = holder.get("error")
        report["traceback"] = holder.get("traceback")
        report["checks"] = {}
    else:
        data = holder["data"]
        report["dataset"] = data["dataset"]
        report["checks"] = data["checks"]
        all_pass = all(v.get("pass") for v in report["checks"].values())
        report["all_pass"] = bool(all_pass)
        report["summary"] = {k: bool(v.get("pass")) for k, v in report["checks"].items()}
        report["status"] = "PASS" if all_pass else "FAIL"

    out_path = os.path.join(HERE, "verify_v3.json")
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
        fh.flush()
    os.replace(tmp, out_path)
    print("[verify_v3] status=%s elapsed=%.2fs wall_ok=%s out=%s"
          % (report["status"], elapsed, report["wall_ok"], out_path))
    if report.get("summary"):
        print("[verify_v3] summary=%s" % json.dumps(report["summary"]))
    return 0 if report["status"] == "PASS" else (1 if report["status"] == "FAIL" else 2)


if __name__ == "__main__":
    raise SystemExit(main())
