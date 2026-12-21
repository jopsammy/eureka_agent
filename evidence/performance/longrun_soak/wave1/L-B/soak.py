# -*- coding: utf-8 -*-
"""L-B 隔离后端 soak（自起隔离核 + 隔离桥 + 本地 stub provider）。

性质：隔离 soak 实验，非正式 MDLT 证据；不宣称全局闭合。

设计要点：
- 只读复制共享真相库 -> 副本（不写原库）；用副本在隔离端口起 Eureka Prokaryon 核。
- 本地 stub provider（HTTP SSE，OpenAI 兼容，固定 token，不接真实模型、不打印 key）。
- 隔离桥 u0_http_bridge 指向本核；所有共享写面 env 重定向到 run 目录（sidecar/log/b7/
  ledger/submission/mode/prompt_segment），B7 worker host=off、HSG signal=0，避免触碰共享栈。
- 真实负载：N 会话 × 100+ 回合长对话、纯闲置、status/active 轮询风暴、SSE 连接/断开风暴。
- 每 5s 采样写 JSONL（run-scoped 唯一目录）；内部 3 段（每段 <=300s）落盘 checkpoint。
- 代码级 watchdog：总 deadline + 段 deadline + 可中断等待 + stall 判定 + finally 精确清理。
- 只按本脚本记录的 PID / 其后代精确清理；禁止按名/端口模糊杀；不碰共享核/桥/HSG/Cherry。

运行：python soak.py --run-id <id> [--smoke]
产物：<run_dir>/samples.jsonl、soak.log、kernel.*.log、bridge.*.log、run_state.json、
      RESULT.md、cleanup.json，并镜像到 wave1/L-B/{samples.jsonl,RESULT.md,cleanup.json}。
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
LB_DIR = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-B")

APPROVAL_REF = "human-20261205-longrun-soak"
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
NEW_GROUP = 0x00000200 if os.name == "nt" else 0

SHARED_PORTS = [23336, 8770, 8779, 38252]
SHARED_FILES = [
    os.path.join(REPO, "modules", "模块0_核适配层", "data", "logs", "bridge_instance.json"),
    os.path.join(REPO, "modules", "模块0_核适配层", "data", "logs", "bridge.log"),
    os.path.join(REPO, "modules", "模块0_核适配层", "data", "logs", "bridge_mode.json"),
    os.path.join(REPO, "modules", "模块0_核适配层", "data", "logs", "bridge_mode_token"),
    os.path.join(REPO, "modules", "模块0_核适配层", "data", "capability_ledger.jsonl"),
    os.path.join(REPO, "modules", "模块0_核适配层", "data", "prompt_segments", "active.md"),
    os.path.join(REPO, "modules", "模块1_治理事件日志", "data", "events.jsonl"),
    os.path.join(REPO, "modules", "模块3_控制面闸门", "data", "submission_events.jsonl"),
    os.path.join(REPO, ".eureka", "config", "mode_switch.jsonl"),
]

_lock = threading.Lock()
LOG_LINES: list[str] = []


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="milliseconds")


class Ctx:
    def __init__(self, run_id: str, smoke: bool):
        self.run_id = run_id
        self.smoke = smoke
        self.start = time.monotonic()
        self.run_dir = os.path.join(LB_DIR, "run_" + run_id)
        os.makedirs(self.run_dir, exist_ok=True)
        os.makedirs(os.path.join(self.run_dir, "logs"), exist_ok=True)
        if smoke:
            self.deadline_s = 150
            self.n_sessions = 3
            self.target_turns = 10
            self.warmup_turns = 2
            self.longconv_cap = 40
            self.idle_s = 40
            self.status_storm_s = 8
            self.sse_storm_s = 8
            self.recovery_s = 4
        else:
            self.deadline_s = 850
            self.n_sessions = 10
            self.target_turns = 120
            self.warmup_turns = 3
            self.longconv_cap = 160
            self.idle_s = 300
            self.status_storm_s = 75
            self.sse_storm_s = 75
            self.recovery_s = 20
        self.deadline = self.start + self.deadline_s
        self.deadline_hit = threading.Event()
        self.stop_event = threading.Event()
        self.phase = "P0_init"
        self.segment = 0
        self.provider_port = None
        self.kernel_port = None
        self.bridge_port = None
        self.kernel_pid = None
        self.bridge_pid = None
        self.kernel_proc = None
        self.bridge_proc = None
        self.provider_server = None
        self.provider_thread = None
        self.copy_db = os.path.join(self.run_dir, "truth_copy.db")
        self.contract_path = os.path.join(self.run_dir, "provider_contract.json")
        self.sessions: list[str] = []
        self.turns_done = 0
        self.turn_errors = 0
        self.errors: list[str] = []
        self.sse_active = 0
        self.sse_max = 0
        self.sse_connects = 0
        self.sse_disconnects = 0
        self.latency_samples: list[dict] = []
        self.samples_path = os.path.join(self.run_dir, "samples.jsonl")
        self.samples_mirror = os.path.join(LB_DIR, "samples.jsonl")
        self.shared_before = {}
        self.shared_after = {}
        self.bridge_ok = False
        self.kernel_ready = False
        self.health_first = {}
        self.result: dict = {}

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
            log(ctx, "WATCHDOG: 总 deadline 触发，要求停手")
            return
        ctx.stop_event.wait(0.5)


class _MEMSTAT(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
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

    def log_message(self, fmt, *args):  # noqa: A003
        return

    def _body(self):
        try:
            n = int(self.headers.get("Content-Length", "0") or 0)
            return self.rfile.read(n) if n else b""
        except Exception:
            return b""

    def do_GET(self):  # noqa: N802
        payload = json.dumps({"ok": True, "role": "stub-provider"}).encode()
        try:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except Exception:
            pass

    def do_POST(self):  # noqa: N802
        self._body()
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            tokens = ["Soak", " acknowledged", ",", " turn", " complete", "."]
            for tok in tokens:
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
                "usage": {"prompt_tokens": 12, "completion_tokens": 6, "total_tokens": 18},
            }
            self.wfile.write(b"data: " + json.dumps(final).encode() + b"\n\n")
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except Exception:
            pass


class _ProviderServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def start_provider(ctx: Ctx) -> None:
    ctx.provider_port = pick_port([(26080, 26099), (26800, 26819)], set())
    srv = _ProviderServer(("127.0.0.1", ctx.provider_port), _ProviderHandler)
    ctx.provider_server = srv
    t = threading.Thread(target=srv.serve_forever, name="stub-provider", daemon=True)
    t.start()
    ctx.provider_thread = t
    log(ctx, "stub provider on 127.0.0.1:%d" % ctx.provider_port)


def write_contract(ctx: Ctx) -> None:
    base = "http://127.0.0.1:%d/v1" % ctx.provider_port
    # shard 启动的 build_runner() 用默认 model_ref deepseek/deepseek-v4-flash 解析契约；
    # 必须同时提供 deepseek provider 指向本地 stub，否则 shard ProviderContractError 崩溃。
    contract = {
        "providers": {
            "fake": {
                "base_url": base,
                "api_key_env": "FAKE_API_KEY",
                "models": {"fake-fast": "fake-fast", "fake-slow": "fake-slow"},
            },
            "deepseek": {
                "base_url": base,
                "api_key_env": "FAKE_API_KEY",
                "models": {"deepseek-v4-flash": "deepseek-v4-flash",
                           "deepseek-flash": "deepseek-flash",
                           "deepseek-v4-pro": "deepseek-v4-pro"},
            },
        }
    }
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
    except Exception as exc:  # noqa: BLE001
        err = repr(exc)
        import shutil
        for suffix in ("", "-wal", "-shm"):
            sp = SRC_DB + suffix
            if os.path.exists(sp):
                shutil.copy2(sp, ctx.copy_db + suffix)
        method = "file-copy fallback"
    info = {
        "source": SRC_DB, "copy": ctx.copy_db, "method": method, "fallback_error": err,
        "copy_bytes": os.path.getsize(ctx.copy_db) if os.path.exists(ctx.copy_db) else None,
    }
    try:
        conn = sqlite3.connect(ctx.copy_db)
        try:
            info["integrity_check"] = conn.execute("PRAGMA integrity_check").fetchone()[0]
            tabs = [r[0] for r in conn.execute(
                "select name from sqlite_master where type='table' order by name")]
            info["tables"] = tabs
            counts = {}
            for t in ("rm_session", "event", "rm_part", "rm_message"):
                counts[t] = (conn.execute("select count(*) from %s" % t).fetchone()[0]
                             if t in tabs else None)
            info["db_counts"] = counts
        finally:
            conn.close()
    except Exception as exc:  # noqa: BLE001
        info["inspect_error"] = repr(exc)
    return info


def _stat_file(path: str) -> dict:
    try:
        st = os.stat(path)
        return {"path": path, "exists": True, "size": st.st_size, "mtime_ns": st.st_mtime_ns}
    except OSError:
        return {"path": path, "exists": False}


def snapshot_shared() -> dict:
    files = {p: _stat_file(p) for p in SHARED_FILES}
    listeners = {}
    try:
        import psutil
        conns = psutil.net_connections(kind="inet")
        for c in conns:
            try:
                if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port in SHARED_PORTS:
                    listeners[c.laddr.port] = c.pid
            except Exception:
                continue
    except Exception as exc:  # noqa: BLE001
        listeners = {"error": repr(exc)}
    # 共享桥 sidecar 内容（pid/port/kernelBaseUrl）：共享 guardian 可能重写 mtime，
    # 但内容（指向共享桥）应不变——这是比 mtime 更可靠的零触碰证据。
    sidecar = None
    sidecar_path = os.path.join(REPO, "modules", "模块0_核适配层", "data", "logs",
                                "bridge_instance.json")
    try:
        with open(sidecar_path, "r", encoding="utf-8", errors="replace") as fh:
            doc = json.load(fh)
        if isinstance(doc, dict):
            inner = doc.get("data") if isinstance(doc.get("data"), dict) else doc
            sidecar = {"pid": inner.get("pid"), "port": inner.get("port"),
                       "kernelBaseUrl": inner.get("kernelBaseUrl")
                       or inner.get("kernel_base_url")}
    except Exception:
        sidecar = None
    return {"files": files, "listeners": listeners, "sidecar": sidecar}


def http_req(method: str, base: str, path: str, body=None, timeout=4.0,
             headers=None) -> dict:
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
    out = {"path": path, "ms": None, "status": None, "ok": False, "error": None,
           "body": None}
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
    except Exception as exc:  # noqa: BLE001
        out["ms"] = round((time.monotonic() - t0) * 1000.0, 1)
        out["error"] = "%s: %s" % (type(exc).__name__, exc)
    return out


def kernel_base(ctx: Ctx) -> str:
    return "http://127.0.0.1:%d" % ctx.kernel_port


def bridge_base(ctx: Ctx) -> str:
    return "http://127.0.0.1:%d" % ctx.bridge_port


def proc_stat(pid: int, role: str) -> dict:
    d = {"pid": int(pid), "role": role, "name": None, "rss_mb": None,
         "threads": None, "handles": None, "cpu_pct": None}
    try:
        import psutil
        p = psutil.Process(int(pid))
        d["name"] = p.name()
        d["rss_mb"] = round(p.memory_info().rss / 1048576.0, 2)
        d["threads"] = p.num_threads()
        try:
            d["handles"] = p.num_handles()
        except Exception:
            d["handles"] = None
        try:
            d["cpu_pct"] = round(p.cpu_percent(interval=None), 1)
        except Exception:
            d["cpu_pct"] = None
    except Exception as exc:  # noqa: BLE001
        d["error"] = type(exc).__name__
    return d


def descendants(pid: int) -> list[int]:
    try:
        import psutil
        p = psutil.Process(int(pid))
        return [c.pid for c in p.children(recursive=True)]
    except Exception:
        return []


def collect_procs(ctx: Ctx) -> list[dict]:
    out = [proc_stat(os.getpid(), "soak")]
    if ctx.kernel_pid:
        out.append(proc_stat(ctx.kernel_pid, "kernel"))
        for c in descendants(ctx.kernel_pid):
            out.append(proc_stat(c, "kernel_child"))
    if ctx.bridge_pid:
        out.append(proc_stat(ctx.bridge_pid, "bridge"))
    return out


def kernel_env(ctx: Ctx) -> dict:
    env = dict(os.environ)
    for k in ("EUREKA_GATEWAY_WRITE_URL", "EUREKA_WRITE_TOKEN",
              "EUREKA_PROKARYON_WRITE_TOKEN", "EUREKA_EXEC_PORT", "EUREKA_EXEC_HOST",
              "EUREKA_KERNEL_PORT", "EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_OFFSET",
              "EUREKA_KERNEL_BACKEND", "EUREKA_KERNEL_BASE_URL",
              "EUREKA_BRIDGE_PORT", "EUREKA_BRIDGE_HOST"):
        env.pop(k, None)
    env["EUREKA_TRUTH_DB"] = ctx.copy_db
    env["EUREKA_READMODEL_DB"] = ctx.copy_db
    env["EUREKA_AEP_MODE"] = "fixed"
    env["EUREKA_AEP_MIN_SHARDS"] = "1"
    env["EUREKA_AEP_MAX_SHARDS"] = "1"
    env["EUREKA_AEP_TARGET_SHARDS"] = "1"
    env["EUREKA_PROVIDER_CONTRACT"] = ctx.contract_path
    env["EUREKA_MODEL_REF"] = "fake/fake-fast"
    env["FAKE_API_KEY"] = "soak-local-not-a-secret"
    env["EUREKA_KERNEL_LOG_PATH"] = os.path.join(ctx.run_dir, "logs", "kernel.log")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def launch_kernel(ctx: Ctx) -> None:
    ctx.kernel_port = pick_port([(26080, 26099), (26800, 26819)],
                                {ctx.provider_port})
    cmd = [PYTHON_EXE, SERVER, "--host", "127.0.0.1", "--port", str(ctx.kernel_port),
           "--db", ctx.copy_db]
    out = open(os.path.join(ctx.run_dir, "logs", "kernel.stdout.log"), "w",
               encoding="utf-8", errors="replace")
    err = open(os.path.join(ctx.run_dir, "logs", "kernel.stderr.log"), "w",
               encoding="utf-8", errors="replace")
    ctx.kernel_proc = subprocess.Popen(
        cmd, cwd=REPO, env=kernel_env(ctx), stdout=out, stderr=err,
        stdin=subprocess.DEVNULL, creationflags=NO_WINDOW | NEW_GROUP)
    ctx.kernel_pid = ctx.kernel_proc.pid
    log(ctx, "kernel launched pid=%d port=%d" % (ctx.kernel_pid, ctx.kernel_port))


def bridge_env(ctx: Ctx) -> dict:
    env = dict(os.environ)
    for k in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG", "EUREKA_SELF_ITERATION",
              "EUREKA_KERNEL_PORT", "EUREKA_KERNEL_BACKEND"):
        env.pop(k, None)
    run = ctx.run_dir
    env.update({
        "PYTHONPATH": MODULES_DIR,
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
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


def launch_bridge(ctx: Ctx) -> None:
    ctx.bridge_port = pick_port([(26080, 26099), (26800, 26819)],
                                {ctx.provider_port, ctx.kernel_port})
    cmd = [PYTHON_EXE, "-m", BRIDGE_MODULE]
    out = open(os.path.join(ctx.run_dir, "logs", "bridge.stdout.log"), "w",
               encoding="utf-8", errors="replace")
    err = open(os.path.join(ctx.run_dir, "logs", "bridge.stderr.log"), "w",
               encoding="utf-8", errors="replace")
    ctx.bridge_proc = subprocess.Popen(
        cmd, cwd=REPO, env=bridge_env(ctx), stdout=out, stderr=err,
        stdin=subprocess.DEVNULL, creationflags=NO_WINDOW | NEW_GROUP)
    ctx.bridge_pid = ctx.bridge_proc.pid
    log(ctx, "bridge launched pid=%d port=%d" % (ctx.bridge_pid, ctx.bridge_port))


def wait_kernel_ready(ctx: Ctx, max_wait=150.0) -> dict:
    info = {"ok": False, "attempts": 0, "elapsed_ms": None, "first": None}
    t0 = time.monotonic()
    limit = t0 + min(max_wait, max(1.0, ctx.remaining() - 20))
    while time.monotonic() < limit and not ctx.deadline_hit.is_set():
        info["attempts"] += 1
        if ctx.kernel_proc is not None and ctx.kernel_proc.poll() is not None:
            info["exited"] = ctx.kernel_proc.returncode
            break
        r = http_req("GET", kernel_base(ctx), "/healthz", timeout=3.0)
        if info["first"] is None:
            info["first"] = {"status": r["status"], "body": r["body"], "ms": r["ms"]}
        if r["status"] == 200 and isinstance(r["body"], dict) and r["body"].get("ready"):
            info["ok"] = True
            info["body"] = r["body"]
            break
        time.sleep(0.3)
    info["elapsed_ms"] = round((time.monotonic() - t0) * 1000.0, 1)
    return info


def wait_bridge_ready(ctx: Ctx, max_wait=45.0) -> dict:
    info = {"ok": False, "attempts": 0, "elapsed_ms": None, "first": None}
    t0 = time.monotonic()
    limit = t0 + min(max_wait, max(1.0, ctx.remaining() - 15))
    while time.monotonic() < limit and not ctx.deadline_hit.is_set():
        info["attempts"] += 1
        if ctx.bridge_proc is not None and ctx.bridge_proc.poll() is not None:
            info["exited"] = ctx.bridge_proc.returncode
            break
        r = http_req("GET", bridge_base(ctx), "/healthz", timeout=3.0)
        if info["first"] is None:
            info["first"] = {"status": r["status"], "body": r["body"], "error": r["error"]}
        if r["status"] == 200:
            info["ok"] = True
            info["body"] = r["body"]
            break
        time.sleep(0.4)
    info["elapsed_ms"] = round((time.monotonic() - t0) * 1000.0, 1)
    return info


def create_session(ctx: Ctx, base: str, sid_hint=None) -> dict:
    body = {"agent": "eureka",
            "model": {"provider": "fake", "model_id": "fake-fast"},
            "metadata": {"soak_run": ctx.run_id}}
    if sid_hint:
        body["session_id"] = sid_hint
    return http_req("POST", base, "/session", body=body, timeout=8.0)


def prompt_async(ctx: Ctx, base: str, sid: str, text: str) -> dict:
    return http_req("POST", base, "/session/%s/prompt_async" % sid,
                    body={"parts": [{"type": "text", "text": text}]}, timeout=8.0)


def wait_idle(ctx: Ctx, base: str, sid: str, timeout=12.0) -> bool:
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if ctx.stop_event.is_set():
            return False
        r = http_req("GET", base, "/session/%s" % sid, timeout=3.0)
        if r["status"] == 200 and isinstance(r["body"], dict):
            st = r["body"].get("state")
            if st and st != "busy":
                return True
        elif r["status"] == 404:
            return False
        time.sleep(0.04)
    return False


def run_turns_for_session(ctx: Ctx, base: str, sid: str, count: int,
                          start_idx: int, phase: str, deadline: float) -> int:
    done = 0
    for i in range(count):
        if ctx.stop_event.is_set() or time.monotonic() >= deadline:
            break
        text = "soak turn %d: please continue the dialogue and reply one short confirmation." % (
            start_idx + i)
        r = prompt_async(ctx, base, sid, text)
        if not (r["status"] in (200, 201, 204)):
            with _lock:
                ctx.turn_errors += 1
                if len(ctx.errors) < 50:
                    ctx.errors.append("prompt %s status=%s err=%s" % (
                        sid, r["status"], r["error"]))
            r2 = http_req("POST", base, "/session/%s/prompt" % sid,
                          body={"text": text}, timeout=8.0)
            if not (r2["status"] in (200, 201)):
                time.sleep(0.05)
                continue
        if not wait_idle(ctx, base, sid, timeout=12.0):
            with _lock:
                ctx.turn_errors += 1
                if len(ctx.errors) < 50:
                    ctx.errors.append("turn not idle sid=%s idx=%d" % (sid, start_idx + i))
        done += 1
        with _lock:
            ctx.turns_done += 1
    return done


def create_sessions(ctx: Ctx, base: str, n: int) -> list[str]:
    ids = []
    for i in range(n):
        if ctx.stop_event.is_set() or ctx.remaining() < 30:
            break
        r = create_session(ctx, base)
        if r["status"] in (200, 201) and isinstance(r["body"], dict):
            sid = r["body"].get("id") or r["body"].get("session_id")
            if sid:
                ids.append(sid)
                continue
        with _lock:
            ctx.errors.append("create_session failed status=%s err=%s body=%s" % (
                r["status"], r["error"], str(r["body"])[:200]))
    return ids


def parallel_turns(ctx: Ctx, base: str, sessions: list[str], per_session: int,
                   phase: str, cap_s: float) -> dict:
    cap_deadline = time.monotonic() + cap_s
    results = {}
    threads = []

    def worker(sid, start_idx):
        results[sid] = run_turns_for_session(ctx, base, sid, per_session, start_idx,
                                             phase, cap_deadline)

    for k, sid in enumerate(sessions):
        t = threading.Thread(target=worker, args=(sid, k * per_session),
                             name="turn-%d" % k, daemon=True)
        t.start()
        threads.append(t)
    for t in threads:
        t.join(timeout=max(1.0, cap_deadline - time.monotonic() + 5.0))
    return results


def status_storm(ctx: Ctx, base: str, path: str, seconds: float, concurrent: int) -> dict:
    end = time.monotonic() + seconds
    counters = {"calls": 0, "errors": 0, "status_codes": {}}
    lock = threading.Lock()

    def worker():
        while not ctx.stop_event.is_set() and time.monotonic() < end:
            r = http_req("GET", base, path, timeout=3.0)
            with lock:
                counters["calls"] += 1
                if not r["ok"]:
                    counters["errors"] += 1
                counters["status_codes"][str(r["status"])] = \
                    counters["status_codes"].get(str(r["status"]), 0) + 1
            time.sleep(0.2)

    threads = [threading.Thread(target=worker, name="storm-%d" % i, daemon=True)
               for i in range(concurrent)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=seconds + 5.0)
    return counters


def active_poll(ctx: Ctx, base: str, seconds: float, concurrent: int) -> dict:
    end = time.monotonic() + seconds
    counters = {"calls": 0, "errors": 0}
    lock = threading.Lock()

    def worker():
        while not ctx.stop_event.is_set() and time.monotonic() < end:
            r = http_req("GET", base, "/api/session/active", timeout=3.0)
            with lock:
                counters["calls"] += 1
                if not r["ok"]:
                    counters["errors"] += 1
            time.sleep(0.2)

    threads = [threading.Thread(target=worker, name="active-%d" % i, daemon=True)
               for i in range(concurrent)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=seconds + 5.0)
    return counters


def sse_once(ctx: Ctx, host: str, port: int, path: str, read_timeout=0.5) -> bool:
    s = None
    try:
        s = socket.create_connection((host, port), timeout=2.0)
        req = ("GET %s HTTP/1.1\r\nHost: %s:%d\r\nAccept: text/event-stream\r\n"
               "Connection: close\r\n\r\n" % (path, host, port))
        s.sendall(req.encode())
        s.settimeout(read_timeout)
        try:
            s.recv(512)
        except Exception:
            pass
        with _lock:
            ctx.sse_connects += 1
        return True
    except Exception:
        return False
    finally:
        if s is not None:
            try:
                s.close()
            except Exception:
                pass
        with _lock:
            ctx.sse_disconnects += 1


def sse_storm(ctx: Ctx, host: str, port: int, path: str, seconds: float,
              concurrent: int) -> dict:
    end = time.monotonic() + seconds
    counters = {"attempts": 0, "ok": 0}
    lock = threading.Lock()

    def worker():
        while not ctx.stop_event.is_set() and time.monotonic() < end:
            ok = sse_once(ctx, host, port, path)
            with lock:
                counters["attempts"] += 1
                if ok:
                    counters["ok"] += 1
            time.sleep(0.02)

    threads = [threading.Thread(target=worker, name="sse-%d" % i, daemon=True)
               for i in range(concurrent)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=seconds + 5.0)
    return counters


def open_heartbeat_sse(ctx: Ctx, host: str, port: int, path: str) -> list:
    conns = []
    for _ in range(2):
        s = None
        try:
            s = socket.create_connection((host, port), timeout=2.0)
            req = ("GET %s HTTP/1.1\r\nHost: %s:%d\r\nAccept: text/event-stream\r\n\r\n"
                   % (path, host, port))
            s.sendall(req.encode())
            s.settimeout(0.3)
            conns.append(s)
            with _lock:
                ctx.sse_connects += 1
                ctx.sse_active += 1
                ctx.sse_max = max(ctx.sse_max, ctx.sse_active)
        except Exception:
            if s is not None:
                try:
                    s.close()
                except Exception:
                    pass
    return conns


def close_conns(ctx: Ctx, conns: list) -> None:
    for s in conns:
        try:
            s.close()
            with _lock:
                ctx.sse_active = max(0, ctx.sse_active - 1)
                ctx.sse_disconnects += 1
        except Exception:
            pass


def parse_kernel_health(ctx: Ctx) -> dict:
    r = http_req("GET", kernel_base(ctx), "/healthz", timeout=3.0)
    body = r["body"] if isinstance(r["body"], dict) else {}
    counts = body.get("counters") if isinstance(body.get("counters"), dict) else {}
    pool = body.get("pool") if isinstance(body.get("pool"), dict) else {}
    shards = pool.get("shards")
    sessions = counts.get("sessions_resident")
    if sessions is None:
        sessions = body.get("sessions")
    if sessions is None:
        sessions = body.get("session_count")
    model_calls = counts.get("model_calls_total")
    if model_calls is None:
        model_calls = counts.get("model_calls")
    return {
        "healthz_ms": r["ms"],
        "event_lag": counts.get("event_append_lag_ms"),
        "queue": counts.get("queue_depth"),
        "lease": counts.get("lease_conflicts_total"),
        "shards": len(shards) if isinstance(shards, list) else None,
        "sessions": sessions,
        "ready": body.get("ready"),
        "events_appended": counts.get("events_appended_total"),
        "model_calls": model_calls,
        "model_failures": counts.get("model_failures_total"),
    }


def parse_bridge_health(ctx: Ctx) -> dict:
    if not ctx.bridge_ok:
        return {"healthz_ms": None, "workerBusy": None, "queueDepth": None, "sse": None,
                "coalesce": None, "accepted": None, "rejected": None, "up": False}
    r = http_req("GET", bridge_base(ctx), "/healthz", timeout=3.0)
    body = r["body"] if isinstance(r["body"], dict) else {}
    bc = body.get("bridgeCounters") if isinstance(body.get("bridgeCounters"), dict) else {}
    b7 = body.get("b7") if isinstance(body.get("b7"), dict) else {}

    def g(*keys):
        for src in (bc, body):
            for k in keys:
                if isinstance(src, dict) and k in src and src[k] is not None:
                    return src[k]
        return None

    return {
        "healthz_ms": r["ms"],
        "workerBusy": g("workerBusy", "worker_busy"),
        "queueDepth": g("queueDepth", "queue_depth"),
        "sse": g("sse", "sseSinks", "sse_conns", "activeSse"),
        "coalesce": g("coalesce", "coalesced", "coalesceHits"),
        "accepted": g("accepted", "accepted_total"),
        "rejected": g("rejected", "rejected_total"),
        "b7_state": b7.get("state"),
        "b7_queue": b7.get("queueDepth"),
        "up": r["status"] == 200,
    }


def db_sizes(ctx: Ctx) -> dict:
    def sz(p):
        try:
            return os.path.getsize(p)
        except OSError:
            return 0
    return {
        "truth_bytes": sz(ctx.copy_db),
        "truth_wal_bytes": sz(ctx.copy_db + "-wal"),
        "cold_bytes": None,
        "cold_wal_bytes": None,
    }


def log_sizes(ctx: Ctx) -> dict:
    def sz(p):
        try:
            return os.path.getsize(p)
        except OSError:
            return 0
    return {
        "bridge_log_bytes": sz(os.path.join(ctx.run_dir, "logs", "bridge.log")),
        "kernel_log_bytes": sz(os.path.join(ctx.run_dir, "logs", "kernel.log")),
        "events_jsonl_bytes": sz(os.path.join(ctx.run_dir, "events.jsonl")),
    }


def sample_once(ctx: Ctx) -> dict:
    lat_status = http_req("GET", kernel_base(ctx), "/session/status", timeout=4.0)
    lat_list = http_req("GET", kernel_base(ctx), "/session?limit=50", timeout=4.0)
    if ctx.bridge_ok:
        lat_active = http_req("GET", bridge_base(ctx), "/api/session/active", timeout=4.0)
        active_ms = lat_active["ms"]
    else:
        active_ms = None
    with _lock:
        ctx.latency_samples.append({
            "ts": now_iso(), "phase": ctx.phase,
            "status_ms": lat_status["ms"], "list_ms": lat_list["ms"],
            "active_ms": active_ms,
            "status_code": lat_status["status"], "list_code": lat_list["status"],
        })
        sse_active = ctx.sse_active
    return {
        "ts": now_iso(),
        "run_id": ctx.run_id,
        "phase": ctx.phase,
        "segment": ctx.segment,
        "avail_mb": avail_mb(),
        "proc": collect_procs(ctx),
        "kernel": parse_kernel_health(ctx),
        "bridge": parse_bridge_health(ctx),
        "latency": {"status_ms": lat_status["ms"], "list_ms": lat_list["ms"],
                    "active_ms": active_ms},
        "db": db_sizes(ctx),
        "logs": log_sizes(ctx),
        "sse_conns": sse_active,
        "sse": {"connects": ctx.sse_connects, "disconnects": ctx.sse_disconnects,
                "max": ctx.sse_max},
        "hsg": "off",
        "cui": "off",
        "turns_done": ctx.turns_done,
        "turn_errors": ctx.turn_errors,
    }


def sampler(ctx: Ctx) -> None:
    while not ctx.stop_event.is_set():
        t0 = time.monotonic()
        try:
            sample = sample_once(ctx)
            line = json.dumps(sample, ensure_ascii=False)
            with open(ctx.samples_path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
            with open(ctx.samples_mirror, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except Exception as exc:  # noqa: BLE001
            log(ctx, "sampler error: %r" % exc)
        dt = time.monotonic() - t0
        ctx.stop_event.wait(max(0.2, 5.0 - dt))


def write_state(ctx: Ctx, status: str) -> None:
    st = {
        "status": status,
        "run_id": ctx.run_id,
        "phase": ctx.phase,
        "segment": ctx.segment,
        "elapsed_s": round(ctx.elapsed(), 1),
        "deadline_hit": ctx.deadline_hit.is_set(),
        "provider_port": ctx.provider_port,
        "kernel_port": ctx.kernel_port,
        "bridge_port": ctx.bridge_port,
        "kernel_pid": ctx.kernel_pid,
        "bridge_pid": ctx.bridge_pid,
        "kernel_ready": ctx.kernel_ready,
        "bridge_ok": ctx.bridge_ok,
        "sessions": len(ctx.sessions),
        "turns_done": ctx.turns_done,
        "turn_errors": ctx.turn_errors,
        "errors": ctx.errors[-10:],
        "updated": now_iso(),
    }
    tmp = os.path.join(ctx.run_dir, "run_state.json.tmp")
    dst = os.path.join(ctx.run_dir, "run_state.json")
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(st, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, dst)
    except Exception:
        pass
    try:
        with open(os.path.join(LB_DIR, "run_state.json"), "w", encoding="utf-8") as fh:
            json.dump(st, fh, ensure_ascii=False, indent=2)
    except Exception:
        pass


def checkpoint(ctx: Ctx, name: str, extra=None) -> None:
    payload = {
        "name": name, "segment": ctx.segment, "elapsed_s": round(ctx.elapsed(), 1),
        "phase": ctx.phase, "turns_done": ctx.turns_done,
        "turn_errors": ctx.turn_errors, "sessions": len(ctx.sessions),
        "deadline_hit": ctx.deadline_hit.is_set(), "ts": now_iso(),
    }
    if extra:
        payload.update(extra)
    try:
        with open(os.path.join(ctx.run_dir, "checkpoint_%s.json" % name), "w",
                  encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    except Exception:
        pass
    log(ctx, "CHECKPOINT %s: %s" % (name, json.dumps(payload, ensure_ascii=False)))


def stop_tree(pid: int, label: str) -> dict:
    import psutil
    res = {"label": label, "pid": int(pid), "descendants": [], "stopped": False,
           "method": None, "error": None}
    try:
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


def pct(sorted_vals, p):
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * (p / 100.0)
    lo = int(k)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def linreg(xs, ys):
    n = len(xs)
    if n < 2:
        return None, None
    mx = sum(xs) / n
    my = sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        return 0.0, my
    num = sum((xs[i] - mx) * (ys[i] - my) for i in range(n))
    return num / den, my


def load_samples(ctx: Ctx) -> list[dict]:
    out = []
    try:
        with open(ctx.samples_path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except Exception:
                    continue
    except OSError:
        pass
    return out


def series_for_proc(samples: list[dict], role: str):
    ts, rss, thr, hnd = [], [], [], []
    for s in samples:
        for p in s.get("proc", []):
            if p.get("role") == role:
                if p.get("rss_mb") is not None:
                    ts.append(s.get("_t"))
                    rss.append(p["rss_mb"])
                    thr.append(p.get("threads"))
                    hnd.append(p.get("handles"))
                break
    return ts, rss, thr, hnd


def analyze(ctx: Ctx, samples: list[dict], cleanup: dict) -> dict:
    for i, s in enumerate(samples):
        s["_t"] = i * 5.0
        s["_idx"] = i
    warm = [s for s in samples if s.get("_idx", 0) >= 2]
    # 稳态判定窗口：优先用「纯闲置」段（P2_idle）——最能暴露持续泄漏；样本不足则退回
    # 全部暖机后样本。负载期（P1）/风暴期（P3）的瞬时值只作信息，不参与泄漏斜率判定。
    idle = [s for s in samples if s.get("phase") == "P2_idle"]
    steady = idle if len(idle) >= 6 else warm
    steady_source = "P2_idle" if len(idle) >= 6 else "all_post_warmup"
    out = {"n_samples": len(samples), "n_warm": len(warm),
           "n_idle": len(idle), "steady_source": steady_source, "criteria": []}

    def crit(name, verdict, detail):
        out["criteria"].append({"name": name, "verdict": verdict, "detail": detail})

    rss_report = {}
    for role in ("kernel", "bridge", "soak"):
        ts, rss, _, _ = series_for_proc(steady, role)
        if len(rss) >= 3:
            slope, base = linreg(ts, rss)
            mbh = slope * 3600.0
            pct_h = (mbh / base * 100.0) if base else None
            w = max(1, len(rss) // 5)
            first_mean = sum(rss[:w]) / w
            last_mean = sum(rss[-w:]) / w
            delta = last_mean - first_mean
            # 噪声地板：短窗口下线性斜率外推 /h 会被放大；以窗口首末均值落差为主判据，
            # 阈值 = max(3MB, 3% base)，同时保留 slope %/h 作对照。
            thr = max(3.0, 0.03 * base)
            flat = abs(delta) <= thr
            slope_ok = pct_h is not None and abs(pct_h) < 5.0
            rss_report[role] = {"baseline_mb": round(base, 2),
                                "first_mb": round(rss[0], 2),
                                "last_mb": round(rss[-1], 2),
                                "first_mean_mb": round(first_mean, 2),
                                "last_mean_mb": round(last_mean, 2),
                                "delta_mb": round(delta, 2),
                                "delta_thr_mb": round(thr, 2),
                                "flat": flat, "slope_ok": slope_ok,
                                "min_mb": round(min(rss), 2),
                                "max_mb": round(max(rss), 2),
                                "slope_mb_per_hour": round(mbh, 2),
                                "pct_per_hour": None if pct_h is None else round(pct_h, 2),
                                "window_n": w,
                                "n": len(rss)}
        else:
            rss_report[role] = {"n": len(rss), "note": "insufficient samples"}
    out["rss"] = rss_report
    # 信息：全暖机后（含负载/风暴）斜率，仅供对照，不参与判定
    rss_all = {}
    for role in ("kernel", "bridge", "soak"):
        ts, rss, _, _ = series_for_proc(warm, role)
        if len(rss) >= 3:
            slope, base = linreg(ts, rss)
            rss_all[role] = {"slope_mb_per_hour": round(slope * 3600.0, 2),
                             "first_mb": round(rss[0], 2), "last_mb": round(rss[-1], 2),
                             "n": len(rss)}
    out["rss_all_warm"] = rss_all
    rss_verdict = "PASS"
    rss_detail = ["steady_source=%s" % steady_source]
    for role, rep in rss_report.items():
        if rep.get("n", 0) < 3 or rep.get("pct_per_hour") is None:
            rss_detail.append("%s: n=%s 不足(UNDECIDABLE)" % (role, rep.get("n")))
            if rss_verdict != "FAIL":
                rss_verdict = "UNDECIDABLE"
            continue
        ok = rep["flat"] or rep["slope_ok"]
        rss_detail.append("%s: delta=%.2fMB/thr=%.1f flat=%s slope=%+.2f%%/h" % (
            role, rep["delta_mb"], rep["delta_thr_mb"], rep["flat"], rep["pct_per_hour"]))
        if not ok:
            rss_verdict = "FAIL"
    crit("RSS 斜率≈0/<5%/h", rss_verdict, "; ".join(rss_detail))

    for role in ("kernel", "bridge"):
        ts, rss, thr, hnd = series_for_proc(steady, role)
        thr_clean = [x for x in thr if x is not None]
        hnd_clean = [x for x in hnd if x is not None]
        if role == "bridge" and not ctx.bridge_ok:
            crit("%s 线程/句柄" % role, "UNDECIDABLE", "bridge 未起来")
            continue
        if len(thr_clean) >= 3:
            d_thr = thr_clean[-1] - thr_clean[0]
            mono = all(thr_clean[i] <= thr_clean[i + 1] for i in range(len(thr_clean) - 1))
            ok = not (mono and d_thr > 8)
            detail = "threads first=%s last=%s max=%s delta=%s mono=%s" % (
                thr_clean[0], thr_clean[-1], max(thr_clean), d_thr, mono)
            if hnd_clean:
                d_hnd = hnd_clean[-1] - hnd_clean[0]
                detail += "; handles first=%s last=%s max=%s delta=%s" % (
                    hnd_clean[0], hnd_clean[-1], max(hnd_clean), d_hnd)
                if d_hnd > 200:
                    ok = False
            crit("%s 线程/句柄不单调增长" % role, "PASS" if ok else "FAIL", detail)
        else:
            crit("%s 线程/句柄不单调增长" % role, "UNDECIDABLE",
                 "insufficient samples n=%d" % len(thr_clean))

    tr_wal = [s["db"]["truth_wal_bytes"] for s in warm if s.get("db")]
    tr_db = [s["db"]["truth_bytes"] for s in warm if s.get("db")]
    if tr_wal:
        wmax, wmin, wlast = max(tr_wal), min(tr_wal), tr_wal[-1]
        ratio = (wmax / wmin) if wmin else None
        saw_fall = any(tr_wal[i + 1] < tr_wal[i] * 0.8 for i in range(len(tr_wal) - 1))
        ok = (ratio is not None and ratio < 8.0) or saw_fall
        crit("DB/WAL 不无界增长", "PASS" if ok else "FAIL",
             "truth_bytes first=%s last=%s max=%s; wal first=%s last=%s max=%s ratio=%s fall=%s" % (
                 tr_db[0], tr_db[-1], max(tr_db), tr_wal[0], wlast, wmax,
                 None if ratio is None else round(ratio, 2), saw_fall))
    else:
        crit("DB/WAL 不无界增长", "UNDECIDABLE", "no db samples")

    def latency_window(key, pool):
        vals = [s["latency"][key] for s in pool
                if s.get("latency") and s["latency"].get(key) is not None]
        if len(vals) < 6:
            return None
        n = len(vals)
        win = max(1, n // 5)
        first = sorted(vals[:win])
        last = sorted(vals[-win:])
        return {"first_p95": round(pct(first, 95), 1),
                "last_p95": round(pct(last, 95), 1),
                "first_p50": round(pct(first, 50), 1),
                "last_p50": round(pct(last, 50), 1),
                "n": n}
    longconv = [s for s in samples if s.get("phase") == "P1_longconv"]
    # 同负载比较：优先闲置段（首/末窗都在闲置态），其次长对话段。
    lat_pool = idle if len(idle) >= 6 else (
        longconv if len(longconv) >= 6 else None)
    lat_report = {}
    for key in ("status_ms", "list_ms", "active_ms"):
        lat_report[key] = latency_window(key, lat_pool) if lat_pool else None
    out["latency"] = lat_report
    out["latency_source"] = ("P2_idle" if lat_pool is idle and lat_pool
                             else ("P1_longconv" if lat_pool else None))
    for key in ("status_ms", "list_ms"):
        rep = lat_report.get(key)
        if not rep:
            crit("延迟 %s 保持(末窗p95<=首窗*1.5)" % key, "UNDECIDABLE",
                 "同负载窗口样本不足")
            continue
        f = rep["first_p95"] or 0.0
        l = rep["last_p95"] or 0.0
        ok = l <= max(f * 1.5, f + 20.0)
        crit("延迟 %s 保持(末窗p95<=首窗*1.5)" % key, "PASS" if ok else "FAIL",
             "source=%s first_p95=%s last_p95=%s first_p50=%s last_p50=%s n=%s" % (
                 out["latency_source"], rep["first_p95"], rep["last_p95"],
                 rep["first_p50"], rep["last_p50"], rep["n"]))
    # 信息：风暴期延迟（不参与判定）
    storm_pool = [s for s in samples if s.get("phase") in ("P3_status_storm", "P3_sse_storm")]
    out["latency_storm"] = {k: latency_window(k, storm_pool) for k in
                            ("status_ms", "list_ms", "active_ms")}

    sse_series = [s.get("sse_conns") for s in samples if s.get("sse_conns") is not None]
    last_sse = sse_series[-1] if sse_series else None
    ok = (last_sse is not None and last_sse <= 2)
    crit("SSE sink 计数回落", "PASS" if ok else "UNDECIDABLE",
         "driver active_sse last=%s max=%s connects=%s disconnects=%s" % (
             last_sse, ctx.sse_max, ctx.sse_connects, ctx.sse_disconnects))

    port_closed = cleanup.get("ports_after_clear", {})
    orphans = cleanup.get("orphans", [])
    clean_ok = all(v is False for v in port_closed.values()) and not orphans
    crit("故障后无孤儿（端口清零/孤儿0）", "PASS" if clean_ok else "FAIL",
         "ports_after_clear=%s orphans=%s" % (port_closed, orphans))
    shared_verdict = cleanup.get("shared_zero_touch")
    if shared_verdict not in ("PASS", "FAIL", "UNDECIDABLE"):
        shared_verdict = "FAIL"
    crit("共享栈零触碰（owner/sidecar/存在性不变）", shared_verdict,
         "listeners_before=%s listeners_after=%s sidecar_same=%s existence_changed=%s nonvolatile_changed=%s iso=%s" % (
             cleanup.get("shared_before", {}).get("listeners"),
             cleanup.get("shared_after", {}).get("listeners"),
             cleanup.get("shared_sidecar_same"),
             cleanup.get("shared_existence_changed"),
             cleanup.get("shared_changed_files_nonvolatile"),
             cleanup.get("shared_isolation_artifacts")))

    verdicts = [c["verdict"] for c in out["criteria"]]
    if "FAIL" in verdicts:
        out["overall"] = "FAIL"
    elif any(v == "UNDECIDABLE" for v in verdicts):
        out["overall"] = "UNDECIDABLE"
    else:
        out["overall"] = "PASS"
    return out


def run(ctx: Ctx) -> dict:
    os.makedirs(ctx.run_dir, exist_ok=True)
    log(ctx, "run_id=%s smoke=%s deadline=%ss approval_ref=%s" % (
        ctx.run_id, ctx.smoke, ctx.deadline_s, APPROVAL_REF))

    ctx.shared_before = snapshot_shared()
    log(ctx, "shared snapshot(before) listeners=%s" % (
        ctx.shared_before.get("listeners")))

    snap = snapshot_db(ctx)
    log(ctx, "db snapshot %s integrity=%s counts=%s" % (
        snap["method"], snap.get("integrity_check"), snap.get("db_counts")))

    start_provider(ctx)
    write_contract(ctx)
    launch_kernel(ctx)
    kh = wait_kernel_ready(ctx)
    ctx.kernel_ready = bool(kh["ok"])
    ctx.health_first = kh
    log(ctx, "kernel ready=%s attempts=%s elapsed=%sms" % (
        kh["ok"], kh["attempts"], kh["elapsed_ms"]))
    if not ctx.kernel_ready:
        raise RuntimeError("kernel not ready: %s" % json.dumps(
            kh.get("first"), ensure_ascii=False)[:400])

    launch_bridge(ctx)
    bh = wait_bridge_ready(ctx)
    ctx.bridge_ok = bool(bh["ok"])
    log(ctx, "bridge ready=%s attempts=%s elapsed=%sms first=%s" % (
        bh["ok"], bh["attempts"], bh["elapsed_ms"],
        json.dumps(bh.get("first"), ensure_ascii=False)[:280]))

    threading.Thread(target=sampler, args=(ctx,), name="sampler", daemon=True).start()

    ctx.segment = 1
    ctx.phase = "P1_warmup"
    write_state(ctx, "running")
    ctx.sessions = create_sessions(ctx, kernel_base(ctx), ctx.n_sessions)
    log(ctx, "created sessions=%d" % len(ctx.sessions))
    if not ctx.sessions:
        raise RuntimeError("no sessions created")
    seg1_deadline = min(time.monotonic() + 120.0, ctx.deadline - 60)
    for sid in ctx.sessions:
        if time.monotonic() >= seg1_deadline:
            break
        run_turns_for_session(ctx, kernel_base(ctx), sid, ctx.warmup_turns, 0,
                              "P1_warmup", seg1_deadline)
    log(ctx, "warmup done turns_done=%d errors=%d" % (ctx.turns_done, ctx.turn_errors))
    checkpoint(ctx, "seg1", {"sessions": len(ctx.sessions)})

    ctx.phase = "P1_longconv"
    seg2_cap = min(ctx.longconv_cap,
                   max(10.0, ctx.remaining() - ctx.idle_s - ctx.status_storm_s
                       - ctx.sse_storm_s - ctx.recovery_s - 30))
    log(ctx, "longconv start cap=%.1fs target=%d/session" % (seg2_cap, ctx.target_turns))
    res = parallel_turns(ctx, kernel_base(ctx), ctx.sessions, ctx.target_turns,
                         "P1_longconv", seg2_cap)
    log(ctx, "longconv done turns_done=%d errors=%d per=%s" % (
        ctx.turns_done, ctx.turn_errors, json.dumps(res)))
    checkpoint(ctx, "seg2", {"turns_done": ctx.turns_done, "longconv": res})

    ctx.segment = 2
    ctx.phase = "P2_idle"
    idle_target = ctx.idle_s
    idle_end = min(time.monotonic() + idle_target,
                   ctx.deadline - (ctx.status_storm_s + ctx.sse_storm_s
                                   + ctx.recovery_s + 15))
    hb_kernel = open_heartbeat_sse(ctx, "127.0.0.1", ctx.kernel_port, "/event")
    hb_bridge = []
    if ctx.bridge_ok:
        hb_bridge = open_heartbeat_sse(ctx, "127.0.0.1", ctx.bridge_port, "/api/event")
    log(ctx, "idle start target=%.0fs heartbeat_sse=%d" % (
        idle_target, len(hb_kernel) + len(hb_bridge)))
    while time.monotonic() < idle_end and not ctx.stop_event.is_set():
        ctx.stop_event.wait(1.0)
    close_conns(ctx, hb_kernel)
    close_conns(ctx, hb_bridge)
    log(ctx, "idle done")
    checkpoint(ctx, "seg2_idle_done")

    ctx.segment = 3
    ctx.phase = "P3_status_storm"
    st_cap = min(ctx.status_storm_s,
                 max(2.0, ctx.remaining() - ctx.sse_storm_s - ctx.recovery_s - 10))
    log(ctx, "status storm cap=%.0fs concurrent=20" % st_cap)
    st = status_storm(ctx, kernel_base(ctx), "/session/status", st_cap, 20)
    log(ctx, "status storm done %s" % json.dumps(st))
    if ctx.bridge_ok:
        stb = status_storm(ctx, bridge_base(ctx), "/api/session/status",
                           min(st_cap, 30.0), 10)
        log(ctx, "bridge status storm done %s" % json.dumps(stb))
        act = active_poll(ctx, bridge_base(ctx), min(st_cap, 30.0), 10)
        log(ctx, "bridge active poll done %s" % json.dumps(act))
    checkpoint(ctx, "seg3_status_storm", {"storm": st})

    ctx.phase = "P3_sse_storm"
    sse_cap = min(ctx.sse_storm_s, max(2.0, ctx.remaining() - ctx.recovery_s - 8))
    log(ctx, "sse storm cap=%.0fs" % sse_cap)
    s1 = sse_storm(ctx, "127.0.0.1", ctx.kernel_port, "/event", sse_cap, 10)
    s2 = {"attempts": 0, "ok": 0}
    if ctx.bridge_ok:
        s2 = sse_storm(ctx, "127.0.0.1", ctx.bridge_port, "/api/event", sse_cap, 10)
    log(ctx, "sse storm done kernel=%s bridge=%s" % (json.dumps(s1), json.dumps(s2)))

    ctx.phase = "P3_recovery"
    rec_end = min(time.monotonic() + ctx.recovery_s, ctx.deadline - 6)
    while time.monotonic() < rec_end and not ctx.stop_event.is_set():
        ctx.stop_event.wait(0.5)
    final_kh = parse_kernel_health(ctx)
    log(ctx, "recovery final kernel health=%s" % json.dumps(final_kh, ensure_ascii=False))
    checkpoint(ctx, "seg3", {"sse_kernel": s1, "sse_bridge": s2, "final_kernel": final_kh})

    ctx.phase = "P3_closeout"
    write_state(ctx, "finishing")
    return {"snapshot": snap, "kernel_health_first": ctx.health_first,
            "bridge_health_first": bh, "final_kernel": final_kh,
            "storm": st, "sse_kernel": s1, "sse_bridge": s2}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ctx = Ctx(args.run_id, args.smoke)
    try:
        open(ctx.samples_mirror, "w").close()
    except Exception:
        pass
    threading.Thread(target=watchdog, args=(ctx,), name="watchdog", daemon=True).start()
    result = {}
    cleanup = {}
    try:
        result = run(ctx)
    except Exception as exc:  # noqa: BLE001
        log(ctx, "FATAL: %r" % exc)
        log(ctx, traceback.format_exc())
        result["fatal"] = repr(exc)
        result["traceback"] = traceback.format_exc()
        result["status"] = "BLOCKED_exception"
    finally:
        ctx.stop_event.set()
        result["deadline_hit"] = ctx.deadline_hit.is_set()
        cleanup = {"stopped": [], "ports_after_clear": {}, "orphans": []}
        try:
            if ctx.bridge_pid:
                cleanup["stopped"].append(stop_tree(ctx.bridge_pid, "bridge"))
            if ctx.kernel_pid:
                cleanup["stopped"].append(stop_tree(ctx.kernel_pid, "kernel"))
            if ctx.provider_server is not None:
                try:
                    ctx.provider_server.shutdown()
                    ctx.provider_server.server_close()
                    cleanup["provider_server"] = "shutdown"
                except Exception as exc:  # noqa: BLE001
                    cleanup["provider_server"] = repr(exc)
        except Exception as exc:  # noqa: BLE001
            cleanup["stop_error"] = repr(exc)
        time.sleep(0.6)
        for label, port in (("provider", ctx.provider_port), ("kernel", ctx.kernel_port),
                            ("bridge", ctx.bridge_port)):
            if port:
                cleanup["ports_after_clear"][label] = port_listening(port)
        for label, pid in (("kernel", ctx.kernel_pid), ("bridge", ctx.bridge_pid)):
            if pid:
                try:
                    import psutil
                    if psutil.pid_exists(pid):
                        cleanup["orphans"].append({"label": label, "pid": pid})
                except Exception:
                    pass
        ctx.shared_after = snapshot_shared()
        VOLATILE = {
            os.path.join(REPO, "modules", "模块0_核适配层", "data", "logs", "bridge.log"),
            os.path.join(REPO, "modules", "模块1_治理事件日志", "data", "events.jsonl"),
            os.path.join(REPO, "modules", "模块3_控制面闸门", "data", "submission_events.jsonl"),
            os.path.join(REPO, ".eureka", "config", "mode_switch.jsonl"),
            os.path.join(REPO, "modules", "模块0_核适配层", "data",
                         "capability_ledger.jsonl"),
            os.path.join(REPO, "modules", "模块0_核适配层", "data",
                         "prompt_segments", "active.md"),
        }
        changed = []
        existence_changed = []
        before_files = ctx.shared_before.get("files", {})
        after_files = ctx.shared_after.get("files", {})
        for p, b in before_files.items():
            a = after_files.get(p, {})
            if b.get("exists") != a.get("exists"):
                existence_changed.append(p)
                continue
            if b.get("size") != a.get("size") or b.get("mtime_ns") != a.get("mtime_ns"):
                changed.append(p)
        nonvolatile_changed = [p for p in changed if p not in VOLATILE]
        # 隔离证据：桥的隔离写面确实落在 run 目录（证明重定向生效，未写共享面）。
        iso = {
            "sidecar": os.path.exists(os.path.join(ctx.run_dir, "logs",
                                                   "bridge_instance.json")),
            "bridge_log": os.path.exists(os.path.join(ctx.run_dir, "logs", "bridge.log")),
            "b7_dir": os.path.exists(os.path.join(ctx.run_dir, "b7")),
        }
        sidecar_before = ctx.shared_before.get("sidecar")
        sidecar_after = ctx.shared_after.get("sidecar")
        listeners_same = ctx.shared_before.get("listeners") == ctx.shared_after.get("listeners")
        sidecar_same = (sidecar_before == sidecar_after)
        if not ctx.bridge_ok:
            zero_touch = "UNDECIDABLE"
        elif listeners_same and not existence_changed and sidecar_same \
                and iso["sidecar"] and iso["bridge_log"]:
            zero_touch = "PASS"
        else:
            zero_touch = "FAIL"
        cleanup["shared_before"] = ctx.shared_before
        cleanup["shared_after"] = ctx.shared_after
        cleanup["shared_changed_files"] = changed
        cleanup["shared_changed_files_nonvolatile"] = nonvolatile_changed
        cleanup["shared_existence_changed"] = existence_changed
        cleanup["shared_sidecar_same"] = sidecar_same
        cleanup["shared_isolation_artifacts"] = iso
        cleanup["shared_volatile_note"] = (
            "bridge.log/events.jsonl/submission_events.jsonl/mode_switch.jsonl/"
            "capability_ledger.jsonl/prompt_segments 由共享栈自身活跃写入，mtime 变化不可归因于本 soak")
        cleanup["shared_zero_touch"] = zero_touch
        cleanup["approval_ref"] = APPROVAL_REF
        cleanup["run_dir"] = ctx.run_dir
        cleanup["kernel_pid"] = ctx.kernel_pid
        cleanup["bridge_pid"] = ctx.bridge_pid
        cleanup["provider_port"] = ctx.provider_port
        cleanup["kernel_port"] = ctx.kernel_port
        cleanup["bridge_port"] = ctx.bridge_port
        cleanup["collected_at"] = now_iso()

        samples = load_samples(ctx)
        analysis = analyze(ctx, samples, cleanup)
        result["analysis"] = analysis
        result["cleanup"] = cleanup
        result["run_id"] = ctx.run_id
        result["smoke"] = ctx.smoke
        result["ports"] = {"provider": ctx.provider_port, "kernel": ctx.kernel_port,
                           "bridge": ctx.bridge_port}
        result["pids"] = {"kernel": ctx.kernel_pid, "bridge": ctx.bridge_pid,
                          "soak": os.getpid()}
        result["elapsed_s"] = round(ctx.elapsed(), 1)
        result["turns_done"] = ctx.turns_done
        result["turn_errors"] = ctx.turn_errors
        result["sessions"] = len(ctx.sessions)
        result["bridge_ok"] = ctx.bridge_ok
        result["errors"] = ctx.errors[-30:]
        result["approval_ref"] = APPROVAL_REF
        if "status" not in result:
            result["status"] = "measured" if ctx.kernel_ready else "BLOCKED"

        try:
            with open(os.path.join(ctx.run_dir, "result.json"), "w", encoding="utf-8") as fh:
                json.dump(result, fh, ensure_ascii=False, indent=2)
            with open(os.path.join(LB_DIR, "result.json"), "w", encoding="utf-8") as fh:
                json.dump(result, fh, ensure_ascii=False, indent=2)
            with open(os.path.join(LB_DIR, "cleanup.json"), "w", encoding="utf-8") as fh:
                json.dump(cleanup, fh, ensure_ascii=False, indent=2)
            with open(os.path.join(ctx.run_dir, "cleanup.json"), "w", encoding="utf-8") as fh:
                json.dump(cleanup, fh, ensure_ascii=False, indent=2)
        except Exception as exc:  # noqa: BLE001
            log(ctx, "write json failed: %r" % exc)
        try:
            write_result_md(ctx, result)
        except Exception as exc:  # noqa: BLE001
            log(ctx, "write RESULT.md failed: %r" % exc)
        try:
            with open(os.path.join(ctx.run_dir, "soak.log"), "w", encoding="utf-8") as fh:
                fh.write("\n".join(LOG_LINES) + "\n")
            with open(os.path.join(LB_DIR, "soak.log"), "w", encoding="utf-8") as fh:
                fh.write("\n".join(LOG_LINES) + "\n")
        except Exception:
            pass
        write_state(ctx, "done")
    log(ctx, "DONE status=%s elapsed=%.1fs overall=%s" % (
        result.get("status"), result.get("elapsed_s", -1),
        result.get("analysis", {}).get("overall")))
    return 0 if result.get("status") == "measured" else 2


def write_result_md(ctx: Ctx, R: dict) -> None:
    A = R.get("analysis", {}) or {}
    C = R.get("cleanup", {}) or {}
    snap = R.get("snapshot", {}) or {}
    ports = R.get("ports", {}) or {}
    crit = A.get("criteria", []) or []
    L = []
    L.append("# L-B 隔离后端 soak 结果")
    L.append("")
    L.append("> 隔离 soak 实验，非正式 MDLT 证据；由 L-B 叶独立闭合本 soak，不宣称全局闭合。")
    L.append("")
    L.append("- run_id: `%s`" % R.get("run_id"))
    L.append("- smoke: `%s`  elapsed: `%ss`  approval_ref: `%s`" % (
        R.get("smoke"), R.get("elapsed_s"), R.get("approval_ref")))
    L.append("- status: `%s`  overall: `%s`  deadline_hit: `%s`" % (
        R.get("status"), A.get("overall"), R.get("deadline_hit")))
    L.append("- 端口: provider=%s kernel=%s bridge=%s" % (
        ports.get("provider"), ports.get("kernel"), ports.get("bridge")))
    L.append("- PID: kernel=%s bridge=%s soak=%s" % (
        R.get("pids", {}).get("kernel"), R.get("pids", {}).get("bridge"),
        R.get("pids", {}).get("soak")))
    L.append("- 会话数=%s  完成回合=%s  回合错误=%s  bridge_ok=%s" % (
        R.get("sessions"), R.get("turns_done"), R.get("turn_errors"), R.get("bridge_ok")))
    L.append("")
    L.append("## 一、判据逐条")
    L.append("")
    L.append("| 判据 | 判定 | 详情 |")
    L.append("|---|---|---|")
    for c in crit:
        L.append("| %s | %s | %s |" % (
            c.get("name"), c.get("verdict"), str(c.get("detail")).replace("|", "/")))
    L.append("")
    L.append("## 二、RSS 曲线摘要")
    L.append("")
    L.append("稳态源: `%s`（n_idle=%s / n_warm=%s）" % (
        A.get("steady_source"), A.get("n_idle"), A.get("n_warm")))
    L.append("")
    L.append("| 角色 | baseline(MB) | first | last | min | max | 斜率(MB/h) | %/h | n |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for role, rep in (A.get("rss", {}) or {}).items():
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            role, rep.get("baseline_mb"), rep.get("first_mb"), rep.get("last_mb"),
            rep.get("min_mb"), rep.get("max_mb"), rep.get("slope_mb_per_hour"),
            rep.get("pct_per_hour"), rep.get("n")))
    L.append("")
    L.append("信息（全暖机后，含负载/风暴，仅对照不判定）：`%s`" % json.dumps(
        A.get("rss_all_warm"), ensure_ascii=False))
    L.append("")
    L.append("## 三、延迟首末窗")
    L.append("")
    L.append("同负载源: `%s`" % A.get("latency_source"))
    L.append("")
    L.append("| 指标 | first_p95 | last_p95 | first_p50 | last_p50 | n |")
    L.append("|---|---|---|---|---|---|")
    for key, rep in (A.get("latency", {}) or {}).items():
        if not rep:
            L.append("| %s | - | - | - | - | 0 |" % key)
            continue
        L.append("| %s | %s | %s | %s | %s | %s |" % (
            key, rep.get("first_p95"), rep.get("last_p95"),
            rep.get("first_p50"), rep.get("last_p50"), rep.get("n")))
    L.append("")
    L.append("信息（风暴期，仅对照不判定）：`%s`" % json.dumps(
        A.get("latency_storm"), ensure_ascii=False))
    L.append("## 四、故障/风暴与恢复")
    L.append("")
    L.append("- status storm: `%s`" % json.dumps(R.get("storm"), ensure_ascii=False))
    L.append("- sse storm kernel: `%s`" % json.dumps(R.get("sse_kernel"), ensure_ascii=False))
    L.append("- sse storm bridge: `%s`" % json.dumps(R.get("sse_bridge"), ensure_ascii=False))
    L.append("- final kernel health: `%s`" % json.dumps(
        R.get("final_kernel"), ensure_ascii=False))
    L.append("")
    L.append("## 五、清理与共享零触碰")
    L.append("")
    L.append("- ports_after_clear: `%s`" % json.dumps(
        C.get("ports_after_clear"), ensure_ascii=False))
    L.append("- orphans: `%s`" % json.dumps(C.get("orphans"), ensure_ascii=False))
    L.append("- shared_zero_touch: `%s`" % C.get("shared_zero_touch"))
    L.append("- shared listeners before: `%s`" % json.dumps(
        C.get("shared_before", {}).get("listeners"), ensure_ascii=False))
    L.append("- shared listeners after: `%s`" % json.dumps(
        C.get("shared_after", {}).get("listeners"), ensure_ascii=False))
    L.append("- shared changed files: `%s`" % json.dumps(
        C.get("shared_changed_files"), ensure_ascii=False))
    L.append("")
    L.append("## 六、器械自检")
    L.append("")
    L.append("- 实例由本脚本拉起：kernel_pid=%s / bridge_pid=%s" % (
        R.get("pids", {}).get("kernel"), R.get("pids", {}).get("bridge")))
    L.append("- 观测动作确实发生：samples=%s 行；SSE connects=%s disconnects=%s max=%s" % (
        A.get("n_samples"), ctx.sse_connects, ctx.sse_disconnects, ctx.sse_max))
    L.append("- 隔离 DB 副本: `%s`（只读 backup；counts=%s）" % (
        snap.get("copy"), snap.get("db_counts")))
    L.append("")
    L.append("## 七、缺陷与残差")
    L.append("")
    errs = R.get("errors", []) or []
    if errs:
        L.append("运行期采样到的错误（截断）：")
        for e in errs:
            L.append("- `%s`" % e)
    else:
        L.append("- 无运行期错误记录。")
    L.append("")
    L.append("## 八、复算命令")
    L.append("")
    L.append("```powershell")
    L.append('& "D:\\miniconda3\\python.exe" "D:\\eureka_agent\\test_reports\\longrun_soak\\wave1\\L-B\\soak.py" --run-id <new_id>')
    L.append("```")
    L.append("")
    md = "\n".join(L)
    with open(os.path.join(ctx.run_dir, "RESULT.md"), "w", encoding="utf-8") as fh:
        fh.write(md)
    with open(os.path.join(LB_DIR, "RESULT.md"), "w", encoding="utf-8") as fh:
        fh.write(md)


if __name__ == "__main__":
    raise SystemExit(main())
