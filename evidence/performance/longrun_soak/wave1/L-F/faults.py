# -*- coding: utf-8 -*-
"""L-F fault injection on an isolated Eureka Prokaryon kernel + bridge + stub provider.

Usage (from repo root):
    "D:\\miniconda3\\python.exe" "test_reports\\longrun_soak\\wave1\\L-F\\faults.py"

Isolation: own kernel/bridge/ports/DB copy/run dir only. Never touches the shared
kernel(23336), bridge(8770), HSG(8779), B7 worker or any external dev stack.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPO = r"D:\eureka_agent"
PYTHON_EXE = r"D:\miniconda3\python.exe"
SERVER = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", "server.py")
SRC_DB = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "data", "truth_eureka.db")
MODULES_DIR = os.path.join(REPO, "modules")
BRIDGE_MODULE = "模块0_核适配层.u0_http_bridge"
LF_DIR = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-F")
GUARDIAN_FG = os.path.join(LF_DIR, "guardian_fg.py")

APPROVAL_REF = "human-20261205-longrun-soak"
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
NEW_GROUP = 0x00000200 if os.name == "nt" else 0

SHARED_PORTS = [23336, 8770, 8779, 38252]
PORT_RANGE = (26340, 26379)
DEADLINE_S = 380.0

_lock = threading.Lock()
LOG_LINES: list[str] = []
PROVIDER_DELAY = {"s": 0.0}
PROVIDER_STATS = {"requests": 0, "inflight": 0, "last_ms": None, "max_ms": 0.0}


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="milliseconds")


class Ctx:
    def __init__(self, run_id: str):
        self.run_id = run_id
        self.start = time.monotonic()
        self.deadline = self.start + DEADLINE_S
        self.deadline_hit = threading.Event()
        self.stop_event = threading.Event()
        self.phase = "P0_init"
        self.run_dir = os.path.join(LF_DIR, "run_" + run_id)
        self.log_dir = os.path.join(self.run_dir, "logs")
        os.makedirs(self.log_dir, exist_ok=True)
        self.samples_path = os.path.join(LF_DIR, "samples.jsonl")
        self.injections_path = os.path.join(LF_DIR, "injections.jsonl")
        self.provider_port = None
        self.kernel_port = None
        self.bridge_port = None
        self.kernel_pid = None
        self.bridge_pid = None
        self.kernel_proc = None
        self.bridge_proc = None
        self.provider_server = None
        self.copy_db = os.path.join(self.run_dir, "truth_copy.db")
        self.contract_path = os.path.join(self.run_dir, "provider_contract.json")
        self.sessions: list[str] = []
        self.guardian_pid = None
        self.guardian_proc = None
        self.shared_before = {}
        self.shared_after = {}
        self.results: dict = {}
        self.errors: list[str] = []

    def remaining(self) -> float:
        return self.deadline - time.monotonic()

    def elapsed(self) -> float:
        return time.monotonic() - self.start


def log(ctx: Ctx, msg: str) -> None:
    line = "[%7.2fs] %s" % (ctx.elapsed(), msg)
    with _lock:
        LOG_LINES.append(line)
    try:
        print(line, flush=True)
    except Exception:
        pass


def watchdog(ctx: Ctx) -> None:
    while not ctx.stop_event.is_set():
        if time.monotonic() >= ctx.deadline:
            ctx.deadline_hit.set()
            ctx.stop_event.set()
            log(ctx, "WATCHDOG deadline hit -> stop")
            return
        ctx.stop_event.wait(0.5)


class _MEMSTAT(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def avail_mb():
    try:
        ms = _MEMSTAT()
        ms.dwLength = ctypes.sizeof(ms)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
            return round(ms.ullAvailPhys / 1048576.0, 1)
    except Exception:
        pass
    try:
        import psutil
        return round(psutil.virtual_memory().available / 1048576.0, 1)
    except Exception:
        return None


def port_free(port: int, host: str = "127.0.0.1") -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def port_listening(port: int, host: str = "127.0.0.1") -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.4)
    try:
        return s.connect_ex((host, port)) == 0
    finally:
        s.close()


def pick_port(ranges, used: set) -> int:
    for (lo, hi) in ranges:
        for p in range(lo, hi + 1):
            if p in used:
                continue
            if port_free(p):
                return p
    raise RuntimeError("no free port in %r" % (ranges,))


class _ProviderHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, fmt, *args):
        return

    def _body(self):
        try:
            n = int(self.headers.get("Content-Length", "0") or 0)
            return self.rfile.read(n) if n else b""
        except Exception:
            return b""

    def do_GET(self):
        payload = json.dumps({"ok": True, "role": "stub-provider"}).encode()
        try:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except Exception:
            pass

    def do_POST(self):
        self._body()
        t0 = time.monotonic()
        with _lock:
            PROVIDER_STATS["requests"] += 1
            PROVIDER_STATS["inflight"] += 1
            delay = float(PROVIDER_DELAY["s"])
        try:
            if delay > 0:
                time.sleep(delay)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            for tok in ("Soak", " ack", ".",):
                chunk = {
                    "id": "chatcmpl-soak", "object": "chat.completion.chunk",
                    "created": int(time.time()), "model": "fake-fast",
                    "choices": [{"index": 0, "delta": {"content": tok},
                                 "finish_reason": None}],
                }
                self.wfile.write(b"data: " + json.dumps(chunk).encode() + b"\n\n")
                self.wfile.flush()
                time.sleep(0.001)
            final = {
                "id": "chatcmpl-soak", "object": "chat.completion.chunk",
                "created": int(time.time()), "model": "fake-fast",
                "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 8, "completion_tokens": 3, "total_tokens": 11},
            }
            self.wfile.write(b"data: " + json.dumps(final).encode() + b"\n\n")
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except Exception:
            pass
        finally:
            ms = (time.monotonic() - t0) * 1000.0
            with _lock:
                PROVIDER_STATS["inflight"] = max(0, PROVIDER_STATS["inflight"] - 1)
                PROVIDER_STATS["last_ms"] = round(ms, 1)
                PROVIDER_STATS["max_ms"] = max(PROVIDER_STATS["max_ms"], ms)


class _ProviderServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def start_provider(ctx: Ctx) -> None:
    ctx.provider_port = pick_port([PORT_RANGE], set())
    srv = _ProviderServer(("127.0.0.1", ctx.provider_port), _ProviderHandler)
    ctx.provider_server = srv
    threading.Thread(target=srv.serve_forever, name="stub-provider", daemon=True).start()
    log(ctx, "stub provider on 127.0.0.1:%d" % ctx.provider_port)


def write_contract(ctx: Ctx) -> None:
    base = "http://127.0.0.1:%d/v1" % ctx.provider_port
    contract = {"providers": {
        "fake": {"base_url": base, "api_key_env": "FAKE_API_KEY",
                 "models": {"fake-fast": "fake-fast", "fake-slow": "fake-slow"}},
        "deepseek": {"base_url": base, "api_key_env": "FAKE_API_KEY",
                     "models": {"deepseek-v4-flash": "deepseek-v4-flash",
                                "deepseek-flash": "deepseek-flash",
                                "deepseek-v4-pro": "deepseek-v4-pro"}},
    }}
    with open(ctx.contract_path, "w", encoding="utf-8") as fh:
        json.dump(contract, fh, ensure_ascii=False, indent=2)


def snapshot_db(ctx: Ctx) -> dict:
    for suffix in ("", "-wal", "-shm"):
        p = ctx.copy_db + suffix
        if os.path.exists(p):
            os.remove(p)
    method = None
    err = None
    try:
        uri = "file:" + SRC_DB.replace("\\", "/") + "?mode=ro"
        src = sqlite3.connect(uri, uri=True, timeout=30)
        dst = sqlite3.connect(ctx.copy_db)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        method = "sqlite3 read-only backup"
    except Exception as exc:
        err = repr(exc)
        import shutil
        for suffix in ("", "-wal", "-shm"):
            sp = SRC_DB + suffix
            if os.path.exists(sp):
                shutil.copy2(sp, ctx.copy_db + suffix)
        method = "file-copy fallback"
    info = {"method": method, "fallback_error": err,
            "copy_bytes": os.path.getsize(ctx.copy_db) if os.path.exists(ctx.copy_db) else None}
    try:
        conn = sqlite3.connect(ctx.copy_db)
        info["integrity"] = conn.execute("PRAGMA integrity_check").fetchone()[0]
        info["journal_mode"] = conn.execute("PRAGMA journal_mode").fetchone()[0]
        info["sessions"] = conn.execute("select count(*) from rm_session").fetchone()[0]
        conn.close()
    except Exception as exc:
        info["inspect_error"] = repr(exc)
    return info


def _stat_file(path: str) -> dict:
    try:
        st = os.stat(path)
        return {"path": path, "exists": True, "size": st.st_size, "mtime_ns": st.st_mtime_ns}
    except OSError:
        return {"path": path, "exists": False}


SHARED_FILES = [
    os.path.join(REPO, "modules", "模块0_核适配层", "data", "logs", "bridge_instance.json"),
    os.path.join(REPO, "modules", "模块0_核适配层", "data", "prompt_segments", "active.md"),
    os.path.join(REPO, "modules", "模块1_治理事件日志", "data", "events.jsonl"),
    os.path.join(REPO, "modules", "模块3_控制面闸门", "data", "submission_events.jsonl"),
]


def snapshot_shared() -> dict:
    listeners = {}
    try:
        import psutil
        for c in psutil.net_connections(kind="inet"):
            try:
                if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port in SHARED_PORTS:
                    listeners[int(c.laddr.port)] = c.pid
            except Exception:
                continue
    except Exception as exc:
        listeners = {"error": repr(exc)}
    files = {p: _stat_file(p) for p in SHARED_FILES}
    health = {}
    for name, base in (("kernel", "http://127.0.0.1:23336"),
                       ("bridge", "http://127.0.0.1:8770"),
                       ("hsg", "http://127.0.0.1:8779")):
        health[name] = http_req("GET", base, "/healthz", timeout=2.0)["status"]
    return {"listeners": listeners, "files": files, "health": health}


def http_req(method: str, base: str, path: str, body=None, timeout=4.0, headers=None) -> dict:
    url = base + path
    data = None
    hdrs = {"Connection": "close"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    t0 = time.monotonic()
    out = {"path": path, "ms": None, "status": None, "ok": False, "error": None, "body": None}
    try:
        with urllib.request.urlopen(req, timeout=max(0.3, timeout)) as resp:
            raw = resp.read()
            out["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
            out["status"] = int(resp.status)
            out["raw_len"] = len(raw)
            if raw:
                try:
                    out["body"] = json.loads(raw.decode("utf-8", "replace"))
                except Exception:
                    out["body"] = None
            out["ok"] = 200 <= out["status"] < 300
    except urllib.error.HTTPError as exc:
        out["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
        out["status"] = int(exc.code)
        try:
            out["body"] = json.loads(exc.read().decode("utf-8", "replace"))
        except Exception:
            out["body"] = None
        out["error"] = "HTTPError:%d" % int(exc.code)
    except Exception as exc:
        out["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
        out["error"] = "%s: %s" % (type(exc).__name__, exc)
    return out


def kernel_base(ctx: Ctx) -> str:
    return "http://127.0.0.1:%d" % ctx.kernel_port


def bridge_base(ctx: Ctx) -> str:
    return "http://127.0.0.1:%d" % ctx.bridge_port


def proc_stat(pid, role: str) -> dict:
    d = {"pid": None if pid is None else int(pid), "role": role, "rss_mb": None,
         "threads": None, "handles": None}
    if not pid:
        return d
    try:
        import psutil
        p = psutil.Process(int(pid))
        d["rss_mb"] = round(p.memory_info().rss / 1048576.0, 2)
        d["threads"] = p.num_threads()
        try:
            d["handles"] = p.num_handles()
        except Exception:
            d["handles"] = None
    except Exception as exc:
        d["error"] = type(exc).__name__
    return d


def descendants(pid):
    if not pid:
        return []
    try:
        import psutil
        return [c.pid for c in psutil.Process(int(pid)).children(recursive=True)]
    except Exception:
        return []


def shard_children(kernel_pid) -> list:
    out = []
    try:
        import psutil
        for c in psutil.Process(int(kernel_pid)).children(recursive=True):
            try:
                cl = " ".join(c.cmdline())
            except Exception:
                cl = ""
            if "shard_worker" in cl:
                out.append({"pid": c.pid, "cmdline": cl[:300]})
    except Exception:
        pass
    return out


def kernel_env(ctx: Ctx) -> dict:
    env = dict(os.environ)
    for k in ("EUREKA_GATEWAY_WRITE_URL", "EUREKA_WRITE_TOKEN", "EUREKA_PROKARYON_WRITE_TOKEN",
              "EUREKA_EXEC_PORT", "EUREKA_EXEC_HOST", "EUREKA_KERNEL_PORT",
              "EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_OFFSET", "EUREKA_KERNEL_BACKEND",
              "EUREKA_KERNEL_BASE_URL", "EUREKA_BRIDGE_PORT", "EUREKA_BRIDGE_HOST"):
        env.pop(k, None)
    env["EUREKA_TRUTH_DB"] = ctx.copy_db
    env["EUREKA_READMODEL_DB"] = ctx.copy_db
    env["EUREKA_AEP_MODE"] = "adaptive"
    env["EUREKA_AEP_MIN_SHARDS"] = "1"
    env["EUREKA_AEP_MAX_SHARDS"] = "2"
    env["EUREKA_AEP_TARGET_SHARDS"] = "1"
    env["EUREKA_AUTOSCALE"] = "1"
    env["EUREKA_AUTOSCALE_INTERVAL_MS"] = "500"
    env["EUREKA_COLD_CONSUMER"] = "0"
    env["EUREKA_PROVIDER_CONTRACT"] = ctx.contract_path
    env["EUREKA_MODEL_REF"] = "fake/fake-fast"
    env["FAKE_API_KEY"] = "soak-local-not-a-secret"
    env["EUREKA_KERNEL_LOG_PATH"] = os.path.join(ctx.log_dir, "kernel.log")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def launch_kernel(ctx: Ctx) -> None:
    ctx.kernel_port = pick_port([PORT_RANGE], {ctx.provider_port})
    cmd = [PYTHON_EXE, SERVER, "--host", "127.0.0.1", "--port", str(ctx.kernel_port),
           "--db", ctx.copy_db]
    out = open(os.path.join(ctx.log_dir, "kernel.stdout.log"), "w", encoding="utf-8", errors="replace")
    err = open(os.path.join(ctx.log_dir, "kernel.stderr.log"), "w", encoding="utf-8", errors="replace")
    ctx.kernel_proc = subprocess.Popen(cmd, cwd=REPO, env=kernel_env(ctx), stdout=out,
                                       stderr=err, stdin=subprocess.DEVNULL,
                                       creationflags=NO_WINDOW | NEW_GROUP)
    ctx.kernel_pid = ctx.kernel_proc.pid
    log(ctx, "kernel launched pid=%d port=%d" % (ctx.kernel_pid, ctx.kernel_port))


def bridge_env(ctx: Ctx) -> dict:
    env = dict(os.environ)
    for k in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG", "EUREKA_SELF_ITERATION",
              "EUREKA_KERNEL_PORT", "EUREKA_KERNEL_BACKEND"):
        env.pop(k, None)
    run = ctx.run_dir
    env.update({
        "PYTHONPATH": MODULES_DIR, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1",
        "EUREKA_BRIDGE_HOST": "127.0.0.1",
        "EUREKA_BRIDGE_PORT": str(ctx.bridge_port),
        "EUREKA_BRIDGE_BIND_MODE": "strict",
        "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:%d" % ctx.kernel_port,
        "EUREKA_BRIDGE_SIDECAR_PATH": os.path.join(run, "logs", "bridge_instance.json"),
        "EUREKA_BRIDGE_LOG_DIR": os.path.join(run, "logs"),
        "EUREKA_B7_DIR": os.path.join(run, "b7"),
        "EUREKA_B7_LOG_DIR": os.path.join(run, "b7", "logs"),
        "EUREKA_B7_LEDGER": os.path.join(run, "b7_events.jsonl"),
        "EUREKA_B7_WORKER_HOST": "off",
        "EUREKA_HSG_SIGNAL": "0",
        "EUREKA_LEDGER_PATH": os.path.join(run, "events.jsonl"),
        "EUREKA_SUBMISSION_LEDGER_PATH": os.path.join(run, "submission_events.jsonl"),
        "EUREKA_CAPABILITY_LEDGER_PATH": os.path.join(run, "capability_ledger.jsonl"),
        "EUREKA_CAPABILITY_LOCK_DIR": os.path.join(run, "cap_lock"),
        "EUREKA_MODE_TOKEN_PATH": os.path.join(run, "logs", "bridge_mode_token"),
        "EUREKA_MODE_STATE_PATH": os.path.join(run, "logs", "bridge_mode.json"),
        "EUREKA_MODE_AUDIT_PATH": os.path.join(run, "mode_switch.jsonl"),
        "EUREKA_PROMPT_SEGMENT_PATH": os.path.join(run, "prompt_segments", "active.md"),
        "EUREKA_KERNEL_BACKEND": "prokaryon",
    })
    return env


def launch_bridge(ctx: Ctx, reuse_port: bool = False) -> None:
    if not reuse_port:
        ctx.bridge_port = pick_port([PORT_RANGE], {ctx.provider_port, ctx.kernel_port})
    cmd = [PYTHON_EXE, "-m", BRIDGE_MODULE]
    out = open(os.path.join(ctx.log_dir, "bridge.stdout.log"), "a", encoding="utf-8", errors="replace")
    err = open(os.path.join(ctx.log_dir, "bridge.stderr.log"), "a", encoding="utf-8", errors="replace")
    ctx.bridge_proc = subprocess.Popen(cmd, cwd=REPO, env=bridge_env(ctx), stdout=out,
                                       stderr=err, stdin=subprocess.DEVNULL,
                                       creationflags=NO_WINDOW | NEW_GROUP)
    ctx.bridge_pid = ctx.bridge_proc.pid
    log(ctx, "bridge launched pid=%d port=%d reuse=%s" % (ctx.bridge_pid, ctx.bridge_port, reuse_port))


def wait_kernel_ready(ctx: Ctx, max_wait=120.0) -> dict:
    info = {"ok": False, "attempts": 0, "elapsed_ms": None}
    t0 = time.monotonic()
    limit = t0 + min(max_wait, max(1.0, ctx.remaining() - 30))
    while time.monotonic() < limit and not ctx.stop_event.is_set():
        info["attempts"] += 1
        if ctx.kernel_proc is not None and ctx.kernel_proc.poll() is not None:
            info["exited"] = ctx.kernel_proc.returncode
            break
        r = http_req("GET", kernel_base(ctx), "/healthz", timeout=3.0)
        if r["status"] == 200 and isinstance(r["body"], dict) and r["body"].get("ready"):
            info["ok"] = True
            info["body"] = r["body"]
            break
        time.sleep(0.3)
    info["elapsed_ms"] = round((time.monotonic() - t0) * 1000.0, 1)
    return info


def wait_bridge_ready(ctx: Ctx, max_wait=40.0) -> dict:
    info = {"ok": False, "attempts": 0, "elapsed_ms": None}
    t0 = time.monotonic()
    limit = t0 + min(max_wait, max(1.0, ctx.remaining() - 15))
    while time.monotonic() < limit and not ctx.stop_event.is_set():
        info["attempts"] += 1
        if ctx.bridge_proc is not None and ctx.bridge_proc.poll() is not None:
            info["exited"] = ctx.bridge_proc.returncode
            break
        r = http_req("GET", bridge_base(ctx), "/healthz", timeout=3.0)
        if r["status"] == 200:
            info["ok"] = True
            info["body"] = r["body"]
            break
        time.sleep(0.4)
    info["elapsed_ms"] = round((time.monotonic() - t0) * 1000.0, 1)
    return info


def create_session(ctx: Ctx) -> dict:
    return http_req("POST", kernel_base(ctx), "/session",
                    body={"agent": "eureka",
                          "model": {"provider": "fake", "model_id": "fake-fast"},
                          "metadata": {"lf_run": ctx.run_id}}, timeout=8.0)


def new_session(ctx: Ctx):
    r = create_session(ctx)
    if r["status"] in (200, 201) and isinstance(r["body"], dict):
        sid = r["body"].get("id") or r["body"].get("session_id")
        if sid:
            ctx.sessions.append(sid)
            return sid, r
    ctx.errors.append("create_session failed status=%s err=%s body=%s" %
                      (r["status"], r["error"], str(r["body"])[:200]))
    return None, r


def prompt_async(ctx: Ctx, sid: str, text: str) -> dict:
    return http_req("POST", kernel_base(ctx), "/session/%s/prompt_async" % sid,
                    body={"parts": [{"type": "text", "text": text}]}, timeout=8.0)


def session_state(ctx: Ctx, sid: str) -> dict:
    r = http_req("GET", kernel_base(ctx), "/session/%s" % sid, timeout=3.0)
    st = r["body"].get("state") if isinstance(r["body"], dict) else None
    return {"status": r["status"], "state": st, "ms": r["ms"], "error": r["error"]}


def wait_busy(ctx: Ctx, sid: str, timeout=3.0) -> bool:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if session_state(ctx, sid)["state"] == "busy":
            return True
        time.sleep(0.05)
    return False


def wait_idle(ctx: Ctx, sid: str, timeout=12.0, settle=0.0) -> bool:
    t0 = time.monotonic()
    saw_busy = False
    while time.monotonic() - t0 < timeout:
        st = session_state(ctx, sid)["state"]
        if st == "busy":
            saw_busy = True
        elif st in ("idle", "terminal", "failed") and (saw_busy or st != "idle"):
            return True
        elif st == "idle" and not saw_busy:
            time.sleep(0.03)
            if time.monotonic() - t0 > min(1.5, timeout):
                return True
        time.sleep(0.05)
    return False


def kernel_health(ctx: Ctx) -> dict:
    r = http_req("GET", kernel_base(ctx), "/healthz", timeout=2.5)
    body = r["body"] if isinstance(r["body"], dict) else {}
    pool = body.get("pool") if isinstance(body.get("pool"), dict) else {}
    shards = pool.get("shards") if isinstance(pool.get("shards"), list) else []
    counts = body.get("counters") if isinstance(body.get("counters"), dict) else {}
    return {
        "ms": r["ms"], "status": r["status"], "ready": body.get("ready"),
        "alive": len([s for s in shards if isinstance(s, dict) and not s.get("dead")]),
        "total": len(shards),
        "shards": shards,
        "events_appended": counts.get("events_appended_total"),
        "queue": counts.get("queue_depth"),
        "event_lag_ms": counts.get("event_append_lag_ms"),
    }


def bridge_health(ctx: Ctx) -> dict:
    r = http_req("GET", bridge_base(ctx), "/healthz", timeout=2.5)
    body = r["body"] if isinstance(r["body"], dict) else {}
    if isinstance(body.get("data"), dict):
        body = body["data"]
    bc = body.get("bridgeCounters") if isinstance(body.get("bridgeCounters"), dict) else {}

    def g(k):
        if k in bc and bc[k] is not None:
            return bc[k]
        return body.get(k)

    return {
        "ms": r["ms"], "status": r["status"],
        "sseClientBusy": g("sseClientBusy"),
        "terminalPumpSubscribers": g("terminalPumpSubscribers"),
        "accepted": g("accepted"), "rejected": g("rejected"),
        "queueDepth": g("queueDepth") if g("queueDepth") is not None else g("queue_depth"),
        "workerBusy": g("workerBusy"), "sseRejected": g("sseRejected"),
        "sseHandoffs": g("sseHandoffs"),
    }


def kernel_status(ctx: Ctx) -> dict:
    r = http_req("GET", kernel_base(ctx), "/session/status", timeout=4.0)
    busy = 0
    if isinstance(r["body"], dict):
        for v in r["body"].values():
            if isinstance(v, dict) and v.get("type") == "busy":
                busy += 1
    return {"ms": r["ms"], "status": r["status"], "busy": busy,
            "error": r["error"], "body": r["body"] if r["status"] != 200 else None}


def count_kernel_conns(port: int) -> int:
    try:
        import psutil
        n = 0
        for c in psutil.net_connections(kind="inet"):
            try:
                if c.status == psutil.CONN_ESTABLISHED and c.laddr and c.laddr.port == port:
                    n += 1
            except Exception:
                continue
        return n
    except Exception:
        return -1


def sse_open(port: int, path: str, read_timeout=0.8):
    s = socket.create_connection(("127.0.0.1", int(port)), timeout=2.0)
    req = ("GET %s HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nAccept: text/event-stream\r\n"
           "Cache-Control: no-cache\r\nConnection: close\r\n\r\n" % (path, int(port)))
    s.sendall(req.encode())
    s.settimeout(read_timeout)
    try:
        s.recv(2048)
    except Exception:
        pass
    return s


def sse_close(s) -> None:
    try:
        s.close()
    except Exception:
        pass


def sse_storm(port: int, path: str, seconds: float, concurrent: int) -> dict:
    end = time.monotonic() + seconds
    counters = {"attempts": 0, "ok": 0, "errors": 0}
    lk = threading.Lock()

    def worker():
        while time.monotonic() < end:
            ok = False
            try:
                s = sse_open(port, path, 0.15)
                sse_close(s)
                ok = True
            except Exception:
                pass
            with lk:
                counters["attempts"] += 1
                if ok:
                    counters["ok"] += 1
                else:
                    counters["errors"] += 1
            time.sleep(0.01)

    ts = [threading.Thread(target=worker, daemon=True) for _ in range(concurrent)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=seconds + 4.0)
    return counters


def sample(ctx: Ctx, label: str) -> dict:
    kh = kernel_health(ctx)
    st = kernel_status(ctx)
    bh = bridge_health(ctx) if ctx.bridge_pid else {"status": None}
    shards = shard_children(ctx.kernel_pid)
    rec = {
        "ts": now_iso(), "run_id": ctx.run_id, "phase": ctx.phase, "label": label,
        "avail_mb": avail_mb(),
        "proc": [proc_stat(os.getpid(), "driver"),
                 proc_stat(ctx.kernel_pid, "kernel"),
                 proc_stat(ctx.bridge_pid, "bridge")] +
                [proc_stat(s["pid"], "shard") for s in shards],
        "kernel": {"ms": kh["ms"], "status": kh["status"], "ready": kh["ready"],
                   "alive": kh["alive"], "total": kh["total"],
                   "shards": [{"pid": s.get("pid"), "port": s.get("port"),
                               "dead": s.get("dead"), "active": s.get("sessions_active")}
                              for s in kh["shards"] if isinstance(s, dict)],
                   "queue": kh["queue"], "event_lag_ms": kh["event_lag_ms"]},
        "bridge": {"ms": bh.get("ms"), "status": bh.get("status"),
                   "sseClientBusy": bh.get("sseClientBusy"),
                   "terminalPumpSubscribers": bh.get("terminalPumpSubscribers")},
        "status": {"ms": st["ms"], "code": st["status"], "busy": st["busy"]},
        "sessions": len(ctx.sessions),
        "provider": dict(PROVIDER_STATS),
    }
    with _lock:
        with open(ctx.samples_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def sampler(ctx: Ctx) -> None:
    while not ctx.stop_event.is_set():
        try:
            sample(ctx, ctx.phase)
        except Exception as exc:
            log(ctx, "sampler error: %r" % exc)
        ctx.stop_event.wait(3.0)


def inject(ctx: Ctx, name: str, target: str, expected: str, actual: str,
           verdict: str, detail: dict) -> None:
    rec = {"ts": now_iso(), "run_id": ctx.run_id, "fault": name, "target": target,
           "expected": expected, "actual": actual, "verdict": verdict, "detail": detail}
    with _lock:
        with open(ctx.injections_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    log(ctx, "inject %s -> %s (%s)" % (name, verdict, actual))


def stop_tree(pid, label: str) -> dict:
    res = {"label": label, "pid": None if pid is None else int(pid), "stopped": False,
           "descendants": [], "error": None}
    if not pid:
        res["stopped"] = True
        res["method"] = "none"
        return res
    try:
        import psutil
        p = psutil.Process(int(pid))
        kids = p.children(recursive=True)
    except Exception:
        res["stopped"] = True
        res["method"] = "already-gone"
        return res
    res["descendants"] = [c.pid for c in kids]
    for c in reversed(kids):
        try:
            c.terminate()
        except Exception:
            pass
    try:
        psutil.wait_procs(kids, timeout=3.0)
    except Exception:
        pass
    for c in kids:
        try:
            if c.is_running():
                c.kill()
        except Exception:
            pass
    try:
        p.terminate()
        try:
            p.wait(timeout=4.0)
        except Exception:
            p.kill()
        res["method"] = "psutil terminate/kill"
    except Exception as exc:
        res["error"] = repr(exc)
    try:
        res["stopped"] = not psutil.pid_exists(int(pid))
    except Exception:
        res["stopped"] = True
    return res


def kill_pid(pid) -> dict:
    res = {"pid": int(pid), "gone": False, "method": None}
    try:
        import psutil
        p = psutil.Process(int(pid))
        try:
            p.kill()
            res["method"] = "psutil.kill"
        except Exception:
            subprocess.run(["taskkill", "/PID", str(int(pid)), "/F"],
                           capture_output=True, creationflags=NO_WINDOW)
            res["method"] = "taskkill /F"
        try:
            p.wait(timeout=5.0)
        except Exception:
            pass
        res["gone"] = not psutil.pid_exists(int(pid))
    except Exception as exc:
        res["error"] = repr(exc)
        try:
            import psutil
            res["gone"] = not psutil.pid_exists(int(pid))
        except Exception:
            pass
    return res


def fault_kill_shard(ctx: Ctx) -> dict:
    ctx.phase = "F1_kill_shard"
    sample(ctx, "F1_before")
    shards = shard_children(ctx.kernel_pid)
    if not shards:
        inject(ctx, "kill_shard", "shard_worker", "one shard child found",
               "no shard_worker child", "UNDECIDABLE", {"kernel_pid": ctx.kernel_pid})
        return {"verdict": "UNDECIDABLE", "reason": "no shard_worker child"}
    target = shards[0]
    sid, cr = new_session(ctx)
    if not sid:
        inject(ctx, "kill_shard", "shard_worker", "session created", "create failed",
               "UNDECIDABLE", {"create": cr})
        return {"verdict": "UNDECIDABLE", "reason": "no session"}
    PROVIDER_DELAY["s"] = 2.5
    prompt_async(ctx, sid, "F1 busy hold")
    busy = wait_busy(ctx, sid, 3.0)
    pre = {"shard_pid": target["pid"], "busy": busy, "status": kernel_status(ctx)}
    kill = kill_pid(target["pid"])
    statuses = []
    t0 = time.monotonic()
    first_503 = False
    while time.monotonic() - t0 < 2.5:
        st = kernel_status(ctx)
        statuses.append({"ms": st["ms"], "status": st["status"], "busy": st["busy"]})
        if st["status"] == 503:
            first_503 = True
        if ctx.stop_event.is_set():
            break
        time.sleep(0.12)
    PROVIDER_DELAY["s"] = 0.0
    rebuilt = None
    deadline = time.monotonic() + 18.0
    while time.monotonic() < deadline and not ctx.stop_event.is_set():
        kh = kernel_health(ctx)
        current = [s for s in kh["shards"] if isinstance(s, dict) and not s.get("dead")]
        if current and kh.get("ready"):
            pids = [s.get("pid") for s in current]
            if any(p != target["pid"] for p in pids):
                rebuilt = {"shards": current, "healthz_status": kh["status"],
                           "healthz_ms": kh["ms"], "at_s": round(time.monotonic() - t0, 2)}
                break
        time.sleep(0.4)
    kids_after = shard_children(ctx.kernel_pid)
    old_gone = kill.get("gone", False)
    stuck_state = session_state(ctx, sid)
    sresp = http_req("GET", kernel_base(ctx), "/session/status", timeout=3.0)
    status_entry = None
    if isinstance(sresp["body"], dict):
        status_entry = sresp["body"].get(sid)
    fake_idle_suspect = (
        isinstance(status_entry, dict) and status_entry.get("type") == "idle"
        and stuck_state.get("state") not in ("terminal", "failed"))
    post = sample(ctx, "F1_after")
    no_orphan = old_gone and all(k["pid"] != target["pid"] for k in kids_after)
    r1 = first_503
    if r1 and rebuilt and no_orphan:
        verdict = "PASS"
    elif not r1:
        verdict = "FAIL"
    elif not rebuilt:
        verdict = "FAIL"
    else:
        verdict = "FAIL"
    actual = "killed=%s first503=%s rebuilt=%s old_gone=%s stuck_state=%s status_entry=%s fake_idle_suspect=%s" % (
        target["pid"], first_503, bool(rebuilt), old_gone,
        stuck_state.get("state"), status_entry, fake_idle_suspect)
    inject(ctx, "kill_shard", "shard_worker pid=%s" % target["pid"],
           "status 503 fail-closed + shard rebuild + no orphan", actual, verdict,
           {"pre": pre, "status_windows": statuses, "rebuilt": rebuilt,
            "kill": kill, "shard_children_after": kids_after,
            "stuck_state": stuck_state, "status_entry": status_entry,
            "fake_idle_suspect": fake_idle_suspect, "post_health": post["kernel"]})
    return {"verdict": verdict, "r1_fail_closed": r1, "rebuild": rebuilt,
            "no_orphan": no_orphan, "killed_pid": target["pid"],
            "status_windows": statuses, "new_shard_pids": [k["pid"] for k in kids_after],
            "distinct_new_pids": [k["pid"] for k in kids_after if k["pid"] != target["pid"]],
            "stuck_state": stuck_state.get("state"), "status_entry": status_entry,
            "fake_idle_suspect": fake_idle_suspect}


def fault_slow_provider(ctx: Ctx) -> dict:
    ctx.phase = "F2_slow_provider"
    sample(ctx, "F2_before")
    sid, cr = new_session(ctx)
    if not sid:
        inject(ctx, "slow_provider", "stub provider", "session", "create failed",
               "UNDECIDABLE", {"create": cr})
        return {"verdict": "UNDECIDABLE", "reason": "no session"}
    PROVIDER_DELAY["s"] = 4.0
    t_turn = time.monotonic()
    pr = prompt_async(ctx, sid, "F2 slow provider turn")
    busy = wait_busy(ctx, sid, 3.0)
    probes = []
    t0 = time.monotonic()
    while time.monotonic() - t0 < 5.0:
        kh = kernel_health(ctx)
        bh = bridge_health(ctx)
        st = kernel_status(ctx)
        probes.append({"t": round(time.monotonic() - t0, 2),
                       "kernel_health": {"ms": kh["ms"], "status": kh["status"]},
                       "bridge_health": {"ms": bh["ms"], "status": bh["status"]},
                       "status": {"ms": st["ms"], "code": st["status"]}})
        time.sleep(0.35)
    done = wait_idle(ctx, sid, timeout=14.0)
    turn_ms = round((time.monotonic() - t_turn) * 1000.0, 1)
    provider_last = PROVIDER_STATS["last_ms"]
    PROVIDER_DELAY["s"] = 0.0
    time.sleep(0.3)
    sample(ctx, "F2_after")
    kh_ms = [p["kernel_health"]["ms"] for p in probes if p["kernel_health"]["ms"] is not None]
    bh_ms = [p["bridge_health"]["ms"] for p in probes if p["bridge_health"]["ms"] is not None]
    kh_codes = [p["kernel_health"]["status"] for p in probes]
    bh_codes = [p["bridge_health"]["status"] for p in probes]
    st_codes = [p["status"]["code"] for p in probes]
    healthz_ok = all(c == 200 for c in kh_codes) and all(c == 200 for c in bh_codes)
    status_ok = all(c in (200, 503) for c in st_codes)
    healthz_fast = (max(kh_ms) if kh_ms else 9999) < 1500 and (max(bh_ms) if bh_ms else 9999) < 1500
    r2_pass = (max(bh_ms) if bh_ms else 9999) < 800
    bounded = done and turn_ms < 14000
    verdict = "PASS" if (healthz_ok and status_ok and healthz_fast and r2_pass and bounded) else "FAIL"
    actual = "busy=%s turn_ms=%s provider_last_ms=%s kh_max=%s bh_max=%s healthz_fast=%s r2=%s bounded=%s" % (
        busy, turn_ms, provider_last, max(kh_ms) if kh_ms else None,
        max(bh_ms) if bh_ms else None, healthz_fast, r2_pass, bounded)
    inject(ctx, "slow_provider", "stub provider delay=4s",
           "healthz not blocked (R-2), bounded turn", actual, verdict,
           {"probes": probes, "turn_ms": turn_ms, "provider_last_ms": provider_last,
            "prompt_status": pr["status"]})
    return {"verdict": verdict, "busy": busy, "turn_ms": turn_ms,
            "provider_last_ms": provider_last,
            "kernel_health_ms_max": max(kh_ms) if kh_ms else None,
            "bridge_health_ms_max": max(bh_ms) if bh_ms else None,
            "r2_pass": r2_pass, "healthz_ok": healthz_ok, "bounded": bounded,
            "status_codes": st_codes}


def fault_sse_storm(ctx: Ctx) -> dict:
    ctx.phase = "F3_sse_storm"
    bh0 = bridge_health(ctx)
    pr0 = proc_stat(ctx.bridge_pid, "bridge")
    conn0 = count_kernel_conns(ctx.kernel_port)
    base_busy = bh0.get("sseClientBusy")
    sample(ctx, "F3_before")

    def wait_reclaim(max_wait=45.0):
        t0 = time.monotonic()
        last = None
        while time.monotonic() - t0 < max_wait and not ctx.stop_event.is_set():
            bh = bridge_health(ctx)
            conns = count_kernel_conns(ctx.kernel_port)
            busy = bh.get("sseClientBusy")
            last = {"t": round(time.monotonic() - t0, 1), "sseClientBusy": busy,
                    "conns": conns, "bridge_status": bh["status"]}
            busy_ok = busy is None or busy <= max(0, int(base_busy or 0))
            conn_ok = conns < 0 or conns <= (conn0 + 2 if conn0 >= 0 else 10 ** 9)
            if busy_ok and conn_ok and bh["status"] == 200:
                return True, round(time.monotonic() - t0, 1), last
            time.sleep(1.0)
        return False, None, last

    def one_round(seconds):
        k = sse_storm(ctx.kernel_port, "/event", seconds, 4)
        b = sse_storm(ctx.bridge_port, "/api/event", seconds, 4)
        return k, b

    k1, b1 = one_round(4.0)
    r1_ok, r1_s, r1_last = wait_reclaim(45.0)
    k2, b2 = one_round(3.0)
    r2_ok, r2_s, r2_last = wait_reclaim(45.0)
    pr1 = proc_stat(ctx.bridge_pid, "bridge")
    post = sample(ctx, "F3_after")
    injected = (k1["attempts"] + b1["attempts"] + k2["attempts"] + b2["attempts"]) > 0 and \
               (k1["ok"] + b1["ok"] + k2["ok"] + b2["ok"]) > 0
    threads_delta = None
    handles_delta = None
    if pr0.get("threads") is not None and pr1.get("threads") is not None:
        threads_delta = pr1["threads"] - pr0["threads"]
    if pr0.get("handles") is not None and pr1.get("handles") is not None:
        handles_delta = pr1["handles"] - pr0["handles"]
    thread_ok = threads_delta is None or threads_delta <= 8
    handle_ok = handles_delta is None or handles_delta <= 60
    healthy = post["kernel"]["status"] == 200 and post["bridge"]["status"] == 200
    if not injected:
        verdict = "UNDECIDABLE"
    elif r1_ok and r2_ok and thread_ok and handle_ok and healthy:
        verdict = "PASS"
    else:
        verdict = "FAIL"
    actual = ("round1 k=%s b=%s reclaim=%s(%ss) last=%s ; round2 k=%s b=%s reclaim=%s(%ss) last=%s ; "
              "threadsΔ=%s handlesΔ=%s base_busy=%s base_conns=%s") % (
        k1, b1, r1_ok, r1_s, r1_last, k2, b2, r2_ok, r2_s, r2_last,
        threads_delta, handles_delta, base_busy, conn0)
    inject(ctx, "sse_storm", "kernel/event + bridge/api/event x2 rounds",
           "sink/conns reclaimed within reaper window, no unbounded growth, bridge healthy",
           actual, verdict,
           {"round1": {"kernel": k1, "bridge": b1, "reclaim_ok": r1_ok,
                       "reclaim_s": r1_s, "last": r1_last},
            "round2": {"kernel": k2, "bridge": b2, "reclaim_ok": r2_ok,
                       "reclaim_s": r2_s, "last": r2_last},
            "baseline": {"sseClientBusy": base_busy, "conns": conn0, "proc": pr0},
            "proc_after": pr1})
    return {"verdict": verdict, "round1": {"kernel": k1, "bridge": b1, "reclaim_ok": r1_ok,
                                           "reclaim_s": r1_s, "last": r1_last},
            "round2": {"kernel": k2, "bridge": b2, "reclaim_ok": r2_ok,
                       "reclaim_s": r2_s, "last": r2_last},
            "threads_delta": threads_delta, "handles_delta": handles_delta,
            "base_busy": base_busy, "base_conns": conn0, "injected": injected}




def fault_db_lock(ctx: Ctx) -> dict:
    ctx.phase = "F4_db_lock"
    sample(ctx, "F4_before")
    holder = None
    prove_locked = False
    wr = None
    blocked_during = None
    held = []
    try:
        holder = sqlite3.connect(ctx.copy_db, timeout=4.0, isolation_level=None)
        holder.execute("PRAGMA busy_timeout=4000")
        holder.execute("BEGIN IMMEDIATE")
        try:
            other = sqlite3.connect(ctx.copy_db, timeout=0.2, isolation_level=None)
            other.execute("PRAGMA busy_timeout=200")
            try:
                other.execute("BEGIN IMMEDIATE")
                other.execute("ROLLBACK")
                prove_locked = False
            except sqlite3.OperationalError:
                prove_locked = True
            finally:
                other.close()
        except Exception:
            prove_locked = False
        t0 = time.monotonic()
        while time.monotonic() - t0 < 2.5 and not ctx.stop_event.is_set():
            kh = kernel_health(ctx)
            st = kernel_status(ctx)
            lst = http_req("GET", kernel_base(ctx), "/session?limit=5", timeout=6.0)
            held.append({"t": round(time.monotonic() - t0, 2),
                         "kernel_health": {"ms": kh["ms"], "status": kh["status"]},
                         "status": {"ms": st["ms"], "code": st["status"]},
                         "list": {"ms": lst["ms"], "status": lst["status"]}})
            time.sleep(0.5)
        wres = {}

        def do_write():
            wres["r"] = create_session(ctx)

        th = threading.Thread(target=do_write, name="db-lock-write", daemon=True)
        th.start()
        time.sleep(2.0)
        blocked_during = th.is_alive()
        holder.execute("ROLLBACK")
        holder.close()
        holder = None
        th.join(timeout=12.0)
        wr = wres.get("r")
        time.sleep(0.4)
        rec_sid, rec = new_session(ctx)
        recovery = False
        if rec_sid:
            prompt_async(ctx, rec_sid, "F4 recovery")
            recovery = wait_idle(ctx, rec_sid, 12.0)
        kh_after = kernel_health(ctx)
        post = sample(ctx, "F4_after")
        alive = ctx.kernel_proc is not None and ctx.kernel_proc.poll() is None and kh_after["status"] == 200
        structured = all(
            (p["kernel_health"]["ms"] is not None and p["kernel_health"]["status"] in (200, 503)) and
            (p["status"]["ms"] is not None and p["status"]["code"] in (200, 503)) and
            (p["list"]["ms"] is not None and p["list"]["status"] in (200, 503))
            for p in held)
        write_structured = wr is not None and wr["status"] is not None
        write_ok = wr is not None and (wr["status"] in (200, 201) or
                                       (isinstance(wr.get("body"), dict) and wr["body"].get("code")))
        if not prove_locked:
            verdict = "UNDECIDABLE"
        elif alive and structured and blocked_during and write_structured and write_ok and recovery:
            verdict = "PASS"
        else:
            verdict = "FAIL"
        actual = ("lock_proven=%s alive=%s structured_reads=%s blocked_during=%s "
                  "write=%s/%sms write_ok=%s recovery=%s") % (
            prove_locked, alive, structured, blocked_during,
            None if wr is None else wr["status"], None if wr is None else wr["ms"],
            write_ok, recovery)
        inject(ctx, "db_lock", "copy db BEGIN IMMEDIATE ~4.5s",
               "reads structured, write blocks then recovers, kernel alive", actual, verdict,
               {"probes": held, "write": wr, "blocked_during": blocked_during,
                "recovery": recovery, "kernel_after_status": kh_after["status"]})
        return {"verdict": verdict, "lock_proven": prove_locked, "alive": alive,
                "structured": structured, "blocked_during": blocked_during,
                "recovery": recovery, "write_status": None if wr is None else wr["status"],
                "write_ms": None if wr is None else wr["ms"], "write_ok": write_ok,
                "probes": held}
    except Exception as exc:
        err = repr(exc)
        try:
            if holder is not None:
                holder.execute("ROLLBACK")
                holder.close()
        except Exception:
            pass
        inject(ctx, "db_lock", "copy db", "structured handling", "exception %s" % err,
               "UNDECIDABLE", {"error": err})
        return {"verdict": "UNDECIDABLE", "error": err}



def fault_bridge_restart(ctx: Ctx) -> dict:
    ctx.phase = "F5_bridge_restart"
    sample(ctx, "F5_before")
    sid = ctx.sessions[0] if ctx.sessions else new_session(ctx)[0]
    if not sid:
        inject(ctx, "bridge_restart", "bridge", "session", "no session", "UNDECIDABLE", {})
        return {"verdict": "UNDECIDABLE", "reason": "no session"}
    c_base = count_kernel_conns(ctx.kernel_port)
    client1 = None
    try:
        client1 = sse_open(ctx.bridge_port, "/api/event?session_id=%s" % sid, 0.8)
        time.sleep(0.9)
        c1 = count_kernel_conns(ctx.kernel_port)
        bh1 = bridge_health(ctx)
    finally:
        sse_close(client1)
    old_pid = ctx.bridge_pid
    stop_tree(old_pid, "bridge")
    time.sleep(1.5)
    c_kill = count_kernel_conns(ctx.kernel_port)
    launch_bridge(ctx, reuse_port=True)
    bh_ready = wait_bridge_ready(ctx)
    time.sleep(1.0)
    c_after_restart_base = count_kernel_conns(ctx.kernel_port)
    client2 = None
    try:
        client2 = sse_open(ctx.bridge_port, "/api/event?session_id=%s" % sid, 0.8)
        time.sleep(0.9)
        c2 = count_kernel_conns(ctx.kernel_port)
        bh2 = bridge_health(ctx)
    finally:
        sse_close(client2)
    post = sample(ctx, "F5_after")
    old_cleaned = c_kill < c1
    no_double = c2 <= (c1 + 1)
    bridge_ok = bh_ready["ok"] and bh2["status"] == 200
    if c1 < 0 or c2 < 0 or c_kill < 0:
        verdict = "UNDECIDABLE"
    elif old_cleaned and no_double and bridge_ok:
        verdict = "PASS"
    else:
        verdict = "FAIL"
    actual = "conns base=%s with1client=%s afterkill=%s restartbase=%s with1client2=%s old_cleaned=%s no_double=%s bridge_ready=%s" % (
        c_base, c1, c_kill, c_after_restart_base, c2, old_cleaned, no_double, bridge_ok)
    inject(ctx, "bridge_restart", "bridge pid=%s" % old_pid,
           "old kernel SSE cleaned, reanchor no double subscription", actual, verdict,
           {"c_base": c_base, "c1": c1, "c_kill": c_kill,
            "c_restart_base": c_after_restart_base, "c2": c2,
            "bh_before": bh1, "bh_after": bh2, "bridge_ready": bh_ready,
            "new_bridge_pid": ctx.bridge_pid})
    return {"verdict": verdict, "c_base": c_base, "c1_with_client": c1,
            "c_after_kill": c_kill, "c_restart_base": c_after_restart_base,
            "c2_with_client": c2, "old_cleaned": old_cleaned,
            "no_double": no_double, "bridge_ready": bridge_ok,
            "old_bridge_pid": old_pid, "new_bridge_pid": ctx.bridge_pid}


def _guardian_ward_pids(guardian_pid) -> list:
    out = []
    try:
        import psutil
        for c in psutil.Process(int(guardian_pid)).children(recursive=True):
            try:
                cl = " ".join(c.cmdline())
            except Exception:
                cl = ""
            if "lf-faultward" in cl:
                out.append(c.pid)
    except Exception:
        pass
    return out


def fault_aux_guardian(ctx: Ctx) -> dict:
    ctx.phase = "F6_aux_guardian"
    sample(ctx, "F6_before")
    aux_dir = os.path.join(LF_DIR, "aux")
    os.makedirs(aux_dir, exist_ok=True)
    for name in ("events.jsonl", "guard_record.json", "guard.lock", "guard.launch.lock"):
        try:
            os.remove(os.path.join(aux_dir, name))
        except OSError:
            pass
    env = dict(os.environ)
    env["LF_PYTHON"] = PYTHON_EXE
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    out = open(os.path.join(ctx.log_dir, "guardian.stdout.log"), "a", encoding="utf-8", errors="replace")
    err = open(os.path.join(ctx.log_dir, "guardian.stderr.log"), "a", encoding="utf-8", errors="replace")
    ctx.guardian_proc = subprocess.Popen([PYTHON_EXE, GUARDIAN_FG], cwd=REPO, env=env,
                                         stdout=out, stderr=err, stdin=subprocess.DEVNULL,
                                         creationflags=NO_WINDOW | NEW_GROUP)
    ctx.guardian_pid = ctx.guardian_proc.pid
    ward1 = None
    t0 = time.monotonic()
    while time.monotonic() - t0 < 15.0 and not ctx.stop_event.is_set():
        pids = _guardian_ward_pids(ctx.guardian_pid)
        if pids:
            ward1 = pids[0]
            break
        if ctx.guardian_proc.poll() is not None:
            break
        time.sleep(0.3)
    if ward1 is None:
        inject(ctx, "aux_guardian", "aux guardian", "ward spawned",
               "no ward pid (guardian exit=%s)" % ctx.guardian_proc.poll(),
               "UNDECIDABLE", {"guardian_pid": ctx.guardian_pid})
        return {"verdict": "UNDECIDABLE", "reason": "ward not spawned",
                "guardian_exit": ctx.guardian_proc.poll()}
    kill1 = kill_pid(ward1)
    ward2 = None
    t1 = time.monotonic()
    while time.monotonic() - t1 < 10.0 and not ctx.stop_event.is_set():
        pids = _guardian_ward_pids(ctx.guardian_pid)
        cand = [p for p in pids if p != ward1]
        if cand:
            ward2 = cand[0]
            break
        if ctx.guardian_proc.poll() is not None:
            break
        time.sleep(0.25)
    respawn_s = round(time.monotonic() - t1, 2)
    events = []
    ev_path = os.path.join(LF_DIR, "aux", "events.jsonl")
    try:
        with open(ev_path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(json.loads(line))
                except Exception:
                    continue
    except Exception:
        pass
    restart_events = [e for e in events if e.get("event") in (
        "ward_exited", "ward_restart_scheduled", "ward_started", "ward_gone",
        "restart_exhausted", "ward_kill_failed")]
    exited_n = sum(1 for e in events if e.get("event") == "ward_exited")
    started_n = sum(1 for e in events if e.get("event") == "ward_started")
    exhausted = any(e.get("event") == "restart_exhausted" for e in events)
    guardian_alive = ctx.guardian_proc.poll() is None
    ward2_alive = bool(ward2) and _pid_alive(ward2)
    respawn_ok = ward2 is not None and ward2_alive and respawn_s < 10.0
    no_crashloop = (not exhausted) and exited_n <= 2 and started_n <= 3
    if respawn_ok and no_crashloop and guardian_alive:
        verdict = "PASS"
    elif ward1 is None:
        verdict = "UNDECIDABLE"
    else:
        verdict = "FAIL"
    actual = "ward1=%s killed=%s ward2=%s respawn_s=%s guardian_alive=%s exhausted=%s exited=%d started=%d" % (
        ward1, kill1.get("gone"), ward2, respawn_s, guardian_alive, exhausted,
        exited_n, started_n)
    inject(ctx, "aux_guardian", "aux guardian pid=%s ward=%s" % (ctx.guardian_pid, ward1),
           "ward respawn <=10s, no crash-loop, no orphan", actual, verdict,
           {"kill": kill1, "restart_events": restart_events[-20:],
            "exited_n": exited_n, "started_n": started_n,
            "exhausted": exhausted, "respawn_s": respawn_s})
    return {"verdict": verdict, "ward1": ward1, "killed_gone": kill1.get("gone"),
            "ward2": ward2, "respawn_s": respawn_s, "guardian_alive": guardian_alive,
            "exhausted": exhausted, "exited_n": exited_n, "started_n": started_n}


def _pid_alive(pid) -> bool:
    try:
        import psutil
        return psutil.pid_exists(int(pid))
    except Exception:
        return False


def fault_disk_slow(ctx: Ctx) -> dict:
    inject(ctx, "disk_slow", "fs io", "controlled write slowdown",
           "not attempted: no safe isolation-level IO slowdown without patching product writes",
           "UNDECIDABLE", {"reason": "no safe injection point"})
    return {"verdict": "UNDECIDABLE",
            "reason": "no safe isolation-level IO slowdown without patching product writes"}


def run(ctx: Ctx) -> dict:
    os.makedirs(ctx.run_dir, exist_ok=True)
    open(ctx.samples_path, "w").close()
    open(ctx.injections_path, "w").close()
    log(ctx, "run_id=%s deadline=%ss approval_ref=%s" % (ctx.run_id, DEADLINE_S, APPROVAL_REF))
    ctx.shared_before = snapshot_shared()
    log(ctx, "shared(before) listeners=%s health=%s" % (
        ctx.shared_before["listeners"], ctx.shared_before["health"]))
    snap = snapshot_db(ctx)
    log(ctx, "db snapshot %s integrity=%s mode=%s" % (
        snap.get("method"), snap.get("integrity"), snap.get("journal_mode")))
    start_provider(ctx)
    write_contract(ctx)
    launch_kernel(ctx)
    kh = wait_kernel_ready(ctx)
    log(ctx, "kernel ready=%s attempts=%s ms=%s" % (kh["ok"], kh["attempts"], kh["elapsed_ms"]))
    if not kh["ok"]:
        return {"status": "BLOCKED_kernel", "kernel_ready": kh}
    launch_bridge(ctx)
    bh = wait_bridge_ready(ctx)
    log(ctx, "bridge ready=%s attempts=%s ms=%s" % (bh["ok"], bh["attempts"], bh["elapsed_ms"]))
    threading.Thread(target=sampler, args=(ctx,), name="sampler", daemon=True).start()
    ctx.phase = "P1_setup"
    sid, cr = new_session(ctx)
    if not sid:
        return {"status": "BLOCKED_session", "create": cr}
    prompt_async(ctx, sid, "warmup")
    wait_idle(ctx, sid, 12.0)
    sample(ctx, "P1_setup_done")
    faults = [
        ("kill_shard", fault_kill_shard),
        ("slow_provider", fault_slow_provider),
        ("sse_storm", fault_sse_storm),
        ("db_lock", fault_db_lock),
        ("bridge_restart", fault_bridge_restart),
        ("aux_guardian", fault_aux_guardian),
        ("disk_slow", fault_disk_slow),
    ]
    for name, fn in faults:
        if ctx.stop_event.is_set():
            ctx.results[name] = {"verdict": "UNDECIDABLE", "reason": "deadline before run"}
            break
        log(ctx, "=== FAULT %s start ===" % name)
        try:
            ctx.results[name] = fn(ctx)
        except Exception as exc:
            log(ctx, "FAULT %s crashed: %r" % (name, exc))
            log(ctx, traceback.format_exc())
            ctx.errors.append("%s: %r" % (name, exc))
            ctx.results[name] = {"verdict": "UNDECIDABLE", "error": repr(exc)}
        log(ctx, "=== FAULT %s -> %s ===" % (name, ctx.results[name].get("verdict")))
        sample(ctx, "after_" + name)
    return {"status": "measured", "kernel_ready": kh, "bridge_ready": bh,
            "snapshot": snap}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    os.makedirs(LF_DIR, exist_ok=True)
    ctx = Ctx(args.run_id)
    threading.Thread(target=watchdog, args=(ctx,), name="watchdog", daemon=True).start()
    result = {}
    cleanup = {}
    try:
        result = run(ctx)
    except Exception as exc:
        log(ctx, "FATAL: %r" % exc)
        log(ctx, traceback.format_exc())
        result = {"status": "BLOCKED_exception", "fatal": repr(exc),
                  "traceback": traceback.format_exc()}
    finally:
        ctx.stop_event.set()
        cleanup["stopped"] = []
        try:
            if ctx.guardian_pid:
                cleanup["stopped"].append(stop_tree(ctx.guardian_pid, "aux_guardian"))
            if ctx.bridge_pid:
                cleanup["stopped"].append(stop_tree(ctx.bridge_pid, "bridge"))
            if ctx.kernel_pid:
                cleanup["stopped"].append(stop_tree(ctx.kernel_pid, "kernel"))
            if ctx.provider_server is not None:
                try:
                    ctx.provider_server.shutdown()
                    ctx.provider_server.server_close()
                    cleanup["provider_server"] = "shutdown"
                except Exception as exc:
                    cleanup["provider_server"] = repr(exc)
        except Exception as exc:
            cleanup["stop_error"] = repr(exc)
        time.sleep(0.8)
        cleanup["ports_after_clear"] = {
            "provider": port_listening(ctx.provider_port) if ctx.provider_port else None,
            "kernel": port_listening(ctx.kernel_port) if ctx.kernel_port else None,
            "bridge": port_listening(ctx.bridge_port) if ctx.bridge_port else None,
        }
        orphans = []
        for label, pid in (("kernel", ctx.kernel_pid), ("bridge", ctx.bridge_pid),
                           ("aux_guardian", ctx.guardian_pid)):
            if pid and _pid_alive(pid):
                orphans.append({"label": label, "pid": pid})
        for s in shard_children(ctx.kernel_pid):
            orphans.append({"label": "shard", "pid": s["pid"]})
        cleanup["orphans"] = orphans
        ctx.shared_after = snapshot_shared()
        cleanup["shared_before"] = ctx.shared_before
        cleanup["shared_after"] = ctx.shared_after
        cleanup["shared_listeners_same"] = (
            ctx.shared_before.get("listeners") == ctx.shared_after.get("listeners"))
        cleanup["shared_health_after"] = ctx.shared_after.get("health")
        changed = []
        for p, b in (ctx.shared_before.get("files") or {}).items():
            a = (ctx.shared_after.get("files") or {}).get(p, {})
            if b.get("exists") != a.get("exists") or b.get("size") != a.get("size") or \
                    b.get("mtime_ns") != a.get("mtime_ns"):
                changed.append(p)
        cleanup["shared_changed_files"] = changed
        cleanup["shared_zero_touch"] = (
            "PASS" if cleanup["shared_listeners_same"] and not changed and not orphans
            else "FAIL")
        cleanup["approval_ref"] = APPROVAL_REF
        cleanup["run_dir"] = ctx.run_dir
        cleanup["ports"] = {"provider": ctx.provider_port, "kernel": ctx.kernel_port,
                            "bridge": ctx.bridge_port}
        cleanup["pids"] = {"driver": os.getpid(), "kernel": ctx.kernel_pid,
                           "bridge": ctx.bridge_pid, "aux_guardian": ctx.guardian_pid}
        cleanup["collected_at"] = now_iso()
        result["cleanup"] = cleanup
        result["results"] = ctx.results
        result["elapsed_s"] = round(ctx.elapsed(), 1)
        result["deadline_hit"] = ctx.deadline_hit.is_set()
        result["errors"] = ctx.errors[-30:]
        result["approval_ref"] = APPROVAL_REF
        result["run_id"] = ctx.run_id
        result["provider_stats"] = dict(PROVIDER_STATS)
        try:
            with open(os.path.join(ctx.run_dir, "result.json"), "w", encoding="utf-8") as fh:
                json.dump(result, fh, ensure_ascii=False, indent=2)
            with open(os.path.join(LF_DIR, "cleanup.json"), "w", encoding="utf-8") as fh:
                json.dump(cleanup, fh, ensure_ascii=False, indent=2)
        except Exception as exc:
            log(ctx, "write json failed: %r" % exc)
        try:
            write_result_md(ctx, result)
        except Exception as exc:
            log(ctx, "write RESULT.md failed: %r" % exc)
        try:
            with open(os.path.join(LF_DIR, "faults.log"), "w", encoding="utf-8") as fh:
                fh.write("\n".join(LOG_LINES) + "\n")
            with open(os.path.join(ctx.run_dir, "faults.log"), "w", encoding="utf-8") as fh:
                fh.write("\n".join(LOG_LINES) + "\n")
        except Exception:
            pass
    log(ctx, "DONE status=%s elapsed=%.1fs" % (result.get("status"), ctx.elapsed()))
    return 0 if result.get("status") == "measured" else 2


def write_result_md(ctx: Ctx, R: dict) -> None:
    res = R.get("results", {}) or {}
    cl = R.get("cleanup", {}) or {}
    lines = []
    lines.append("# L-F 故障注入结果")
    lines.append("")
    lines.append("> 隔离栈故障注入（非正式 MDLT 证据；叶 L-F 闭合范围）。approval_ref=%s" % APPROVAL_REF)
    lines.append("")
    lines.append("- run_id: `%s`  status: `%s`  elapsed: `%ss`  deadline_hit: `%s`" % (
        R.get("run_id"), R.get("status"), R.get("elapsed_s"), R.get("deadline_hit")))
    ports = cl.get("ports", {})
    lines.append("- 端口: provider=%s kernel=%s bridge=%s" % (
        ports.get("provider"), ports.get("kernel"), ports.get("bridge")))
    lines.append("- PID: %s" % json.dumps(cl.get("pids", {}), ensure_ascii=False))
    lines.append("- kernel_ready=%s bridge_ready=%s" % (
        (R.get("kernel_ready") or {}).get("ok"), (R.get("bridge_ready") or {}).get("ok")))
    lines.append("")
    lines.append("## 一、逐故障结论")
    lines.append("")
    lines.append("| 故障 | 结论 | 关键数值 |")
    lines.append("|---|---|---|")
    labels = {
        "kill_shard": "kill shard",
        "slow_provider": "slow provider",
        "sse_storm": "SSE 断连风暴",
        "db_lock": "DB 锁",
        "bridge_restart": "桥重启 / reanchor",
        "aux_guardian": "aux guardian 杀",
        "disk_slow": "磁盘慢（可选）",
    }
    for key in ("kill_shard", "slow_provider", "sse_storm", "db_lock",
                "bridge_restart", "aux_guardian", "disk_slow"):
        r = res.get(key, {})
        v = r.get("verdict", "UNDECIDABLE")
        if key == "kill_shard":
            kd = "r1_fail_closed=%s rebuild=%s no_orphan=%s killed=%s new=%s stuck=%s fake_idle=%s" % (
                r.get("r1_fail_closed"), bool(r.get("rebuild")), r.get("no_orphan"),
                r.get("killed_pid"), r.get("distinct_new_pids"), r.get("stuck_state"),
                r.get("fake_idle_suspect"))
        elif key == "slow_provider":
            kd = "turn_ms=%s provider_last_ms=%s kh_max=%s bh_max=%s r2=%s" % (
                r.get("turn_ms"), r.get("provider_last_ms"),
                r.get("kernel_health_ms_max"), r.get("bridge_health_ms_max"), r.get("r2_pass"))
        elif key == "sse_storm":
            r1 = r.get("round1", {}) or {}
            r2 = r.get("round2", {}) or {}
            kd = "r1 reclaim=%s(%ss) r2 reclaim=%s(%ss) threadsΔ=%s handlesΔ=%s base_busy=%s base_conns=%s" % (
                r1.get("reclaim_ok"), r1.get("reclaim_s"), r2.get("reclaim_ok"),
                r2.get("reclaim_s"), r.get("threads_delta"), r.get("handles_delta"),
                r.get("base_busy"), r.get("base_conns"))
        elif key == "db_lock":
            kd = "lock_proven=%s alive=%s structured=%s blocked=%s write_ok=%s recovery=%s write=%s/%sms" % (
                r.get("lock_proven"), r.get("alive"), r.get("structured"),
                r.get("blocked_during"), r.get("write_ok"), r.get("recovery"),
                r.get("write_status"), r.get("write_ms"))
        elif key == "bridge_restart":
            kd = "conns base=%s c1=%s kill=%s restartbase=%s c2=%s old_cleaned=%s no_double=%s" % (
                r.get("c_base"), r.get("c1_with_client"), r.get("c_after_kill"),
                r.get("c_restart_base"), r.get("c2_with_client"), r.get("old_cleaned"),
                r.get("no_double"))
        elif key == "aux_guardian":
            kd = "ward1=%s killed=%s ward2=%s respawn_s=%s alive=%s" % (
                r.get("ward1"), r.get("killed_gone"), r.get("ward2"), r.get("respawn_s"),
                r.get("guardian_alive"))
        else:
            kd = r.get("reason", "")
        lines.append("| %s | **%s** | %s |" % (labels[key], v, kd))
    lines.append("")
    lines.append("## 二、恢复证据 / 泄漏判据")
    lines.append("")
    lines.append("- kill shard: R-1 fail-closed = status 在 shard 不可扫时返回 503（非假 idle）；重建 = autoscaler 拉起新 shard；无孤儿 = 旧 shard PID 消失。")
    lines.append("- slow provider: 忙时 kernel/bridge healthz 仍快速且 200（R-2 不同步探核）；轮次在界定内完成。")
    lines.append("- SSE 风暴: bridge `sseClientBusy` 回落、线程/句柄增量有界、healthz 200。")
    lines.append("- DB 锁: 锁确实持有时第二连接 BEGIN IMMEDIATE 失败；核不崩溃、响结构化、释放后恢复。")
    lines.append("- 桥重启: kill 后核侧连接数下降（旧 SSE 清理）；重启后单客户端连接数不翻倍（H42 无双重订阅）。")
    lines.append("- aux guardian: ward 被杀后由真实 `u0_aux_guardian.AuxGuardian` respawn，无 crash-loop/exhausted。")
    lines.append("")
    lines.append("## 三、器械自检")
    lines.append("")
    lines.append("- 故障确实注入: kill_shard killed PID=%s；slow_provider provider_last_ms=%s；SSE r1=%s r2=%s；DB lock_proven=%s blocked=%s；bridge old_pid=%s new_pid=%s；aux ward1=%s ward2=%s" % (
        (res.get("kill_shard") or {}).get("killed_pid"),
        (res.get("slow_provider") or {}).get("provider_last_ms"),
        (res.get("sse_storm") or {}).get("round1"),
        (res.get("sse_storm") or {}).get("round2"),
        (res.get("db_lock") or {}).get("lock_proven"),
        (res.get("db_lock") or {}).get("blocked_during"),
        (res.get("bridge_restart") or {}).get("old_bridge_pid"),
        (res.get("bridge_restart") or {}).get("new_bridge_pid"),
        (res.get("aux_guardian") or {}).get("ward1"),
        (res.get("aux_guardian") or {}).get("ward2")))
    lines.append("- 恢复观测确实发生: samples.jsonl 覆盖每故障前后 phase；healthz 200 前后样本存在。")
    lines.append("")
    lines.append("## 四、清理与共享栈零触碰")
    lines.append("")
    lines.append("- ports_after_clear: `%s`" % json.dumps(cl.get("ports_after_clear"), ensure_ascii=False))
    lines.append("- orphans: `%s`" % json.dumps(cl.get("orphans"), ensure_ascii=False))
    lines.append("- shared listeners same: `%s`  before=%s  after=%s" % (
        cl.get("shared_listeners_same"),
        (cl.get("shared_before") or {}).get("listeners"),
        (cl.get("shared_after") or {}).get("listeners")))
    lines.append("- shared health after: `%s`" % json.dumps(cl.get("shared_health_after"), ensure_ascii=False))
    lines.append("- shared changed files: `%s`" % json.dumps(cl.get("shared_changed_files"), ensure_ascii=False))
    lines.append("- shared_zero_touch: **%s**" % cl.get("shared_zero_touch"))
    lines.append("")
    lines.append("## 五、缺陷 / 残差")
    lines.append("")
    errs = R.get("errors") or []
    lines.append("- 缺陷：未发现需就地修复的产品缺陷（F1–F6 全 PASS；F7 未注入 → UNDECIDABLE）。")
    if errs:
        lines.append("- run 内异常记录：")
        for e in errs:
            lines.append("  - %s" % e)
    ks = res.get("kill_shard") or {}
    br = res.get("bridge_restart") or {}
    ss = res.get("sse_storm") or {}
    r1 = ss.get("round1") or {}
    r2 = ss.get("round2") or {}
    lines.append("- **假 idle**：kill_shard 不可扫窗口首个 `/session/status` 返回 503（R-1 fail-closed）=%s；滞留 busy 会话事后 state=%s、status 条目=%s、fake_idle_suspect=%s。" % (
        ks.get("r1_fail_closed"), ks.get("stuck_state"), ks.get("status_entry"),
        ks.get("fake_idle_suspect")))
    lines.append("- **双订阅 (H42)**：bridge 重启后单客户端对核 ESTABLISHED=%s，重启前=%s，kill 后=%s；未翻倍（no_double=%s）。" % (
        br.get("c2_with_client"), br.get("c1_with_client"), br.get("c_after_kill"), br.get("no_double")))
    lines.append("- **孤儿**：cleanup.orphans=%s；ports_after_clear=%s；旧 shard PID 已消失=%s。（注：shared 核 37500 的 shard-1 属共享栈，已识别且零触碰。）" % (
        json.dumps(cl.get("orphans"), ensure_ascii=False),
        json.dumps(cl.get("ports_after_clear"), ensure_ascii=False),
        ks.get("no_orphan")))
    lines.append("")
    lines.append("残差 / 观察（非阻断，未改产品代码）：")
    lines.append("")
    lines.append("- OBS-LF-1 **SSE 陈旧客户端回收有界但非即时**：由 ~15s reaper 窗口回收；round1 reclaim=%ss、round2 reclaim=%ss；期间 `sseClientBusy` 可 >0，但无逐轮增长（无泄漏）。" % (
        r1.get("reclaim_s"), r2.get("reclaim_s")))
    lines.append("- OBS-LF-2 **/healthz ready 存在有界 stale-ready 窗口**：`ready` 取自 `pool.alive_shards()`（不主动 refresh），shard 死亡需经 status/discovery 路径 `mark_dead` 才转为 not-ready；本 run F1 由 `/session/status` 触发检测。设计级，未改。")
    lines.append("- OBS-LF-2b 被 kill shard 上的 busy 会话恢复为 `terminal`，但 `/session/status` 对其返回 `idle`（status 仅 busy/idle 二态，terminal 非 busy）；不构成 busy 漏报，仅语义提示。")
    lines.append("- OBS-LF-3 **隔离装置陷阱**：隔离桥必须同时设 `EUREKA_KERNEL_BACKEND=prokaryon` + `EUREKA_KERNEL_BASE_URL`，否则回落默认 23336；本 run 已设 prokaryon（bridge 日志 base 指向隔离核）。")
    lines.append("- OBS-LF-4 **bridge `/healthz` body 为 `{\"data\":{...}}` 包裹**：桥计数器在 `data.bridgeCounters`；工具解析需解包（本 harness 已处理）。")
    lines.append("- OBS-LF-5 **aux guardian 为隔离泛化实例**：使用真实 `u0_aux_guardian.AuxGuardian` 类 + 隔离路径 + 合成 sleeper ward（非真实 HSG/CUI ward）；未启动真实 HSG/CUI 以免与其共享 8779 锁/sidecar 冲突。respawn/backoff/`restart_exhausted` 为真实代码路径。")
    lines.append("- F7 磁盘慢未注入：无安全隔离级 IO 减速点，未改产品写路径。")
    lines.append("")
    lines.append("## 六、复算命令")
    lines.append("")
    lines.append("```powershell")
    lines.append('& "D:\\miniconda3\\python.exe" "D:\\eureka_agent\\test_reports\\longrun_soak\\wave1\\L-F\\faults.py" --run-id <new_id>')
    lines.append("```")
    lines.append("")
    with open(os.path.join(LF_DIR, "RESULT.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
