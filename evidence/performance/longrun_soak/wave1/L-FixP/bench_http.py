# -*- coding: utf-8 -*-
"""L-P 波形：隔离核 HTTP 端点延迟测量（/healthz /session/status /session?limit=1）。

- 隔离端口 26200-26219（bind 实测领用）；固定 1 shard；DB 用 event-only 副本
  （从 gen 的 truth.db 复制并对副本 DROP rm_* —— 仅派生面，源库零触碰）。
- EUREKA_COLD_CONSUMER=0：隔离「读路径投影成本」，不被冷面后台 ingest 干扰
  （生产默认 ON；冷面接线/H37 另用 cold_h37_check 小规模验证）。
- 每端点 cold + warm 多轮；status/list 每轮之间 sleep>60ms 以越过 50ms catch_up
  节流，暴露「每次调用全量 catch_up」缺陷。
- 服务端 RSS 看门狗：>950MB 即按自记录 PID 精确终止，并把后续轮记 BLOCKED。
- 只按本脚本记录 PID 清理；不碰共享栈（23336/8770/8779/38252）。

用法: python http_bench.py <scale>
产物: <L-P>/http_<scale>.json ; <L-P>/logs/http_<scale>.log ; <L-P>/http/s<scale>/
"""
from __future__ import annotations

import ctypes
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
from ctypes import wintypes

REPO = r"D:\eureka_agent"
PYTHON_EXE = r"D:\miniconda3\python.exe"
SERVER = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", "server.py")
LP_BASE = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-P")
BASE = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-FixP")
SCALE = int(sys.argv[1]) if len(sys.argv) > 1 else 10000
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "bench"
SRC_DB = os.path.join(LP_BASE, "db", "s%d" % SCALE, "truth.db")
RUNDIR = os.path.join(BASE, "bench", "%s_s%d" % (PREFIX, SCALE))
COPY_DB = os.path.join(RUNDIR, "truth.db")
OUT = os.path.join(BASE, "%s_%d.json" % (PREFIX, SCALE))
LOGDIR = os.path.join(BASE, "logs")
os.makedirs(LOGDIR, exist_ok=True)

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
LIMIT_MB = 950.0
DEADLINE_S = 280.0
START = time.monotonic()
DEADLINE = START + DEADLINE_S
deadline_hit = threading.Event()
stop_event = threading.Event()
CUR_PORT = None
SERVER_PROC = None
RSS = {"peak_mb": 0.0, "killed": False, "samples": []}
WATCH_LOCK = threading.Lock()
LOG_LINES = []


def log(msg):
    line = "[%7.2fs] %s" % (time.monotonic() - START, msg)
    LOG_LINES.append(line)
    try:
        print(line, flush=True)
    except Exception:
        pass


def remaining():
    return DEADLINE - time.monotonic()


def working_set_bytes(pid):
    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    p = ctypes.WinDLL("psapi", use_last_error=True)
    h = k.OpenProcess(0x1000, False, int(pid))
    if not h:
        return None
    try:
        c = PMC(); c.cb = ctypes.sizeof(c)
        return int(c.WorkingSetSize) if p.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb) else None
    finally:
        k.CloseHandle(h)


def rss_of(pid):
    v = working_set_bytes(pid)
    return None if v is None else round(v / 1048576.0, 1)


def watchdog():
    while not stop_event.is_set():
        if time.monotonic() >= DEADLINE:
            deadline_hit.set()
            return
        if SERVER_PROC is not None and SERVER_PROC.poll() is None:
            v = working_set_bytes(SERVER_PROC.pid)
            if v is not None:
                mb = v / 1048576.0
                with WATCH_LOCK:
                    if mb > RSS["peak_mb"]:
                        RSS["peak_mb"] = round(mb, 1)
                if mb > LIMIT_MB and not RSS["killed"]:
                    RSS["killed"] = True
                    RSS["killed_at_mb"] = round(mb, 1)
                    log("!! server RSS %.1fMB > %.0fMB gate -> kill" % (mb, LIMIT_MB))
                    kill_pid(SERVER_PROC.pid)
        stop_event.wait(0.05)


def ps_pid_alive(pid):
    try:
        import psutil
        return psutil.pid_exists(int(pid))
    except Exception:
        return False


def kill_pid(pid):
    try:
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        "Stop-Process -Id %d -Force -ErrorAction SilentlyContinue" % int(pid)],
                       capture_output=True, text=True, timeout=15, creationflags=NO_WINDOW)
    except Exception:
        pass


def ps_children(pid):
    cmd = ("Get-CimInstance Win32_Process -Filter \"ParentProcessId=%d\" "
           "| Select-Object -ExpandProperty ProcessId" % int(pid))
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
                             capture_output=True, text=True, timeout=20, creationflags=NO_WINDOW)
        return [int(t) for t in (out.stdout or "").split() if t.strip().isdigit()]
    except Exception:
        return []


def descendants(root, depth=4):
    parent_of = {}
    frontier = [int(root)]; seen = {int(root)}
    for _ in range(depth):
        nxt = []
        for p in frontier:
            for c in ps_children(p):
                if c in seen:
                    continue
                seen.add(c); parent_of[c] = p; nxt.append(c)
        if not nxt:
            break
        frontier = nxt
    return parent_of


def port_free(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.4)
    try:
        return s.connect_ex(("127.0.0.1", int(port))) != 0
    finally:
        s.close()


def prepare_db():
    os.makedirs(RUNDIR, exist_ok=True)
    for suf in ("", "-wal", "-shm"):
        p = COPY_DB + suf
        if os.path.exists(p):
            os.remove(p)
    shutil.copy2(SRC_DB, COPY_DB)
    conn = sqlite3.connect(COPY_DB)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        tabs = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'rm_%'")]
        for t in tabs:
            conn.execute('DROP TABLE IF EXISTS "%s"' % t)
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        n = conn.execute("SELECT COUNT(*) FROM event").fetchone()[0]
    finally:
        conn.close()
    return {"copy": COPY_DB, "events": n, "dropped_rm_tables": tabs,
            "db_bytes": os.path.getsize(COPY_DB)}


def http_get(path, timeout_s):
    url = "http://127.0.0.1:%d%s" % (CUR_PORT, path)
    t0 = time.monotonic()
    res = {"path": path, "timeout_s": round(timeout_s, 2), "ms": None, "status": None,
           "bytes": 0, "timeout": False, "error": None, "server_rss_mb": None}
    try:
        req = urllib.request.Request(url, headers={"Connection": "close"})
        with urllib.request.urlopen(req, timeout=max(0.5, timeout_s)) as resp:
            data = resp.read()
            res["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
            res["status"] = int(resp.status)
            res["bytes"] = len(data)
    except socket.timeout:
        res["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
        res["timeout"] = True; res["error"] = "socket.timeout"
    except urllib.error.HTTPError as exc:
        res["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
        res["status"] = int(exc.code); res["error"] = "HTTPError"
    except Exception as exc:  # noqa: BLE001
        res["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
        res["error"] = repr(exc)
    if SERVER_PROC is not None:
        res["server_rss_mb"] = rss_of(SERVER_PROC.pid)
    return res


def poll_health(max_wait=150.0):
    info = {"ok": False, "attempts": 0, "elapsed_ms": None, "server_alive": True}
    t0 = time.monotonic()
    limit = min(t0 + max_wait, DEADLINE - 20)
    while time.monotonic() < limit and not deadline_hit.is_set():
        info["attempts"] += 1
        if SERVER_PROC.poll() is not None:
            info["server_alive"] = False; break
        r = http_get("/healthz", 3.0)
        if r["status"] == 200:
            info["ok"] = True; break
        time.sleep(0.3)
    info["elapsed_ms"] = round((time.monotonic() - t0) * 1000.0, 1)
    info["server_rss_mb"] = rss_of(SERVER_PROC.pid)
    return info


def percentile(vals, p):
    if not vals:
        return None
    if len(vals) == 1:
        return vals[0]
    k = (len(vals) - 1) * (p / 100.0)
    lo = int(k); hi = min(lo + 1, len(vals) - 1); frac = k - lo
    return vals[lo] + (vals[hi] - vals[lo]) * frac


def summarize(samples):
    ok = [s["ms"] for s in samples if not s.get("timeout") and s.get("error") is None
          and s.get("ms") is not None and (s.get("status") or 0) == 200]
    ok.sort()
    return {"samples": len(samples), "success": len(ok),
            "timeouts": sum(1 for s in samples if s.get("timeout")),
            "errors": sum(1 for s in samples if s.get("error") and not s.get("timeout")),
            "p50_ms": round(percentile(ok, 50), 1) if ok else None,
            "p95_ms": round(percentile(ok, 95), 1) if ok else None,
            "min_ms": ok[0] if ok else None, "max_ms": ok[-1] if ok else None}


def measure_endpoint(key, path, rounds, per_timeout, spacing=0.08, skip_if_rss=False):
    samples = []
    for rnd in range(1, rounds + 1):
        if deadline_hit.is_set() or remaining() < 8.0:
            samples.append({"round": rnd, "path": path, "ms": None, "status": None,
                            "timeout": False, "error": "SKIPPED_DEADLINE"})
            break
        if skip_if_rss and RSS["killed"]:
            samples.append({"round": rnd, "path": path, "ms": None, "status": None,
                            "timeout": False, "error": "BLOCKED_RSS_GATE"})
            break
        eff = min(per_timeout, max(1.0, remaining() - 3.0))
        r = http_get(path, eff)
        r["round"] = rnd
        samples.append(r)
        log("  %s r%d ms=%s status=%s rss=%s err=%s" % (
            key, rnd, r["ms"], r["status"], r.get("server_rss_mb"), r["error"]))
        if spacing:
            time.sleep(spacing)
    return samples


def main():
    global CUR_PORT, SERVER_PROC
    os.makedirs(RUNDIR, exist_ok=True)
    RESULT = {"scale": SCALE, "limit_mb": LIMIT_MB, "disclaimer":
              "隔离实验；EUREKA_COLD_CONSUMER=0；非正式 MDLT 证据"}

    wd = threading.Thread(target=watchdog, daemon=True); wd.start()
    try:
        prep = prepare_db()
        RESULT["prepare"] = prep
        log("prepared copy events=%d db=%.1fMB dropped=%s" % (
            prep["events"], prep["db_bytes"] / 1048576.0, prep["dropped_rm_tables"]))

        port = None
        tries = []
        for cand in range(26220, 26240):
            busy = not port_free(cand)
            tries.append({"port": cand, "listening": busy})
            if not busy:
                port = cand; break
        if port is None:
            raise RuntimeError("no free port in 26220..26239")
        CUR_PORT = port
        RESULT["port"] = port; RESULT["port_tries"] = tries
        log("port=%d" % port)

        env = dict(os.environ)
        for k in ("EUREKA_GATEWAY_WRITE_URL", "EUREKA_WRITE_TOKEN",
                  "EUREKA_PROKARYON_WRITE_TOKEN", "EUREKA_EXEC_PORT", "EUREKA_EXEC_HOST",
                  "EUREKA_KERNEL_PORT", "EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_OFFSET"):
            env.pop(k, None)
        env.update({"EUREKA_TRUTH_DB": COPY_DB, "EUREKA_READMODEL_DB": COPY_DB,
                    "EUREKA_AEP_MODE": "fixed", "EUREKA_AEP_MIN_SHARDS": "1",
                    "EUREKA_AEP_MAX_SHARDS": "1", "EUREKA_AEP_TARGET_SHARDS": "1",
                    "EUREKA_COLD_CONSUMER": "0", "PYTHONIOENCODING": "utf-8"})

        out_log = os.path.join(RUNDIR, "server.stdout.log")
        err_log = os.path.join(RUNDIR, "server.stderr.log")
        out_f = open(out_log, "w", encoding="utf-8", errors="replace")
        err_f = open(err_log, "w", encoding="utf-8", errors="replace")
        cmd = [PYTHON_EXE, SERVER, "--host", "127.0.0.1", "--port", str(port), "--db", COPY_DB]
        log("launch %s" % " ".join(cmd))
        SERVER_PROC = subprocess.Popen(cmd, cwd=REPO, env=env, stdout=out_f, stderr=err_f,
                                       creationflags=NO_WINDOW)
        RESULT["server_pid"] = SERVER_PROC.pid
        log("server pid=%d" % SERVER_PROC.pid)

        health = poll_health()
        RESULT["health"] = health
        log("health ok=%s tries=%d %sms rss=%s" % (
            health["ok"], health["attempts"], health["elapsed_ms"], health.get("server_rss_mb")))

        desc = descendants(SERVER_PROC.pid)
        RESULT["shard_pids"] = sorted(desc.keys())
        log("descendants=%s" % sorted(desc.keys()))

        meas = {}
        if health["ok"]:
            meas["healthz_cold"] = measure_endpoint("healthz-cold", "/healthz", 3, 10.0, spacing=0.05)
            meas["healthz_warm"] = measure_endpoint("healthz-warm", "/healthz", 6, 10.0, spacing=0.05)
            # status: cold (first triggers full catch_up), then warm
            meas["status"] = measure_endpoint("status", "/session/status", 6, 30.0,
                                              spacing=0.6, skip_if_rss=True)
            # list: spacing>50ms so each call re-triggers catch_up (defect probe)
            meas["list"] = measure_endpoint("list", "/session?limit=1", 6, 30.0,
                                            spacing=0.08, skip_if_rss=True)
        RESULT["measurements"] = meas
        RESULT["summary"] = {k: summarize(v) for k, v in meas.items()}
        RESULT["rss"] = {"peak_mb": RSS["peak_mb"], "killed": RSS["killed"],
                         "killed_at_mb": RSS.get("killed_at_mb")}
        RESULT["status"] = "measured" if health["ok"] else "BLOCKED_health"
    except Exception as exc:  # noqa: BLE001
        RESULT["status"] = "BLOCKED_exception"
        RESULT["fatal"] = repr(exc)
        RESULT["traceback"] = traceback.format_exc()
        log("FATAL %r" % (exc,)); log(traceback.format_exc())
    finally:
        stop_event.set()
        RESULT["deadline_hit"] = deadline_hit.is_set()
        cleanup = {"killed": []}
        if SERVER_PROC is not None:
            extra = descendants(SERVER_PROC.pid)
            targets = list(reversed(sorted(set(list(extra.keys())))) )
            if SERVER_PROC.pid not in targets:
                targets.append(SERVER_PROC.pid)
            for pid in targets:
                alive = ps_pid_alive(pid)
                if alive:
                    kill_pid(pid)
                cleanup["killed"].append({"pid": pid, "was_alive": alive})
            try:
                SERVER_PROC.wait(timeout=8)
            except Exception:
                pass
            try:
                out_f.close(); err_f.close()
            except Exception:
                pass
        if CUR_PORT is not None:
            time.sleep(0.4)
            cleanup["port_still_listening"] = not port_free(CUR_PORT)
        RESULT["cleanup"] = cleanup
        RESULT["rss"] = {"peak_mb": RSS["peak_mb"], "killed": RSS["killed"],
                         "killed_at_mb": RSS.get("killed_at_mb")}
        RESULT["elapsed_s"] = round(time.monotonic() - START, 2)
        with open(os.path.join(LOGDIR, "%s_%d.log" % (PREFIX, SCALE)), "w", encoding="utf-8") as fh:
            fh.write("\n".join(LOG_LINES) + "\n")
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(RESULT, fh, ensure_ascii=False, indent=2)
        log("DONE status=%s elapsed=%ss" % (RESULT.get("status"), RESULT.get("elapsed_s")))
    return 0 if RESULT.get("status") == "measured" else 2


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    raise SystemExit(main())
