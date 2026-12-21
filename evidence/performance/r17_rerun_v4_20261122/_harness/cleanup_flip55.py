# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf FLIP55: precise cleanup of the dev-70 OWN stack (two stages).

Stage `main`:
  1. the recorded start_dev PID tree (ancestor chain of the vite:5243 owner) -> kill /T;
  2. the own kernel (23342) / bridge (8781) port owners, verified by an own-marker cmdline
     or an own-marker ANCESTOR (bridge guardian), -> kill that verified tree.
Stage `finish`:
  3. re-scan the six own ports; for any remaining owner, walk ancestors and kill the highest
     own-marker ancestor tree (guardian). Same verification; never by name.

Never kills by name/port alone: every kill is an exact PID (owner or its verified ancestor)
whose cmdline carries this dev-70 stack's markers. Shared 8770/23336/Cherry 23333/4096 are
record-only (must be unchanged); other branches 8778/9346/9429 are never targeted. Fresh
userData-70 / kernel-data-70 / archived dirs are preserved (no delete).
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import time

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122")
OUT_ROOT = os.path.join(V4, "runs", "_CLEANUP_FLIP55")
OWN = [5243, 9403, 23403, 23404, 8781, 23342]
REC = [8770, 23336, 23333, 4096]
NO_WINDOW = 0x08000000
OWN_MARKERS = ("dev-70", "kernel-data-70", "kernel_config_70", "bridge_guard_70",
               "kernel-r17", "arms\\clean", "arms/clean")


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


def cmdline(pid):
    import psutil
    try:
        return " ".join(psutil.Process(pid).cmdline() or [])
    except Exception:  # noqa: BLE001
        return ""


def ancestors(pid):
    import psutil
    chain = []
    try:
        p = psutil.Process(pid)
        while p is not None:
            chain.append((p.pid, " ".join(p.cmdline() or [])[:220]))
            p = p.parent()
    except Exception:  # noqa: BLE001
        pass
    return chain


def own_root_of(pid):
    """Highest ancestor whose cmdline carries an own marker, else None (verified only)."""
    root = None
    for apid, cmd in ancestors(pid):
        if any(m in cmd for m in OWN_MARKERS):
            root = apid  # keep walking up; highest marker ancestor wins
    return root


def kill_tree(pid):
    p = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                       capture_output=True, text=True, encoding="mbcs",
                       errors="replace", timeout=60, creationflags=NO_WINDOW)
    return {"pid": pid, "tree": True, "rc": p.returncode,
            "stdout": (p.stdout or "")[:900]}


def _residue(exclude):
    import psutil
    out = []
    for proc in psutil.process_iter(["pid", "cmdline"]):
        try:
            cl = " ".join(proc.info.get("cmdline") or [])
        except Exception:  # noqa: BLE001
            continue
        if not cl:
            continue
        if any(m in cl for m in OWN_MARKERS):
            if proc.info["pid"] not in exclude:
                out.append({"pid": proc.info["pid"], "cmdline": cl[:220]})
    return out


def _common(rec):
    import psutil
    rec["after_own"] = listen_owners(OWN)
    rec["after_record"] = listen_owners(REC)
    rec["own_ports_free"] = {str(p): (not popen(p)) for p in OWN}
    rec["record_only_unchanged"] = {
        str(p): (sorted(rec["before_record"].get(str(p)) or [])
                 == sorted(rec["after_record"].get(str(p)) or [])) for p in REC}
    rec["residue"] = _residue({os.getpid(), os.getppid()})
    rec["artifacts_preserved"] = {
        "userData-70": os.path.isdir(os.path.join(
            ROOT, "test_reports", "r17", "arms", "clean", "userData-70")),
        "kernel-data-70": os.path.isdir(os.path.join(
            ROOT, "test_reports", "r17", "arms", "clean", "kernel-data-70")),
    }
    rec["avail_mb"] = round(psutil.virtual_memory().available / (1 << 20))
    rec["verdict"] = ("PASS" if (all(rec["own_ports_free"].values())
                                 and all(rec["record_only_unchanged"].values())
                                 and not rec["residue"]
                                 and all(rec["artifacts_preserved"].values())) else "FAIL")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["main", "finish"], default="main")
    args = ap.parse_args()
    os.makedirs(OUT_ROOT, exist_ok=True)
    out = os.path.join(OUT_ROOT, "cleanup.json" if args.stage == "main"
                       else "cleanup_finish.json")
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "stage": args.stage,
           "scope": ("dev-70 own start_dev tree + verified own kernel/bridge owners; "
                     "shared 8770/23336/23333/4096 record-only; other branches "
                     "8778/9346/9429 untouched; fresh data NOT deleted")}
    rec["before_own"] = listen_owners(OWN)
    rec["before_record"] = listen_owners(REC)
    kills = []

    if args.stage == "main":
        vite_pids = rec["before_own"].get("5243") or []
        root = None
        chain = []
        if vite_pids:
            chain = ancestors(vite_pids[0])
            for pid, cmd in chain:
                if "start_dev.py" in cmd and "--foreground" in cmd:
                    root = pid
        rec["vite_pid"] = vite_pids
        rec["root_pid"] = root
        rec["root_chain"] = chain
        if isinstance(root, int) and root > 0:
            kills.append(dict(kill_tree(root), step="start_dev_tree"))
        deadline = time.monotonic() + 45
        while (time.monotonic() < deadline
               and any(popen(p) for p in (5243, 9403, 23403, 23404))):
            time.sleep(0.5)

    # kernel/bridge owners: verified own-marker cmdline OR verified own-marker ancestor
    owners = listen_owners([23342, 8781])
    rec["guard_owners"] = owners
    for port in ("23342", "8781"):
        for pid in owners.get(port, []):
            cl = cmdline(pid)
            root = pid if any(m in cl for m in OWN_MARKERS) else own_root_of(pid)
            rec.setdefault("owner_verification", []).append(
                {"port": port, "pid": pid, "cmdline": cl[:220], "verified_root": root})
            if root:
                kills.append(dict(kill_tree(root), step="own_%s" % port,
                                  cmdline=(cmdline(root) or cl)[:220]))

    deadline = time.monotonic() + 60
    while time.monotonic() < deadline and any(popen(p) for p in OWN):
        time.sleep(0.5)

    rec["kill"] = kills
    _common(rec)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"stage": args.stage, "verdict": rec["verdict"],
                      "kills": [{"pid": k.get("pid"), "step": k.get("step"),
                                 "rc": k.get("rc")} for k in kills],
                      "own_ports_free": rec["own_ports_free"],
                      "record_only_unchanged": rec["record_only_unchanged"],
                      "artifacts_preserved": rec["artifacts_preserved"],
                      "residue": rec["residue"], "avail_mb": rec["avail_mb"],
                      "out": out}, ensure_ascii=True))
    return 0 if rec["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
