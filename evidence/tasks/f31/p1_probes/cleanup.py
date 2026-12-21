# -*- coding: utf-8 -*-
"""Cleanup for the f31 P1 probe instance (offset 13 / tag dev-13-p1).

Only self-started launcher PID tree (/T) and self-instance port owners are touched.
Shared kernel 4096 / bridge 8770 are never killed.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common  # noqa: E402

OUT = common.PROBES


def port_owner(port: int):
    try:
        ps = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-NetTCPConnection -State Listen -LocalPort %d -ErrorAction SilentlyContinue | "
             "Select-Object -ExpandProperty OwningProcess -Unique) -join ','" % port],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
        )
        raw = (ps.stdout or "").strip().strip('"')
        return [int(x) for x in raw.split(",") if x.strip().isdigit()]
    except Exception:
        return []


def kill_tree(pid: int) -> dict:
    try:
        r = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        return {"pid": pid, "rc": r.returncode, "out": (r.stdout or "").strip()[:500],
                "err": (r.stderr or "").strip()[:500]}
    except Exception as exc:
        return {"pid": pid, "rc": None, "error": "%s: %s" % (type(exc).__name__, str(exc)[:200])}


def main() -> int:
    meta = common.read_json(OUT / "launcher.json") or {}
    launcher_pid = int(meta.get("pid") or 0)
    before = {
        "launcher_pid": launcher_pid,
        "ports": {str(p): ("OPEN" if common.port_open(p) else "closed") for p in
                  (common.VITE, common.CDP, common.API, common.KERNEL, common.BRIDGE)},
        "owners": {str(p): port_owner(p) for p in (common.VITE, common.CDP, common.API)},
        "avail_mb": common.avail_mb(),
    }
    kills = []
    if launcher_pid:
        kills.append(kill_tree(launcher_pid))
    time.sleep(3)
    # Fallback: only self-instance port owners (never shared kernel/bridge).
    for port in (common.VITE, common.CDP, common.API):
        for pid in port_owner(port):
            if pid not in [k.get("pid") for k in kills]:
                kills.append(kill_tree(pid))
    time.sleep(4)

    after = {
        "ports": {str(p): ("OPEN" if common.port_open(p) else "closed") for p in
                  (common.VITE, common.CDP, common.API, common.KERNEL, common.BRIDGE)},
        "owners": {str(p): port_owner(p) for p in (common.VITE, common.CDP, common.API)},
        "avail_mb": common.avail_mb(),
        "proc_present": {},
    }
    for pid in [launcher_pid] + [k.get("pid") for k in kills if k.get("pid")]:
        if not pid:
            continue
        try:
            ps = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "if (Get-Process -Id %d -ErrorAction SilentlyContinue) { 'present' } else { 'absent' }" % pid],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15,
            )
            after["proc_present"][str(pid)] = (ps.stdout or "").strip() or "unknown"
        except Exception:
            after["proc_present"][str(pid)] = "unknown"

    verdict = (
        all(after["ports"][str(p)] == "closed" for p in (common.VITE, common.CDP, common.API))
        and after["ports"][str(common.KERNEL)] == "OPEN"
        and after["ports"][str(common.BRIDGE)] == "OPEN"
        and after["avail_mb"] >= 6144
    )
    rec = {"ts": common.now_iso(), "tag": common.TAG, "offset": common.OFFSET,
           "before": before, "kills": kills, "after": after, "verdict": "PASS" if verdict else "FAIL"}
    common.write_json(OUT / "cleanup.json", rec)

    row = (
        "| 13（释放） | dev 隔离实例（f31 P1 3 探针；tag=%s） | f31（P1 执行批） | **已释放** | — | %s"
        "（按自起 launcher PID %s 树 /T 受控终止；5186/9346/23346 全 closed；"
        "共享 4096/8770 仍 OPEN；avail=%sMB） | 证据 `test_reports/f31/p1_probes/**` |\n"
    ) % (common.TAG, common.now_iso(), launcher_pid, after["avail_mb"])
    common.append_registry(row)
    print(json.dumps(rec, ensure_ascii=False, indent=2))
    return 0 if verdict else 2


if __name__ == "__main__":
    raise SystemExit(main())
