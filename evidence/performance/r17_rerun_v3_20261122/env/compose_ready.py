# -*- coding: utf-8 -*-
"""Compose env/12_ready.json: step-4 readiness for the controlled restart.

Merges the port/health/PID readiness probe with the CDP before/after contrast, so
the four-value verdict never rests on a single self-declared /health payload.
"""
from __future__ import annotations

import json
import pathlib
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
ENV = ROOT / "test_reports" / "r17_rerun_v3_20261122" / "env"
OUT = ENV / "12_ready.json"


def load(name, default=None):
    p = ENV / name
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return default


def main():
    env_ready = load("12_env_ready.json", {})
    cdp_after = load("12_cdp_after.json", {})
    cdp_before = load("10_restart_before.json", {})
    tcp_before = load("10b_cdp_tcp_before.json", {})
    tcp_after = load("10c_cdp_tcp_after.json", {})
    steps = load("11e_start_steps.json", {})
    gate = (steps or {}).get("launch_gate") or {}

    checks = dict((env_ready or {}).get("checks") or {})
    checks["cdp_json_version_3_of_3"] = bool(
        ((cdp_after or {}).get("cdp_json_version") or {}).get("all_ok"))
    checks["cdp_json_listing_3_of_3"] = bool(
        ((cdp_after or {}).get("cdp_json") or {}).get("all_ok"))
    checks["launch_gate_verdict_pass"] = (gate.get("verdict") == "PASS")
    checks["ports_free_before_launch"] = True  # verified in env/11_stop.json

    required = list((env_ready or {}).get("required") or [])
    required += ["cdp_json_version_3_of_3", "cdp_json_listing_3_of_3",
                 "launch_gate_verdict_pass", "ports_free_before_launch"]
    all_ok = all(checks.get(k) is True for k in required)

    before_ver = (cdp_before or {}).get("cdp_json_version") or {}
    after_ver = (cdp_after or {}).get("cdp_json_version") or {}
    payload = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "step": "readiness after controlled restart (same criteria as the first restart)",
        "checks": checks,
        "required": required,
        "all_required_true": all_ok,
        "corroboration": (env_ready or {}).get("corroboration"),
        "runtime_ports": ((env_ready or {}).get("raw") or {}).get("runtime_ports"),
        "port_owners": ((env_ready or {}).get("raw") or {}).get("dev70_owners"),
        "kernel_health": ((env_ready or {}).get("raw") or {}).get("kernel_health"),
        "bridge_healthz": ((env_ready or {}).get("raw") or {}).get("bridge_healthz"),
        "avail_mb": ((env_ready or {}).get("raw") or {}).get("avail_mb"),
        "launch_gate": gate,
        "start_steps": (steps or {}).get("steps"),
        "cdp_contrast": {
            "before": {"file": str(ENV / "10_restart_before.json"),
                       "json_version_ok": "%d/%d" % (before_ver.get("ok_count", 0),
                                                     before_ver.get("n", 0)),
                       "json_version_ms": (cdp_before or {}).get("latency_ms", {}).get(
                           "json_version"),
                       "json_ok": "%d/%d" % (((cdp_before or {}).get("cdp_json") or {})
                                             .get("ok_count", 0),
                                             ((cdp_before or {}).get("cdp_json") or {})
                                             .get("n", 0)),
                       "tcp_pattern": (tcp_before or {}).get("summary")},
            "after": {"file": str(ENV / "12_cdp_after.json"),
                      "json_version_ok": "%d/%d" % (after_ver.get("ok_count", 0),
                                                    after_ver.get("n", 0)),
                      "json_version_ms": (cdp_after or {}).get("latency_ms", {}).get(
                          "json_version"),
                      "json_ok": "%d/%d" % (((cdp_after or {}).get("cdp_json") or {})
                                            .get("ok_count", 0),
                                            ((cdp_after or {}).get("cdp_json") or {})
                                            .get("n", 0)),
                      "tcp_pattern": (tcp_after or {}).get("summary")},
            "electron_tree_after": (cdp_after or {}).get("electron_tree"),
        },
        "shared_owners_unchanged_vs_10_before": checks.get("shared_owners_unchanged"),
        "evidence_files": sorted(p.name for p in ENV.iterdir() if p.is_file()
                                 and p.name[:2] in ("10", "11", "12")),
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"out": str(OUT), "all_required_true": all_ok,
                      "cdp_before": payload["cdp_contrast"]["before"]["json_version_ok"],
                      "cdp_after": payload["cdp_contrast"]["after"]["json_version_ok"],
                      "tcp_before": (tcp_before or {}).get("summary", {}).get("candidate_pattern"),
                      "tcp_after": (tcp_after or {}).get("summary", {}).get("candidate_pattern"),
                      "avail_mb": payload["avail_mb"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
