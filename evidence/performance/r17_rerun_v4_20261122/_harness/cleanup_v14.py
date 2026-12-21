# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf FRESH-RUN (F): precise own-stack cleanup + CLEANUP_V14.json.

Stops ONLY the dev-70 OWN stack by exact PID / own launchers:
  * dev (electron/vite/api)  -> start_dev.py --stop --json (own instance state)
  * kernel (23342)           -> kernel_launcher_r17.py --arm clean --stop (recorded PID)
  * bridge (8781) + guard    -> u0_bridge_standalone --stop --guard-path <bridge_guard_70.json>
Never kills by name/port; never touches shared kernel 23336 / bridge 8770 / HSG 8779 /
Cherry 23333 / dev-77. Archives/data are NOT deleted.
"""
import json
import os
import socket
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122")
OUT = os.path.join(V4, "runs", "_CLEANUP_V14")
os.makedirs(OUT, exist_ok=True)

OWN_PORTS = [5243, 9403, 23403, 23404, 8781, 23342]
RECORD_ONLY = [8770, 23336, 23333, 4096, 8779]
NO_WINDOW = 0x08000000

BOOT_ENV = {
    "EUREKA_LEASE_TTL_MS": "180000",
    "EUREKA_EXEC_CONFIG": os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                                       "kernel-data-70", "kernel_config_70.json"),
    "EUREKA_KERNEL_CONFIG_PATH": os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                                              "kernel-data-70", "kernel_config_70.json"),
    "EUREKA_KERNEL_WRITE_LAG_MS_MAX": "120000",
    "TASK_MAX_DEPTH": "3", "MAX_TOOL_ROUNDS": "12", "MAX_MODEL_CALLS": "16",
    "R17_OFFSET": "70", "R17_INSTANCE_TAG": "dev-70",
    "R17_KERNEL_PORT": "23342", "R17_CDP_PORT": "9403", "R17_VITE_PORT": "5243",
    "R17_API_PORT": "23403", "R17_BRIDGE_PORT": "8781",
    "R17_KERNEL_DATA": os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                                    "kernel-data-70"),
    "PYTHONPATH": ROOT,
}


def env():
    e = dict(os.environ)
    e.update(BOOT_ENV)
    return e


def port_open(port):
    s = socket.socket()
    s.settimeout(0.4)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def owners(ports):
    out = {}
    try:
        import psutil
        for c in psutil.net_connections(kind="inet"):
            if c.laddr and c.status == psutil.CONN_LISTEN and c.laddr.port in ports:
                out.setdefault(str(c.laddr.port), []).append(c.pid)
    except Exception as exc:  # noqa: BLE001
        out["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:120])
    return out


def run(cmd, timeout, cwd=ROOT, tag=""):
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, cwd=cwd, env=env(),
                           creationflags=NO_WINDOW)
        return {"tag": tag, "rc": p.returncode, "wall_s": round(time.monotonic() - t0, 1),
                "stdout_head": (p.stdout or "")[:900], "stderr_head": (p.stderr or "")[:400]}
    except Exception as exc:  # noqa: BLE001
        return {"tag": tag, "rc": None, "wall_s": round(time.monotonic() - t0, 1),
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:200])}


def main():
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "scope": "dev-70 own stack only (exact PID / own launchers)",
           "own_ports": OWN_PORTS, "record_only_ports": RECORD_ONLY}
    rec["before_owners_own"] = owners(OWN_PORTS)
    rec["before_owners_record_only"] = owners(RECORD_ONLY)
    rec["before_open_own"] = {str(p): port_open(p) for p in OWN_PORTS}

    rec["steps"] = {}
    rec["steps"]["dev_stop"] = run([sys.executable, os.path.join(ROOT, "start_dev.py"),
                                    "--stop", "--json"], 180, tag="start_dev_stop")
    rec["steps"]["kernel_stop"] = run([sys.executable, os.path.join(ROOT, "test_reports",
                                       "r17", "_harness", "kernel_launcher_r17.py"),
                                      "--stop", "--arm", "clean"], 60, tag="kernel_stop")
    BRIDGE_GUARD = os.path.join(ROOT, "test_reports", "r17", "arms", "clean", "gate",
                                "bridge_guard_70.json")
    MODULES = os.path.join(ROOT, "modules")
    rec["steps"]["bridge_stop"] = run([sys.executable, "-m",
                                       "妯″潡0_鏍搁€傞厤灞?u0_bridge_standalone",
                                       "--stop", "--port", "8781",
                                       "--guard-path", BRIDGE_GUARD], 40, cwd=MODULES,
                                      tag="bridge_stop")

    deadline = time.monotonic() + 60
    while time.monotonic() < deadline and any(port_open(p) for p in OWN_PORTS):
        time.sleep(0.5)

    rec["after_owners_own"] = owners(OWN_PORTS)
    rec["after_open_own"] = {str(p): port_open(p) for p in OWN_PORTS}
    rec["after_owners_record_only"] = owners(RECORD_ONLY)

    ro_unchanged = {}
    for p in RECORD_ONLY:
        a = sorted(rec["before_owners_record_only"].get(str(p)) or [])
        b = sorted(rec["after_owners_record_only"].get(str(p)) or [])
        ro_unchanged[str(p)] = (a == b)
    own_free = {str(p): (not rec["after_open_own"][str(p)]) for p in OWN_PORTS}
    rec["own_ports_free"] = own_free
    rec["record_only_unchanged"] = ro_unchanged
    rec["record_only_note"] = ("8779/23333 are NOT ours; recorded only (equal-owner check). "
                               "8770/23336/4096 must stay equal.")
    ok = all(own_free.values()) and all(ro_unchanged.values())
    rec["verdict"] = "PASS" if ok else "FAIL"
    rec["archives_preserved"] = True
    rec["note"] = ("stopped only dev-70 own stack via exact launchers; archives/data not "
                   "deleted; shared surfaces untouched (record-only).")

    p = os.path.join(OUT, "CLEANUP_V14.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    # also a non-clobbering copy in the arm evidence dir
    arm_copy = os.path.join(ROOT, "test_reports", "r17", "arms", "clean", "cleanup_v14.json")
    try:
        with open(arm_copy, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=1)
    except Exception:  # noqa: BLE001
        pass
    print(json.dumps({"verdict": rec["verdict"], "own_ports_free": own_free,
                      "record_only_unchanged": ro_unchanged,
                      "after_owners_own": rec["after_owners_own"],
                      "out": p}, ensure_ascii=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())


