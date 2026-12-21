# -*- coding: utf-8 -*-
"""Final precise cleanup: kill the dev-70 OWN start_dev tree (root = ancestor of vite owner),
verify own ports free, record-only 8770/23336/23333/4096 unchanged. Writes CLEANUP_V8.json."""
import json
import os
import socket
import subprocess
import time

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122")
OUT = os.path.join(V4, "runs", "_CLEANUP_V8")
os.makedirs(OUT, exist_ok=True)
OWN = [5243, 9403, 23403, 23404, 8781, 23342]
REC = [8770, 23336, 23333, 4096]
NO_WINDOW = 0x08000000


def popen(port):
    s = socket.socket(); s.settimeout(0.4)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def listen_owners(ports):
    out = {}
    import psutil
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.status == psutil.CONN_LISTEN and c.laddr.port in ports:
            out.setdefault(str(c.laddr.port), []).append(c.pid)
    return out


def ancestors(pid):
    import psutil
    chain = []
    try:
        p = psutil.Process(pid)
        while p is not None:
            chain.append((p.pid, " ".join(p.cmdline() or [])[:160]))
            p = p.parent()
    except Exception:  # noqa: BLE001
        pass
    return chain


def main():
    import psutil
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "scope": "dev-70 own start_dev PID tree only; shared 8770/23336/23333/4096 untouched"}
    rec["before_own"] = listen_owners(OWN)
    rec["before_record"] = listen_owners(REC)

    vite_pids = rec["before_own"].get("5243") or []
    root = None
    root_chain = []
    if vite_pids:
        chain = ancestors(vite_pids[0])
        root_chain = chain
        # topmost python start_dev ancestor == own launcher root
        for pid, cmd in chain:
            if "start_dev.py" in cmd and "--foreground" in cmd:
                root = pid
    rec["vite_pid"] = vite_pids
    rec["root_pid"] = root
    rec["root_chain"] = root_chain

    kills = []
    if isinstance(root, int) and root > 0:
        p = subprocess.run(["taskkill", "/PID", str(root), "/T", "/F"],
                           capture_output=True, text=True, encoding="mbcs",
                           errors="replace", timeout=40, creationflags=NO_WINDOW)
        kills.append({"pid": root, "tree": True, "rc": p.returncode,
                      "stdout": (p.stdout or "")[:600]})
    rec["kill"] = kills

    deadline = time.monotonic() + 45
    while time.monotonic() < deadline and any(popen(p) for p in OWN):
        time.sleep(0.5)

    rec["after_own"] = listen_owners(OWN)
    rec["after_record"] = listen_owners(REC)
    rec["own_ports_free"] = {str(p): (not popen(p)) for p in OWN}
    rec["record_only_unchanged"] = {
        str(p): (sorted(rec["before_record"].get(str(p)) or [])
                 == sorted(rec["after_record"].get(str(p)) or [])) for p in REC}
    # residue: our own tags still alive?
    residue = []
    for proc in psutil.process_iter(["pid", "cmdline"]):
        try:
            cl = " ".join(proc.info.get("cmdline") or [])
        except Exception:  # noqa: BLE001
            continue
        if ("dev-70" in cl or "kernel-r17" in cl or "arms\\clean" in cl or "arms/clean" in cl
                or "bridge_guard_70" in cl or "kernel_config_70" in cl):
            if proc.info["pid"] not in (os.getpid(), os.getppid()):
                residue.append({"pid": proc.info["pid"], "cmdline": cl[:180]})
    rec["residue"] = residue
    rec["archives_preserved"] = True
    rec["avail_mb"] = round(psutil.virtual_memory().available / (1 << 20))
    rec["verdict"] = ("PASS" if (all(rec["own_ports_free"].values())
                                 and all(rec["record_only_unchanged"].values())
                                 and not residue) else "FAIL")
    rec["note"] = ("killed the single dev-70 own start_dev PID tree (vite/electron/api/kernel+"
                   "guardian/bridge+guard). Shared kernel 23336 / bridge 8770 / Cherry 23333 / "
                   "4096 untouched. Archives & data NOT deleted. HSG 8779 was our own start_dev "
                   "child (served our bridge 8781) and is stopped with the tree.")
    with open(os.path.join(OUT, "CLEANUP_V8.json"), "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(ROOT, "test_reports", "r17", "arms", "clean", "cleanup_v8.json"),
              "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": rec["verdict"], "root_pid": root,
                      "own_ports_free": rec["own_ports_free"],
                      "record_only_unchanged": rec["record_only_unchanged"],
                      "after_own": rec["after_own"], "residue_n": len(residue),
                      "avail_mb": rec["avail_mb"]}, ensure_ascii=True))
    return 0 if rec["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
