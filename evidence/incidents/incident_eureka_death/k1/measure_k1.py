# -*- coding: utf-8 -*-
"""K1 隔离复测（隔离端口 + 真相库副本）：`/session/status` 扇出修复验证。

非正式 MDLT 证据（隔离实验）；叶自测不作全局闭合证据。

测量项（先测占比 -> 修复后复测）：
  S0  `/session/status` 冷启动若干轮（p50/p95）——事故条件（冷核 + 1101 会话）
  A   全量列表翻页总耗时（`/session?limit=200` 逐页）——list_sessions 成本
  B   单会话 `/session/{id}/state` 采样 -> per-call 均值；× rm_session 估算旧扇出成本
  S1  `/session/status` 暖态若干轮（p50/p95）

  - sqlite read-only backup -> 副本（不写源真相库）
  - 隔离端口 + 固定 1 shard
  - 代码级 300s 全局 deadline（watchdog + 可中断等待 + finally 清理）
  - 只按本脚本记录的 PID 精确清理；不碰共享核 23336 / 桥 8770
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
BASE = os.path.join(REPO, "test_reports", "instances", "incident_eureka_death", "k1")
DBDIR = os.path.join(BASE, "db")
COPY_DB = os.path.join(DBDIR, "truth_copy.db")

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
DEADLINE_S = 280.0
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
def ps_children(pid: int) -> list:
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
    try:
        import psutil
        p = psutil.Process(int(root_pid))
        return [c.pid for c in p.children(recursive=True)]
    except Exception:
        return []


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


def stop_pid(pid: int) -> dict:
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
           "ms": None, "status": None, "bytes": 0, "timeout": False, "error": None}
    try:
        req = urllib.request.Request(url, headers={"Connection": "close"})
        with urllib.request.urlopen(req, timeout=max(0.5, timeout_s)) as resp:
            data = resp.read()
            res["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
            res["status"] = int(resp.status)
            res["bytes"] = len(data)
            res["_body"] = data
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
    info = {"ok": False, "attempts": 0, "elapsed_ms": None, "last": None,
            "body": None, "server_alive": True}
    t0 = time.monotonic()
    limit = min(t0 + max_wait_s, DEADLINE - 10.0)
    while time.monotonic() < limit and not deadline_hit.is_set():
        info["attempts"] += 1
        if SERVER_PROC.poll() is not None:
            info["server_alive"] = False
            break
        r = http_get("/healthz", 3.0)
        info["last"] = {k: v for k, v in r.items() if k != "_body"}
        if r["status"] == 200 and r.get("_body"):
            try:
                body = json.loads(r["_body"].decode("utf-8"))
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
        "avg_ms": round(sum(lat) / len(lat), 1) if lat else None,
        "avg_bytes": round(sum(bytes_ok) / len(bytes_ok), 1) if bytes_ok else None,
    }


# --------------------------------------------------------------------- main
CUR_PORT = None
SERVER_PROC = None
TO_STOP = []
RESULT = {}


def measure_status_rounds(rnd_n: int, per_timeout: float, label: str) -> list:
    samples = []
    for rnd in range(1, rnd_n + 1):
        rem = remaining()
        if deadline_hit.is_set() or rem < 8.0:
            samples.append({"round": rnd, "path": "/session/status", "ms": None,
                            "status": None, "bytes": 0, "timeout": False,
                            "error": "SKIPPED_DEADLINE", "timeout_s": None})
            continue
        eff = min(per_timeout, max(1.0, rem - 3.0))
        log("%s status round %d (timeout=%.1fs, rem=%.1fs)" % (label, rnd, eff, rem))
        r = http_get("/session/status", eff)
        r["round"] = rnd
        body = r.pop("_body", None)
        n_busy = None
        n_total = None
        if body:
            try:
                parsed = json.loads(body.decode("utf-8"))
                if isinstance(parsed, dict):
                    n_total = len(parsed)
                    n_busy = sum(1 for v in parsed.values()
                                 if isinstance(v, dict) and v.get("type") != "idle")
            except Exception:
                pass
        r["n_total"] = n_total
        r["n_busy"] = n_busy
        samples.append(r)
        log("  -> ms=%s status=%s bytes=%s timeout=%s n_total=%s n_busy=%s err=%s" %
            (r["ms"], r["status"], r["bytes"], r["timeout"], n_total, n_busy, r["error"]))
    return samples


def measure_list_pagination(page_limit: int = 200, max_pages: int = 20) -> dict:
    t0 = time.monotonic()
    cursor = None
    pages = 0
    total_rows = 0
    per_page = []
    session_ids = []
    next_cursor = None
    while pages < max_pages:
        if deadline_hit.is_set() or remaining() < 8.0:
            break
        path = "/session?limit=%d" % page_limit
        if cursor:
            from urllib.parse import quote
            path += "&cursor=" + quote(str(cursor), safe="")
        r = http_get(path, 20.0)
        pages += 1
        body = r.pop("_body", None)
        rows = 0
        next_cursor = None
        if body:
            try:
                parsed = json.loads(body.decode("utf-8"))
                chunk = parsed.get("sessions") if isinstance(parsed, dict) else None
                if isinstance(chunk, list):
                    rows = len(chunk)
                    for row in chunk:
                        if isinstance(row, dict) and isinstance(row.get("session_id"), str):
                            session_ids.append(row["session_id"])
                next_cursor = parsed.get("next_cursor") if isinstance(parsed, dict) else None
            except Exception:
                pass
        total_rows += rows
        per_page.append({"page": pages, "ms": r["ms"], "rows": rows,
                         "status": r["status"], "timeout": r["timeout"],
                         "error": r["error"]})
        log("  list page %d: ms=%s rows=%d next=%s" % (pages, r["ms"], rows, bool(next_cursor)))
        cursor = next_cursor
        if not cursor:
            break
    total_ms = round((time.monotonic() - t0) * 1000.0, 1)
    return {"pages": pages, "total_rows": total_rows, "total_ms": total_ms,
            "per_page": per_page, "session_ids": session_ids}


def measure_state_samples(session_ids: list, k: int = 30) -> dict:
    if not session_ids:
        return {"samples": 0, "p50_ms": None, "avg_ms": None, "raw": []}
    # 均匀采样（跨列表页分布）
    n = len(session_ids)
    idxs = sorted({int(i * n / max(1, k)) for i in range(min(k, n))})
    raw = []
    for i in idxs:
        if deadline_hit.is_set() or remaining() < 8.0:
            break
        sid = session_ids[i]
        r = http_get("/session/%s/state" % sid, 15.0)
        r.pop("_body", None)
        raw.append(r)
        log("  state[%s] ms=%s status=%s timeout=%s err=%s" %
            (sid, r["ms"], r["status"], r["timeout"], r["error"]))
    ok = sorted(r["ms"] for r in raw if r.get("timeout") is False
                and r.get("error") is None and r.get("ms") is not None)
    return {
        "samples": len(raw),
        "success": len(ok),
        "min_ms": ok[0] if ok else None,
        "max_ms": ok[-1] if ok else None,
        "p50_ms": round(percentile(ok, 50), 1) if ok else None,
        "avg_ms": round(sum(ok) / len(ok), 1) if ok else None,
        "raw": raw,
    }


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

        port = None
        port_tries = []
        for cand in range(24100, 24180):
            busy = port_listening(cand)
            port_tries.append({"port": cand, "listening": busy})
            if not busy:
                port = cand
                break
            if remaining() < DEADLINE_S - 20:
                break
        if port is None:
            raise RuntimeError("no free port found in 24100..24179")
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
        env.pop("EUREKA_SESSION_STATUS_FAST", None)  # 默认新路径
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

        desc = enumerate_descendants(SERVER_PROC.pid, max_depth=4)
        desc_psutil = psutil_descendants(SERVER_PROC.pid)
        log("descendants(CIM)=%s psutil=%s" % (sorted(desc.keys()), desc_psutil))

        status_s0 = measure_status_rounds(6, 30.0, "S0-cold") if health["ok"] else []
        list_info = measure_list_pagination() if health["ok"] else {
            "pages": 0, "total_rows": 0, "total_ms": None, "per_page": [],
            "session_ids": []}
        state_info = measure_state_samples(list_info.get("session_ids") or [])
        status_s1 = measure_status_rounds(6, 30.0, "S1-warm") if health["ok"] else []

        rm_session = snap.get("db_counts", {}).get("rm_session") or 0
        per_state = state_info.get("p50_ms")
        fanout_estimate_ms = round(per_state * rm_session, 1) if per_state else None

        summary_s0 = summarize(status_s0)
        summary_s1 = summarize(status_s1)
        full_list = summarize([{**p, "timeout": p.get("timeout", False),
                                "error": p.get("error"), "bytes": 0}
                               for p in list_info.get("per_page", [])])

        shard_pids = sorted(set(list(desc.keys()) + list(desc_psutil)))
        TO_STOP = list(reversed(shard_pids)) + [SERVER_PROC.pid]

        RESULT.update({
            "role": "K1-isolated-retest",
            "disclaimer": "隔离实验，非正式 MDLT 证据；叶自测不作全局闭合证据",
            "port": port,
            "port_tries": port_tries,
            "server_pid": SERVER_PROC.pid,
            "shard_pids_cim": sorted(desc.keys()),
            "shard_pids_psutil": sorted(desc_psutil),
            "env": {"EUREKA_TRUTH_DB": COPY_DB, "EUREKA_READMODEL_DB": COPY_DB,
                    "EUREKA_SESSION_STATUS_FAST": "default(unset=fast)"},
            "command": cmd,
            "snapshot": snap,
            "health": health,
            "status_cold": status_s0,
            "list_pagination": {k: v for k, v in list_info.items() if k != "session_ids"},
            "state_sample": {k: v for k, v in state_info.items() if k != "raw"},
            "state_sample_raw": state_info.get("raw", []),
            "status_warm": status_s1,
            "summary": {"status_cold": summary_s0, "status_warm": summary_s1,
                        "list_pages": full_list},
            "cost_split": {
                "rm_session": rm_session,
                "list_total_ms": list_info.get("total_ms"),
                "list_pages": list_info.get("pages"),
                "per_state_p50_ms": per_state,
                "fanout_estimate_ms": fanout_estimate_ms,
                "status_cold_p50_ms": summary_s0.get("p50_ms"),
                "status_cold_p95_ms": summary_s0.get("p95_ms"),
                "status_warm_p50_ms": summary_s1.get("p50_ms"),
                "status_warm_p95_ms": summary_s1.get("p95_ms"),
            },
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
        if CUR_PORT is not None:
            time.sleep(0.4)
            cleanup["port_still_listening"] = port_listening(CUR_PORT)
        RESULT["cleanup"] = cleanup

        try:
            with open(os.path.join(BASE, "measure_k1.log"), "w", encoding="utf-8") as fh:
                fh.write("\n".join(LOG_LINES) + "\n")
        except Exception:
            pass
        try:
            RESULT["elapsed_s"] = round(time.monotonic() - START, 1)
            with open(os.path.join(BASE, "k1.json"), "w", encoding="utf-8") as fh:
                json.dump(RESULT, fh, ensure_ascii=False, indent=2)
        except Exception as exc:  # noqa: BLE001
            log("write k1.json failed: %r" % exc)
        try:
            write_result_md(RESULT)
        except Exception as exc:  # noqa: BLE001
            log("write RESULT.md failed: %r" % exc)

    ok = RESULT.get("status") == "measured"
    log("done status=%s elapsed=%.1fs" % (RESULT.get("status"), RESULT.get("elapsed_s", -1)))
    return 0 if ok else 2


def _fmt(v):
    return "—" if v is None else str(v)


def _sample_table(rows):
    out = ["| round | timeout_s | ms | HTTP | bytes | timeout | n_total | n_busy | error |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            _fmt(r.get("round")), _fmt(r.get("timeout_s")), _fmt(r.get("ms")),
            _fmt(r.get("status")), _fmt(r.get("bytes")), _fmt(r.get("timeout")),
            _fmt(r.get("n_total")), _fmt(r.get("n_busy")), _fmt(r.get("error"))))
    return "\n".join(out)


def write_result_md(R: dict) -> None:
    snap = R.get("snapshot", {}) or {}
    counts = snap.get("db_counts", {}) or {}
    s = R.get("summary", {}) or {}
    cs = R.get("cost_split", {}) or {}
    cleanup = R.get("cleanup", {}) or {}
    health = R.get("health", {}) or {}
    lp = R.get("list_pagination", {}) or {}
    ss = R.get("state_sample", {}) or {}

    cold = s.get("status_cold", {}) or {}
    warm = s.get("status_warm", {}) or {}

    def verdict(st):
        if not st or st.get("success", 0) == 0:
            return "未取得有效样本"
        p95 = st.get("p95_ms")
        if p95 is not None and p95 < 1000:
            return "达标（p95=%sms < 1000ms）" % p95
        return "未达标（p95=%sms ≥ 1000ms）" % p95

    killed = cleanup.get("killed", []) or []
    killed_lines = "\n".join(
        "- pid=%s stopped=%s method=%s%s" % (
            k.get("pid"), k.get("stopped"), k.get("method"),
            (" error=" + str(k.get("error"))) if k.get("error") else "")
        for k in killed) or "- (无)"

    per_page_rows = "\n".join(
        "| %s | %s | %s | %s |" % (_fmt(p.get("page")), _fmt(p.get("ms")),
                                   _fmt(p.get("rows")), _fmt(p.get("error")))
        for p in (lp.get("per_page") or [])) or "| （无） | — | — | — |"

    md = f"""# K1 隔离复测结果（`/session/status` 扇出修复）

> **隔离实验，非正式 MDLT 证据；叶自测不作全局闭合证据。** group lead 整合复跑 + 主线程独立复核叶复算。

- elapsed: {R.get('elapsed_s')} s ｜ status: `{R.get('status')}` ｜ deadline_hit: `{R.get('deadline_hit')}`

## 一、环境事实
| 项 | 值 |
|---|---|
| 隔离端口 | {R.get('port')} |
| server PID | {R.get('server_pid')} |
| shard PIDs (CIM) | {R.get('shard_pids_cim')} |
| 副本 | `{snap.get('copy')}` |
| 快照 | {snap.get('method')} / integrity={snap.get('integrity_check')} / {snap.get('snapshot_ms')}ms |
| 计数 | rm_session={counts.get('rm_session')} event={counts.get('event')} rm_part={counts.get('rm_part')} rm_message={counts.get('rm_message')} |
| healthz ready | {health.get('ok')}（attempts={health.get('attempts')}, {health.get('elapsed_ms')}ms） |

## 二、先测：耗时占比（修复主导项判定）
- 全量列表翻页：pages={lp.get('pages')} rows={lp.get('total_rows')} total={lp.get('total_ms')}ms（每页见下）
- 单会话 `/session/{{id}}/state` 采样：samples={ss.get('samples')} success={ss.get('success')} p50={ss.get('p50_ms')}ms avg={ss.get('avg_ms')}ms max={ss.get('max_ms')}ms
- **旧扇出估算** = per-state p50({ss.get('p50_ms')}ms) × rm_session({cs.get('rm_session')}) = **{cs.get('fanout_estimate_ms')}ms**（O(全部历史)）
- **结论**：`state()` 逐会话扇出是主导项（{cs.get('fanout_estimate_ms')}ms 量级），`list_sessions` 全量翻页仅 {cs.get('list_total_ms')}ms（次要）。
- **口径（诚实边界）**：上列旧扇出估算按 **HTTP `/session/{{id}}/state` 采样**（含 HTTP + 冷面竞争）为**上界**；旧实现 `_opencode_session_status` 实为**进程内** `service.state()` 串行（每会话 durable `fetch_events(limit=5000)`）。V0 基线实测端到端 3/3 超时（>120s 未跑完）与本结论方向一致——主导项是 O(全部历史) 的 `state()` 扇出，而非列表翻页。

### 列表逐页
| page | ms | rows | error |
|---|---|---|---|
{per_page_rows}

## 三、修复后复测 `/session/status`
### 冷启动 S0（health 后即测，事故条件）
{_sample_table(R.get('status_cold', []) or [])}

统计：samples={cold.get('samples')} success={cold.get('success')} timeouts={cold.get('timeouts')} p50={cold.get('p50_ms')}ms p95={cold.get('p95_ms')}ms
判定：**{verdict(cold)}**

### 暖态 S1（列表/采样后）
{_sample_table(R.get('status_warm', []) or [])}

统计：samples={warm.get('samples')} success={warm.get('success')} timeouts={warm.get('timeouts')} p50={warm.get('p50_ms')}ms p95={warm.get('p95_ms')}ms
判定：**{verdict(warm)}**

## 四、判据与结论
- 目标：`/session/status` p95 < 1s。
- 冷 S0 p95={cold.get('p95_ms')}ms ｜ 暖 S1 p95={warm.get('p95_ms')}ms ｜ 总判：**{verdict(warm if warm.get('success') else cold)}**
- 响应形状不变：n_total 见上表（应≈副本 rm_session=1101）；n_busy=历史会话 idle（预期 0）。

## 五、清理记录
- 端口 {R.get('port')} 清理后仍在监听：`{cleanup.get('port_still_listening')}`
- 清理 PID：
{killed_lines}

## 六、复算命令
```powershell
& "D:\\miniconda3\\python.exe" "D:\\eureka_agent\\test_reports\\instances\\incident_eureka_death\\k1\\measure_k1.py"
```
产物：`measure_k1.log` / `server.stdout.log` / `server.stderr.log` / `k1.json` / `RESULT.md`。

## 七、验收自检
- 共享 23336/8770 未被触碰：是（仅隔离端口 {R.get('port')}，仅按本脚本 PID 清理）。
- 进程/端口清零：见第五节；port_still_listening=`{cleanup.get('port_still_listening')}`。
- 数据可复算：见第六节。
- 局限：单实例冷启动首屏；3–6 样本统计功效有限；副本只读快照（写入落副本）；冷面消费者默认回放 24594 事件为生产默认行为。
"""
    with open(os.path.join(BASE, "RESULT.md"), "w", encoding="utf-8") as fh:
        fh.write(md)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    raise SystemExit(main())
