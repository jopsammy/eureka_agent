# -*- coding: utf-8 -*-
"""W9-C teardown: kill ONLY own private instance PID tree; verify private ports
FREE; capture post sentinels + diff -> evidence/cleanup_report.json + selfcheck.json."""
from __future__ import annotations

import argparse
import glob
import json
import os
import socket
import subprocess
import sys
import time

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import w9c_snapshot  # noqa: E402


def _read_json(p):
    try:
        with open(p, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return {}


def _dump(p, obj):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def tcp_free(port):
    s = None
    try:
        s = socket.create_connection(("127.0.0.1", port), timeout=0.4)
        return False
    except OSError:
        return True
    finally:
        if s is not None:
            try:
                s.close()
            except Exception:  # noqa: BLE001
                pass


def kill_tree(pid):
    try:
        subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"],
                       creationflags=NO_WINDOW, capture_output=True, timeout=20)
    except Exception:  # noqa: BLE001
        pass


def collect_own_pids(rd):
    pids = set()
    k = _read_json(os.path.join(rd, "logs", "pids_kernel.json"))
    if k.get("kernel_pid"):
        pids.add(int(k["kernel_pid"]))
    for f in glob.glob(os.path.join(rd, "logs", "bridge_launch_report_*.json")):
        r = _read_json(f)
        for key in ("guard_pid", "bridge_child_pid"):
            if r.get(key):
                try:
                    pids.add(int(r[key]))
                except (TypeError, ValueError):
                    pass
    for f in glob.glob(os.path.join(rd, "logs", "bridge_instance_*.json")):
        r = _read_json(f)
        if r.get("pid"):
            try:
                pids.add(int(r["pid"]))
            except (TypeError, ValueError):
                pass
    return sorted(pids)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--kernel-port", type=int, default=24816)
    ap.add_argument("--bridge-port", type=int, default=24817)
    a = ap.parse_args()
    rd = os.path.abspath(a.run_dir)
    pre = _read_json(os.path.join(rd, "snapshots", "pre_injection_sentinels.json"))
    cherry = set(pre.get("cherry_23333_owner_pids") or [])
    own = collect_own_pids(rd)
    killed = []
    for pid in own:
        if pid in cherry:
            killed.append({"pid": pid, "skipped": "cherry_owner"}); continue
        kill_tree(pid); killed.append({"pid": pid, "killed": True})
    t0 = time.monotonic()
    while time.monotonic() - t0 < 15.0:
        if tcp_free(a.kernel_port) and tcp_free(a.bridge_port):
            break
        time.sleep(0.4)
    kfree = tcp_free(a.kernel_port); bfree = tcp_free(a.bridge_port)
    post = w9c_snapshot.capture_sentinels()
    _dump(os.path.join(rd, "snapshots", "post_injection_sentinels.json"), post)
    keys = ["cherry_23333_owner_pids", "cherry_23333_health_status",
            "w9b_holdout_source_dir", "w7b_prior_dir", "current_note_sha256", "public_schema"]
    diffs = {k: {"pre": pre.get(k), "post": post.get(k), "same": pre.get(k) == post.get(k)} for k in keys}
    isolation_ok = all(v["same"] for v in diffs.values())
    cleanup = {"schema_version": "w9c-cleanup-1.0.0", "own_pids_collected": own, "killed": killed,
               "kernel_port": a.kernel_port, "kernel_port_free": kfree,
               "bridge_port": a.bridge_port, "bridge_port_free": bfree,
               "cherry_23333_owner_pids_untouched": sorted(pre.get("cherry_23333_owner_pids") or []),
               "ts_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    _dump(os.path.join(rd, "evidence", "cleanup_report.json"), cleanup)
    _dump(os.path.join(rd, "evidence", "selfcheck.json"),
          {"schema_version": "w9c-selfcheck-1.0.0", "pre_sentinels": pre, "post_sentinels": post,
           "compare": diffs, "isolation_ok_shared_unchanged": isolation_ok})
    print(json.dumps({"kernel_port_free": kfree, "bridge_port_free": bfree,
                      "isolation_ok_shared_unchanged": isolation_ok,
                      "killed": [k.get("pid") for k in killed if k.get("killed")]}))
    return 0 if (kfree and bfree and isolation_ok) else 4


if __name__ == "__main__":
    raise SystemExit(main())
