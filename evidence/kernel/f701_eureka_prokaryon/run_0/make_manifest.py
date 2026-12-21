"""E0 阈值 manifest 派生（primary scope）+ 基线聚合（可复算；不预设常量）。

输入（实测证据）：
  run_0/baseline/{M1,M2,M3,M4}.baseline.json
  prereg/E0_prereg.json（取 baseline fingerprint / N_sweep / W_ms / n_min_design）

输出：
  run_0/baseline/metrics.json                 基线聚合（供 manifest derived_from）
  run_0/baseline_reference.json               探针 --baseline-json 用的**扁平切片**
  run_0/threshold_manifest.json               审计/契约形态（nested；含派生规则与时序门）
  run_0/threshold_manifest.flat.json          探针 --manifest 用的扁平投影（同值）

派生规则（**先声明、后机械应用**；不因结果调整）：
  R1 noise_frac(m) = max(CV(m), (p95-p50)/p50 * 0.5)          # CV = σ/μ（基线样本）
  R2 M1: m1_ratio   = 1 - max(0.05, noise_frac(M1))
  R3 M2: m2_ratio   = 1 + max(0.10, noise_frac(M2))
         queue_bound = max(ceil(2 * p50(queue_depth_max)), 10)
  R4 M3: mem_threshold[N] = max(0, baseline_mem[N]) + max(3 * sigma_rss[N]/N, 1.0)   # MB
  R5 M4: affected_ratio 判据 = treat ≤ base；fail_closed = true；recovery_bounded = true
"""
from __future__ import annotations

import json
import math
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(ROOT, "baseline")
PREREG = os.path.abspath(os.path.join(ROOT, "..", "prereg", "E0_prereg.json"))


def load(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def pct(values, p):
    if not values:
        return None
    ordered = sorted(float(v) for v in values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * (p / 100.0)
    lo, hi = math.floor(rank), math.ceil(rank)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (rank - lo)


def cv(values):
    vals = [float(v) for v in values]
    if len(vals) < 2:
        return 0.0
    mu = statistics.fmean(vals)
    if mu == 0:
        return 0.0
    return statistics.pstdev(vals) / abs(mu)


def main() -> int:
    m1 = load(os.path.join(BASE, "M1.baseline.json"))
    m2 = load(os.path.join(BASE, "M2.baseline.json"))
    m3 = load(os.path.join(BASE, "M3.baseline.json"))
    m4 = load(os.path.join(BASE, "M4.baseline.json"))
    prereg = load(PREREG)

    # ---- M1
    _m1_detail = (m1.get("evidence") or {}).get("detail") or {}
    m1_samples = [s["m1_ms"] for s in m1["evidence"]["samples"]]
    m1_p50 = float(m1["value"])  # 与探针自报 p50 一致（A/B 同源口径）
    # p95 取探针在**全 40 样本**上的自报值（evidence.detail.p95_ms）；
    # 落盘的 evidence.samples 只是子集（5 条），不能用于分位数
    m1_p95 = float(_m1_detail.get("p95_ms") or pct(m1_samples, 95))
    m1_cv = cv(m1_samples)
    m1_noise = max(m1_cv, (m1_p95 - m1_p50) / m1_p50 * 0.5)
    m1_ratio = 1.0 - max(0.05, m1_noise)

    # ---- M2
    m2_samples = m2["evidence"]["samples"]
    t = [s["t_ms"] for s in m2_samples]
    c = [s["events_appended_total"] for s in m2_samples]
    inst = []
    for i in range(1, len(t)):
        dt = (t[i] - t[i - 1]) / 1000.0
        if dt > 0 and c[i] is not None and c[i - 1] is not None:
            inst.append((c[i] - c[i - 1]) / dt)
    m2_eps = float(m2["value"])
    m2_cv = cv(inst)
    m2_p50 = float(pct(inst, 50))
    m2_p95 = float(pct(inst, 95))
    m2_noise = max(m2_cv, (m2_p95 - m2_p50) / max(m2_p50, 1e-9) * 0.5)
    m2_ratio = 1.0 + max(0.10, m2_noise)
    qmax = [s["queue_depth_max"] for s in m2_samples if s.get("queue_depth_max") is not None]
    queue_bound = max(int(math.ceil(2 * float(pct(qmax, 50)))), 10)

    # ---- M3
    n_sweep = list(prereg["load"]["N_sweep"])
    mem = {str(k): float(v) for k, v in m3["value"].items()}
    per_n = m3["evidence"]["per_n_summary"]
    noise_path = os.path.join(BASE, "rss_noise.json")
    sigma_idle = 0.0
    if os.path.exists(noise_path):
        sigma_idle = float(load(noise_path).get("sigma_bytes") or 0.0)
    sigma_rss = {}
    mem_threshold = {}
    for n in n_sweep:
        key = str(n)
        sigma_n = float(per_n[key].get("rss_sigma_bytes") or 0.0)
        sigma = (sigma_n ** 2 + sigma_idle ** 2) ** 0.5
        sigma_rss[key] = sigma
        margin_mb = max(3.0 * sigma / (1024.0 * 1024.0) / n, 1.0)
        mem_threshold[key] = round(max(0.0, mem[key]) + margin_mb, 4)

    # ---- M4
    m4v = m4["value"]

    baseline_metrics = {
        "schema": "f701/e0-baseline-metrics/1",
        "run": "run_0",
        "arm": "baseline",
        "source": "opencode-dev (dirty=39; 见 note F-1) + fake provider",
        "window_ms": int(prereg["load"]["W_ms"]),
        "N_sweep": n_sweep,
        "N_declared": int(prereg["load"]["N_declared"]),
        "metrics": {
            "A_main_kernel": {
                "value": m1_p50, "unit": "ms", "p50": m1_p50, "p95": m1_p95,
                "samples_n": int(m1["samples_n"]),
        "samples_n_note": "M1 的 40 个样本中仅 5 条明细落盘；分位数取探针自报 p50/p95（全 40 样本）", "cv": round(m1_cv, 6),
                "status": m1["status"], "source_file": "run_0/baseline/M1.baseline.json",
            },
            "throughput_queue": {
                "value": m2_eps, "unit": "events/s",
                "throughput_eps": m2_eps, "queue_depth_max_p50": float(pct(qmax, 50)),
                "queue_depth_max_peak": float(max(qmax)) if qmax else None,
                "samples_n": len(m2_samples), "cv": round(m2_cv, 6),
                "status": m2["status"], "source_file": "run_0/baseline/M2.baseline.json",
            },
            "memory_per_session": {
                "value": mem, "unit": "MB/session",
                "mem_mb_per_session": mem,
                "rss_sigma_bytes": sigma_rss,
            "rss_sigma_idle_bytes": sigma_idle,
                "samples_n": int(m3["samples_n"]),
                "status": m3["status"], "source_file": "run_0/baseline/M3.baseline.json",
            },
            "crash_recovery": {
                "value": m4v,
                "affected_ratio": m4v["affected_ratio"],
                "fail_closed": m4v["fail_closed"],
                "recovery_bounded": m4v["recovery_bounded"],
                "samples_n": int(m4["samples_n"]),
                "status": m4["status"], "source_file": "run_0/baseline/M4.baseline.json",
            },
        },
    }

    ts = time.time()
    mtime_ms = int(ts * 1000)
    manifest = {
        "manifest_id": "f701_e0_primary@1",
        "scope": "primary",
        "run": "run_0",
        "derived_from": "run_0/baseline/metrics.json#/metrics/{metric}",
        "source_fingerprint": prereg["baseline"]["commit_or_tree_fingerprint"],
        "baseline_dirty": {
            "dirty": prereg["baseline"].get("dirty"),
            "dirty_diff_sha256": prereg["baseline"].get("dirty_diff_sha256"),
            "disclosure": "基线 = 当前 dev 核（含他支线核改动），非上游 clean opencode；结论须标注",
        },
        "samples_n": int(m1["samples_n"]),
        "samples_n_note": "M1 的 40 个样本中仅 5 条明细落盘；分位数取探针自报 p50/p95（全 40 样本）",
        "samples_n_min": int(prereg["samples"]["n_min"]),
        "samples_n_min_design": int(prereg["samples"]["n_min_design"]),
        "window_ms": int(prereg["load"]["W_ms"]),
        "noise_floor_sigma": {
            "A_main_kernel_cv": round(m1_cv, 6),
            "throughput_cv": round(m2_cv, 6),
            "rss_sigma_bytes": sigma_rss,
            "rss_sigma_idle_bytes": sigma_idle,
        },
        "derivation_rule": {
            "R1": "noise_frac(m) = max(CV(m), (p95-p50)/p50*0.5)",
            "R2": "m1_ratio = 1 - max(0.05, noise_frac(M1))",
            "R3": "m2_ratio = 1 + max(0.10, noise_frac(M2)); queue_bound = max(ceil(2*p50(queue_depth_max)),10)",
            "R4": "mem_threshold[N] = max(0, baseline_mem[N]) + max(3*sqrt(sigma@N^2+sigma@0^2)/N, 1.0) MB（sigma 来自 run_0/baseline/rss_noise.json 与 per_n_summary）",
            "R5": "affected_ratio(treat) <= affected_ratio(base); fail_closed; recovery_bounded",
            "note": "规则在看处理臂结果之前写定并机械应用；未按结果回调",
        },
        "metrics": {
            "A_main_kernel": {
                "metric": "A_main_kernel", "relative_threshold": round(m1_ratio, 6),
                "m1_ratio": round(m1_ratio, 6),
                "baseline_p50_ms": m1_p50, "baseline_p95_ms": m1_p95,
                "noise_frac": round(m1_noise, 6),
                "require_treat_p50_ms_le": round(m1_p50 * m1_ratio, 3),
            },
            "throughput_queue": {
                "metric": "throughput_queue", "relative_threshold": round(m2_ratio, 6),
                "m2_ratio": round(m2_ratio, 6), "queue_bound": queue_bound,
                "baseline_eps": m2_eps,
                "require_treat_eps_ge": round(m2_eps * m2_ratio, 4),
            },
            "memory_per_session": {
                "metric": "memory_per_session", "relative_threshold": None,
                "mem_threshold": mem_threshold, "baseline_mem": mem,
            },
            "crash_recovery": {
                "metric": "crash_recovery", "relative_threshold": None,
                "m4_components": ["affected_ratio", "fail_closed", "recovery_bounded"],
                "baseline": m4v,
            },
        },
        "mtime_gate": {
            "primary": "baseline.end < manifest.mtime < fixed.start",
            "manifest_mtime_ms": mtime_ms,
            "manifest_mtime_iso": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(ts)),
            "fixed_must_start_after_ms": mtime_ms,
        },
    }

    flat = {
        "manifest_id": manifest["manifest_id"],
        "scope": "primary",
        "m1_ratio": manifest["metrics"]["A_main_kernel"]["m1_ratio"],
        "relative_threshold_m1": manifest["metrics"]["A_main_kernel"]["relative_threshold"],
        "m2_ratio": manifest["metrics"]["throughput_queue"]["m2_ratio"],
        "relative_threshold_m2": manifest["metrics"]["throughput_queue"]["relative_threshold"],
        "queue_bound": manifest["metrics"]["throughput_queue"]["queue_bound"],
        "mem_threshold": mem_threshold,
        "m4_components": manifest["metrics"]["crash_recovery"]["m4_components"],
        "note": "flat projection of run_0/threshold_manifest.json（同值；供探针 --manifest 读取）",
    }

    baseline_ref = {
        "run": "run_0",
        "arm": "baseline",
        "source": "run_0/baseline/metrics.json（扁平切片；供探针 --baseline-json）",
        "p50_ms": m1_p50,
        "p95_ms": m1_p95,
        "throughput_eps": m2_eps,
        "mem_mb_per_session": mem,
        "affected_ratio": m4v["affected_ratio"],
        "fail_closed": m4v["fail_closed"],
        "recovery_bounded": m4v["recovery_bounded"],
    }

    out = {
        os.path.join(BASE, "metrics.json"): baseline_metrics,
        os.path.join(ROOT, "baseline_reference.json"): baseline_ref,
        os.path.join(ROOT, "threshold_manifest.json"): manifest,
        os.path.join(ROOT, "threshold_manifest.flat.json"): flat,
    }
    for path, payload in out.items():
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2, sort_keys=False)
        print("wrote", path)

    print(json.dumps({
        "M1": {"p50": m1_p50, "p95": m1_p95, "cv": round(m1_cv, 4), "noise": round(m1_noise, 4),
               "m1_ratio": round(m1_ratio, 4), "require_le": round(m1_p50 * m1_ratio, 2)},
        "M2": {"eps": round(m2_eps, 3), "cv": round(m2_cv, 4), "noise": round(m2_noise, 4),
               "m2_ratio": round(m2_ratio, 4), "queue_bound": queue_bound,
               "require_ge": round(m2_eps * m2_ratio, 3)},
        "M3": {"mem": mem, "sigma_rss": {k: round(v, 1) for k, v in sigma_rss.items()},
               "mem_threshold": mem_threshold},
        "M4": m4v,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
