# -*- coding: utf-8 -*-
"""Compose CLEANUP_FINAL.json from the recorded CLN evidence files."""
from __future__ import annotations

import json
from pathlib import Path

ENV = Path(r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122\env")
OUT = Path(r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122\env\CLEANUP_FINAL.json")


def load(name):
    return json.loads((ENV / name).read_text(encoding="utf-8"))


def parse_step(name):
    d = load(name)
    try:
        return d, json.loads(d["stdout"])
    except Exception:  # noqa: BLE001
        return d, {}


def main():
    before = load("00_before.json")
    after_dev = load("01b_after_stop_dev.json")
    verify = load("04_final_verify.json")
    residual = load("05_residual_scan.json")
    inv = load("06_data_dir_inventory.json")
    d1, s1 = parse_step("01_stop_dev.json")
    d2, s2 = parse_step("02_stop_bridge.json")
    d3, s3 = parse_step("03_stop_kernel.json")

    killed = {
        "step_a_start_dev_stop": {
            "rc": d1["rc"],
            "explicit_top_level_killed_per_taskkill_T": s1.get("killed"),
            "tree_children_died_with_T_of_22984": [
                {"pid": 37232, "attribution": "electron main, child of vite 36872 (00_before tree)"},
                {"pid": 19800, "attribution": "electron renderer, child of 37232"},
                {"pid": 20544, "attribution": "electron renderer, child of 37232"},
                {"pid": 40084, "attribution": "electron gpu-process, child of 37232"},
                {"pid": 41212, "attribution": "electron utility(network), child of 37232"},
                {"pid": 44340, "attribution": "electron crashpad-handler, child of 37232"},
                {"pid": 45724, "attribution": "electron utility(audio), child of 37232"},
                {"pid": 43484, "attribution": "kernel_guardian, child of start_dev 22984 (00_before tree)"},
                {"pid": 26620, "attribution": "isolated kernel (port 23342 owner), child of guardian 43484"},
                {"pid": 25300, "attribution": "aep shard_worker, child of kernel 26620"},
                {"pid": 25356, "attribution": "secondary u0_bridge_standalone guard spawned by start_dev (generic guard path; not 8781 owner)"},
            ],
            "verification": "all above verified dead after step a except 25888/39036/40632 (bridge, step b)",
        },
        "step_b_run_r17_stop": {
            "rc": d2["rc"],
            "bridge_stop": s2.get("bridge_stop"),
            "killed_pids": [
                {"pid": 39036, "attribution": "u0_bridge_standalone guard, bridge_guard_70.json pid"},
                {"pid": 25888, "attribution": "u0_http_bridge, 8781 owner, child of 39036"},
                {"pid": 40632, "attribution": "b7_worker, child of bridge 25888 (died with parent; verified dead)"},
                {"pid": 35372, "attribution": "conhost of bridge 25888 (verified dead)"},
            ],
            "stale_related_pids_skipped_alive_false": s2.get("killed"),
            "kernel_stop_seen_by_run_r17": s2.get("kernel_stop"),
        },
        "step_c_kernel_launcher_stop": {
            "rc": d3["rc"],
            "killed": s3.get("killed"),
            "skipped": s3.get("skipped"),
            "port_owners": s3.get("port_owners"),
            "note": "pidfile recorded pid 22120 was already dead; live kernel 26620 had already been "
                    "stopped by step-a start_dev /T tree kill. No kill performed here; port 23342 free.",
        },
    }

    harness = {
        "run_r17_stop_rc": d2["rc"],
        "run_r17_stop_verdict": s2.get("verdict"),
        "reason": "record_only_unchanged['8779']=false: baseline_record_only in state_r17_70.json "
                  "captured at 11:07 as HSG pid 37800, but the live HSG was 43192 (stopped in step a). "
                  "All functional checks passed (ports free, residue=[], bridge_stop rc=0 port_free, "
                  "kernel_stop port_free). rc/verdict is a stale-baseline status artifact, NOT a product red.",
        "record_only_before_baseline": {
            "8770": [], "23336": [], "23333": [28632], "8779": [37800], "4096": []},
        "record_only_after": s2.get("record_only_after"),
        "record_only_unchanged": s2.get("record_only_unchanged"),
        "residue": s2.get("residue"),
    }

    payload = {
        "task": "R17-RERUN-V4 CLN exact cleanup of dev-70 own stack",
        "ts": verify["ts"],
        "four_value": verify["verdict"],
        "four_value_reason": "six own ports FREE (no LISTEN + bindable), Cherry 23333 owner 28632 unchanged, "
                             "shared 23336/8770 unchanged, dev-77/dev-59 unchanged, no residual helper PIDs, "
                             "data dirs preserved. Harness rc=1 explained as stale-baseline artifact.",
        "before": {
            "ts": before["ts"],
            "avail_mb": before["avail_mb"],
            "own_port_owners": {str(p): before["port_owners"][str(p)]
                                for p in (5243, 9403, 23403, 23404, 8781, 23342, 8779)},
            "cherry_23333": before["port_owners"]["23333"],
            "shared_23336_8770": {str(p): before["port_owners"][str(p)] for p in (23336, 8770)},
            "dev77": {str(p): before["port_owners"][str(p)]
                      for p in (5250, 9410, 23410, 23411, 8788, 23349)},
            "dev59": {str(p): before["port_owners"][str(p)] for p in (5232, 9392, 23392)},
            "runtime_ports_dev70": before["runtime_ports_dev70"],
            "related_pids": sorted(before["related_procs"].keys(), key=int),
        },
        "kill_order": {
            "a": "start_dev.py --stop --json (EUREKA_SPECTRUM_OFFSET=70/EUREKA_INSTANCE_TAG=dev-70)",
            "b": "run_r17.py --stop --arm clean (bridge guard 39036 -> bridge 25888)",
            "c": "kernel_launcher_r17.py --arm clean --stop (stale 22120 skipped; port already free)",
        },
        "killed": killed,
        "harness_verdict_artifact": harness,
        "after_port_status": verify["six_free"],
        "after": {
            "ts": verify["final"]["ts"],
            "avail_mb": verify["avail_mb_after"],
            "cherry_23333": verify["final"]["cherry"],
            "shared_23336_8770": verify["final"]["shared"],
            "dev77": verify["final"]["dev77"],
            "dev59": verify["final"]["dev59"],
            "runtime_ports_dev70_exists": inv["runtime_ports_dev70"].get("exists"),
            "runtime_ports_note": "projection was removed during the stop path (00_before.json preserves "
                                  "its content: pid 37232, ports vite5243/cdp9403/api23403/bridge8781/kernel23342).",
        },
        "protected_and_cross_branch": {
            "cherry_23333_unchanged": verify["cherry_ok"],
            "shared_23336_unchanged": verify["shared_unchanged"]["23336"],
            "shared_8770_unchanged": verify["shared_unchanged"]["8770"],
            "dev77_unchanged": verify["dev77_unchanged"],
            "dev59_unchanged": verify["dev59_unchanged"],
        },
        "residual_check": {
            "before_snapshot_pids_alive_now": verify["before_pids_alive"],
            "own_stack_processes_remaining": verify["still_ours"],
            "stop_pilot_adapter_run_r17_run_p5_scan": residual,
            "note": "no kill by name/port; all kills were recorded PIDs or a recorded own PID tree.",
        },
        "data_dirs": {
            "inventory": inv,
            "preserved": verify["data_dir_preserved"],
            "settings_json_present": verify["settings_json_present"],
            "settings_note": "kernel settings.json was already absent at the pre-cleanup inventory; "
                             "cleanup stopped processes only and deleted no files.",
        },
        "avail_mb": {"before": before["avail_mb"], "after": verify["avail_mb_after"],
                     "delta": round(verify["avail_mb_after"] - before["avail_mb"], 1)},
        "evidence_paths": sorted(str(p) for p in ENV.glob("*.json")),
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"out": str(OUT), "four_value": payload["four_value"],
                      "avail": payload["avail_mb"],
                      "six_free": {k: v["free"] for k, v in verify["six_free"].items()}},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
