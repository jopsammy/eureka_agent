#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E2 独立 verdict 自检（E2-VERDICT / E2-FIX-1）。

只读：不写任何文件（`--negative-test` 亦全在内存内）。
覆盖：
  1. Decimal 精确重算 W1:M2 = effective_events_per_s（独立于 e2_stats.json / recompute 产物）
  2. bootstrap 95% CI 与 Cliff's delta 复算（同 e2_stats.py 方法：paired rep-block, 10,000, seed 20261111）
  3. W1:M2 门判定（ratio >= m2_ratio=1.1 ∧ qmax <= queue_bound=40）
  4. verdict.json 的 gates G1–G5 断言（G1 pass=true；G4/G5 UNDECIDABLE + 原因）
  5. result == not_met；per_metric W2:M1 FAIL；W1:M4 BLOCKED(seed_mismatch)；AEP UNDECIDABLE；N=50/100 NOT_RUN
  6. HARD-2 分区机判 12/12 rep 闭合（turns_closed == billable_calls）
  7. 4 个旧 verdict（run_0 / run_e0b / run_e0c / run_e1）sha256
  8. evidence_unchanged 全量 sha256
  9. 报告检索：`175.5` 只允许出现在撤回段（同行含 撤回/RETRACTED/withdrawn）
 10. 报告同文一致性：E2_REPORT.md == E2_REPORT_v2.md；E2_REPORT_v1.html 存在且含 SUPERSEDED

红先证：`--negative-test` 对上述判据逐一注入反事实变异，**每个变异必须抛 AssertionError**；
任一变异仍绿 ⇒ 该判据无区分力 ⇒ 本自检 FAIL。

代码级时间墙（AGENTS §4.13 v46）：整轮 120 s（threading.Timer 强杀 / exit 70）、单步 30 s、
30 s 无进展 = STALL、RSS > 1024 MB 或系统 avail < 6144 MB 即停。
"""

from __future__ import annotations

import copy
import hashlib
import io
import json
import os
import sys
import threading
import time
from decimal import Decimal, getcontext

getcontext().prec = 28

E2_ROOT = os.path.dirname(os.path.abspath(__file__))
SEED = 20261111
RESAMPLES = 10000
ALPHA = 0.05

WALL_WHOLE_S = 120.0
WALL_STEP_S = 30.0
STALL_S = 30.0
RSS_LIMIT_MB = 1024.0
AVAIL_MIN_MB = 6144.0

RETRACTED_TOKEN = "175.5"
ANNOTATION_TOKENS = ("撤回", "RETRACTED", "withdrawn")

_T0 = time.monotonic()
_last = _T0


def _hard_kill():
    sys.stderr.write("WALL_HARD_DEADLINE_120s\n")
    sys.stderr.flush()
    os._exit(70)


def progress(tag: str):
    global _last
    now = time.monotonic()
    _last = now
    print(f"PROGRESS {{'t': {now - _T0:.3f}, 'tag': '{tag}'}}")
    sys.stdout.flush()


class WallTimeout(Exception):
    pass


def check_wall(tag: str, step_t0: float | None = None):
    now = time.monotonic()
    if now - _T0 > WALL_WHOLE_S:
        raise WallTimeout(f"whole>{WALL_WHOLE_S}s at {tag}")
    if step_t0 is not None and now - step_t0 > WALL_STEP_S:
        raise WallTimeout(f"step>{WALL_STEP_S}s at {tag}")
    if now - _last > STALL_S:
        raise WallTimeout(f"STALL(>{STALL_S}s) at {tag}")


def _rss_mb():
    try:
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        gc = k32.GetCurrentProcess
        gc.restype = wintypes.HANDLE
        gi = psapi.GetProcessMemoryInfo
        gi.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
        gi.restype = wintypes.BOOL
        c = PMC()
        c.cb = ctypes.sizeof(PMC)
        if not gi(gc(), ctypes.byref(c), c.cb):
            return None
        return c.WorkingSetSize / (1024.0 * 1024.0)
    except Exception:
        return None


def _avail_mb():
    try:
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        s = MS()
        s.dwLength = ctypes.sizeof(MS)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)):
            return None
        return s.ullAvailPhys / (1024.0 * 1024.0)
    except Exception:
        return None


def assert_resources(tag: str):
    rss = _rss_mb()
    avail = _avail_mb()
    if rss is not None:
        _assert(rss <= RSS_LIMIT_MB, f"resource: rss={rss:.1f}MB>{RSS_LIMIT_MB}MB at {tag}")
    if avail is not None:
        _assert(avail >= AVAIL_MIN_MB, f"resource: avail={avail:.1f}MB<{AVAIL_MIN_MB}MB at {tag}")
    return {"rss_mb": rss, "avail_mb": avail}


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def P(*parts: str) -> str:
    return os.path.join(E2_ROOT, *parts)


def load_json(*parts: str):
    with io.open(P(*parts), encoding="utf-8") as fh:
        return json.load(fh)


def read_text(path: str) -> str:
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def sha256_file(path: str):
    with open(path, "rb") as fh:
        b = fh.read()
    return len(b), hashlib.sha256(b).hexdigest()


def mean(xs):
    xs = [float(x) for x in xs]
    return sum(xs) / len(xs)


def dec_mean(xs):
    ds = [Decimal(str(x)) for x in xs]
    return sum(ds) / Decimal(len(ds))


def arm_effective(rep_rel: str, value_file: str):
    j = load_json(*rep_rel.split("/"), value_file)
    v = j["value"]
    det = j["evidence"]["detail"]
    return {
        "source": f"{rep_rel}/{value_file}",
        "effective_per_s": float(v["effective_per_s"]),
        "completed_turns": int(v["completed_turns"]),
        "completed_turns_per_s": float(v["completed_turns_per_s"]),
        "completed_sessions_field": int(v["completed_sessions"]),
        "n": int(v["n"]),
        "billable_calls": int(det.get("billable_calls", -1)),
        "outcomes": det.get("outcomes") or {},
        "turns_failed": int(det.get("turns_failed", -1)),
        "in_flight_at_end": int(v["in_flight_at_end"]),
        "errors_n": len(v.get("errors") or []),
        "queue_depth_max": int(v["queue_depth_max"]),
    }


def independent_w1m2():
    base = [arm_effective(f"baseline/fake_loop_v2_r{i}", "M2LOOP.baseline.json") for i in (1, 2, 3)]
    treat = [arm_effective(f"treatment/fake_loop_r{i}", "M2LOOP.fixed.json") for i in (1, 2, 3)]
    b = [x["effective_per_s"] for x in base]
    t = [x["effective_per_s"] for x in treat]

    import numpy as np

    rng = np.random.default_rng(SEED)
    nb = np.asarray(b, dtype=float)
    nt = np.asarray(t, dtype=float)
    ratios = np.empty(RESAMPLES)
    diffs = np.empty(RESAMPLES)
    for i in range(RESAMPLES):
        idx = rng.integers(0, nb.size, nb.size)
        bm = nb[idx].mean()
        tm = nt[idx].mean()
        ratios[i] = tm / bm
        diffs[i] = tm - bm
    ci = [
        float(np.percentile(ratios, 100 * ALPHA / 2)),
        float(np.percentile(ratios, 100 * (1 - ALPHA / 2))),
    ]
    ci_diff = [
        float(np.percentile(diffs, 100 * ALPHA / 2)),
        float(np.percentile(diffs, 100 * (1 - ALPHA / 2))),
    ]

    better = worse = total = 0
    for x in b:
        for y in t:
            total += 1
            if y > x:
                better += 1
            elif y < x:
                worse += 1
    delta = {
        "delta": (better - worse) / total,
        "pairs": total,
        "wins": better,
        "losses": worse,
    }
    return {
        "base": base,
        "treat": treat,
        "b": b,
        "t": t,
        "mean_base": mean(b),
        "mean_treat": mean(t),
        "dec_ratio": dec_mean(t) / dec_mean(b),
        "ratio": mean(t) / mean(b),
        "ci": ci,
        "ci_diff": ci_diff,
        "delta": delta,
        "qmax_treat": max(x["queue_depth_max"] for x in treat),
    }


# ---------------------------------------------------------------- checks
def check_ratio(rec, verdict):
    _assert(
        abs(float(rec["dec_ratio"]) - 5.7857142857142865) < 1e-9,
        f"Decimal ratio != 5.7857142857: {rec['dec_ratio']}",
    )
    _assert(
        abs(rec["ratio"] - float(rec["dec_ratio"])) < 1e-12,
        f"float/Decimal divergence {rec['ratio']} vs {rec['dec_ratio']}",
    )
    _assert(
        abs(rec["mean_base"] - 24.266666666666666) < 1e-9,
        f"mean_base unexpected: {rec['mean_base']}",
    )
    _assert(abs(rec["mean_treat"] - 140.4) < 1e-9, f"mean_treat unexpected: {rec['mean_treat']}")
    _assert(rec["b"] == [24.2, 24.2, 24.4], f"baseline effective_per_s unexpected: {rec['b']}")
    _assert(rec["t"] == [144.0, 154.2, 123.0], f"treatment effective_per_s unexpected: {rec['t']}")

    m2 = verdict["per_metric"]["W1"]["M2"]
    _assert(m2["unit"] == "effective_events_per_s", f"W1:M2 unit != effective_events_per_s: {m2['unit']}")
    _assert(
        abs(m2["ratio"] - rec["ratio"]) < 1e-12,
        f"verdict ratio {m2['ratio']} != recomputed {rec['ratio']}",
    )
    _assert(
        abs(m2["ci95"][0] - rec["ci"][0]) < 1e-12 and abs(m2["ci95"][1] - rec["ci"][1]) < 1e-12,
        f"verdict CI {m2['ci95']} != recomputed {rec['ci']}",
    )
    _assert(
        abs(float(m2["decimal_ratio"]) - float(rec["dec_ratio"])) < 1e-20,
        "verdict decimal_ratio != recomputed Decimal ratio",
    )
    _assert(m2["cliffs_delta"] == rec["delta"]["delta"] == 1.0, "Cliff's delta must be +1.0")
    _assert(m2["cliffs_pairs"] == rec["delta"]["pairs"] == 9, "Cliff's pairs must be 9")
    _assert(m2["status"] == "PASS", f"W1:M2 status != PASS: {m2['status']}")
    _assert(rec["ratio"] >= m2["threshold_ratio"], f"ratio {rec['ratio']} < m2_ratio {m2['threshold_ratio']}")
    _assert(
        rec["qmax_treat"] <= m2["queue_bound"],
        f"qmax {rec['qmax_treat']} > queue_bound {m2['queue_bound']}",
    )
    _assert(m2["headline_ratio"] == "5.78", f"headline_ratio != '5.78': {m2['headline_ratio']}")
    _assert(m2["retracted"]["ratio_was"] == 175.5, "retraction record for old value missing")
    _assert(m2["retracted"]["retained_as_record"] is True, "old value must be retained as record")
    return True


def check_partition(rec, recompute):
    bad = []
    for group, arr in (("baseline", rec["base"]), ("treatment", rec["treat"])):
        for i, a in enumerate(arr, 1):
            oc = a["outcomes"]
            completed = int(oc.get("completed", 0))
            aborted = int(oc.get("aborted", 0))
            failed = int(oc.get("failed", 0)) + int(a["turns_failed"])
            incomplete = int(a["in_flight_at_end"])
            closed = completed + aborted + failed + incomplete
            ok = (
                completed == a["completed_turns"]
                and closed == a["billable_calls"]
                and a["errors_n"] == 0
            )
            if not ok:
                bad.append((group, i, completed, aborted, failed, incomplete, closed, a["billable_calls"]))
    _assert(not bad, f"HARD-2 partition not closed: {bad}")
    _assert(recompute["HARD2_partition"]["all_closed"] is True, "recompute artifact all_closed != true")
    _assert(recompute["HARD2_partition"]["n_reps_checked"] == 12, "recompute n_reps_checked != 12")
    demo = recompute["HARD2_partition"]["voided_assertion_demo"]
    _assert(
        any(d["completed_sessions_le_N"] is False for d in demo),
        "voided assertion demo must show completed_sessions > N for closed-loop",
    )
    return True


def check_gates(v):
    g = v["gates"]
    for k in ("G1", "G2", "G3", "G4", "G5"):
        _assert(k in g, f"verdict.gates missing {k}")
    _assert(g["G1"]["pass"] is True, "G1.pass must be true (prereg before baseline)")
    for wk in ("W1", "W2"):
        _assert(
            g["G1"]["evidence"][wk]["prereg_lt_baseline_start"] is True,
            f"G1[{wk}] prereg_lt_baseline_start must be true",
        )
    _assert(g["G2"]["pass"] is True, "G2.pass must be true")
    _assert(
        all(g["G2"]["evidence"][wk]["baseline_end_lt_manifest"] is True for wk in ("W1", "W2")),
        "G2 evidence booleans must be true",
    )
    _assert(g["G3"]["pass"] is True, "G3.pass must be true")
    _assert(
        all(g["G3"]["evidence"][wk]["manifest_lt_fixed_start"] is True for wk in ("W1", "W2")),
        "G3 evidence booleans must be true",
    )
    for k in ("G4", "G5"):
        _assert(g[k]["status"] == "UNDECIDABLE", f"{k}.status must be UNDECIDABLE, got {g[k]['status']}")
        _assert(g[k]["pass"] is None, f"{k}.pass must be null (undecidable)")
        _assert("secondary_aep" in g[k]["reason"], f"{k}.reason must cite secondary_aep")
    _assert(
        "aep_scale_events" in g["G4"]["reason"] and "undecidable" in g["G4"]["reason"],
        "G4.reason must state aep_scale_events undecidable",
    )
    return True


def check_result(v):
    _assert(v["result"] == "not_met", f"result must be 'not_met', got {v['result']!r}")
    dec = v["result_decisive"]
    _assert(dec["cell"] == "W2:M1", "decisive cell must be W2:M1")
    _assert(dec["status"] == "FAIL", "decisive status must be FAIL")
    _assert(dec["observed_ratio"] > dec["threshold_ratio"], "W2:M1 ratio must exceed threshold (FAIL)")
    _assert(v["G_ROUND_GO"] is False, "G-ROUND-GO must be false")
    _assert(v["semantic_gate"] == "pass", "semantic_gate must be pass")
    _assert(v["aep_gate"] == "undecidable", "aep_gate must be undecidable")
    return True


def check_per_metric(v):
    w1 = v["per_metric"]["W1"]
    w2 = v["per_metric"]["W2"]
    _assert(w1["M1"]["status"] == "PASS", "W1:M1 must be PASS")
    _assert(w1["M2"]["status"] == "PASS", "W1:M2 must be PASS")
    _assert(w1["M3"]["status"] == "PASS", "W1:M3 must be PASS (not-worse)")
    _assert(
        w1["M4"]["status"] == "BLOCKED(seed_mismatch)",
        f"W1:M4 must be BLOCKED(seed_mismatch), got {w1['M4']['status']}",
    )
    _assert(
        w1["M4"]["components"]["equal_denominator"] is False,
        "W1:M4 equal_denominator must be false",
    )
    _assert(w1["AEP"]["status"] == "UNDECIDABLE", "W1:AEP must be UNDECIDABLE")
    _assert(w1["AEP"]["undecidable_keys"] == ["aep_scale_events"], "AEP undecidable key must be aep_scale_events")
    _assert(w2["M1"]["status"] == "FAIL", "W2:M1 must be FAIL")
    _assert(w2["M2"]["status"] == "PASS", "W2:M2 must be PASS")
    _assert(
        w2["M2"]["unit"] == "completed_turns_per_s",
        f"W2:M2 unit must be completed_turns_per_s, got {w2['M2']['unit']}",
    )
    _assert(w2["SEM"]["status"] == "PASS", "W2:SEM must be PASS")
    _assert(w2["M3"]["status"] == "UNMEASURED", "W2:M3 must be UNMEASURED")
    _assert(w2["M4"]["status"] == "UNMEASURED", "W2:M4 must be UNMEASURED")
    ns = v["n_scale"]
    _assert(ns["N_50"] == "NOT_RUN" and ns["N_100"] == "NOT_RUN", "N=50/100 must be NOT_RUN")
    _assert(ns["n20_unlock_gate_satisfied"] is False, "N=20 unlock gate must be unsatisfied")
    return True


def check_old_verdicts(v):
    root = os.path.dirname(E2_ROOT)
    for name, meta in v["old_verdicts_untouched"].items():
        if name == "policy":
            continue
        path = os.path.join(root, name, "verdict.json")
        _assert(os.path.exists(path), f"old verdict missing: {path}")
        n, h = sha256_file(path)
        _assert(h == meta["sha256"], f"{name} verdict sha256 changed: {h} != {meta['sha256']}")
        _assert(n == meta["bytes"], f"{name} verdict size changed: {n} != {meta['bytes']}")
    _assert(
        len([k for k in v["old_verdicts_untouched"] if k != "policy"]) == 4,
        "must record exactly 4 old verdicts",
    )
    return True


def check_evidence_unchanged(v):
    root = os.path.dirname(E2_ROOT)
    seen = 0
    for rel, meta in v["evidence_unchanged"]["files"].items():
        path = os.path.join(root, rel.replace("/", os.sep))
        _assert(os.path.exists(path), f"evidence file missing: {rel}")
        n, h = sha256_file(path)
        _assert(h == meta["sha256"], f"evidence sha256 changed: {rel} {h} != {meta['sha256']}")
        _assert(n == meta["bytes"], f"evidence size changed: {rel} {n} != {meta['bytes']}")
        seen += 1
    _assert(seen >= 8, f"evidence_unchanged coverage too small: {seen}")
    return True


def scan_reports(files: dict):
    """175.5 只允许出现在撤回段（同行含 撤回/RETRACTED/withdrawn）。"""
    hits = 0
    for path, text in files.items():
        for i, line in enumerate(text.splitlines(), 1):
            if RETRACTED_TOKEN in line:
                hits += 1
                _assert(
                    any(tok in line for tok in ANNOTATION_TOKENS),
                    f"unannotated {RETRACTED_TOKEN} in {os.path.basename(path)}:{i}",
                )
    _assert(hits >= 4, f"retraction records missing in reports (hits={hits})")
    return True


def check_report_content(files: dict, texts: dict):
    v2 = texts["E2_REPORT_v2.md"]
    gates = texts["E2_GATES.md"]
    corr = texts["E2_CORRECTIONS.md"]
    _assert("5.7857" in v2 and "≈5.78×" in v2, "E2_REPORT_v2.md must state 5.7857 / ≈5.78×")
    _assert("effective_events_per_s" in v2, "E2_REPORT_v2.md must name effective_events_per_s")
    _assert("5.7857" in gates, "E2_GATES.md must state 5.7857 for W1:M2")
    _assert("完成轮次/秒" in gates, "E2_GATES.md must relabel W2:M2 as 完成轮次/秒")
    _assert("BLOCKED(seed_mismatch)" in gates, "E2_GATES.md must keep M4 BLOCKED(seed_mismatch)")
    _assert("UNDECIDABLE" in gates, "E2_GATES.md must keep AEP UNDECIDABLE")
    _assert("NOT_RUN" in gates, "E2_GATES.md must keep N=50/100 NOT_RUN")
    _assert("NOT_MET" in gates, "E2_GATES.md must keep overall NOT_MET")
    _assert("HARD-1" in corr and "HARD-2" in corr, "E2_CORRECTIONS.md must record HARD-1/HARD-2")
    _assert("voided" in corr or "VOIDED" in corr, "E2_CORRECTIONS.md must record the void")
    _assert("SUPERSEDED" in texts["E2_REPORT_v1.html"], "E2_REPORT_v1.html must carry SUPERSEDED banner")
    _assert(
        files["E2_REPORT.md"] == files["E2_REPORT_v2.md"],
        "E2_REPORT.md must be byte-identical to E2_REPORT_v2.md",
    )
    return True


def load_report_files():
    d = P("report")
    names = sorted(
        [f for f in os.listdir(d) if f.endswith(".md") or f.endswith(".html")]
    )
    files = {}
    for n in names:
        p = os.path.join(d, n)
        files[n] = read_text(p).replace("\r\n", "\n")
    return files


def run_all(negative: bool = False) -> int:
    timer = threading.Timer(WALL_WHOLE_S, _hard_kill)
    timer.daemon = True
    timer.start()

    results = []
    mutations = []
    try:
        step = time.monotonic()
        progress("load")
        verdict = load_json("verdict.json")
        recompute = load_json("stats", "e2_w1m2_recompute.json")
        corrected = load_json("stats", "e2_stats_corrected.json")
        files = load_report_files()
        check_wall("load", step)

        step = time.monotonic()
        progress("recompute")
        rec = independent_w1m2()
        check_wall("recompute", step)

        checks = [
            ("ratio_decimal_ci", lambda v=verdict, r=rec: check_ratio(r, v)),
            ("hard2_partition", lambda r=rec, m=recompute: check_partition(r, m)),
            ("gates_G1_G5", lambda v=verdict: check_gates(v)),
            ("result_not_met", lambda v=verdict: check_result(v)),
            ("per_metric", lambda v=verdict: check_per_metric(v)),
            ("old_verdict_shas", lambda v=verdict: check_old_verdicts(v)),
            ("evidence_unchanged", lambda v=verdict: check_evidence_unchanged(v)),
            ("report_175_5_annotated", lambda f=files: scan_reports(f)),
            ("report_content", lambda f=files, t=files: check_report_content(f, t)),
        ]

        for name, fn in checks:
            st = time.monotonic()
            fn()
            progress(f"check_ok:{name}")
            check_wall(f"check:{name}", st)
            results.append({"check": name, "ok": True})
            assert_resources(f"check:{name}")

        # 纠正覆盖层自洽（W1:M2 单元与门均已换量）
        cell = next(c for c in corrected["cells"] if c.get("id") == "W1:M2")
        gate = next(
            g
            for g in corrected["gates"]
            if g.get("gate") == "M2" and g.get("workload") == "W1"
        )
        _assert(cell["unit"] == "effective_events_per_s", "corrected cell unit mismatch")
        _assert(gate["unit"] == "effective_events_per_s", "corrected W1:M2 gate unit mismatch")
        _assert(
            gate["retracted"]["ratio_was"] == 175.5,
            "corrected gate must retain retracted ratio record",
        )
        progress("check_ok:corrected_overlay")
        results.append({"check": "corrected_overlay", "ok": True})

        if negative:
            progress("negative_test")
            # ---- 红先证：每个变异必须使指定判据变红 ----
            def mut_ratio():
                r = copy.deepcopy(rec)
                r["t"] = [48.0, 51.4, 41.0]
                r["mean_treat"] = mean(r["t"])
                r["ratio"] = mean(r["t"]) / mean(r["b"])
                r["dec_ratio"] = dec_mean(r["t"]) / dec_mean(r["b"])
                return lambda: check_ratio(r, copy.deepcopy(verdict))

            def mut_ci():
                v = copy.deepcopy(verdict)
                v["per_metric"]["W1"]["M2"]["ci95"] = [102.5, 257.0]
                return lambda: check_ratio(copy.deepcopy(rec), v)

            def mut_g1():
                v = copy.deepcopy(verdict)
                v["gates"]["G1"]["pass"] = False
                return lambda: check_gates(v)

            def mut_g4():
                v = copy.deepcopy(verdict)
                v["gates"]["G4"]["status"] = "PASS"
                return lambda: check_gates(v)

            def mut_result():
                v = copy.deepcopy(verdict)
                v["result"] = "met"
                return lambda: check_result(v)

            def mut_m4():
                v = copy.deepcopy(verdict)
                v["per_metric"]["W1"]["M4"]["status"] = "PASS"
                return lambda: check_per_metric(v)

            def mut_old_sha():
                v = copy.deepcopy(verdict)
                v["old_verdicts_untouched"]["run_e0c"]["sha256"] = "0" * 64
                return lambda: check_old_verdicts(v)

            def mut_evidence():
                v = copy.deepcopy(verdict)
                v["evidence_unchanged"]["files"]["e2/threshold_manifest.json"]["sha256"] = "0" * 64
                return lambda: check_evidence_unchanged(v)

            def mut_report():
                f = copy.deepcopy(files)
                f["E2_GATES.md"] = f["E2_GATES.md"] + "\n未标注引用：W1 吞吐 175.5×\n"
                return lambda: scan_reports(f)

            def mut_partition():
                r = copy.deepcopy(rec)
                r["treat"][0]["billable_calls"] = r["treat"][0]["billable_calls"] + 1
                return lambda: check_partition(r, copy.deepcopy(recompute))

            cases = [
                ("ratio_5.78_or_ci", mut_ratio()),
                ("ci_effective", mut_ci()),
                ("g1_pass_true", mut_g1()),
                ("g4_undecidable", mut_g4()),
                ("result_not_met", mut_result()),
                ("w1m4_blocked", mut_m4()),
                ("old_verdict_sha", mut_old_sha()),
                ("evidence_sha", mut_evidence()),
                ("report_unannotated_175_5", mut_report()),
                ("hard2_partition", mut_partition()),
            ]
            red_ok = 0
            for name, fn in cases:
                try:
                    fn()
                except AssertionError:
                    red_ok += 1
                    results.append({"mutation": name, "red": True})
                else:
                    results.append({"mutation": name, "red": False})
                    print(f"NEGATIVE_FAIL: mutation '{name}' stayed green (no discriminating power)")
            _assert(red_ok == len(cases), f"red-first failed: {red_ok}/{len(cases)}")

        wall = {
            "whole_s": round(time.monotonic() - _T0, 3),
            "whole_limit_s": WALL_WHOLE_S,
            "step_limit_s": WALL_STEP_S,
            "stall_limit_s": STALL_S,
            "resources": {"rss_mb": _rss_mb(), "avail_mb": _avail_mb()},
        }
        summary = {
            "RESULT": "PASS",
            "mode": "negative_test" if negative else "normal",
            "checks": results,
            "w1m2": {
                "base": rec["b"],
                "treat": rec["t"],
                "ratio": rec["ratio"],
                "decimal_ratio": str(rec["dec_ratio"]),
                "ci95": rec["ci"],
                "mean_diff_ci95": rec["ci_diff"],
                "cliffs_delta": rec["delta"]["delta"],
                "pairs": rec["delta"]["pairs"],
                "queue_depth_max_treat": rec["qmax_treat"],
                "gate_pass": True,
            },
            "gates": {k: (v.get("pass") if "pass" in v else v.get("status")) for k, v in verdict["gates"].items()},
            "result": verdict["result"],
            "wall": wall,
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        timer.cancel()
        return 0
    except WallTimeout as exc:
        sys.stderr.write(f"WALL_ABORT: {exc}\n")
        timer.cancel()
        return 3
    except AssertionError as exc:
        sys.stderr.write(f"ASSERTION_FAILED: {exc}\n")
        timer.cancel()
        return 1
    except Exception as exc:  # noqa: BLE001
        import traceback

        traceback.print_exc()
        sys.stderr.write(f"ERROR: {exc}\n")
        timer.cancel()
        return 1


def main(argv) -> int:
    negative = "--negative-test" in argv[1:]
    return run_all(negative=negative)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
