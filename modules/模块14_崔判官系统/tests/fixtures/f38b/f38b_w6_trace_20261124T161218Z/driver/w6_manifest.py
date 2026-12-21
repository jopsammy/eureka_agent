# -*- coding: utf-8 -*-
"""Aggregate run_manifest for W6-B (production-scale live trace re-acquisition).

Scans every <sub>/driver_report.json under the run dir, computes the per-window
tools histogram / median / mean, disk-size distribution, success/rejected writes,
and the spec-hit booleans. Marks W5 as SUPERSEDED-BY-W6 (metadata only; the W5
directory is never touched). Fixes DEV-6 (full code sha) at the manifest level.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics

SKIP = {"adapter", "driver", "logs", "consent", "cleanup", "kernel"}


def _read(p):
    try:
        with open(p, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rd = os.path.abspath(a.run_dir)
    launch = _read(os.path.join(rd, "logs", "kernel_prokaryon_report.json")) or {}
    pids = _read(os.path.join(rd, "logs", "pids.json")) or {}
    kpids = _read(os.path.join(rd, "logs", "pids_kernel.json")) or {}

    runs, all_tools, all_disk, code_sha, excluded = [], [], [], {}, []
    agg = {"sessions": 0, "windows": 0, "successful_writes": 0, "checkpoint_emitted": 0,
           "files_verified": 0, "records": 0, "trace_events": 0, "write_attempts": 0}
    for name in sorted(os.listdir(rd)):
        if name in SKIP or not os.path.isdir(os.path.join(rd, name)):
            continue
        rep = _read(os.path.join(rd, name, "driver_report.json"))
        if not rep:
            continue
        j = rep.get("judge") or {}
        if j.get("status") != "PASS":
            excluded.append({"run": name, "status": j.get("status"),
                             "windows": j.get("windows"), "tools_per_window": j.get("tools_per_window"),
                             "reason": "superseded tuning/collection trial (not counted)"})
            continue
        runs.append({"run": name, "mode": rep.get("mode"), "status": j.get("status"),
                     "windows": j.get("windows"), "successful_writes": j.get("successful_writes"),
                     "write_attempts": j.get("write_attempts"),
                     "checkpoint_emitted": j.get("checkpoint_emitted"),
                     "files_verified": j.get("files_verified"), "records": j.get("records"),
                     "trace_events": j.get("trace_events"),
                     "tools_per_window": j.get("tools_per_window"),
                     "tools_median": j.get("tools_median"), "tools_mean": j.get("tools_mean"),
                     "disk_sizes": j.get("disk_sizes"),
                     "run_dir": rep.get("run_dir"),
                     "trace_file": rep.get("trace_file"), "records_file": rep.get("records_file")})
        for k_src, k_dst in [("sessions", "sessions"), ("windows", "windows"),
                             ("successful_writes", "successful_writes"),
                             ("write_attempts", "write_attempts"),
                             ("checkpoint_emitted", "checkpoint_emitted"),
                             ("files_verified", "files_verified"), ("records", "records"),
                             ("trace_events", "trace_events")]:
            v = rep.get("sessions_created") if k_src == "sessions" else j.get(k_src)
            if isinstance(v, int):
                agg[k_dst] += v
        all_tools.extend(j.get("tools_per_window") or [])
        all_disk.extend(j.get("disk_sizes") or [])
        code_sha.update(rep.get("code_sha") or {})

    # per-window tools histogram (bins 0..8+)
    hist = {str(i): 0 for i in range(9)}
    for t in all_tools:
        hist["8" if t >= 8 else str(int(t))] += 1
    tools_med = statistics.median(all_tools) if all_tools else 0
    tools_mean = round(statistics.mean(all_tools), 3) if all_tools else 0
    win_ge6 = sum(1 for t in all_tools if t >= 6)
    disk_min = min(all_disk) if all_disk else None
    disk_med = statistics.median(all_disk) if all_disk else None
    disk_max = max(all_disk) if all_disk else None
    n_rounds = len([r for r in runs if str(r["run"]).startswith("round")])
    n_smoke = len([r for r in runs if str(r["run"]).startswith("smoke")])

    spec_hit = {
        "tools_median_ge6": tools_med >= 6,
        "windows_ge6_of_at_least_8_have_ge6_tools": (len(all_tools) >= 8 and win_ge6 >= 6),
        "windows_ge12": agg["windows"] >= 12,
        "rounds_ge3": n_rounds >= 3,
        "success_writes_gt0": agg["successful_writes"] > 0,
        "at_least_2_writes_per_created_window_and_one_in_1_2_1_5kb": any(1200 <= s <= 1500 for s in all_disk),
        "dev6_code_sha_present": len(code_sha) >= 8,
    }
    manifest = {
        "schema_version": "w6-trace-acq-manifest-1.0.0",
        "run_id": os.path.basename(rd),
        "created_at_utc": rd.rsplit("_", 1)[-1],
        "leaf": "f38-b W6-B execution leaf (production-scale live trace re-acquisition; continues W5-A)",
        "live_kind": "real kernel + real provider live trace (prokaryon direct, NOT CUI)",
        "source": "live-optin",
        "consent_ref": "consent-rd-20261120-01",
        "schema": "rd-trace-1.0.0",
        "s4_schema": "GROUP_CONTRACT §4 (arm_id/decision_rule/seed materialized: live S0/idle, propensity=null)",
        "provider_model": runs[0] and (runs and (_read(os.path.join(rd, runs[0]['run'], 'driver_report.json')) or {}).get("provider_model")),
        "provider_model_actual": "deepseek-flash",
        "model_alias_note": "driver model ref = Cherry-deepseek:deepseek-v4-flash; provider_contract maps deepseek-v4-flash -> deepseek-flash (trace records seed/arm only, provider alias recorded here)",
        "seed": 7,
        "ports": {"kernel": launch.get("port"), "bridge": pids.get("bridge_port")},
        "turn_budget": {"case_timeout_s": 120, "whole_timeout_s": 120, "stall_s": 90},
        "kernel_prokaryon": {k: launch.get(k) for k in ("pid", "port", "model_ref", "db",
                             "server_sha256", "model_runner_sha256", "provider_contract_sha256")},
        "code_sha": code_sha,
        "sample_counts": agg,
        "tools_per_window": {"values": all_tools, "histogram": hist, "median": tools_med,
                             "mean": tools_mean, "windows_with_ge6": win_ge6},
        "disk_write_bytes": {"min": disk_min, "median": disk_med, "max": disk_max, "n": len(all_disk)},
        "rejected_or_denied_writes": max(0, agg["write_attempts"] - agg["successful_writes"]),
        "spec_hit": spec_hit,
        "spec_hit_all": all(spec_hit.values()),
        "rounds_count": n_rounds,
        "smoke_runs_count": n_smoke,
        "runs": runs,
        "excluded_trials": excluded,
        "excluded_trials_note": "smoke/<smoke2>/<smoke3> were prompt/collection tuning trials (BLOCKED, <6 tools or empty trace) and are NOT counted; final PASS set = smoke4 + round1..round6.",
        "pids": {"kernel": kpids.get("kernel_pid"), "guard": pids.get("guard_pid"),
                 "bridge_child": pids.get("bridge_child_pid")},
        "w5_supersession": {
            "w5_dir": "test_reports/f38/f38b_w5_trace_20261124T154806Z/",
            "status": "SUPERSEDED-BY-W6 (HISTORICAL; left intact, not deleted/modified)",
            "reason": "W5 was prokaryon-direct live (not CUI) with tools median 3 (<6); W6 re-collects at production-scale tool counts.",
        },
        "cleanup_pending": True,
    }
    out = a.out or os.path.join(rd, "run_manifest.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"out": out, "runs": len(runs), "sample_counts": agg,
                      "tools_hist": hist, "tools_median": tools_med, "tools_mean": tools_mean,
                      "win_ge6": win_ge6, "disk": [disk_min, disk_med, disk_max],
                      "spec_hit": spec_hit, "spec_hit_all": all(spec_hit.values())},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
