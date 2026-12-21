# -*- coding: utf-8 -*-
"""N21-V8 residual exact-PID stop (own bridge 8781 survived the start_dev tree kill).

The start_dev tree kill (CLEANUP_V8RUN.json) killed the bridge guard parent but left the
standalone bridge child (pid recorded at boot = own instance). This stops ONLY that exact
recorded PID (no name/port matching), re-verifies ports, and appends `residual_stop` to
CLEANUP_V8RUN.json (original `before_*` evidence kept intact).
"""
import json
import os
import socket
import subprocess
import time

ROOT = r"D:\eureka_agent"
RUN = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "runs", "R17_ROOT_N21V8")
PATH = os.path.join(RUN, "CLEANUP_V8RUN.json")
OWN = [5243, 9403, 23403, 23404, 8781, 23342]
NO_WINDOW = 0x08000000
# exact recorded own pids (boot.json after_pids.bridge == 30768; bridge guard 19800 recorded
# in the start_dev ancestry chain at cleanup time). Never matched by name/port below.
TARGETS = [30768, 19800]


def popen(port):
    s = socket.socket()
    s.settimeout(0.4)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def listen_owners(ports):
    import psutil
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.status == psutil.CONN_LISTEN and c.laddr.port in ports:
            out.setdefault(str(c.laddr.port), []).append(c.pid)
    return out


def main():
    import psutil
    rec = json.load(open(PATH, encoding="utf-8"))
    cur = listen_owners(OWN)
    steps = []
    for target in TARGETS:
        try:
            proc = psutil.Process(target)
        except Exception:  # noqa: BLE001
            steps.append({"target_pid": target, "skipped": "not_alive"})
            continue
        cl = " ".join(proc.cmdline() or [])
        own = ("arms\\clean" in cl or "arms/clean" in cl or "bridge_guard_70" in cl
               or "kernel_config_70" in cl or "dev-70" in cl)
        step = {"target_pid": target, "own_cmdline": own, "cmdline": cl[:200]}
        if not own:
            step["skipped"] = "cmdline_not_own"
            steps.append(step)
            continue
        p = subprocess.run(["taskkill", "/PID", str(target), "/T", "/F"],
                           capture_output=True, text=True, encoding="mbcs",
                           errors="replace", timeout=60, creationflags=NO_WINDOW)
        step["rc"] = p.returncode
        step["stdout"] = (p.stdout or "")[:600]
        steps.append(step)

    deadline = time.monotonic() + 45
    while time.monotonic() < deadline and any(popen(p) for p in OWN):
        time.sleep(0.5)

    rec["residual_stop"] = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                            "steps": steps, "holders_before": cur}
    rec["after_own"] = listen_owners(OWN)
    rec["own_ports_free"] = {str(p): (not popen(p)) for p in OWN}
    residue = []
    for proc in psutil.process_iter(["pid", "cmdline"]):
        try:
            cl = " ".join(proc.info.get("cmdline") or [])
        except Exception:  # noqa: BLE001
            continue
        if ("dev-70" in cl or "kernel-r17" in cl or "arms\\clean" in cl or "arms/clean" in cl
                or "bridge_guard_70" in cl or "kernel_config_70" in cl):
            if proc.info["pid"] not in (os.getpid(), os.getppid()):
                residue.append({"pid": proc.info["pid"], "cmdline": cl[:200]})
    rec["residue"] = residue
    rec["avail_mb"] = round(psutil.virtual_memory().available / (1 << 20))
    rec["verdict"] = ("PASS" if (all(rec["own_ports_free"].values())
                                 and all(rec["record_only_unchanged"].values())
                                 and not residue
                                 and all(rec["artifacts_preserved"].values())) else "FAIL")
    with open(PATH, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": rec["verdict"], "residual_stop": step,
                      "own_ports_free": rec["own_ports_free"],
                      "after_own": rec["after_own"], "residue_n": len(residue),
                      "avail_mb": rec["avail_mb"]}, ensure_ascii=True))
    return 0 if rec["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
