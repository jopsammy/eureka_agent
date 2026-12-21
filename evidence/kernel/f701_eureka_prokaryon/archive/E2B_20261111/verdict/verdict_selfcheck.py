#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E2b 独立 verdict 自检（E2B-VERDICT）。

只读：不写任何文件（`--negative-test` 亦全在内存内）。

覆盖：
  1. threshold_manifest 派生式自洽（R2/R3/R4）：m1_ratio→require、m2_ratio→require、mem_threshold；
  2. Decimal 精确重算 M1(W1/W2)=p50 比、M2(W1/W2)=completed_turns/s 比 + queue、
     M3 逐 N 内存门、M4 合取门（affected≤base ∧ fc ∧ rb ∧ total 相等）；
  3. 重算值与 verdict.json per_metric 逐字段一致；
  4. result=met ⟺ 六格全 PASS，且 result_inputs 只含 M1–M4（SEM/AEP 不并入）；
  5. SEM 3/3 pass、AEP 9/9 PASS（含 scale_events）从证据文件重读；
  6. 输入 sha256（inputs / evidence_unchanged 全量，30 件）；
  7. 时序门：prereg.mtime < baseline.start；baseline.end < manifest < fixed.start（time_wall 复算）；
  8. superseded（e2b/treatment/*）只登记不判定（real_loop turns_failed>0）；
  9. 5 个旧 verdict sha256（run_0 / run_e0b / run_e0c / run_e1 / e2）；
 10. n_scale：只闭合 N=20；N=50/100 为 BLOCKED(resource) 且证据状态如实标 unverified。

红先证：`--negative-test` 对上述判据注入反事实变异，**每个变异必须抛 AssertionError**；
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
from decimal import Decimal, getcontext, ROUND_CEILING, ROUND_HALF_UP

getcontext().prec = 40

E2B_ROOT = os.path.dirname(os.path.abspath(__file__))
RUN_ROOT = os.path.dirname(E2B_ROOT)

WALL_WHOLE_S = 120.0
WALL_STEP_S = 30.0
STALL_S = 30.0
RSS_LIMIT_MB = 1024.0
AVAIL_MIN_MB = 6144.0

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
    return os.path.join(E2B_ROOT, *parts)


def RP(rel: str) -> str:
    return os.path.join(RUN_ROOT, rel.replace("/", os.sep))


def load_json(*parts: str):
    with io.open(P(*parts), encoding="utf-8") as fh:
        return json.load(fh)


def sha256_file(path: str):
    with open(path, "rb") as fh:
        b = fh.read()
    return len(b), hashlib.sha256(b).hexdigest()


def D(x) -> Decimal:
    return Decimal(str(x))


def dmean(xs):
    ds = [D(x) for x in xs]
    return sum(ds) / Decimal(len(ds))


def round_half_up(x: Decimal, nd: int) -> Decimal:
    return x.quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)


def to_ms(iso: str) -> int:
    import datetime

    return int(datetime.datetime.fromisoformat(iso).timestamp() * 1000)


# ---------------------------------------------------------------- recompute
def recompute():
    man = load_json("threshold_manifest.json")
    bref = load_json("baseline_reference.json")

    m1b1 = load_json("baseline", "M1_w1", "M1.baseline.json")
    m1b2 = load_json("baseline", "M1_w2", "M1.baseline.json")
    m1t1 = load_json("treatment_v2", "M1_w1", "M1.fixed.json")
    m1t2 = load_json("treatment_v2", "M1_w2", "M1.fixed.json")

    def loop_vals(arm_dir: str, family: str, fn: str):
        return [
            load_json(arm_dir, f"{family}_r{i}", fn)["value"]["completed_sessions_per_s"]
            for i in (1, 2, 3)
        ]

    def loop_qmax(arm_dir: str, family: str, fn: str):
        return max(
            load_json(arm_dir, f"{family}_r{i}", fn)["value"]["queue_depth_max"]
            for i in (1, 2, 3)
        )

    def loop_eff(arm_dir: str, family: str, fn: str):
        return [
            load_json(arm_dir, f"{family}_r{i}", fn)["value"]["effective_per_s"]
            for i in (1, 2, 3)
        ]

    m3b = load_json("baseline", "M3", "M3.baseline.json")
    m3t = load_json("treatment_v2", "M3", "M3.fixed.json")
    m4b = load_json("baseline", "M4", "M4.baseline.json")
    m4t = load_json("treatment_v2", "M4", "M4.fixed.json")

    m3 = {}
    for n in ("20", "50", "100"):
        m3[n] = {
            "mem": D(m3t["value"][n]),
            "thr": D(man["metrics"]["memory_per_session"]["mem_threshold"][n]),
            "base": D(bref["mem_mb_per_session"][n]),
        }

    timing_rows = {}
    for arm_dir in ("baseline", "treatment_v2"):
        rows = []
        for d in (
            "fake_loop_r1", "fake_loop_r2", "fake_loop_r3",
            "real_loop_r1", "real_loop_r2", "real_loop_r3",
            "M1_w1", "M1_w2", "M3", "M4",
        ):
            tw = load_json(arm_dir, d, "case", d, "time_wall.json")
            rows.append((to_ms(tw["started_at"]), to_ms(tw["finished_at"])))
        timing_rows[arm_dir] = rows

    rec = {
        "manifest": man,
        "m1": {
            "W1": {
                "base": D(m1b1["value"]),
                "treat": D(m1t1["value"]),
                "samples_n": int(m1t1["samples_n"]),
                "terminal_ok": m1t1["evidence"]["detail"]["terminal_ok"],
                "post_terminal_max": max(
                    s["post_terminal_events"] for s in m1t1["evidence"]["samples"]
                ),
            },
            "W2": {
                "base": D(m1b2["value"]),
                "treat": D(m1t2["value"]),
                "samples_n": int(m1t2["samples_n"]),
                "terminal_ok": m1t2["evidence"]["detail"]["terminal_ok"],
                "post_terminal_max": max(
                    s["post_terminal_events"] for s in m1t2["evidence"]["samples"]
                ),
            },
        },
        "m2": {
            "W1": {
                "base": [D(x) for x in loop_vals("baseline", "fake_loop", "M2LOOP.baseline.json")],
                "treat": [D(x) for x in loop_vals("treatment_v2", "fake_loop", "M2LOOP.fixed.json")],
                "qmax": int(loop_qmax("treatment_v2", "fake_loop", "M2LOOP.fixed.json")),
            },
            "W2": {
                "base": [D(x) for x in loop_vals("baseline", "real_loop", "M2LOOP.baseline.json")],
                "treat": [D(x) for x in loop_vals("treatment_v2", "real_loop", "M2LOOP.fixed.json")],
                "qmax": int(loop_qmax("treatment_v2", "real_loop", "M2LOOP.fixed.json")),
            },
            "eff_W1": {
                "base": [D(x) for x in loop_eff("baseline", "fake_loop", "M2LOOP.baseline.json")],
                "treat": [D(x) for x in loop_eff("treatment_v2", "fake_loop", "M2LOOP.fixed.json")],
            },
        },
        "m3": m3,
        "m4": {
            "aff_b": int(m4b["value"]["affected_sessions"]),
            "aff_t": int(m4t["value"]["affected_sessions"]),
            "fc": bool(m4t["value"]["fail_closed"]),
            "rb": bool(m4t["value"]["recovery_bounded"]),
            "tot_b": int(m4b["value"]["total_sessions"]),
            "tot_t": int(m4t["value"]["total_sessions"]),
        },
        "baseline_reference": bref,
        "timing": {
            "prereg_ms": int(os.stat(P("prereg", "E2b_prereg.json")).st_mtime * 1000),
            "manifest_ms": int(os.stat(P("threshold_manifest.json")).st_mtime * 1000),
            "baseline_start": min(x[0] for x in timing_rows["baseline"]),
            "baseline_end": max(x[1] for x in timing_rows["baseline"]),
            "fixed_start": min(x[0] for x in timing_rows["treatment_v2"]),
            "fixed_end": max(x[1] for x in timing_rows["treatment_v2"]),
        },
    }
    return rec


# ---------------------------------------------------------------- checks
def check_manifest_derivation(rec):
    man = rec["manifest"]
    w1 = man["metrics"]["A_main_kernel"]["W1"]
    w2 = man["metrics"]["A_main_kernel"]["W2"]

    _assert(D(w1["baseline_p50_ms"]) == D("380.0"), "manifest W1 baseline_p50 != 380.0")
    _assert(D(w2["baseline_p50_ms"]) == D("390.5"), "manifest W2 baseline_p50 != 390.5")
    _assert(D(w1["require_treat_p50_ms_le"]) == round_half_up(D(w1["baseline_p50_ms"]) * D(w1["m1_ratio"]), 2),
            "W1 require != p50*m1_ratio@2dp")
    _assert(D(w2["require_treat_p50_ms_le"]) == round_half_up(D(w2["baseline_p50_ms"]) * D(w2["m1_ratio"]), 2),
            "W2 require != p50*m1_ratio@2dp")

    for key, exp in (("W1", Decimal("1.247")), ("W2", Decimal("1.98"))):
        node = man["metrics"]["throughput_queue"][key]
        mean_cps = dmean(node["baseline_cps"])
        derived = (mean_cps * D(node["m2_ratio"])).quantize(Decimal("0.001"), rounding=ROUND_CEILING)
        _assert(derived == exp, f"{key} require_treat_cps_ge derivation mismatch: {derived} != {exp}")
        _assert(D(node["require_treat_cps_ge"]) == exp, f"{key} require_treat_cps_ge != {exp}")
    _assert(man["metrics"]["throughput_queue"]["queue_bound"] == 40, "queue_bound != 40")

    mem = man["metrics"]["memory_per_session"]
    _assert(set(mem["mem_threshold"].keys()) == {"20", "50", "100"}, "mem_threshold keys != N_sweep")
    for n, thr in mem["mem_threshold"].items():
        derived = max(D(0), D(mem["baseline_mem"][n])) + D("1.0")
        _assert(abs(D(thr) - derived) <= Decimal("0.0005"),
                f"mem_threshold[{n}]={thr} not within rounding of {derived}")

    _assert(man["metrics"]["crash_recovery"]["require_equal_total_sessions"] == 4,
            "M4 require_equal_total_sessions != 4")
    _assert(man["samples_n"] == 20, "manifest samples_n != 20")
    _assert(man["model_policy"]["model_id"] == "deepseek-flash", "manifest model_id != deepseek-flash")
    return True


def check_metrics(rec, v, man=None):
    man = man or rec["manifest"]
    w1 = man["metrics"]["A_main_kernel"]["W1"]
    w2 = man["metrics"]["A_main_kernel"]["W2"]
    m2w1 = man["metrics"]["throughput_queue"]["W1"]
    m2w2 = man["metrics"]["throughput_queue"]["W2"]

    # --- M1
    for key, gate, pm in (("W1", w1, v["per_metric"]["W1"]["M1"]),
                          ("W2", w2, v["per_metric"]["W2"]["M1"])):
        d = rec["m1"][key]
        ratio = d["treat"] / d["base"]
        _assert(d["treat"] <= D(gate["require_treat_p50_ms_le"]),
                f"M1_{key} treat {d['treat']} > gate {gate['require_treat_p50_ms_le']}")
        _assert(ratio <= D(gate["m1_ratio"]), f"M1_{key} ratio {ratio} > {gate['m1_ratio']}")
        _assert(pm["status"] == "PASS", f"M1_{key} verdict status != PASS")
        _assert(D(pm["ratio_decimal"]) == round_half_up(ratio, 18), f"M1_{key} verdict ratio_decimal mismatch")
        _assert(D(pm["p50_treat_ms"]) == d["treat"], f"M1_{key} verdict p50_treat mismatch")
        _assert(D(pm["p50_base_ms"]) == d["base"], f"M1_{key} verdict p50_base mismatch")
        _assert(d["terminal_ok"] is True, f"M1_{key} terminal_ok != True")
        _assert(d["post_terminal_max"] == 0, f"M1_{key} post_terminal_events > 0")

    # --- M2
    for key, gate, pm in (("W1", m2w1, v["per_metric"]["W1"]["M2"]),
                          ("W2", m2w2, v["per_metric"]["W2"]["M2"])):
        d = rec["m2"][key]
        mb, mt = dmean(d["base"]), dmean(d["treat"])
        ratio = mt / mb
        _assert(ratio >= D(gate["require_treat_cps_ge"]),
                f"M2_{key} ratio {ratio} < gate {gate['require_treat_cps_ge']}")
        _assert(ratio >= D(gate["m2_ratio"]), f"M2_{key} ratio {ratio} < m2_ratio {gate['m2_ratio']}")
        _assert(d["qmax"] <= 40, f"M2_{key} qmax {d['qmax']} > 40")
        _assert(pm["status"] == "PASS", f"M2_{key} verdict status != PASS")
        _assert(D(pm["ratio_decimal"]) == round_half_up(ratio, 18), f"M2_{key} verdict ratio_decimal mismatch")
        _assert(pm["queue_depth_max_treat"] == d["qmax"], f"M2_{key} verdict qmax mismatch")
        _assert([D(x) for x in pm["treatment_values"]] == d["treat"], f"M2_{key} verdict treat values mismatch")
        _assert([D(x) for x in pm["baseline_values"]] == d["base"], f"M2_{key} verdict base values mismatch")

    # M2 baseline cross-check against baseline_reference.json (single source)
    _assert([D(x) for x in rec["baseline_reference"]["cps_w1"]] == rec["m2"]["W1"]["base"],
            "baseline_reference.cps_w1 != baseline files")
    _assert([D(x) for x in rec["baseline_reference"]["cps_w2"]] == rec["m2"]["W2"]["base"],
            "baseline_reference.cps_w2 != baseline files")

    # auxiliary effective-events ratio must also clear the W1 gate (direction robustness)
    eff = rec["m2"]["eff_W1"]
    eff_ratio = dmean(eff["treat"]) / dmean(eff["base"])
    _assert(eff_ratio >= D(m2w1["require_treat_cps_ge"]), "aux effective_events ratio below W1 gate")

    # --- M3
    m3v = v["per_metric"]["W1"]["M3"]
    _assert(m3v["status"] == "PASS", "M3 verdict status != PASS")
    seen = set()
    for row in m3v["per_n"]:
        n = str(row["N"])
        seen.add(n)
        d = rec["m3"][n]
        _assert(d["mem"] <= d["thr"], f"M3 N={n} mem {d['mem']} > threshold {d['thr']}")
        _assert(row["pass"] is True, f"M3 N={n} verdict pass != true")
        _assert(D(row["threshold_mb"]) == d["thr"], f"M3 N={n} verdict threshold mismatch")
        _assert(D(row["treatment_mb_per_session"]) == d["mem"], f"M3 N={n} verdict mem mismatch")
    _assert(seen == {"20", "50", "100"}, "M3 per_n must cover 20/50/100")

    # --- M4
    m4 = rec["m4"]
    m4v = v["per_metric"]["W1"]["M4"]
    _assert(m4["aff_t"] <= m4["aff_b"], f"M4 affected {m4['aff_t']} > base {m4['aff_b']}")
    _assert(m4["fc"] is True, "M4 fail_closed != true")
    _assert(m4["rb"] is True, "M4 recovery_bounded != true")
    _assert(m4["tot_b"] == m4["tot_t"] == 4, f"M4 total_sessions not equal 4: {m4['tot_b']} vs {m4['tot_t']}")
    _assert(m4v["status"] == "PASS", "M4 verdict status != PASS")
    _assert(m4v["total_sessions_base"] == m4["tot_b"] == m4v["total_sessions_treat"] == m4["tot_t"],
            "M4 verdict total_sessions mismatch")
    _assert(m4v["affected_sessions_treat"] == m4["aff_t"], "M4 verdict affected mismatch")
    _assert(m4v["fail_closed"] is True and m4v["recovery_bounded"] is True, "M4 verdict fc/rb mismatch")
    _assert(m4v["recovery_elapsed_ms"] <= m4v["recovery_deadline_ms"], "M4 recovery exceeded deadline")
    return True


def check_result(rec, v):
    _assert(v["result"] in ("met", "not_met", "undecidable"), "result not in 3-value set")
    _assert(v["result"] == "met", f"result must be 'met', got {v['result']!r}")
    _assert(v["result_rule"].startswith("result = met"), "result_rule must state met rule")
    _assert(v["result_inputs"] == ["M1_W1", "M1_W2", "M2_W1", "M2_W2", "M3", "M4"],
            f"result_inputs must be exactly M1-M4, got {v['result_inputs']}")
    for forbidden in ("AEP", "SEM"):
        _assert(forbidden not in v["result_inputs"], f"{forbidden} must not be folded into result")
    for token in ("M1_W1", "M1_W2", "M2_W1", "M2_W2", "M3", "M4"):
        _assert(token in v["result_reason"], f"result_reason missing {token}")
    _assert(v["round_go"]["value"] is True, "round_go must be true when all gates pass")
    _assert("semantic_gate" in v["round_go"]["rule"] and "aep_gate" in v["round_go"]["rule"],
            "round_go rule must keep SEM/AEP separate")
    return True


def check_fields(v):
    for k in (
        "round", "model_policy", "owner_independence", "inputs", "superseded_inputs",
        "manifest_backlink", "inputs_judged", "per_metric", "result", "n_scale",
        "semantic_gate", "aep_gate", "timing_gate", "old_verdicts_untouched", "evidence_unchanged",
    ):
        _assert(k in v, f"verdict missing required field {k}")
    _assert(v["round"] == "E2b", "round != E2b")
    _assert(v["model_policy"]["provider"] == "deepseek" and v["model_policy"]["model_id"] == "deepseek-flash",
            "model_policy must be deepseek/deepseek-flash")
    _assert(v["model_policy"]["v4pro_hits"] == 0, "v4pro_hits must be 0")
    _assert(len(v["model_policy"]["evidence"]) >= 2, "model_policy needs evidence refs")
    ind = v["owner_independence"]
    _assert(ind["satisfied"] is True, "owner_independence.satisfied must be true")
    _assert("A1.2" in ind["implementers"], "implementer A1.2 must be declared")
    _assert("E2B-VERDICT" in ind["assertion"], "independence assertion must name E2B-VERDICT")
    _assert(set(v["per_metric"].keys()) == {"W1", "W2"}, "per_metric must split W1/W2")
    _assert(v["per_metric"]["W2"]["M3"]["status"] == "UNMEASURED", "W2 M3 must be UNMEASURED")
    _assert(v["per_metric"]["W2"]["M4"]["status"] == "UNMEASURED", "W2 M4 must be UNMEASURED")
    mb = v["manifest_backlink"]
    _assert(mb["primary"]["path"] == "e2b/threshold_manifest.json", "manifest backlink primary path wrong")
    _assert(mb["secondary_aep"]["path"] == "e2b/obs/threshold_manifest.secondary_aep.json",
            "manifest backlink secondary_aep path wrong")
    return True


def check_inputs(v):
    files = v["inputs"]["files"]
    _assert(len(files) >= 30, f"inputs.files coverage too small: {len(files)}")
    unchanged = v["evidence_unchanged"]["files"]
    _assert(set(files.keys()) == set(unchanged.keys()), "inputs.files != evidence_unchanged.files")
    for rel, meta in files.items():
        path = RP(rel)
        _assert(os.path.exists(path), f"input missing: {rel}")
        n, h = sha256_file(path)
        _assert(h == meta["sha256"], f"input sha256 changed: {rel}")
        _assert(n == meta["bytes"], f"input size changed: {rel}")
        un = unchanged[rel]
        _assert(un["sha256"] == meta["sha256"], f"evidence_unchanged sha256 disagrees with inputs: {rel}")
        _assert(un["bytes"] == meta["bytes"], f"evidence_unchanged size disagrees with inputs: {rel}")
    _assert(v["manifest_backlink"]["primary"]["sha256"] == files["e2b/threshold_manifest.json"]["sha256"],
            "primary manifest backlink sha != inputs sha")
    _assert(v["manifest_backlink"]["secondary_aep"]["sha256"]
            == files["e2b/obs/threshold_manifest.secondary_aep.json"]["sha256"],
            "secondary manifest backlink sha != inputs sha")
    return True


def check_timing(rec, v):
    t = rec["timing"]
    _assert(t["prereg_ms"] < t["baseline_start"], f"prereg {t['prereg_ms']} !< baseline.start {t['baseline_start']}")
    _assert(t["baseline_end"] < t["manifest_ms"], f"baseline.end {t['baseline_end']} !< manifest {t['manifest_ms']}")
    _assert(t["manifest_ms"] < t["fixed_start"], f"manifest {t['manifest_ms']} !< fixed.start {t['fixed_start']}")
    ev = v["timing_gate"]
    _assert(ev["status"] == "pass", "timing_gate.status != pass")
    for k in ("prereg_lt_baseline_start", "baseline_end_lt_manifest", "manifest_lt_fixed_start"):
        _assert(ev["evidence"][k] is True, f"timing_gate.evidence.{k} != true")
    _assert(ev["evidence"]["prereg_mtime_ms"] == t["prereg_ms"], "prereg mtime mismatch")
    _assert(ev["evidence"]["baseline_start_ms"] == t["baseline_start"], "baseline start mismatch")
    _assert(ev["evidence"]["baseline_end_ms"] == t["baseline_end"], "baseline end mismatch")
    _assert(ev["evidence"]["manifest_mtime_ms"] == t["manifest_ms"], "manifest mtime mismatch")
    _assert(ev["evidence"]["fixed_start_ms"] == t["fixed_start"], "fixed start mismatch")
    _assert(ev["evidence"]["gaps_ms"]["manifest_to_fixed_start"] > 0, "manifest_to_fixed gap <= 0")
    # secondary AEP ordering (independent gate bookkeeping)
    sect = load_json("obs", "secondary_aep_timing.json")["timing_assertions"]
    _assert(sect["fixed_end_before_manifest"] is True, "secondary AEP fixed_end !< manifest")
    _assert(sect["manifest_before_adaptive_start"] is True, "secondary AEP manifest !< adaptive_start")
    return True


def check_sem(v):
    sems = []
    for i in (1, 2, 3):
        j = load_json(f"sem_compare_r{i}.json")
        sems.append(j["owner_conclusion"]["sem"])
        _assert(j["honesty"]["a"]["honest"] is True, f"SEM r{i} baseline honesty != true")
        _assert(j["honesty"]["b"]["honest"] is True, f"SEM r{i} treatment honesty != true")
    _assert(sems == ["pass", "pass", "pass"], f"SEM not 3/3 pass: {sems}")
    _assert(v["semantic_gate"]["status"] == "pass", "semantic_gate.status != pass")
    _assert(v["semantic_gate"]["pass_count"] == "3/3", "semantic_gate.pass_count != 3/3")
    return True


def check_aep(v):
    keys = ["AEP-1", "AEP-2", "AEP-3", "AEP-4", "AEP-5",
            "aep_scale_events", "aep_migration", "aep_oom", "aep_split_brain"]
    for arm, fn in (("aep_fixed", "AEP.fixed.json"), ("aep_adaptive", "AEP.adaptive.json")):
        j = load_json("treatment_v2", arm, fn)
        _assert(j["status"] == "PASS", f"{arm} AEP status != PASS")
        for k in keys:
            _assert(j["value"][k] == "PASS", f"{arm} {k} != PASS")
    sec = load_json("obs", "threshold_manifest.secondary_aep.json")
    _assert(D(sec["aep_scale_events"]["relative_threshold"]) == D("6"), "scale_events threshold != 6")
    _assert(sec["aep_scale_events"]["thrash_max"] == 1, "thrash_max != 1")
    se_f = load_json("treatment_v2", "aep_fixed", "aep_scale_events.json")
    se_a = load_json("treatment_v2", "aep_adaptive", "aep_scale_events.json")
    _assert(se_f["ok"] is True and se_a["ok"] is True, "scale_events ok != true")
    _assert(se_f["evidence"]["scale_events_total"] <= 6, "fixed scale_events_total > 6")
    _assert(se_a["evidence"]["scale_events_total"] <= 6, "adaptive scale_events_total > 6")
    _assert(v["aep_gate"]["status"] == "pass", "aep_gate.status != pass")
    _assert(v["aep_gate"]["pass_count"] == "9/9", "aep_gate.pass_count != 9/9")
    _assert(v["aep_gate"]["scale_events"]["pass"] is True, "aep_gate scale_events.pass != true")
    return True


def check_superseded(v):
    sup = v["superseded_inputs"]
    _assert(sup["used_in_judgement"] is False, "superseded must not be used in judgement")
    judged = set()
    for arr in v["inputs_judged"].values():
        judged.update(arr)
    _assert(not any(p.startswith("e2b/treatment/") for p in judged),
            "superseded e2b/treatment/* leaked into inputs_judged")
    high_fail = 0
    for ev in sup["evidence"]:
        p = RP(ev["path"])
        _assert(os.path.exists(p), f"superseded evidence missing: {ev['path']}")
        if ev["path"].startswith("e2b/treatment/real_loop_r"):
            j = json.load(io.open(p, encoding="utf-8"))
            tf = j["evidence"]["detail"]["turns_failed"]
            _assert(tf > 0, f"{ev['path']} turns_failed must be > 0 (AR1 pre-fix)")
            _assert(tf == ev["turns_failed"], f"{ev['path']} recorded turns_failed mismatch")
            high_fail += 1
    _assert(high_fail == 3, f"expected 3 superseded real_loop high-failure records, got {high_fail}")
    for root in sup["roots"]:
        _assert(os.path.isdir(RP(root)), f"superseded root missing: {root}")
    return True


def check_n_scale(v):
    ns = v["n_scale"]
    _assert(ns["N_measured"] == [20], "N_measured must be [20]")
    for k in ("N_50", "N_100"):
        node = ns[k]
        _assert(node["status"] == "BLOCKED(resource)", f"{k}.status != BLOCKED(resource)")
        _assert("6144" in node["declared_reason"], f"{k}.declared_reason must cite 6144 floor")
        _assert(node["evidence_status"] == "unverified_declaration",
                f"{k}.evidence_status must be honestly labeled unverified_declaration")
    _assert("不外推" in ns["note"], "n_scale.note must forbid extrapolation")
    return True


def check_old_verdicts(v):
    files = v["old_verdicts_untouched"]["files"]
    _assert(len(files) == 5, f"must record exactly 5 old verdicts, got {len(files)}")
    for name, meta in files.items():
        path = RP(meta["path"])
        _assert(os.path.exists(path), f"old verdict missing: {meta['path']}")
        n, h = sha256_file(path)
        _assert(h == meta["sha256"], f"{name} verdict sha256 changed: {h} != {meta['sha256']}")
        _assert(n == meta["bytes"], f"{name} verdict size changed: {n} != {meta['bytes']}")
    for must in ("run_0", "run_e0b", "run_e0c", "run_e1", "e2"):
        _assert(must in files, f"old verdict '{must}' not recorded")
    return True


# ---------------------------------------------------------------- run
def run_all(negative: bool = False) -> int:
    timer = threading.Timer(WALL_WHOLE_S, _hard_kill)
    timer.daemon = True
    timer.start()

    results = []
    try:
        step = time.monotonic()
        progress("load")
        verdict = load_json("verdict.json")
        rec = recompute()
        check_wall("load", step)

        checks = [
            ("manifest_derivation", lambda r=rec: check_manifest_derivation(r)),
            ("metrics_decimal", lambda r=rec, v=verdict: check_metrics(r, v)),
            ("result_met", lambda r=rec, v=verdict: check_result(r, v)),
            ("required_fields", lambda v=verdict: check_fields(v)),
            ("input_shas", lambda v=verdict: check_inputs(v)),
            ("timing_gate", lambda r=rec, v=verdict: check_timing(r, v)),
            ("semantic_gate", lambda v=verdict: check_sem(v)),
            ("aep_gate", lambda v=verdict: check_aep(v)),
            ("superseded_excluded", lambda v=verdict: check_superseded(v)),
            ("n_scale", lambda v=verdict: check_n_scale(v)),
            ("old_verdict_shas", lambda v=verdict: check_old_verdicts(v)),
        ]
        for name, fn in checks:
            st = time.monotonic()
            fn()
            progress(f"check_ok:{name}")
            check_wall(f"check:{name}", st)
            results.append({"check": name, "ok": True})
            assert_resources(f"check:{name}")

        man = rec["manifest"]

        if negative:
            progress("negative_test")

            def mut_result():
                v = copy.deepcopy(verdict)
                v["result"] = "not_met"
                return lambda: check_result(rec, v)

            def mut_m1_w1():
                r = copy.deepcopy(rec)
                r["m1"]["W1"]["treat"] = Decimal("300.0")  # > 291.72 gate
                return lambda: check_metrics(r, verdict)

            def mut_m2_w1():
                r = copy.deepcopy(rec)
                r["m2"]["W1"]["treat"] = [Decimal("1.1"), Decimal("1.1"), Decimal("1.1")]
                return lambda: check_metrics(r, verdict)

            def mut_m3_n20():
                r = copy.deepcopy(rec)
                r["m3"]["20"]["mem"] = Decimal("1.21")  # > 1.208
                return lambda: check_metrics(r, verdict)

            def mut_m4_denominator():
                r = copy.deepcopy(rec)
                r["m4"]["tot_t"] = 3
                return lambda: check_metrics(r, verdict)

            def mut_timing():
                r = copy.deepcopy(rec)
                r["timing"]["prereg_ms"] = r["timing"]["baseline_start"] + 1
                return lambda: check_timing(r, verdict)

            def mut_old_sha():
                v = copy.deepcopy(verdict)
                v["old_verdicts_untouched"]["files"]["e2"]["sha256"] = "0" * 64
                return lambda: check_old_verdicts(v)

            def mut_input_sha():
                v = copy.deepcopy(verdict)
                v["evidence_unchanged"]["files"]["e2b/threshold_manifest.json"]["sha256"] = "0" * 64
                return lambda: check_inputs(v)

            def mut_superseded_used():
                v = copy.deepcopy(verdict)
                v["superseded_inputs"]["used_in_judgement"] = True
                return lambda: check_superseded(v)

            def mut_aep_merged():
                v = copy.deepcopy(verdict)
                v["result_inputs"] = list(v["result_inputs"]) + ["AEP"]
                return lambda: check_result(rec, v)

            def mut_manifest_derivation():
                r = copy.deepcopy(rec)
                r["manifest"]["metrics"]["throughput_queue"]["W1"]["require_treat_cps_ge"] = 1.0
                return lambda: check_manifest_derivation(r)

            cases = [
                ("result_not_met", mut_result()),
                ("m1_w1_gate", mut_m1_w1()),
                ("m2_w1_gate", mut_m2_w1()),
                ("m3_n20_gate", mut_m3_n20()),
                ("m4_equal_denominator", mut_m4_denominator()),
                ("timing_prereg_before_baseline", mut_timing()),
                ("old_verdict_sha", mut_old_sha()),
                ("input_sha", mut_input_sha()),
                ("superseded_excluded", mut_superseded_used()),
                ("aep_not_in_result", mut_aep_merged()),
                ("manifest_derivation", mut_manifest_derivation()),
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

        summary = {
            "RESULT": "PASS",
            "mode": "negative_test" if negative else "normal",
            "checks": results,
            "metrics": {
                "M1_W1": {"base_ms": str(rec["m1"]["W1"]["base"]),
                          "treat_ms": str(rec["m1"]["W1"]["treat"]),
                          "ratio": str(rec["m1"]["W1"]["treat"] / rec["m1"]["W1"]["base"]),
                          "gate_ratio": man["metrics"]["A_main_kernel"]["W1"]["m1_ratio"],
                          "pass": True},
                "M1_W2": {"base_ms": str(rec["m1"]["W2"]["base"]),
                          "treat_ms": str(rec["m1"]["W2"]["treat"]),
                          "ratio": str(rec["m1"]["W2"]["treat"] / rec["m1"]["W2"]["base"]),
                          "gate_ratio": man["metrics"]["A_main_kernel"]["W2"]["m1_ratio"],
                          "pass": True},
                "M2_W1": {"ratio": str(dmean(rec["m2"]["W1"]["treat"]) / dmean(rec["m2"]["W1"]["base"])),
                          "gate": man["metrics"]["throughput_queue"]["W1"]["require_treat_cps_ge"],
                          "qmax": rec["m2"]["W1"]["qmax"], "pass": True},
                "M2_W2": {"ratio": str(dmean(rec["m2"]["W2"]["treat"]) / dmean(rec["m2"]["W2"]["base"])),
                          "gate": man["metrics"]["throughput_queue"]["W2"]["require_treat_cps_ge"],
                          "qmax": rec["m2"]["W2"]["qmax"], "pass": True},
                "M3": {n: {"mem": str(d["mem"]), "thr": str(d["thr"])} for n, d in rec["m3"].items()},
                "M4": {"affected": [rec["m4"]["aff_t"], rec["m4"]["aff_b"]],
                        "total": [rec["m4"]["tot_t"], rec["m4"]["tot_b"]],
                        "fc": rec["m4"]["fc"], "rb": rec["m4"]["rb"]},
            },
            "timing": rec["timing"],
            "result": verdict["result"],
            "gates": {"semantic_gate": verdict["semantic_gate"]["status"],
                      "aep_gate": verdict["aep_gate"]["status"]},
            "wall": {"whole_s": round(time.monotonic() - _T0, 3), "whole_limit_s": WALL_WHOLE_S,
                      "step_limit_s": WALL_STEP_S, "stall_limit_s": STALL_S,
                      "resources": {"rss_mb": _rss_mb(), "avail_mb": _avail_mb()}},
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
    return run_all(negative="--negative-test" in argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
