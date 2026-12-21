# -*- coding: utf-8 -*-
"""Independent verification measurement (verifier leaf).

Isolated ports + DB copies only. Starts current fixed session/server.py,
measures /session?limit=1 and /session/status (fast path), then starts a second
isolated server with EUREKA_SESSION_STATUS_FAST=0 to reproduce the legacy
O(all) fan-out behavior (bounded client timeout). Cleans up ONLY its own PID
tree; never touches shared 23336/8770/8779/4901.

Writes verify_measure.json + logs under this directory.
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
INCIDENT = os.path.dirname(HERE)
BASELINE_DB = os.path.join(INCIDENT, "baseline", "db", "truth_copy.db")
REPO = os.path.abspath(os.path.join(INCIDENT, "..", "..", ".."))
SERVER = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", "server.py")
CREATE_NO_WINDOW = 0x08000000

FAST_PORT = 24190
LEGACY_PORT = 24191
DEADLINE_S = 240.0
T0 = time.monotonic()


def deadline_left() -> float:
    return DEADLINE_S - (time.monotonic() - T0)


def log(msg: str) -> None:
    line = "[%s] %s" % (datetime.now().strftime("%H:%M:%S"), msg)
    print(line, flush=True)


def port_free(port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.settimeout(0.25)
        return s.connect_ex(("127.0.0.1", port)) != 0
    finally:
        s.close()


def snapshot_db(src: str, dst: str) -> dict:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst):
        os.remove(dst)
    t = time.perf_counter()
    src_uri = "file:%s?mode=ro" % src.replace("\\", "/")
    con = sqlite3.connect(src_uri, uri=True)
    try:
        out = sqlite3.connect(dst)
        try:
            con.backup(out)
            out.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        finally:
            out.close()
    finally:
        con.close()
    ms = (time.perf_counter() - t) * 1000.0
    con = sqlite3.connect(dst)
    try:
        integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
        counts = {}
        for tbl in ("rm_session", "event", "rm_part"):
            try:
                counts[tbl] = con.execute("SELECT COUNT(*) FROM %s" % tbl).fetchone()[0]
            except Exception:
                counts[tbl] = None
    finally:
        con.close()
    return {"dst": dst, "bytes": os.path.getsize(dst), "snapshot_ms": round(ms, 1),
            "integrity": integrity, "counts": counts}


def http_get(port: int, path: str, timeout: float):
    t = time.perf_counter()
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            return {"path": path, "timeout_s": timeout,
                    "ms": round((time.perf_counter() - t) * 1000.0, 1),
                    "status": int(resp.status), "bytes": len(body),
                    "timeout": False, "error": None, "body": body}
    except urllib.error.HTTPError as exc:
        body = exc.read()
        return {"path": path, "timeout_s": timeout,
                "ms": round((time.perf_counter() - t) * 1000.0, 1),
                "status": int(exc.code), "bytes": len(body),
                "timeout": False, "error": "http_error", "body": body}
    except Exception as exc:  # noqa: BLE001
        return {"path": path, "timeout_s": timeout,
                "ms": round((time.perf_counter() - t) * 1000.0, 1),
                "status": None, "bytes": 0, "timeout": True,
                "error": "%s: %s" % (type(exc).__name__, exc), "body": b""}


def pct(values, q):
    vals = sorted(v for v in values if v is not None)
    if not vals:
        return None
    if len(vals) == 1:
        return round(vals[0], 1)
    idx = (len(vals) - 1) * (q / 100.0)
    lo = int(idx)
    hi = min(lo + 1, len(vals) - 1)
    frac = idx - lo
    return round(vals[lo] + (vals[hi] - vals[lo]) * frac, 1)


def start_server(port: int, db_path: str, fast: bool, tag: str):
    env = dict(os.environ)
    env["EUREKA_TRUTH_DB"] = db_path
    env["EUREKA_READMODEL_DB"] = db_path
    env["EUREKA_AEP_MODE"] = "fixed"
    env["EUREKA_AEP_MIN_SHARDS"] = "1"
    env["EUREKA_AEP_MAX_SHARDS"] = "1"
    env["EUREKA_AEP_TARGET_SHARDS"] = "1"
    env["EUREKA_SESSION_STATUS_FAST"] = "1" if fast else "0"
    for key in ("EUREKA_GATEWAY_WRITE_URL", "EUREKA_WRITE_TOKEN", "EUREKA_PROKARYON_WRITE_TOKEN"):
        env.pop(key, None)
    out_path = os.path.join(HERE, "server_%s.stdout.log" % tag)
    err_path = os.path.join(HERE, "server_%s.stderr.log" % tag)
    out = open(out_path, "wb")
    err = open(err_path, "wb")
    proc = subprocess.Popen(
        [sys.executable, SERVER, "--host", "127.0.0.1", "--port", str(port), "--db", db_path],
        cwd=REPO, env=env, stdout=out, stderr=err,
        creationflags=CREATE_NO_WINDOW,
    )
    return proc, out, err, out_path, err_path


def wait_health(port: int, timeout_s: float) -> dict:
    deadline = time.monotonic() + timeout_s
    attempts = 0
    last = None
    while time.monotonic() < deadline and deadline_left() > 0:
        attempts += 1
        r = http_get(port, "/healthz", 3.0)
        last = r
        if r["status"] == 200:
            try:
                body = json.loads(r["body"].decode("utf-8"))
            except Exception:
                body = {}
            if body.get("ready"):
                return {"ok": True, "attempts": attempts, "elapsed_ms": r["ms"],
                        "last": {k: v for k, v in r.items() if k != "body"}, "body": body}
        time.sleep(0.2)
    return {"ok": False, "attempts": attempts,
            "last": ({k: v for k, v in last.items() if k != "body"} if last else None)}


def stop_server(proc) -> dict:
    import psutil

    killed = []
    try:
        parent = psutil.Process(proc.pid)
        children = parent.children(recursive=True)
    except Exception:
        children = []
    procs = children + ([psutil.Process(proc.pid)] if proc.poll() is None else [])
    # terminate children first, then parent
    for p in children + [None]:
        pass
    order = children + ([proc] if proc.poll() is None else [])
    for p in order:
        try:
            if isinstance(p, psutil.Process):
                if p.is_running():
                    p.terminate()
                    try:
                        p.wait(timeout=5)
                    except Exception:
                        p.kill()
                    killed.append({"pid": p.pid, "method": "terminate/kill"})
            else:
                p.terminate()
                try:
                    p.wait(timeout=5)
                except Exception:
                    p.kill()
                killed.append({"pid": p.pid, "method": "terminate/kill"})
        except Exception as exc:
            killed.append({"pid": getattr(p, "pid", None), "error": str(exc)})
    try:
        proc.wait(timeout=10)
    except Exception:
        pass
    # re-scan descendants that survived
    try:
        for p in psutil.Process(proc.pid).children(recursive=True):
            if p.is_running():
                p.kill()
                killed.append({"pid": p.pid, "method": "post-kill"})
    except Exception:
        pass
    return {"killed": killed}


def measure_fast(port: int, db_path: str) -> dict:
    rec = {"port": port, "db": db_path, "port_free_at_start": port_free(port)}
    proc, out, err, out_path, err_path = start_server(port, db_path, True, "fast")
    rec.update({"pid": proc.pid, "stdout": out_path, "stderr": err_path})
    try:
        health = wait_health(port, 60.0)
        rec["health"] = health
        if not health["ok"]:
            rec["status"] = "health_not_ready"
            return rec
        rec["measurements"] = {"session_limit1": [], "session_status": []}
        for i in range(3):
            r = http_get(port, "/session?limit=1", 30.0)
            r["round"] = i + 1
            rec["measurements"]["session_limit1"].append({k: v for k, v in r.items() if k != "body"})
        for i in range(3):
            r = http_get(port, "/session/status", 120.0)
            body = r.pop("body")
            r["round"] = i + 1
            try:
                parsed = json.loads(body.decode("utf-8"))
                r["n_total"] = len(parsed)
                r["n_busy"] = sum(1 for v in parsed.values()
                                  if isinstance(v, dict) and v.get("type") == "busy")
            except Exception:
                r["n_total"] = None
                r["n_busy"] = None
            rec["measurements"]["session_status"].append(r)
        lim = [x["ms"] for x in rec["measurements"]["session_limit1"] if not x["timeout"]]
        sta = [x["ms"] for x in rec["measurements"]["session_status"] if not x["timeout"]]
        rec["summary"] = {
            "session_limit1": {"samples": len(lim), "min": min(lim) if lim else None,
                               "max": max(lim) if lim else None,
                               "p50": pct(lim, 50), "p95": pct(lim, 95)},
            "session_status": {"samples": len(sta), "min": min(sta) if sta else None,
                               "max": max(sta) if sta else None,
                               "p50": pct(sta, 50), "p95": pct(sta, 95),
                               "timeouts": sum(1 for x in rec["measurements"]["session_status"] if x["timeout"])},
        }
        rec["status"] = "measured"
        return rec
    finally:
        rec["cleanup"] = stop_server(proc)
        for f in (out, err):
            try:
                f.close()
            except Exception:
                pass
        rec["port_free_after"] = port_free(port)


def measure_legacy(port: int, db_path: str) -> dict:
    rec = {"port": port, "db": db_path, "port_free_at_start": port_free(port)}
    proc, out, err, out_path, err_path = start_server(port, db_path, False, "legacy")
    rec.update({"pid": proc.pid, "stdout": out_path, "stderr": err_path})
    try:
        health = wait_health(port, 60.0)
        rec["health"] = {k: v for k, v in health.items() if k != "body"}
        if not health["ok"]:
            rec["status"] = "health_not_ready"
            return rec
        r = http_get(port, "/session/status", 60.0)
        body = r.pop("body")
        try:
            parsed = json.loads(body.decode("utf-8"))
            r["n_total"] = len(parsed)
        except Exception:
            r["n_total"] = None
        rec["measurement"] = r
        rec["status"] = "measured"
        return rec
    finally:
        rec["cleanup"] = stop_server(proc)
        for f in (out, err):
            try:
                f.close()
            except Exception:
                pass
        rec["port_free_after"] = port_free(port)


def main() -> int:
    result = {
        "role": "verifier-isolated-measurement",
        "disclaimer": "isolated; not formal MDLT evidence; no shared kernel/bridge touched",
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "baseline_source": BASELINE_DB,
        "deadline_s": DEADLINE_S,
        "recompute": {"k1_old_fanout_estimate_ms": None},
    }
    if not os.path.exists(BASELINE_DB):
        result["status"] = "baseline_db_missing"
        result["error"] = BASELINE_DB
        write_json(result)
        return 2
    fast_db = os.path.join(HERE, "db", "truth_fast.db")
    legacy_db = os.path.join(HERE, "db", "truth_legacy.db")
    log("snapshot fast db")
    result["fast_snapshot"] = snapshot_db(BASELINE_DB, fast_db)
    log("fast snapshot: %s" % result["fast_snapshot"]["counts"])
    result["fast"] = measure_fast(FAST_PORT, fast_db)
    log("fast: %s" % result["fast"].get("summary"))
    log("snapshot legacy db")
    result["legacy_snapshot"] = snapshot_db(BASELINE_DB, legacy_db)
    result["legacy"] = measure_legacy(LEGACY_PORT, legacy_db)
    log("legacy: %s" % result["legacy"].get("measurement"))
    result["status"] = "measured"
    result["finished_at"] = datetime.now().isoformat(timespec="seconds")
    write_json(result)
    return 0


def write_json(result: dict) -> None:
    path = os.path.join(HERE, "verify_measure.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    log("wrote %s" % path)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001
        log("FATAL: %s: %s" % (type(exc).__name__, exc))
        raise
