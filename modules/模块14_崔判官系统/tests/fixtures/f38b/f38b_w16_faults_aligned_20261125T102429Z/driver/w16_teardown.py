# -*- coding: utf-8 -*-
"""W16-B2 teardown: kill ONLY own private instance PID tree; verify ports FREE;
capture post sentinels + content-identity diff -> cleanup_report.json + selfcheck.json."""
from __future__ import annotations
import argparse, glob, json, os, socket, subprocess, sys, time
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import w16_snapshot  # noqa: E402
TRANS = (".db-shm", ".db-wal", "-shm", "-wal", ".shm")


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
        s = socket.create_connection(("127.0.0.1", port), timeout=0.4); return False
    except OSError:
        return True
    finally:
        if s is not None:
            try: s.close()
            except Exception: pass


def kill_tree(pid):
    try:
        subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"], creationflags=NO_WINDOW, capture_output=True, timeout=20)
    except Exception:  # noqa: BLE001
        pass


def collect_own(rd):
    pids = set()
    k = _read_json(os.path.join(rd, "logs", "pids_kernel.json"))
    if k.get("kernel_pid"):
        pids.add(int(k["kernel_pid"]))
    for f in glob.glob(os.path.join(rd, "logs", "bridge_launch_report_*.json")):
        r = _read_json(f)
        for key in ("guard_pid", "bridge_child_pid"):
            if r.get(key):
                try: pids.add(int(r[key]))
                except (TypeError, ValueError): pass
    for f in glob.glob(os.path.join(rd, "logs", "bridge_instance_*.json")):
        r = _read_json(f)
        if r.get("pid"):
            try: pids.add(int(r["pid"]))
            except (TypeError, ValueError): pass
    return sorted(pids)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True); ap.add_argument("--kernel-port", type=int, default=24816)
    ap.add_argument("--bridge-port", type=int, default=24817)
    a = ap.parse_args(); rd = os.path.abspath(a.run_dir)
    pre = _read_json(os.path.join(rd, "snapshots", "pre_injection_sentinels.json"))
    cherry = set(pre.get("cherry_23333_owner_pids") or [])
    own = collect_own(rd); killed = []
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
    post = w16_snapshot.capture_sentinels()
    _dump(os.path.join(rd, "snapshots", "post_injection_sentinels.json"), post)
    strict_keys = ["cherry_23333_owner_pids", "cherry_23333_health_status", "current_note_sha256"]
    dir_keys = ["w16_calib_input", "w15_calib_input", "w9b_dir", "w7b_dir", "public_schema"]
    strict = {k: {"pre": pre.get(k), "post": post.get(k), "same": pre.get(k) == post.get(k)} for k in strict_keys}
    dirs = {}
    for k in dir_keys:
        a0 = pre.get(k) or {}; b0 = post.get(k) or {}
        content_same = (a0.get("file_count") == b0.get("file_count") and a0.get("total_bytes") == b0.get("total_bytes"))
        dirs[k] = {"pre": a0, "post": b0, "content_same": content_same,
                   "mtime_drift_only": (content_same and a0.get("latest_mtime") != b0.get("latest_mtime"))}
    isolation_ok = all(v["same"] for v in strict.values()) and all(v["content_same"] for v in dirs.values())
    cleanup = {"schema_version": "w16b2-cleanup-1.0.0", "own_pids_collected": own, "killed": killed,
               "kernel_port": a.kernel_port, "kernel_port_free": kfree,
               "bridge_port": a.bridge_port, "bridge_port_free": bfree,
               "cherry_23333_owner_pids_untouched": sorted(pre.get("cherry_23333_owner_pids") or []),
               "ts_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    _dump(os.path.join(rd, "evidence", "cleanup_report.json"), cleanup)
    _dump(os.path.join(rd, "evidence", "selfcheck.json"),
          {"schema_version": "w16b2-selfcheck-1.0.0", "strict": strict, "dirs": dirs,
           "isolation_ok_shared_unchanged": isolation_ok})
    print(json.dumps({"kernel_port_free": kfree, "bridge_port_free": bfree,
                      "isolation_ok": isolation_ok, "killed": [k.get("pid") for k in killed if k.get("killed")]}))
    return 0 if (kfree and bfree and isolation_ok) else 4


if __name__ == "__main__":
    raise SystemExit(main())
