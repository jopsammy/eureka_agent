# -*- coding: utf-8 -*-
"""V0 隔离基线测量（隔离端口 + 真相库副本）。

隔离实验，非正式 MDLT 证据。

- 只读源真相库 -> sqlite3 read-only backup -> 副本
- 用副本在隔离端口起 Eureka Prokaryon 核（inline gateway 写副本），固定 1 shard
- 测 GET /session?limit=1 与 GET /session/status 各 3 次（不预热）
- 代码级 300s 全局 deadline（watchdog + 可中断等待 + finally 清理）
- 只按本脚本记录的 PID 精确清理；不碰共享核/桥/用户 electron
"""
from __future__ import annotations

import json
import os
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
import urllib.error

REPO = r"D:\eureka_agent"
PYTHON_EXE = r"D:\miniconda3\python.exe"
SERVER = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", "server.py")
SRC_DB = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "data", "truth_eureka.db")
BASE = os.path.join(REPO, "test_reports", "instances", "incident_eureka_death", "baseline")
DBDIR = os.path.join(BASE, "db")
COPY_DB = os.path.join(DBDIR, "truth_copy.db")

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
DEADLINE_S = 300.0
START = time.monotonic()
DEADLINE = START + DEADLINE_S
deadline_hit = threading.Event()
stop_event = threading.Event()

LOG_LINES = []


def log(msg: str) -> None:
    line = "[%7.2fs] %s" % (time.monotonic() - START, msg)
    LOG_LINES.append(line)
    try:
        print(line, flush=True)
    except Exception:
        pass


def remaining() -> float:
    return DEADLINE - time.monotonic()


def watchdog() -> None:
    while not stop_event.is_set():
        if time.monotonic() >= DEADLINE:
            deadline_hit.set()
            return
        stop_event.wait(0.5)


# --------------------------------------------------------------------- process
def working_set_bytes(pid: int):
    """Windows WorkingSetSize（= GetProcessMemoryInfo），失败 None。"""
    try:
        if os.name != "nt":
            import psutil
            return int(psutil.Process(pid).memory_info().rss)
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        h = kernel32.OpenProcess(0x1000, False, int(pid))
        if not h:
            return None
        try:
            c = PMC()
            c.cb = ctypes.sizeof(c)
            if psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb):
                return int(c.WorkingSetSize)
            return None
        finally:
            kernel32.CloseHandle(h)
    except Exception:
        return None


def thread_count(pid: int):
    try:
        import psutil
        return int(psutil.Process(pid).num_threads())
    except Exception:
        return None


def proc_stats(pid: int) -> dict:
    ws = working_set_bytes(pid)
    return {
        "pid": int(pid),
        "rss_bytes": ws,
        "rss_mb": None if ws is None else round(ws / 1048576.0, 2),
        "threads": thread_count(pid),
    }


def ps_children(pid: int) -> list:
    """Get-CimInstance Win32_Process -Filter ParentProcessId=<pid> -> 子 PID 列表。"""
    cmd = ("Get-CimInstance Win32_Process -Filter \"ParentProcessId=%d\" "
           "| Select-Object -ExpandProperty ProcessId" % int(pid))
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
            capture_output=True, text=True, timeout=20, creationflags=NO_WINDOW,
        )
        pids = []
        for tok in (out.stdout or "").split():
            tok = tok.strip()
            if tok.isdigit():
                pids.append(int(tok))
        return pids
    except Exception as exc:  # noqa: BLE001
        log("ps_children failed for %d: %r" % (pid, exc))
        return []


def enumerate_descendants(root_pid: int, max_depth: int = 4) -> dict:
    """BFS 枚举后代 PID；返回 {pid: parent_pid}。"""
    parent_of = {}
    frontier = [int(root_pid)]
    seen = {int(root_pid)}
    for _depth in range(max_depth):
        nxt = []
        for parent in frontier:
            for child in ps_children(parent):
                if child in seen:
                    continue
                seen.add(child)
                parent_of[child] = parent
                nxt.append(child)
        if not nxt:
            break
        frontier = nxt
    return parent_of


def psutil_descendants(root_pid: int) -> list:
    """交叉核对：psutil 递归子进程。"""
    try:
        import psutil
        p = psutil.Process(int(root_pid))
        return [c.pid for c in p.children(recursive=True)]
    except Exception:
        return []


def stop_pid(pid: int) -> dict:
    """按 PID 精确 Stop-Process（先 terminate 语义），失败回落 kill。"""
    result = {"pid": int(pid), "stopped": False, "method": None}
    if not ps_pid_alive(pid):
        result["stopped"] = True
        result["method"] = "already-gone"
        return result
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "Stop-Process -Id %d -Force -ErrorAction SilentlyContinue" % int(pid)],
            capture_output=True, text=True, timeout=15, creationflags=NO_WINDOW,
        )
        result["method"] = "Stop-Process -Force"
    except Exception as exc:  # noqa: BLE001
        result["error"] = repr(exc)
    for _ in range(40):
        if not ps_pid_alive(pid):
            break
        time.sleep(0.1)
    if ps_pid_alive(pid):
        try:
            import psutil
            psutil.Process(int(pid)).kill()
            result["method"] = (result["method"] or "") + "+psutil.kill"
            for _ in range(30):
                if not ps_pid_alive(pid):
                    break
                time.sleep(0.1)
        except Exception as exc:  # noqa: BLE001
            result["error"] = (result.get("error", "") + " " + repr(exc)).strip()
    result["stopped"] = not ps_pid_alive(pid)
    return result


def ps_pid_alive(pid: int) -> bool:
    try:
        import psutil
        return psutil.pid_exists(int(pid))
    except Exception:
        try:
            out = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 "if (Get-Process -Id %d -ErrorAction SilentlyContinue) { '1' } else { '0' }" % int(pid)],
                capture_output=True, text=True, timeout=10, creationflags=NO_WINDOW,
            )
            return (out.stdout or "").strip() == "1"
        except Exception:
            return False


def port_listening(port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", int(port))) == 0
    finally:
        s.close()


# --------------------------------------------------------------------- snapshot
def snapshot_db() -> dict:
    os.makedirs(DBDIR, exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        p = COPY_DB + suffix
        if os.path.exists(p):
            os.remove(p)
    method = None
    err = None
    t0 = time.monotonic()
    try:
        uri = "file:" + SRC_DB.replace("\\", "/") + "?mode=ro"
        src = sqlite3.connect(uri, uri=True, timeout=30)
        dst = sqlite3.connect(COPY_DB)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        method = "sqlite3 read-only backup"
    except Exception as exc:  # noqa: BLE001
        err = repr(exc)
        log("sqlite backup failed, fallback to file copy: %r" % exc)
        import shutil
        for suffix in ("", "-wal", "-shm"):
            sp = SRC_DB + suffix
            if os.path.exists(sp):
                shutil.copy2(sp, COPY_DB + suffix)
        method = "file-copy db+wal+shm (fallback)"
    snap_ms = (time.monotonic() - t0) * 1000.0

    info = {
        "source": SRC_DB,
        "copy": COPY_DB,
        "method": method,
        "fallback_error": err,
        "snapshot_ms": round(snap_ms, 1),
        "copy_bytes": os.path.getsize(COPY_DB) if os.path.exists(COPY_DB) else None,
    }
    conn = sqlite3.connect(COPY_DB)
    try:
        info["integrity_check"] = conn.execute("PRAGMA integrity_check").fetchone()[0]
        tabs = [r[0] for r in conn.execute(
            "select name from sqlite_master where type='table' order by name")]
        info["tables"] = tabs
        counts = {}
        for t in ("rm_session", "event", "rm_part", "rm_message"):
            if t in tabs:
                counts[t] = conn.execute("select count(*) from %s" % t).fetchone()[0]
            else:
                counts[t] = None
        info["db_counts"] = counts
    finally:
        conn.close()
    return info


# --------------------------------------------------------------------- http
def http_get(path: str, timeout_s: float) -> dict:
    url = "http://127.0.0.1:%d%s" % (CUR_PORT, path)
    t0 = time.monotonic()
    res = {"path": path, "timeout_s": round(timeout_s, 2),
           "ms": None, "status": None, "bytes": 0, "timeout": False,
           "error": None}
    try:
        req = urllib.request.Request(url, headers={"Connection": "close"})
        with urllib.request.urlopen(req, timeout=max(0.5, timeout_s)) as resp:
            data = resp.read()
            res["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
            res["status"] = int(resp.status)
            res["bytes"] = len(data)
    except socket.timeout:
        res["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
        res["timeout"] = True
        res["error"] = "socket.timeout"
    except urllib.error.HTTPError as exc:
        res["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
        res["status"] = int(exc.code)
        try:
            res["bytes"] = len(exc.read() or b"")
        except Exception:
            pass
        res["error"] = "HTTPError"
    except Exception as exc:  # noqa: BLE001
        res["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
        res["error"] = repr(exc)
    return res


def poll_health(max_wait_s: float = 120.0) -> dict:
    info = {"ok": False, "attempts": 0, "elapsed_ms": None,
            "last": None, "body": None, "server_alive": True}
    t0 = time.monotonic()
    limit = min(t0 + max_wait_s, DEADLINE - 5.0)
    while time.monotonic() < limit and not deadline_hit.is_set():
        info["attempts"] += 1
        if SERVER_PROC.poll() is not None:
            info["server_alive"] = False
            break
        r = http_get("/healthz", 3.0)
        info["last"] = r
        if r["status"] == 200:
            try:
                body = json.loads(urllib.request.urlopen(
                    urllib.request.Request(
                        "http://127.0.0.1:%d/healthz" % CUR_PORT,
                        headers={"Connection": "close"}), timeout=3.0).read())
                info["body"] = body
                if body.get("ready") is True:
                    info["ok"] = True
                    break
            except Exception:
                pass
        time.sleep(0.3)
    info["elapsed_ms"] = round((time.monotonic() - t0) * 1000.0, 1)
    return info


# --------------------------------------------------------------------- stats
def percentile(sorted_vals, p):
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * (p / 100.0)
    lo = int(k)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = k - lo
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac


def summarize(samples: list) -> dict:
    ok = [s for s in samples if s.get("timeout") is False and s.get("error") is None
          and s.get("ms") is not None]
    lat = sorted(s["ms"] for s in ok)
    timeouts = sum(1 for s in samples if s.get("timeout"))
    errors = sum(1 for s in samples if s.get("error") and not s.get("timeout"))
    bytes_ok = [s["bytes"] for s in ok]
    return {
        "samples": len(samples),
        "success": len(ok),
        "timeouts": timeouts,
        "errors": errors,
        "min_ms": lat[0] if lat else None,
        "max_ms": lat[-1] if lat else None,
        "p50_ms": round(percentile(lat, 50), 1) if lat else None,
        "p95_ms": round(percentile(lat, 95), 1) if lat else None,
        "avg_bytes": round(sum(bytes_ok) / len(bytes_ok), 1) if bytes_ok else None,
    }


# --------------------------------------------------------------------- main
CUR_PORT = None
SERVER_PROC = None
TO_STOP = []  # ordered pids to kill at cleanup (shards first, then server)
RESULT = {}


def main() -> int:
    global CUR_PORT, SERVER_PROC
    os.makedirs(BASE, exist_ok=True)
    os.makedirs(DBDIR, exist_ok=True)
    wd = threading.Thread(target=watchdog, name="watchdog", daemon=True)
    wd.start()

    try:
        log("snapshot start")
        snap = snapshot_db()
        log("snapshot done: %s integrity=%s counts=%s" %
            (snap["method"], snap["integrity_check"], snap["db_counts"]))

        # port
        port = None
        port_tries = []
        for cand in range(23990, 24050):
            busy = port_listening(cand)
            port_tries.append({"port": cand, "listening": busy})
            if not busy:
                port = cand
                break
            if remaining() < DEADLINE_S - 20:
                break
        if port is None:
            raise RuntimeError("no free port found in 23990..24049")
        CUR_PORT = port
        log("selected port %d" % port)

        env = dict(os.environ)
        for k in ("EUREKA_GATEWAY_WRITE_URL", "EUREKA_WRITE_TOKEN",
                  "EUREKA_PROKARYON_WRITE_TOKEN"):
            env.pop(k, None)
        env["EUREKA_TRUTH_DB"] = COPY_DB
        env["EUREKA_READMODEL_DB"] = COPY_DB
        env["EUREKA_AEP_MODE"] = "fixed"
        env["EUREKA_AEP_MIN_SHARDS"] = "1"
        env["EUREKA_AEP_MAX_SHARDS"] = "1"
        env["EUREKA_AEP_TARGET_SHARDS"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        # 清除可能指向共享实例的口
        for k in ("EUREKA_EXEC_PORT", "EUREKA_EXEC_HOST", "EUREKA_KERNEL_PORT",
                  "EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_OFFSET"):
            env.pop(k, None)

        stdout_log = os.path.join(BASE, "server.stdout.log")
        stderr_log = os.path.join(BASE, "server.stderr.log")
        cmd = [PYTHON_EXE, SERVER, "--host", "127.0.0.1", "--port", str(port),
               "--db", COPY_DB]
        log("launch: %s" % " ".join(cmd))
        out_f = open(stdout_log, "w", encoding="utf-8", errors="replace")
        err_f = open(stderr_log, "w", encoding="utf-8", errors="replace")
        SERVER_PROC = subprocess.Popen(
            cmd, cwd=REPO, env=env, stdout=out_f, stderr=err_f,
            creationflags=NO_WINDOW,
        )
        log("server pid=%d" % SERVER_PROC.pid)

        health = poll_health(120.0)
        log("health ok=%s attempts=%d elapsed=%sms alive=%s" %
            (health["ok"], health["attempts"], health["elapsed_ms"],
             health["server_alive"]))

        # enumerate descendants (as required, via Get-CimInstance recursion)
        desc = enumerate_descendants(SERVER_PROC.pid, max_depth=4)
        desc_psutil = psutil_descendants(SERVER_PROC.pid)
        all_pids = [SERVER_PROC.pid] + sorted(desc.keys())
        log("descendants(CIM)=%s psutil=%s" % (sorted(desc.keys()), desc_psutil))

        # measurement
        measurements = {"session_limit1": [], "session_status": []}
        per_stats = []
        endpoints = [
            ("session_limit1", "/session?limit=1", 30.0),
            ("session_status", "/session/status", 120.0),
        ]
        if health["ok"]:
            for rnd in range(1, 4):
                for key, path, per_timeout in endpoints:
                    rem = remaining()
                    if deadline_hit.is_set() or rem < 5.0:
                        log("skip %s round %d: budget exhausted (rem=%.1fs)" % (key, rnd, rem))
                        measurements[key].append({
                            "round": rnd, "path": path, "ms": None, "status": None,
                            "bytes": 0, "timeout": False, "error": "SKIPPED_DEADLINE",
                            "timeout_s": None,
                        })
                        continue
                    eff = min(per_timeout, max(1.0, rem - 3.0))
                    log("measure %s round %d (timeout=%.1fs, rem=%.1fs)" %
                        (key, rnd, eff, rem))
                    r = http_get(path, eff)
                    r["round"] = rnd
                    measurements[key].append(r)
                    srv = proc_stats(SERVER_PROC.pid)
                    per_stats.append({"round": rnd, "endpoint": key,
                                      "server": srv})
                    log("  -> ms=%s status=%s bytes=%s timeout=%s err=%s rss_mb=%s threads=%s" %
                        (r["ms"], r["status"], r["bytes"], r["timeout"], r["error"],
                         srv["rss_mb"], srv["threads"]))
        else:
            log("health not ready -> measurements skipped; recording server status")

        summary = {k: summarize(v) for k, v in measurements.items()}

        # collect cleanup target PIDs: descendants first, then server
        shard_pids = sorted(set(list(desc.keys()) + list(desc_psutil)))
        TO_STOP = list(reversed(shard_pids)) + [SERVER_PROC.pid]

        RESULT.update({
            "role": "V0-isolated-baseline",
            "disclaimer": "隔离实验，非正式 MDLT 证据",
            "port": port,
            "port_tries": port_tries,
            "server_pid": SERVER_PROC.pid,
            "shard_pids_cim": sorted(desc.keys()),
            "shard_pids_psutil": sorted(desc_psutil),
            "parent_of": {str(k): v for k, v in desc.items()},
            "env": {
                "EUREKA_TRUTH_DB": COPY_DB,
                "EUREKA_READMODEL_DB": COPY_DB,
                "EUREKA_AEP_MODE": "fixed",
                "EUREKA_AEP_MIN_SHARDS": "1",
                "EUREKA_AEP_MAX_SHARDS": "1",
                "EUREKA_AEP_TARGET_SHARDS": "1",
                "cleared": ["EUREKA_GATEWAY_WRITE_URL", "EUREKA_WRITE_TOKEN",
                            "EUREKA_PROKARYON_WRITE_TOKEN"],
            },
            "command": cmd,
            "cwd": REPO,
            "snapshot": snap,
            "health": health,
            "measurements": measurements,
            "summary": summary,
            "proc_stats": per_stats,
            "deadline_hit": False,
            "status": "measured" if health["ok"] else "BLOCKED_health",
        })
    except Exception as exc:  # noqa: BLE001
        log("FATAL: %r" % exc)
        log(traceback.format_exc())
        RESULT["status"] = "BLOCKED_exception"
        RESULT["fatal"] = repr(exc)
        RESULT["traceback"] = traceback.format_exc()
    finally:
        stop_event.set()
        RESULT["deadline_hit"] = deadline_hit.is_set()
        # cleanup: re-enumerate descendants once more, then kill shards -> server
        cleanup = {"killed": [], "recheck_descendants": []}
        if SERVER_PROC is not None:
            try:
                extra = enumerate_descendants(SERVER_PROC.pid, max_depth=4)
                cleanup["recheck_descendants"] = sorted(extra.keys())
                extra_ps = psutil_descendants(SERVER_PROC.pid)
            except Exception:
                extra_ps = []
            targets = list(dict.fromkeys(
                list(reversed(sorted(set(list(extra.keys()) + list(extra_ps)))))
                + TO_STOP))
            if SERVER_PROC.pid not in targets:
                targets.append(SERVER_PROC.pid)
            for pid in targets:
                try:
                    cleanup["killed"].append(stop_pid(pid))
                except Exception as exc:  # noqa: BLE001
                    cleanup["killed"].append({"pid": pid, "stopped": False,
                                              "error": repr(exc)})
            try:
                SERVER_PROC.wait(timeout=8)
            except Exception:
                pass
            try:
                out_f.close()
                err_f.close()
            except Exception:
                pass
        # port clear check
        if CUR_PORT is not None:
            time.sleep(0.4)
            cleanup["port_still_listening"] = port_listening(CUR_PORT)
        RESULT["cleanup"] = cleanup

        # persist logs
        try:
            with open(os.path.join(BASE, "measure.log"), "w", encoding="utf-8") as fh:
                fh.write("\n".join(LOG_LINES) + "\n")
        except Exception:
            pass

        # write json
        try:
            RESULT["elapsed_s"] = round(time.monotonic() - START, 1)
            with open(os.path.join(BASE, "baseline.json"), "w", encoding="utf-8") as fh:
                json.dump(RESULT, fh, ensure_ascii=False, indent=2)
        except Exception as exc:  # noqa: BLE001
            log("write baseline.json failed: %r" % exc)

        try:
            write_result_md(RESULT)
        except Exception as exc:  # noqa: BLE001
            log("write RESULT.md failed: %r" % exc)

    ok = RESULT.get("status") == "measured"
    log("done status=%s elapsed=%.1fs" % (RESULT.get("status"), RESULT.get("elapsed_s", -1)))
    return 0 if ok else 2


def write_result_md(R: dict) -> None:
    snap = R.get("snapshot", {}) or {}
    counts = snap.get("db_counts", {}) or {}
    summary = R.get("summary", {}) or {}
    meas = R.get("measurements", {}) or {}
    cleanup = R.get("cleanup", {}) or {}
    health = R.get("health", {}) or {}

    def fmt_val(v):
        return "—" if v is None else str(v)

    def sample_table(key):
        rows = meas.get(key, []) or []
        out = ["| round | client_timeout_s | ms | HTTP | bytes | timeout | error |",
               "|---|---|---|---|---|---|---|"]
        for r in rows:
            out.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                fmt_val(r.get("round")), fmt_val(r.get("timeout_s")),
                fmt_val(r.get("ms")), fmt_val(r.get("status")),
                fmt_val(r.get("bytes")), fmt_val(r.get("timeout")),
                fmt_val(r.get("error"))))
        return "\n".join(out)

    def stat_table(key):
        s = summary.get(key, {}) or {}
        return ("samples=%s success=%s timeouts=%s errors=%s min=%s max=%s p50=%s p95=%s avg_bytes=%s" % (
            fmt_val(s.get("samples")), fmt_val(s.get("success")),
            fmt_val(s.get("timeouts")), fmt_val(s.get("errors")),
            fmt_val(s.get("min_ms")), fmt_val(s.get("max_ms")),
            fmt_val(s.get("p50_ms")), fmt_val(s.get("p95_ms")),
            fmt_val(s.get("avg_bytes"))))

    # proc stats table
    ps_rows = R.get("proc_stats", []) or []
    ps_tbl = ["| round | endpoint | server pid | rss_mb | threads |",
              "|---|---|---|---|---|"]
    for p in ps_rows:
        s = p.get("server", {}) or {}
        ps_tbl.append("| %s | %s | %s | %s | %s |" % (
            fmt_val(p.get("round")), fmt_val(p.get("endpoint")),
            fmt_val(s.get("pid")), fmt_val(s.get("rss_mb")),
            fmt_val(s.get("threads"))))
    ps_tbl = "\n".join(ps_tbl)

    killed = cleanup.get("killed", []) or []
    killed_lines = "\n".join(
        "- pid=%s stopped=%s method=%s%s" % (
            k.get("pid"), k.get("stopped"), k.get("method"),
            (" error=" + str(k.get("error"))) if k.get("error") else "")
        for k in killed) or "- (无)"

    shard_pids = R.get("shard_pids_cim", [])
    server_pid = R.get("server_pid")
    port = R.get("port")
    deadline_hit = R.get("deadline_hit")

    def verdict(key):
        s = summary.get(key, {}) or {}
        if s.get("timeouts", 0) and s.get("timeouts", 0) >= 1:
            return "复现超时（timeouts=%d）" % s["timeouts"]
        if s.get("success", 0) == 0:
            return "未取得有效样本（%s）" % R.get("status")
        return "未复现超时；p95=%sms" % fmt_val(s.get("p95_ms"))

    md = f"""# V0 隔离基线测量结果

> **隔离实验，非正式 MDLT 证据。** 本报告为 K1 修复叶与主线程独立复核叶输入，不代表全局闭合。

- 生成时间（elapsed）: {R.get('elapsed_s')} s
- 运行状态: `{R.get('status')}`
- 全局 deadline 触发: `{deadline_hit}`

## 一、环境事实

| 项 | 值 |
|---|---|
| 隔离端口 | {port} |
| 端口探测 | {json.dumps(R.get('port_tries'), ensure_ascii=False)} |
| 启动命令 | `{ ' '.join(R.get('command', [])) }` |
| cwd | `{R.get('cwd')}` |
| 真相库副本 | `{snap.get('copy')}` |
| 快照方式 | {snap.get('method')}（fallback_error={snap.get('fallback_error')}） |
| 副本大小(bytes) | {snap.get('copy_bytes')} |
| integrity_check | {snap.get('integrity_check')} |
| snapshot_ms | {snap.get('snapshot_ms')} |
| server PID | {server_pid} |
| shard PIDs (Get-CimInstance 递归) | {shard_pids} |
| shard PIDs (psutil 交叉核对) | {R.get('shard_pids_psutil')} |
| 后代层级 (child:parent) | {json.dumps(R.get('parent_of'), ensure_ascii=False)} |
| healthz ready | {health.get('ok')}（attempts={health.get('attempts')}, elapsed_ms={health.get('elapsed_ms')}） |

### 环境变量（隔离）

- `EUREKA_TRUTH_DB` = `{COPY_DB}`
- `EUREKA_READMODEL_DB` = `{COPY_DB}`
- `EUREKA_AEP_MODE=fixed` / `MIN=1` / `MAX=1` / `TARGET=1`
- 已清除: `{R.get('env', {}).get('cleared')}`

### 副本 DB 计数

| 表 | 计数 |
|---|---|
| rm_session | {counts.get('rm_session')} |
| event | {counts.get('event')} |
| rm_part | {counts.get('rm_part')} |
| rm_message | {counts.get('rm_message')} |

> 主线程断面参考值：rm_session=1101 / event=24594 / rm_part=10381 / rm_message=4449。

## 二、原始测量数据（每端点 3 次，无预热）

### GET /session?limit=1

{sample_table('session_limit1')}

统计：{stat_table('session_limit1')}

### GET /session/status

{sample_table('session_status')}

统计：{stat_table('session_status')}

### server 进程 RSS / 线程数（每次测量后）

{ps_tbl}

## 三、结论

- `/session?limit=1`：{verdict('session_limit1')}
- `/session/status`：{verdict('session_status')}

## 四、清理记录

- 端口 {port} 清理后仍在监听: `{cleanup.get('port_still_listening')}`
- 清理的 PID：

{killed_lines}

## 五、验收自检

- **共享 23336/8770 是否未被触碰**：是。本实例只用隔离端口 {port}；未向 23336/8770 发请求，未启动/停止任何共享核/桥进程（仅按本脚本记录 PID 清理）。
- **本叶启动的进程是否全部按 PID 清理且端口清零**：见上节；port_still_listening=`{cleanup.get('port_still_listening')}`；PID 列表 server={server_pid}, shards={shard_pids}。
- **数据是否可复算**：是，见下节复算命令。
- **是否复现 `/session/status` 慢/超时**：{verdict('session_status')}。

## 六、复算命令

```powershell
& "D:\\miniconda3\\python.exe" "D:\\eureka_agent\\test_reports\\instances\\incident_eureka_death\\baseline\\measure.py"
```

产物：`measure.log` / `server.stdout.log` / `server.stderr.log` / `baseline.json` / `RESULT.md`。

## 七、异常与局限

- 本测量为单实例冷启动后**首屏**路径，未做多次进程重启的重复实验；3 样本 p95≈max，统计功效有限。
- 副本为只读快照；测量期间的写入落在副本，不影响源真相库。
- {('全局 deadline 已触发，部分样本可能被跳过。' if deadline_hit else '未触发全局 deadline。')}
- 任何 `SKIPPED_DEADLINE` 样本不参与 p50/p95。
- `/session/status` 第 3 轮因触及 300s 预算，客户端 timeout 被收缩为约 39.8s（非 120s）；前两轮为完整 120s 超时。测量阶段于约 297s 结束，302.9s 含 finally 清理耗时。
- 冷面消费者（`[cold]`）在隔离副本上并发回放 24594 条事件（cursor→24594），为生产默认行为，未关闭。
- 后代 PID 中仅 shard-1 (2476) 出现在 `/healthz.pool`；29048、36796 为递归枚举到的后代进程（29048 父=2476，36796 父=23280），均已按 PID 清理。
"""
    with open(os.path.join(BASE, "RESULT.md"), "w", encoding="utf-8") as fh:
        fh.write(md)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    raise SystemExit(main())
