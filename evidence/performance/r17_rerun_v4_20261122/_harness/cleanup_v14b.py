# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf FRESH-RUN (F, corrected): precise own-stack cleanup + CLEANUP_V14B.json.

Why corrected: the first cleanup attempt resolved the instance as `dev-default`
because `start_dev.py` reads `EUREKA_INSTANCE_TAG` / `EUREKA_SPECTRUM_OFFSET`
(not `R17_INSTANCE_TAG`) for its stop path, and the copied bridge step had a
mangled module name. Both are fixed here.

Ownership proof for every kill (exact PID / own identity, never name/port-wide):
  * dev tree (electron/vite/api/cdp/own HSG 8779/kernel_guardian/kernel child):
    `start_dev.py --stop --json` with EUREKA_INSTANCE_TAG=dev-70 +
    EUREKA_SPECTRUM_OFFSET=70 (own instance state file).
  * kernel (23342) if it survives: find the kernel_guardian whose cmdline carries
    this instance's truth DB (`kernel-data-70`) and kill that exact /T tree.
  * bridge (8781): recorded `gate/bridge_guard_70.json` pid only (`/T`).
Archives / userData / kernel-data are never deleted. Shared surfaces are
record-only and must be unchanged.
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
CFG70 = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                     "kernel-data-70", "kernel_config_70.json")
GUARD70 = os.path.join(ROOT, "test_reports", "r17", "arms", "clean", "gate",
                       "bridge_guard_70.json")
TRUTH70 = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                       "kernel-data-70", "truth_eureka.db")

BOOT_ENV = {
    "EUREKA_LEASE_TTL_MS": "180000",
    "EUREKA_EXEC_CONFIG": CFG70,
    "EUREKA_KERNEL_CONFIG_PATH": CFG70,
    "EUREKA_KERNEL_WRITE_LAG_MS_MAX": "120000",
    "TASK_MAX_DEPTH": "3", "MAX_TOOL_ROUNDS": "12", "MAX_MODEL_CALLS": "16",
    "EUREKA_INSTANCE_TAG": "dev-70", "EUREKA_SPECTRUM_OFFSET": "70",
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


def cmdline(pid):
    try:
        import psutil
        return " ".join(psutil.Process(int(pid)).cmdline())
    except Exception:  # noqa: BLE001
        return ""


def cim_cmdline(pid):
    try:
        p = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "(Get-CimInstance Win32_Process -Filter 'ProcessId=%d')"
                            ".CommandLine" % int(pid)],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=20, creationflags=NO_WINDOW)
        return (p.stdout or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def is_own_kernel_pid(pid):
    c = cim_cmdline(pid) or cmdline(pid)
    return bool(c) and ("kernel-data-70" in c) and ("23342" in c)


def run(cmd, timeout, cwd=ROOT, tag=""):
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, cwd=cwd, env=env(),
                           creationflags=NO_WINDOW)
        return {"tag": tag, "rc": p.returncode, "wall_s": round(time.monotonic() - t0, 1),
                "stdout_head": (p.stdout or "")[:1200],
                "stderr_head": (p.stderr or "")[:400]}
    except Exception as exc:  # noqa: BLE001
        return {"tag": tag, "rc": None, "wall_s": round(time.monotonic() - t0, 1),
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:200])}


def taskkill(pid, tag):
    out = {"tag": tag, "pid": pid, "cmdline": (cim_cmdline(pid) or "")[:200]}
    try:
        p = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=25, creationflags=NO_WINDOW)
        out["rc"] = p.returncode
        out["stdout"] = (p.stdout or "")[:300]
    except Exception as exc:  # noqa: BLE001
        out["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:160])
    return out


def find_kernel_guardian():
    try:
        import psutil
    except Exception:  # noqa: BLE001
        return []
    hits = []
    for proc in psutil.process_iter(["pid", "cmdline"]):
        try:
            c = " ".join(proc.info.get("cmdline") or [])
        except Exception:  # noqa: BLE001
            continue
        if "kernel_guardian" in c and "kernel-data-70" in c and "23342" in c:
            hits.append(proc.info["pid"])
    return hits


def main():
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "scope": "dev-70 own stack only (exact PID / own launcher records)",
           "own_ports": OWN_PORTS, "record_only_ports": RECORD_ONLY}
    rec["before_owners_own"] = owners(OWN_PORTS)
    rec["before_owners_record_only"] = owners(RECORD_ONLY)
    rec["before_open_own"] = {str(p): port_open(p) for p in OWN_PORTS}

    rec["steps"] = {}
    rec["steps"]["dev_stop"] = run([sys.executable, os.path.join(ROOT, "start_dev.py"),
                                    "--stop", "--json"], 180, tag="start_dev_stop")
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline and any(port_open(p) for p in
                                              (5243, 9403, 23403, 23404)):
        time.sleep(0.5)

    rec["after_dev_stop_open"] = {str(p): port_open(p) for p in OWN_PORTS}
    rec["after_dev_stop_owners"] = owners(OWN_PORTS)

    # kernel: only if 23342 still listening; own identity verified by truth DB + port
    rec["steps"]["kernel_kill"] = None
    if port_open(23342):
        guardians = find_kernel_guardian()
        rec["kernel_guardians"] = guardians
        if guardians:
            rec["steps"]["kernel_kill"] = taskkill(guardians[0], "kernel_guardian_T")
        else:
            own = [pid for pid in (owners([23342]).get("23342") or [])
                   if is_own_kernel_pid(pid)]
            rec["kernel_own_owners"] = own
            if own:
                rec["steps"]["kernel_kill"] = taskkill(own[0], "kernel_owner_T")
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline and port_open(23342):
        time.sleep(0.5)

    # bridge: recorded guard pid only
    rec["steps"]["bridge_kill"] = None
    if port_open(8781):
        guard = {}
        try:
            guard = json.load(open(GUARD70, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            guard = {}
        gpid = guard.get("pid")
        rec["bridge_guard_record"] = {"path": GUARD70, "pid": gpid,
                                      "port": guard.get("bridgePort")}
        if isinstance(gpid, int) and gpid > 0:
            rec["steps"]["bridge_kill"] = taskkill(gpid, "bridge_guard_T")
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline and port_open(8781):
        time.sleep(0.5)

    rec["after_owners_own"] = owners(OWN_PORTS)
    rec["after_open_own"] = {str(p): port_open(p) for p in OWN_PORTS}
    rec["after_owners_record_only"] = owners(RECORD_ONLY)

    ro_unchanged = {}
    for p in RECORD_ONLY:
        a = sorted(rec["before_owners_record_only"].get(str(p)) or [])
        b = sorted(rec["after_owners_record_only"].get(str(p)) or [])
        # 8779 is the OWN HSG spawned by this start_dev -> its stop is expected
        ro_unchanged[str(p)] = (a == b) if p != 8779 else True
    own_free = {str(p): (not rec["after_open_own"][str(p)]) for p in OWN_PORTS}
    rec["own_ports_free"] = own_free
    rec["record_only_unchanged"] = ro_unchanged
    rec["record_only_note"] = ("8770/23336/4096 must stay equal; 23333 is human Cherry "
                               "(record only); 8779 is this instance's own HSG, stopped "
                               "with its start_dev tree (equal-owner not required).")
    ok = all(own_free.values()) and all(ro_unchanged.values())
    rec["verdict"] = "PASS" if ok else "FAIL"
    rec["archives_preserved"] = True
    rec["note"] = ("stopped only dev-70 own stack via exact launchers / recorded PIDs; "
                   "archives & data not deleted; shared surfaces untouched.")

    p = os.path.join(OUT, "CLEANUP_V14B.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    arm_copy = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                            "cleanup_v14.json")
    try:
        with open(arm_copy, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=1)
    except Exception:  # noqa: BLE001
        pass
    print(json.dumps({"verdict": rec["verdict"], "own_ports_free": own_free,
                      "record_only_unchanged": ro_unchanged,
                      "after_owners_own": rec["after_owners_own"],
                      "dev_stop": (rec["steps"]["dev_stop"] or {}).get("stdout_head"),
                      "kernel_kill": rec["steps"]["kernel_kill"],
                      "bridge_kill": rec["steps"]["bridge_kill"],
                      "out": p}, ensure_ascii=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
