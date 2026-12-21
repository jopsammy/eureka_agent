# -*- coding: utf-8 -*-
"""Compose env/result.json (four-value closeout) from measured evidence files."""
from __future__ import annotations

import json
import pathlib
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
ENV = ROOT / "test_reports" / "r17_rerun_v3_20261122" / "env"


def load(name):
    p = ENV / name
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.is_file() else None


def load_console_json(name):
    """Console capture may be mojibake (PowerShell native-stdout decode); regex the
    ASCII key fields out so evidence stays honest instead of failing to parse."""
    p = ENV / name
    if not p.is_file():
        return None, "missing"
    txt = p.read_text(encoding="utf-8-sig", errors="replace")
    try:
        return json.loads(txt), "valid_json"
    except Exception:  # noqa: BLE001
        pass
    import re
    out = {}
    m = re.search(r'"status":\s*"([a-z_]+)"', txt)
    if m:
        out["status"] = m.group(1)
    m = re.search(r'"action":\s*"([a-z_]+)"', txt)
    if m:
        out["action"] = m.group(1)
    m = re.search(r'"ports_released":\s*(true|false)', txt)
    if m:
        out["ports_released"] = (m.group(1) == "true")
    m = re.search(r'"cleaned_up":\s*(true|false)', txt)
    if m:
        out["cleaned_up"] = (m.group(1) == "true")
    m = re.search(r'"instance_ports":\s*\[([0-9,\s]*)\]', txt)
    if m:
        out["instance_ports"] = [int(x) for x in m.group(1).split(",") if x.strip()]
    m = re.search(r'"killed":\s*(\[\[.*?\]\])', txt)
    if m:
        try:
            out["killed"] = json.loads(m.group(1))
        except Exception:  # noqa: BLE001
            out["killed_raw"] = m.group(1)
    m = re.search(r'"guard_stops":\s*(\[[^\]]*\])', txt)
    if m:
        out["guard_stops"] = m.group(1)
    return out, "console_capture_partial(regex: CJK warning mojibake broke JSON quoting)"


def main():
    before = load("00_before.json")
    stop, stop_parse = load_console_json("01_stop_dev.json")
    residual = load("02_stop_residual.json")
    archive = load("03_archive_check.json")
    gate = load("03_launch_gate.json")
    kernel_gate = load("03a_kernel_gate.json")
    ready = load("04_ready.json")
    pre = load("03_prelaunch_ports.json")

    required_ok = bool(ready and ready.get("all_required_true"))
    ports_all_free_before_launch = bool(pre) and all(
        len(v) == 0 for v in pre["dev70"].values())

    if not ports_all_free_before_launch:
        verdict, reason = "BLOCKED", "port_occupied"
    elif not (gate and gate.get("verdict") == "PASS"):
        verdict, reason = "FAIL", "launch_not_ready"
    elif not required_ok:
        verdict, reason = "FAIL", "readiness_checks_not_met"
    else:
        verdict, reason = "PASS", None

    payload = {
        "leaf": "R17-RERUN-V3 / WP-2 (instance environment)",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "verdict": verdict,
        "reason": reason,
        "not_global_closure": True,
        "scope_note": "instance lifecycle only; no MDLT sampling run by this leaf",
        "steps": {
            "00_before": {
                "file": str(ENV / "00_before.json"),
                "avail_mb": (before or {}).get("avail_mb"),
                "dev70_owners": ((before or {}).get("port_owners") or {}).get("dev70"),
                "shared_owners": ((before or {}).get("port_owners") or {}).get("shared"),
            },
            "01_stop_dev": {
                "file": str(ENV / "01_stop_dev.json"),
                "parse_mode": stop_parse,
                "status": (stop or {}).get("status"),
                "killed": (stop or {}).get("killed"),
                "instance_ports": (stop or {}).get("instance_ports"),
                "ports_released": (stop or {}).get("ports_released"),
                "guard_stops": (stop or {}).get("guard_stops"),
                "second_source": "env/02_stop_residual.json (independent port/PID measurement)",
            },
            "02_stop_residual": {
                "file": str(ENV / "02_stop_residual.json"),
                "ports_free": (residual or {}).get("ports_free"),
                "recorded_alive_after": [r["pid"] for r in
                                         (residual or {}).get("recorded_pids_status", [])
                                         if r["alive"]],
                "shared_unchanged": all(v["same"] for v in
                                        (residual or {}).get("shared_unchanged", {}).values()),
                "protected_others_unchanged": all(
                    v["same"] for v in
                    (residual or {}).get("protected_others_unchanged", {}).values()),
                "kill_commands": (residual or {}).get("kill_commands"),
            },
            "03_archive": {
                "file": str(ENV / "03_archive_check.json"),
                "invalidated_md_exists": (archive or {}).get("invalidated_md_exists"),
                "samples_is_old_aggregate": (archive or {}).get("samples_is_old_aggregate"),
                "invalid_runs_file_count": (archive or {}).get("invalid_runs_file_count"),
                "evidence_deleted": (archive or {}).get("evidence_deleted"),
                "action": (archive or {}).get("action"),
            },
            "03_prelaunch_ports": {
                "file": str(ENV / "03_prelaunch_ports.json"),
                "dev70_all_free": ports_all_free_before_launch,
                "avail_mb": (pre or {}).get("avail_mb"),
            },
            "03_launch": {
                "console_capture": str(ENV / "03_launch.txt"),
                "authoritative_gate_json": str(ENV / "03_launch_gate.json"),
                "source_gate_json": str(ROOT / "test_reports/r17/arms/clean/gate/launch_dev70_70.json"),
                "value": (gate or {}).get("value"),
                "verdict": (gate or {}).get("verdict"),
                "start_dev_pid": (gate or {}).get("start_dev_pid"),
                "dev_pid": (gate or {}).get("dev_pid"),
                "dev_alive": (gate or {}).get("dev_alive"),
                "instance_port_owners": (gate or {}).get("instance_port_owners"),
                "related_pids": (gate or {}).get("related_pids"),
                "kernel_gate": {
                    "file": str(ENV / "03a_kernel_gate.json"),
                    "kernel_pid": ((kernel_gate or {}).get("kernel") or {}).get("pid"),
                    "healthz": (kernel_gate or {}).get("healthz"),
                    "session_status": (kernel_gate or {}).get("session_status"),
                    "provider_key_injected": (kernel_gate or {}).get("provider_key_injected"),
                    "key_persisted": (kernel_gate or {}).get("key_persisted"),
                    "window_env": (kernel_gate or {}).get("window_env"),
                },
                "bridge_guard": {"file": str(ENV / "03b_bridge_guard.json")},
            },
            "04_ready": {
                "file": str(ENV / "04_ready.json"),
                "checks": (ready or {}).get("checks"),
                "required": (ready or {}).get("required"),
                "all_required_true": required_ok,
                "corroboration": (ready or {}).get("corroboration"),
                "runtime_ports": (ready or {}).get("raw", {}).get("runtime_ports"),
                "owners": (ready or {}).get("raw", {}).get("dev70_owners"),
                "avail_mb": (ready or {}).get("raw", {}).get("avail_mb"),
            },
        },
        "deviations": [
            "launch_dev70_r17.py preflight (evaluate()) hard-requires dedicated bridge 8781 "
            "healthy AND isolated kernel 23342 /healthz+/session/status 200 before any spawn; "
            "a literal cold '--arm clean' launch after stopping bridge+kernel would therefore "
            "BLOCK(infra_absent). Brought both up first with the campaign's own recorded harness "
            "launchers (kernel_launcher_r17.py, run_r17.py --start-bridge) - no source change - "
            "then ran the named launch_dev70_r17.py --arm clean.",
            "console captures from PowerShell redirection are UTF-16LE; converted to UTF-8 in "
            "place (text preserved). Authoritative launcher/kernel gate JSONs copied verbatim "
            "into env/ as 03_launch_gate.json / 03a_kernel_gate.json.",
            "03_launch.txt console tail is partly mojibake (PowerShell native-stdout decode); the "
            "authoritative record for launch status is the launcher-written gate JSON.",
            "01_stop_dev.json is the same kind of console capture: the CJK 'warnings' string is "
            "mojibake and broke JSON quoting at char ~829, so it is not machine-parseable as a "
            "whole. Key ASCII fields were extracted by regex; the independent second source for "
            "the stop is env/02_stop_residual.json (measured port owners + PID liveness).",
        ],
        "anomalies_residuals": [
            "HSG 8779 is owned by another instance (pid 37800); own HSG reports "
            "unavailable/foreign_bridge and was NOT hijacked (same as pre-restart state).",
            "api+1 port 23404 is not listening (also absent in the before snapshot); only api "
            "23403 is required and listening.",
            "recorded parents 7628 (kernel) and 36056 (bridge guard) were already dead before "
            "any action; no guardian respawn observed after the exact-PID stops.",
            "shared kernel 23336 / shared bridge 8770 are absent (not listening) both before and "
            "after; compared as 'absent == absent' (unchanged), never started/restarted.",
            "HSG 8779 (37800) and human Cherry 23333 (28632) owners identical before and after.",
        ],
        "registry": {
            "file": str(ROOT / "test_reports/instances/OFFSET_REGISTRY.md"),
            "mode": "append only (2 rows: RELEASED old stack, IN USE R17-RERUN-V3)",
        },
        "evidence_env_dir": str(ENV),
        "probe_scripts": [
            str(ENV / "probe_env.py"), str(ENV / "record_stop_residual.py"),
            str(ENV / "check_archive.py"), str(ENV / "append_registry.py"),
            str(ENV / "compose_result.py"),
        ],
    }
    (ENV / "result.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdict": verdict, "reason": reason,
                      "required_all_true": required_ok,
                      "ports_all_free_before_launch": ports_all_free_before_launch,
                      "out": str(ENV / "result.json")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
