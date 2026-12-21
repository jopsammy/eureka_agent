# -*- coding: utf-8 -*-
"""W51 leaf-2 INDEPENDENT recompute (cross-check of group numbers).

Role: W51 leaf-2 independent recompute. This is NOT the group runner.
We do NOT import `w51/run_w51.py`; we re-derive the whole event-level loop
ourselves, importing only the permitted low-level general pieces:

    crash_model_v3 (generate_crashes_v3 / hazard_v3)
    trace_source   (load_w15_pooled / load_w40b)
    w50/value_loss (SessionValue / seq_of_nearest_earlier / dp_exact)
    w48/equal_budget (fit_calibration / predict_session_q / budget_count / place_q)

`place_uniform` is RE-IMPLEMENTED here (byte-identical semantics) rather than
imported, so the uniform baseline is not taken from group code.

Scope (S3 dataset): tier in {high, medium}, arm in {bytes, graded},
rho in {0.0, 0.5, 1.0}, k=1, d in {1, 3}.
For every cell, at equal budget C = budget_count(feats, k), recompute event-level
P(V_lost <= d) for six strategies:
  uniform / spacing / value_oracle / q_weighted(true q) / q_dp_qhat(H1 qhat->DP) /
  full_oracle
and
  d_clean_pp = full_oracle - value_oracle   (pp)
  d_qdp_pp   = q_dp_qhat    - value_oracle  (pp)

then diff against the group JSON
  test_reports/f38/f38b_w51_group_20261127T092923Z/w51_results.json
  cells['S3|<tier>|rho<r>|<arm>|k1|d<d>']
comparing delta_clean_pp / delta_qdp_pp / points.value_oracle.point /
points.full_oracle.point, plus a per-cell point-count table (counts_match).

Code-level deadline (watchdog + finally) <= 180 s; fixed seeds (0..59).
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import random
import sys
import threading
import time
import traceback

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = r"D:\eureka_agent"
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

from modules.模块14_崔判官系统.bench.f38b.v2 import (  # noqa: E402
    crash_model_v3,
    trace_source,
)
from modules.模块14_崔判官系统.bench.f38b.v2.w48.equal_budget import (  # noqa: E402
    fit_calibration,
    predict_session_q,
    budget_count,
    place_q,
)
from modules.模块14_崔判官系统.bench.f38b.v2.w50.value_loss import (  # noqa: E402
    SessionValue,
    seq_of_nearest_earlier,
    dp_exact,
)

# ---------------------------------------------------------------------------
# frozen recompute protocol
# ---------------------------------------------------------------------------
BASE = os.path.join(WORKSPACE, "test_reports", "f38")
GROUP_JSON = os.path.join(
    BASE, "f38b_w51_group_20261127T092923Z", "w51_results.json"
)
DATASET = "S3"
CANVAS_TAG = "W40bS3"
TIERS = ("high", "medium")
RHOS = (0.0, 0.5, 1.0)
ARMS = ("bytes", "graded")
K = 1
DS = (1, 3)
N_SEEDS = 60
DEADLINE_S = 180.0

STRATS = ("uniform", "spacing", "value_oracle", "q_weighted", "q_dp_qhat", "full_oracle")


# ---------------------------------------------------------------------------
# code-level deadline
# ---------------------------------------------------------------------------
class _Watchdog:
    def __init__(self, seconds: float):
        self.seconds = float(seconds)
        self.timer = None
        self.fired = False

    def _fire(self):
        self.fired = True
        try:
            import _thread
            _thread.interrupt_main()
        except Exception:
            pass

    def __enter__(self):
        self.timer = threading.Timer(self.seconds, self._fire)
        self.timer.daemon = True
        self.timer.start()
        return self

    def __exit__(self, *exc):
        if self.timer is not None:
            self.timer.cancel()
        return False


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def place_uniform_reimpl(features, k_per_window: int, seed: int):
    """Re-implementation of crash_model.place_uniform (identical semantics).

    One random.Random(seed); iterate windows in sorted order; per window take
    ``min(k, len(steps))`` uniformly-sampled step indices (sorted).
    """
    rng = random.Random(seed)
    by_win = {}
    for f in features:
        by_win.setdefault(f.window_index, []).append(f)
    out = []
    for wi in sorted(by_win):
        steps = sorted(by_win[wi], key=lambda x: x.seq)
        kk = min(k_per_window, len(steps))
        if kk <= 0:
            continue
        chosen = sorted(rng.sample(range(len(steps)), kk))
        for idx in chosen:
            out.append(steps[idx])
    return out


def point_and_count(vlost_arr, d: int):
    """Return (round(k/n,5), k, n) exactly like the group runner's point."""
    n = len(vlost_arr)
    if n == 0:
        return 0.0, 0, 0
    kk = int(np.count_nonzero(np.asarray(vlost_arr, dtype=float) <= int(d)))
    return round(kk / n, 5), kk, n


def vlost_for(safe_map, svmap, flat):
    """V_lost per event using recorded-safe seqs and the arm SessionValue."""
    out = []
    for (sid, cseq, sd, _q) in flat:
        safes = safe_map[sid]
        out.append(svmap[sid].vlost(seq_of_nearest_earlier(safes, cseq), cseq))
    return out


def _seed(*parts) -> int:
    key = "|".join(str(p) for p in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big") % (2 ** 31)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def run(out_dir: str, deadline_s: float = DEADLINE_S) -> dict:
    t0 = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)

    def check(stage: str) -> None:
        el = time.monotonic() - t0
        if el > deadline_s:
            raise TimeoutError("deadline %.0fs exceeded at %s (%.1fs)" % (deadline_s, stage, el))

    report = {
        "experiment": "W51 leaf-2 independent recompute (S3 equal-budget event-level)",
        "role": "W51 leaf-2 independent recompute",
        "did_not_import": "modules/.../w51/run_w51.py",
        "imported_general_pieces": [
            "crash_model_v3.generate_crashes_v3 / hazard_v3",
            "trace_source.load_w15_pooled / load_w40b",
            "w50.value_loss.SessionValue / seq_of_nearest_earlier / dp_exact",
            "w48.equal_budget.fit_calibration / predict_session_q / budget_count / place_q",
        ],
        "reimplemented": ["place_uniform (uniform baseline, not imported from group/model)",
                          "event assembly + strategy placement + delta loop"],
        "scope": {
            "dataset": DATASET, "tiers": list(TIERS), "rhos": list(RHOS),
            "arms": list(ARMS), "k": K, "ds": list(DS), "n_seeds": N_SEEDS,
            "seeds": list(range(N_SEEDS)),
        },
        "base": BASE,
        "group_json": GROUP_JSON,
        "out": out_dir,
        "status": "running",
    }

    try:
        with _Watchdog(deadline_s):
            check("start")
            base = BASE
            calib = trace_source.load_w15_pooled(base, arm="S2")
            model, calib_diag = fit_calibration(calib, "W15S2")
            report["calibration_rows"] = calib_diag.get("n_rows")
            check("calibrate")

            ds = trace_source.load_w40b(base, DATASET)
            report["dataset"] = {
                "trace_name": ds.name,
                "n_sessions": len(ds.sessions),
                "n_working_windows": ds.n_working_windows(),
                "n_points": len(ds.canvas_points()),
            }

            sdata = {}
            for sid in sorted(ds.sessions):
                sess = ds.sessions[sid]
                feats = sess.features()
                points = sess.all_points()
                if not feats or not points:
                    continue
                qhat = predict_session_q(model, feats, CANVAS_TAG)
                seq_order = sorted(int(p.seq) for p in points)
                feats_by_seq = {f.seq: f for f in feats}
                sv = {arm: SessionValue(points, arm) for arm in ("const",) + ARMS}
                qhat_by_seq = {f.seq: float(qhat[i]) for i, f in enumerate(feats)}
                C = budget_count(feats, K)
                sdata[sid] = {
                    "feats": feats, "points": points, "n": len(seq_order),
                    "seq_order": seq_order, "feats_by_seq": feats_by_seq,
                    "sv": sv, "qhat_by_seq": qhat_by_seq, "C": C,
                }
            report["sessions"] = {sid: {"n": info["n"], "C": info["C"]}
                                  for sid, info in sdata.items()}
            check("sessions")

            # ---- events per (tier, rho): y_phys with qev = hazard_v3 ----
            events = {}
            for sid, info in sdata.items():
                feats = info["feats"]
                for tier in TIERS:
                    for rho in RHOS:
                        bucket = events.setdefault((tier, rho), [])
                        for sd_seed in range(N_SEEDS):
                            cs = crash_model_v3.generate_crashes_v3(
                                feats, "risk_conditioned", tier, rho, sd_seed)
                            for f in cs.y_phys:
                                qev = crash_model_v3.hazard_v3(f, tier, rho)
                                bucket.append((sid, int(f.seq), sd_seed, float(qev)))
            check("events")
            report["event_counts"] = {
                "%s|rho%.2f" % (tier, rho): len(events[(tier, rho)])
                for tier in TIERS for rho in RHOS
            }

            # ---- uniform placement cache: paired to crash seed ----
            # seed formula: sd_seed*1000 + 17  (same pairing as the event's crash seed)
            uni_cache = {}
            for sid, info in sdata.items():
                for sd_seed in range(N_SEEDS):
                    chosen = place_uniform_reimpl(info["feats"], K, sd_seed * 1000 + 17)
                    uni_cache[(sid, sd_seed)] = sorted(f.seq for f in chosen)

            # ---- per-cell recompute ----
            cells = {}
            for tier in TIERS:
                for rho in RHOS:
                    flat = events[(tier, rho)]
                    if not flat:
                        continue
                    for arm in ARMS:
                        svmap = {sid: sdata[sid]["sv"][arm] for sid in sdata}
                        # uniform (event-paired)
                        uni_arr = []
                        for (sid_e, cseq, sd_seed, _q) in flat:
                            us = uni_cache[(sid_e, sd_seed)]
                            uni_arr.append(svmap[sid_e].vlost(
                                seq_of_nearest_earlier(us, cseq), cseq))
                        # true-q heuristic (place_q on hazard_v3 * v)
                        trueq_safe = {}
                        for sid, info in sdata.items():
                            w = np.asarray(
                                [crash_model_v3.hazard_v3(f, tier, rho) * info["sv"][arm].v_at(f.seq)
                                 for f in info["feats"]], dtype=float)
                            trueq_safe[sid] = sorted(
                                p.seq for p in place_q(info["feats"], w, info["C"], "global"))
                        for d in DS:
                            # spacing: const value, unit weights
                            spacing_safe, spacing_counts = {}, {}
                            for sid, info in sdata.items():
                                _, sel = dp_exact(info["sv"]["const"].step_cum,
                                                  [1.0] * info["n"], info["n"], info["C"], d)
                                spacing_safe[sid] = sorted(info["seq_order"][i] for i in sel)
                                spacing_counts[sid] = len(sel)
                            # value_oracle: arm value, unit weights
                            value_safe, value_counts = {}, {}
                            for sid, info in sdata.items():
                                _, sel = dp_exact(info["sv"][arm].step_cum,
                                                  [1.0] * info["n"], info["n"], info["C"], d)
                                value_safe[sid] = sorted(info["seq_order"][i] for i in sel)
                                value_counts[sid] = len(sel)
                            # q_dp_qhat: arm value, H1 qhat weights
                            qdp_safe, qdp_counts = {}, {}
                            for sid, info in sdata.items():
                                ew = [info["qhat_by_seq"].get(s, 0.0) for s in info["seq_order"]]
                                if sum(ew) <= 0:
                                    ew = [1.0] * info["n"]
                                _, sel = dp_exact(info["sv"][arm].step_cum, ew,
                                                  info["n"], info["C"], d)
                                qdp_safe[sid] = sorted(info["seq_order"][i] for i in sel)
                                qdp_counts[sid] = len(sel)
                            # full_oracle: arm value, hazard_v3 event weights
                            full_safe, full_counts = {}, {}
                            for sid, info in sdata.items():
                                ew = [crash_model_v3.hazard_v3(info["feats_by_seq"][s], tier, rho)
                                      if s in info["feats_by_seq"] else 0.0
                                      for s in info["seq_order"]]
                                _, sel = dp_exact(info["sv"][arm].step_cum, ew,
                                                  info["n"], info["C"], d)
                                full_safe[sid] = sorted(info["seq_order"][i] for i in sel)
                                full_counts[sid] = len(sel)

                            sp_arr = vlost_for(spacing_safe, svmap, flat)
                            vo_arr = vlost_for(value_safe, svmap, flat)
                            tq_arr = vlost_for(trueq_safe, svmap, flat)
                            qdp_arr = vlost_for(qdp_safe, svmap, flat)
                            fo_arr = vlost_for(full_safe, svmap, flat)

                            pts = {
                                "uniform": point_and_count(uni_arr, d),
                                "spacing": point_and_count(sp_arr, d),
                                "value_oracle": point_and_count(vo_arr, d),
                                "q_weighted": point_and_count(tq_arr, d),
                                "q_dp_qhat": point_and_count(qdp_arr, d),
                                "full_oracle": point_and_count(fo_arr, d),
                            }
                            # point count table (per-strategy total vs C_total)
                            C_total = sum(info["C"] for info in sdata.values())
                            counts = {
                                "uniform": sum(len(uni_cache[(sid, 0)]) for sid in sdata),
                                "spacing": sum(spacing_counts.values()),
                                "value_oracle": sum(value_counts.values()),
                                "q_weighted": sum(len(trueq_safe[sid]) for sid in sdata),
                                "q_dp_qhat": sum(qdp_counts.values()),
                                "full_oracle": sum(full_counts.values()),
                            }
                            counts_unique = {k: v for k, v in counts.items()}
                            counts_match = bool(all(v == C_total for v in counts_unique.values()))
                            # per-session counts detail (each must equal that session's C)
                            per_session_ok = True
                            for sid, info in sdata.items():
                                ch = {
                                    "uniform": len(uni_cache[(sid, 0)]),  # constant per (sid,k)
                                    "spacing": spacing_counts[sid],
                                    "value_oracle": value_counts[sid],
                                    "q_weighted": len(trueq_safe[sid]),
                                    "q_dp_qhat": qdp_counts[sid],
                                    "full_oracle": full_counts[sid],
                                }
                                if any(v != info["C"] for v in ch.values()):
                                    per_session_ok = False

                            # deltas from 5-decimal rounded points (match group protocol)
                            pv = pts["value_oracle"][0]
                            pf = pts["full_oracle"][0]
                            pqdp = pts["q_dp_qhat"][0]
                            p_uni = pts["uniform"][0]
                            p_sp = pts["spacing"][0]
                            p_tq = pts["q_weighted"][0]
                            n_ev = pts["value_oracle"][2]
                            ck = "%s|%s|rho%.2f|%s|k%d|d%d" % (DATASET, tier, rho, arm, K, d)
                            cells[ck] = {
                                "n_events": n_ev,
                                "C_total": C_total,
                                "points": {st: {"point": pts[st][0], "k": pts[st][1]}
                                           for st in STRATS},
                                "recomputed": {
                                    "delta_clean_pp": round((pf - pv) * 100, 3),
                                    "delta_qdp_pp": round((pqdp - pv) * 100, 3),
                                    "value_oracle_point": pv,
                                    "full_oracle_point": pf,
                                    "uniform_point": p_uni,
                                    "spacing_point": p_sp,
                                    "q_weighted_point": p_tq,
                                    "q_dp_qhat_point": pqdp,
                                },
                                "counts": counts,
                                "counts_match": counts_match,
                                "per_session_counts_ok": per_session_ok,
                            }
                    check("cell_%s_rho%.2f_%s" % (tier, rho, arm))
            report["cells"] = cells
            check("cells_done")

            # ---- compare to group JSON ----
            group = json.load(open(GROUP_JSON, "r", encoding="utf-8"))
            gcells = group.get("cells", {})
            cmp = {}
            max_clean = 0.0
            max_qdp = 0.0
            max_vo = 0.0
            max_fo = 0.0
            for ck, mine in cells.items():
                g = gcells.get(ck)
                if g is None:
                    cmp[ck] = {"missing_in_group": True}
                    continue
                g_clean = g.get("delta_clean_pp")
                g_qdp = g.get("delta_qdp_pp")
                g_vo = g.get("points", {}).get("value_oracle", {}).get("point")
                g_fo = g.get("points", {}).get("full_oracle", {}).get("point")
                m = mine["recomputed"]
                d_clean = None if g_clean is None else round(abs(m["delta_clean_pp"] - g_clean), 6)
                d_qdp = None if g_qdp is None else round(abs(m["delta_qdp_pp"] - g_qdp), 6)
                d_vo = None if g_vo is None else round(abs(m["value_oracle_point"] - g_vo), 6)
                d_fo = None if g_fo is None else round(abs(m["full_oracle_point"] - g_fo), 6)
                if d_clean is not None:
                    max_clean = max(max_clean, d_clean)
                if d_qdp is not None:
                    max_qdp = max(max_qdp, d_qdp)
                if d_vo is not None:
                    max_vo = max(max_vo, d_vo)
                if d_fo is not None:
                    max_fo = max(max_fo, d_fo)
                cmp[ck] = {
                    "group": {
                        "delta_clean_pp": g_clean, "delta_qdp_pp": g_qdp,
                        "value_oracle_point": g_vo, "full_oracle_point": g_fo,
                        "group_n": g.get("n"), "group_status": g.get("status"),
                    },
                    "recompute": {
                        "delta_clean_pp": m["delta_clean_pp"],
                        "delta_qdp_pp": m["delta_qdp_pp"],
                        "value_oracle_point": m["value_oracle_point"],
                        "full_oracle_point": m["full_oracle_point"],
                    },
                    "abs_diff": {
                        "delta_clean_pp": d_clean, "delta_qdp_pp": d_qdp,
                        "value_oracle_point": d_vo, "full_oracle_point": d_fo,
                    },
                    "counts_match": mine["counts_match"],
                    "per_session_counts_ok": mine["per_session_counts_ok"],
                    "n_events_match_group": (g.get("n") == mine["n_events"]),
                }
            report["compare"] = cmp
            report["n_cells"] = len(cells)
            report["n_compared"] = sum(1 for v in cmp.values() if not v.get("missing_in_group"))
            report["max_abs_diff"] = {
                "delta_clean_pp": max_clean,
                "delta_qdp_pp": max_qdp,
                "value_oracle_point": max_vo,
                "full_oracle_point": max_fo,
            }
            report["all_counts_match"] = bool(all(c["counts_match"] for c in cells.values()))
            report["all_per_session_counts_ok"] = bool(
                all(c["per_session_counts_ok"] for c in cells.values()))
            # tolerances: recompute uses identical arithmetic, so expect exact match
            TOL = 1e-6
            report["verdict"] = {
                "clean_match": bool(max_clean <= TOL),
                "qdp_match": bool(max_qdp <= TOL),
                "vo_point_match": bool(max_vo <= TOL),
                "fo_point_match": bool(max_fo <= TOL),
                "tolerance": TOL,
                "overall_match": bool(max_clean <= TOL and max_qdp <= TOL
                                      and max_vo <= TOL and max_fo <= TOL),
            }
            report["status"] = "completed"
            check("compare_done")

    except (TimeoutError, KeyboardInterrupt) as e:
        report["status"] = "BLOCKED_OR_TIMEOUT"
        report["error"] = "%s: %s" % (type(e).__name__, e)
    except Exception as e:  # noqa: BLE001
        report["status"] = "ERROR"
        report["error"] = "%s: %s" % (type(e).__name__, e)
        report["traceback"] = traceback.format_exc()
    finally:
        report["elapsed_s"] = round(time.monotonic() - t0, 3)
        report["deadline_s"] = deadline_s
        report["wall_ok"] = bool(time.monotonic() - t0 <= deadline_s)
        _write_json(os.path.join(out_dir, "recompute.json"), report)
    return report


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.ndarray,)):
        return o.tolist()
    raise TypeError("not JSON serializable: %r" % (type(o),))


def _write_json(path: str, obj) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, default=_json_default)
        fh.flush()
    os.replace(tmp, path)


def main(argv=None) -> int:
    out = HERE
    rep = run(out)
    print("[leaf2] status=%s elapsed=%.1fs n_cells=%s compared=%s"
          % (rep.get("status"), rep.get("elapsed_s", -1),
             rep.get("n_cells"), rep.get("n_compared")))
    print("[leaf2] max_abs_diff=%s" % (rep.get("max_abs_diff"),))
    print("[leaf2] verdict=%s" % (rep.get("verdict"),))
    print("[leaf2] all_counts_match=%s all_per_session_counts_ok=%s"
          % (rep.get("all_counts_match"), rep.get("all_per_session_counts_ok")))
    return 0 if rep.get("status") == "completed" else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException as exc:  # noqa: BLE001
        print("INTERNAL_ERROR: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        print(traceback.format_exc(), file=sys.stderr)
        raise SystemExit(1)
