# -*- coding: utf-8 -*-
"""CLN final verifier: bounded wait for TIME_WAIT decay + protected/cross-branch
comparison + data-dir existence + residue check. Read-only apart from its own JSON.
"""
from __future__ import annotations

import json
import socket
import statistics
import time
from pathlib import Path

import psutil

ROOT = Path(r"D:\eureka_agent")
ENV = ROOT / "test_reports" / "r17_rerun_v4_20261122" / "env"

SIX = [5243, 9403, 23403, 23404, 8781, 23342]
CHERRY = 23333
SHARED = [23336, 8770]
DEV77 = [5250, 9410, 23410, 23411, 8788, 23349]
DEV59 = [5232, 9392, 23392]

BEFORE_DEAD = [22984, 36872, 37232, 43192, 43484, 26620, 25300, 25356,
               39036, 25888, 40632, 35372, 39316,
               3888, 10712, 25996, 27888, 30504, 32556, 32648, 33828,
               34848, 37280, 38700, 41084, 42984]


def owners(port):
    out = []
    try:
        for c in psutil.net_connections(kind="tcp"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN and c.pid:
                out.append(c.pid)
    except Exception:  # noqa: BLE001
        return None
    return sorted(set(out))


def bindable(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", int(port)))
        return True
    except OSError:
        return False
    finally:
        s.close()


def snapshot():
    return {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "six": {str(p): {"listen": owners(p), "bindable": bindable(p)} for p in SIX},
        "cherry": owners(CHERRY),
        "shared": {str(p): owners(p) for p in SHARED},
        "dev77": {str(p): owners(p) for p in DEV77},
        "dev59": {str(p): owners(p) for p in DEV59},
    }


def main():
    before = json.loads((ENV / "00_before.json").read_text(encoding="utf-8"))
    samples = []
    deadline = time.monotonic() + 25.0
    while time.monotonic() < deadline:
        s = snapshot()
        samples.append(s)
        ok = all((not v["listen"]) and v["bindable"] for v in s["six"].values())
        if ok:
            break
        time.sleep(2.0)

    final = samples[-1]
    six_free = {p: {"listen": v["listen"], "bindable": v["bindable"],
                    "free": (not v["listen"]) and v["bindable"]}
                for p, v in final["six"].items()}
    cherry_ok = final["cherry"] == before["port_owners"][str(CHERRY)] == [28632]
    shared_ok = {p: final["shared"][p] == before["port_owners"][str(p)] for p in map(str, SHARED)}
    dev77_ok = {p: final["dev77"][p] == before["port_owners"][str(p)] for p in map(str, DEV77)}
    dev59_ok = {p: final["dev59"][p] == before["port_owners"][str(p)] for p in map(str, DEV59)}
    residual_alive = [pid for pid in BEFORE_DEAD if psutil.pid_exists(pid)]

    # our own stack processes still matching attribution keys (must be empty)
    still_ours = []
    for proc in psutil.process_iter(["pid"]):
        try:
            cl = " ".join(proc.cmdline()).lower()
        except Exception:  # noqa: BLE001
            continue
        pid = proc.info["pid"]
        if any(k in cl for k in ("dev-70", "userdata-70", "kernel-data-70",
                                 "r17\\arms\\clean", "r17/arms/clean",
                                 "kernel_launcher_r17", "launch_dev70_r17",
                                 "bridge_guard_70.json")):
            still_ours.append({"pid": pid, "cmdline": cl[:200]})

    kd = ROOT / "test_reports/r17/arms/clean/kernel-data-70"
    data_dirs = {
        "kernel_data_70": kd.exists(),
        "truth_db": (kd / "truth_eureka.db").exists(),
        "kernel_config_70": (kd / "kernel_config_70.json").exists(),
        "kernel_log_dir": (kd / "logs").exists(),
        "bridge_sidecar": (ROOT / "test_reports/instances/dev-70/logs/bridge_instance.json").exists(),
        "userdata_70": (ROOT / "test_reports/r17/arms/clean/userData-70").exists(),
    }
    # settings.json is NOT a data-dir-preservation target; it was already absent in the
    # pre-cleanup listing (18:20 inventory: logs/, kernel_config_70.json, kernel_pid_70.json,
    # truth_eureka.db*). Cleanup only stopped processes and never deleted files.
    settings_json_present = (kd / "settings.json").exists()
    data_dir_preserved = (data_dirs["kernel_data_70"] and data_dirs["truth_db"]
                          and data_dirs["kernel_log_dir"] and data_dirs["bridge_sidecar"]
                          and data_dirs["userdata_70"])
    vm = psutil.virtual_memory()
    verdict = ("PASS" if (all(v["free"] for v in six_free.values())
                          and cherry_ok and all(shared_ok.values())
                          and all(dev77_ok.values()) and all(dev59_ok.values())
                          and not residual_alive and not still_ours
                          and data_dir_preserved)
               else "FAIL")
    payload = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "samples_n": len(samples),
        "first_ts": samples[0]["ts"],
        "final": final,
        "six_free": six_free,
        "cherry_ok": cherry_ok,
        "shared_unchanged": shared_ok,
        "dev77_unchanged": dev77_ok,
        "dev59_unchanged": dev59_ok,
        "before_pids_alive": residual_alive,
        "still_ours": still_ours,
        "data_dirs": data_dirs,
        "settings_json_present": settings_json_present,
        "data_dir_preserved": data_dir_preserved,
        "avail_mb_before": before["avail_mb"],
        "avail_mb_after": round(vm.available / 1048576, 1),
        "verdict": verdict,
    }
    (ENV / "04_final_verify.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                                              encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
