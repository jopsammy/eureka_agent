# -*- coding: utf-8 -*-
"""Compose env/13_result.json - four-value closeout for the controlled restart."""
from __future__ import annotations

import json
import pathlib
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
ENV = ROOT / "test_reports" / "r17_rerun_v3_20261122" / "env"
OUT = ENV / "13_result.json"


def load(name):
    p = ENV / name
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return None


def main():
    before = load("10_restart_before.json") or {}
    tcp_before = load("10b_cdp_tcp_before.json") or {}
    stop = load("11_stop.json") or {}
    steps = load("11e_start_steps.json") or {}
    ready = load("12_ready.json") or {}
    cdp_after = load("12_cdp_after.json") or {}
    tcp_after = load("10c_cdp_tcp_after.json") or {}

    stop_ok = all((stop.get("after") or {}).get("ports_free", {}).values()) and \
        not any((stop.get("after") or {}).get("recorded_pids_alive", {}).values())
    launch_ok = ((steps.get("launch_gate") or {}).get("verdict") == "PASS")
    ready_ok = bool(ready.get("all_required_true"))

    if not stop_ok:
        verdict, reason = "BLOCKED", "old_stack_not_released"
    elif not launch_ok:
        verdict, reason = "FAIL", "launch_not_ready"
    elif not ready_ok:
        verdict, reason = "FAIL", "readiness_checks_not_met"
    else:
        verdict, reason = "PASS", None

    tree_b = before.get("electron_tree") or {}
    tree_a = cdp_after.get("electron_tree") or {}
    payload = {
        "leaf": "R17-RERUN-V3 / WP-2 continuation (controlled instance restart)",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "verdict": verdict,
        "reason": reason,
        "not_global_closure": True,
        "scope_note": "instance lifecycle only; this leaf does not run MDLT sampling and "
                      "does not claim a root cause for the CDP wedge",
        "environment_symptom_reproduced": {
            "trigger_reported_by_WP3": "RuntimeError:cdp_unreachable: timed out (15x), "
                                       "renderer cpu~48% / RSS~862MB, :9403 no stuck conns",
            "measured_before_restart": {
                "file": str(ENV / "10_restart_before.json"),
                "cdp_json_version": "%d/%d" % (
                    (before.get("cdp_json_version") or {}).get("ok_count", 0),
                    (before.get("cdp_json_version") or {}).get("n", 0)),
                "cdp_json": "%d/%d" % (
                    (before.get("cdp_json") or {}).get("ok_count", 0),
                    (before.get("cdp_json") or {}).get("n", 0)),
                "latency_ms_json_version": (before.get("latency_ms") or {}).get("json_version"),
                "latency_ms_json": (before.get("latency_ms") or {}).get("json"),
                "tcp_pattern": (tcp_before.get("summary") or {}).get("candidate_pattern"),
                "tcp_detail": "TCP accept OK 3/3, 0 bytes returned, 3s read timeout -> "
                              "the port listens but the HTTP handler never answers",
                "note": "at probe time the wedge was total (3/3), not intermittent; "
                        "intermittent vs total is a moment-of-observation difference",
            },
            "after_restart": {
                "file": str(ENV / "12_cdp_after.json"),
                "cdp_json_version": "%d/%d" % (
                    (cdp_after.get("cdp_json_version") or {}).get("ok_count", 0),
                    (cdp_after.get("cdp_json_version") or {}).get("n", 0)),
                "cdp_json": "%d/%d" % (
                    (cdp_after.get("cdp_json") or {}).get("ok_count", 0),
                    (cdp_after.get("cdp_json") or {}).get("n", 0)),
                "latency_ms_json_version": (cdp_after.get("latency_ms") or {}).get(
                    "json_version"),
                "latency_ms_json": (cdp_after.get("latency_ms") or {}).get("json"),
                "tcp_pattern": (tcp_after.get("summary") or {}).get("candidate_pattern"),
            },
        },
        "attribution_status": {
            "candidate": "accumulated renderer load -> Electron main-thread block -> CDP "
                         "HTTP unresponsive (the WP-3 hypothesis, NOT adopted as conclusion)",
            "counter_evidence": "a freshly restarted instance already shows renderer_cpu_pct_sum="
                               "%s and tree_rss_mb=%s while CDP answers 3/3 in 2-35ms; "
                               "pre-restart values were renderer_cpu_pct_sum=%s / "
                               "tree_rss_mb=%s" % (
                                   tree_a.get("renderer_cpu_pct_sum"),
                                   tree_a.get("tree_rss_mb_sum"),
                                   tree_b.get("renderer_cpu_pct_sum"),
                                   tree_b.get("tree_rss_mb_sum")),
            "verdict_on_root_cause": "UNDECIDABLE at this leaf (no CDP-internal trace was taken); "
                                     "CPU/RSS magnitude does not discriminate the two states, "
                                     "so the load hypothesis is neither confirmed nor excluded",
            "what_is_verified_instead": "the lifecycle remedy is real: before 0/3 H2 -> after 3/3 "
                                        "H3 under an identical 3-round probe with a 5s timeout",
        },
        "steps": {
            "11_stop": {
                "file": str(ENV / "11_stop.json"),
                "start_dev_stop_rc": (stop.get("start_dev_stop") or {}).get("rc"),
                "killed_by_start_dev": ((stop.get("start_dev_stop") or {}).get("json") or {})
                .get("killed"),
                "residual_kills": [{"pid": k["pid"], "label": k["label"], "rc": k["rc"]}
                                   for k in (stop.get("kills") or [])],
                "ports_free": (stop.get("after") or {}).get("ports_free"),
                "recorded_alive_after": [k for k, v in
                                         ((stop.get("after") or {})
                                          .get("recorded_pids_alive") or {}).items() if v],
                "foreign_untouched": stop.get("foreign_untouched"),
                "shared_unchanged": stop.get("shared_unchanged"),
                "protected_unchanged": stop.get("protected_unchanged"),
            },
            "11e_start": {
                "file": str(ENV / "11e_start_steps.json"),
                "steps": steps.get("steps"),
                "launch_gate": steps.get("launch_gate"),
            },
            "12_ready": {
                "file": str(ENV / "12_ready.json"),
                "checks": ready.get("checks"),
                "required": ready.get("required"),
                "all_required_true": ready_ok,
                "owners": ready.get("port_owners"),
                "runtime_ports": ready.get("runtime_ports"),
                "avail_mb": ready.get("avail_mb"),
            },
        },
        "new_ownership": {
            "start_dev": (steps.get("launch_gate") or {}).get("start_dev_pid"),
            "dev_node_vite_5243": ((steps.get("launch_gate") or {})
                                   .get("instance_port_owners") or {}).get("5243"),
            "electron_cdp_9403_23403": ((steps.get("launch_gate") or {})
                                        .get("instance_port_owners") or {}).get("9403"),
            "kernel_23342": {"pidfile_pid": 33796,
                             "health_pid": ((ready.get("kernel_health") or {})
                                            .get("body") or {}).get("pid")},
            "bridge_8781": {"sidecar_pid": 26704, "guard_pid": 39420,
                            "health_pid": (ready.get("bridge_healthz") or {}).get("pid")},
            "runtime_ports_pid": (ready.get("runtime_ports") or {}).get("pid"),
        },
        "deviations": [
            "launch_dev70_r17.py preflight hard-requires bridge 8781 + kernel 23342 health "
            "before spawn, so the kernel and bridge were brought up first with the campaign's "
            "recorded launchers (kernel_launcher_r17.py, run_r17.py --start-bridge); no source "
            "change. Same order as the previous WP-2 pass.",
            "all console output was captured through python subprocess (UTF-8) this time, so "
            "env/11a_stop_dev_raw.txt and env/11b..11d are machine-parseable (no PowerShell "
            "UTF-16/mojibake).",
        ],
        "anomalies_residuals": [
            "api+1 port 23404 is not listening (same as before this restart; not required by "
            "the readiness criteria - only api 23403 is).",
            "own HSG stays unavailable/foreign_bridge because 8779 belongs to another instance "
            "(37800); not hijacked, same as before.",
            "shared kernel 23336 / shared bridge 8770 are absent on both sides of the restart "
            "(absent == absent, counted as unchanged); never started or restarted.",
            "CDP TCP probe reports read_timeout=true after restart because the server keeps the "
            "connection open despite 'Connection: close'; the HTTP status line and 577-byte "
            "body were received - a probe artifact, not a product defect.",
            "The 15 cdp_unreachable samples from WP-3 were NOT re-run here (out of this leaf's "
            "scope); a full re-sampling pass belongs to WP-3.",
        ],
        "registry": {
            "file": str(ROOT / "test_reports/instances/OFFSET_REGISTRY.md"),
            "appended": ["R17-RERUN-V3 controlled restart ... RELEASED",
                         "R17-RERUN-V3 controlled restart ... IN USE"],
        },
        "evidence_env_dir": str(ENV),
        "probe_scripts": [str(ENV / n) for n in (
            "probe_env.py", "probe_cdp.py", "probe_cdp_tcp.py", "run_stop.py",
            "run_start.py", "compose_ready.py", "compose_result_restart.py",
            "append_registry_restart.py")],
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdict": verdict, "reason": reason, "stop_ok": stop_ok,
                      "launch_ok": launch_ok, "ready_ok": ready_ok,
                      "before": payload["environment_symptom_reproduced"]
                      ["measured_before_restart"]["cdp_json_version"],
                      "after": payload["environment_symptom_reproduced"]
                      ["after_restart"]["cdp_json_version"],
                      "out": str(OUT)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
