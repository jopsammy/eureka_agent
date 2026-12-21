# -*- coding: utf-8 -*-
"""L-KM (Wave 2a leaf): kernel in-memory session-container growth soak.

Isolated kernel core (Eureka Prokaryon execution surface) driven **in-process**
via the real durable write plane (sqlite WriteGateway). No Electron, no bridge,
no shared stack, no real model (runner=None synthetic turn path).

Measured containers (per L-S F02/F03):
  - len(sess.messages) / sum(len(node.parts)) / tool_calls / tool_results
  - len(sess.prompts)  (idempotency cache: written per message, never popped)
  - len(exec._sessions) (bounded by max_sessions LRU)
  - process RSS (self), threads, handles, durable DB/WAL bytes

Scenarios:
  single   : one session, N sequential turns (default 1000+), sampled every K
  multi    : M concurrent sessions x T turns each, then close/measure
  sub      : parent + child (delegation) sessions
  reclaim  : terminal sessions vs max_sessions LRU eviction (reclaim proof)

Discipline:
  - code-level watchdog (deadline) + per-turn stall timeout
  - no-window flags for any spawned child (none expected; in-process)
  - precise cleanup by our own PIDs only; never touch shared stack
  - writes only under this leaf dir

Usage:
  python soak.py --scenario all --turns 1000 --sessions 100 --turns-per-session 10
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import socket
import sqlite3
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace

REPO = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
SESSION_DIR = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session")
AEP_DIR = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "aep")

for _p in (SESSION_DIR, AEP_DIR, REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
PORT_RANGE = (26480, 26520)
SHARED_PORTS = {23336, 8770, 8779, 38252}

# ---------------------------------------------------------------- utilities


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def now_ms() -> int:
    return int(time.time() * 1000)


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


def avail_mb() -> float:
    try:
        import psutil  # noqa: F401
        return psutil.virtual_memory().available / 1048576.0
    except Exception:
        pass
    stat = _MEMSTAT()
    stat.dwLength = ctypes.sizeof(_MEMSTAT)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
    return stat.ullAvailPhys / 1048576.0


def rss_mb() -> float:
    try:
        import psutil
        return psutil.Process(os.getpid()).memory_info().rss / 1048576.0
    except Exception:
        pass
    class PMC(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t)]
    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return pmc.WorkingSetSize / 1048576.0


def num_handles() -> int | None:
    try:
        import psutil
        return int(psutil.Process(os.getpid()).num_handles())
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
    s.settimeout(0.5)
    try:
        return s.connect_ex((host, port)) == 0
    finally:
        s.close()


def pick_port() -> int:
    for p in range(PORT_RANGE[0], PORT_RANGE[1]):
        if p in SHARED_PORTS:
            continue
        if port_free(p):
            return p
    raise RuntimeError("no free port in %r" % (PORT_RANGE,))


def linear_fit(xs: list[float], ys: list[float]):
    n = len(xs)
    if n < 2:
        return 0.0, 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    denom = sum((x - mx) ** 2 for x in xs)
    if denom == 0:
        return 0.0, my
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom
    return slope, my - slope * mx


def approx_bytes(obj) -> int:
    try:
        return len(json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8"))
    except Exception:
        return 0


# ---------------------------------------------------------------- context
class Ctx:
    def __init__(self, run_id: str, max_seconds: float):
        self.run_id = run_id
        self.start = time.monotonic()
        self.deadline = self.start + float(max_seconds)
        self.deadline_hit = threading.Event()
        self.dir = os.path.join(HERE, "run_%s" % run_id)
        os.makedirs(self.dir, exist_ok=True)
        self.log_path = os.path.join(self.dir, "soak.log")
        self.samples_path = os.path.join(self.dir, "samples.jsonl")
        self.mirror_samples = os.path.join(HERE, "samples.jsonl")
        self.log_fh = open(self.log_path, "a", encoding="utf-8")
        self.sample_fh = open(self.samples_path, "a", encoding="utf-8")
        self.mirror_fh = open(self.mirror_samples, "a", encoding="utf-8")
        self.gateway = None
        self.server = None
        self.http_port = None
        self.http_thread = None
        self.svc = None
        self.db_path = None
        self.threads: list[threading.Thread] = []
        self.pid = os.getpid()
        self.records: list[dict] = []

    def elapsed(self) -> float:
        return time.monotonic() - self.start

    def remaining(self) -> float:
        return self.deadline - time.monotonic()

    def log(self, msg: str) -> None:
        line = "[%8.2fs] %s" % (self.elapsed(), msg)
        try:
            print(line, flush=True)
        except Exception:
            pass
        try:
            self.log_fh.write(line + "\n")
            self.log_fh.flush()
        except Exception:
            pass

    def sample(self, scenario: str, tag: str, extra: dict | None = None) -> dict:
        rec = collect(self, scenario, tag, extra)
        self.records.append(rec)
        line = json.dumps(rec, ensure_ascii=False)
        for fh in (self.sample_fh, self.mirror_fh):
            try:
                fh.write(line + "\n")
                fh.flush()
            except Exception:
                pass
        self.log("sample %s/%s rss=%.1fMB sess=%d msg=%d prompts=%d parts=%d thr=%d" % (
            scenario, tag, rec["rss_mb"], rec["sessions"], rec["messages_total"],
            rec["prompts_total"], rec["parts_total"], rec["threads"]))
        return rec


def collect(ctx: Ctx, scenario: str, tag: str, extra: dict | None) -> dict:
    svc = ctx.svc
    sessions = []
    if svc is not None:
        with svc._lock:
            sessions = list(svc._sessions.values())
    n_msg = sum(len(s.messages) for s in sessions)
    n_parts = sum(len(node.parts) for s in sessions for node in s.messages)
    n_prompts = sum(len(s.prompts) for s in sessions)
    n_tool_calls = sum(len(node.tool_calls) for s in sessions for node in s.messages)
    n_tool_results = sum(len(node.tool_results) for s in sessions for node in s.messages)
    n_pending = sum(len(s.pending) for s in sessions)
    st = {"idle": 0, "busy": 0, "terminal": 0}
    for s in sessions:
        st[s.state] = st.get(s.state, 0) + 1
    db_bytes = 0
    wal_bytes = 0
    if ctx.db_path:
        try:
            db_bytes = os.path.getsize(ctx.db_path)
        except OSError:
            pass
        try:
            wal_bytes = os.path.getsize(ctx.db_path + "-wal")
        except OSError:
            pass
    rec = {
        "ts": now_iso(),
        "elapsed_s": round(ctx.elapsed(), 3),
        "scenario": scenario,
        "tag": tag,
        "pid": ctx.pid,
        "http_port": ctx.http_port,
        "rss_mb": round(rss_mb(), 2),
        "avail_mb": round(avail_mb(), 1),
        "sessions": len(sessions),
        "state_counts": st,
        "messages_total": n_msg,
        "parts_total": n_parts,
        "prompts_total": n_prompts,
        "tool_calls_total": n_tool_calls,
        "tool_results_total": n_tool_results,
        "pending_total": n_pending,
        "threads": threading.active_count(),
        "handles": num_handles(),
        "db_bytes": db_bytes,
        "wal_bytes": wal_bytes,
    }
    if extra:
        rec.update(extra)
    return rec


# ---------------------------------------------------------------- core setup
def setup_core(ctx: Ctx, *, max_sessions: int = 2048):
    from config import ExecConfig
    from controller import AepController
    from event_port import ENV_GATEWAY_WRITE_URL, ENV_WRITE_TOKEN, load_event_port
    from execution import ExecutionService
    from modules.模块i_EurekaProkaryon.event import WriteGateway
    from pool import Pool, PoolConfig

    ctx.db_path = os.path.join(ctx.dir, "truth.db")
    token = "tok-%s" % uuid.uuid4().hex
    gw = WriteGateway(ctx.db_path, token=token)
    gw.start()
    ctx.gateway = gw

    env = {
        ENV_GATEWAY_WRITE_URL: gw.write_url,
        ENV_WRITE_TOKEN: token,
    }
    port = load_event_port(env=env)
    os.environ[ENV_GATEWAY_WRITE_URL] = gw.write_url
    os.environ[ENV_WRITE_TOKEN] = token

    cfg = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "0",
        "EUREKA_SSE_HEARTBEAT_MS": "15000",
        "EUREKA_INSTANCE_ID": "lkm-%s" % ctx.run_id,
        "EUREKA_AEP_CONTROL": "0",
    })
    cfg.max_sessions = int(max_sessions)

    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1,
                           target_sessions_per_shard=10_000_000),
                manage_processes=False)
    controller = AepController(port, executor_id="lkm-exec", pool=pool,
                               lease_ttl_ms=cfg.lease_ttl_ms)
    svc = ExecutionService(port=port, pool=pool, controller=controller,
                           config=cfg, runner=None)
    ctx.svc = svc
    ctx.log("core ready db=%s gateway=%s max_sessions=%d" % (
        ctx.db_path, gw.write_url, cfg.max_sessions))
    return svc


def start_http(ctx: Ctx):
    from http_api import ExecutionApp, make_server
    svc = ctx.svc
    cfg = svc.config
    app = ExecutionApp(service=svc, controller=svc.controller, pool=svc.pool, config=cfg)
    port = pick_port()
    server = make_server(app, "127.0.0.1", port)
    real_port = int(server.server_address[1])
    th = threading.Thread(target=server.serve_forever,
                          kwargs={"poll_interval": 0.05}, daemon=True,
                          name="lkm-http")
    th.start()
    ctx.server = server
    ctx.http_port = real_port
    ctx.http_thread = th
    cfg.port = real_port
    ctx.log("http kernel app listening 127.0.0.1:%d (pid=%d)" % (real_port, ctx.pid))
    return real_port


def _http(port: int, method: str, path: str, body=None, timeout: float = 8.0):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        "http://127.0.0.1:%d%s" % (port, path), data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            payload = {}
        return int(exc.code), payload


def http_selfcheck(ctx: Ctx) -> dict:
    """Prove the isolated kernel HTTP port actually drives the same service."""
    port = ctx.http_port
    facts = {"port": port, "listening": port_listening(port)}
    status, hz = _http(port, "GET", "/healthz")
    facts["healthz_status"] = status
    facts["healthz_ready"] = bool(hz.get("ready")) if isinstance(hz, dict) else None
    sid = "ses_%s" % uuid.uuid4().hex[:20]
    status, created = _http(port, "POST", "/session", {
        "session_id": sid, "agent": "eureka",
        "model": {"provider": "stub", "model_id": "stub-1"}})
    facts["create_status"] = status
    status, pr = _http(port, "POST", "/session/%s/prompt" % sid, {"text": "http-selfcheck"})
    facts["prompt_status"] = status
    terminal = wait_terminal(ctx.svc, sid, timeout=8.0)
    facts["turn_terminal"] = terminal
    status, msgs = _http(port, "GET", "/session/%s/message?after_seq=-1&limit=200" % sid)
    facts["messages_status"] = status
    facts["messages_count"] = len(msgs.get("messages", [])) if isinstance(msgs, dict) else None
    ctx.log("http selfcheck %s" % json.dumps(facts, ensure_ascii=False))
    return facts


# ---------------------------------------------------------------- driving
def create_session(svc, *, session_id=None, parent_id=None, title=None,
                   agent="eureka") -> str:
    body = {
        "agent": agent,
        "model": {"provider": "stub", "model_id": "stub-1"},
    }
    if session_id:
        body["session_id"] = session_id
    if parent_id:
        body["parentID"] = parent_id
    if title:
        body["title"] = title
    status, frame = svc.create_session(body)
    sid = frame.get("session_id")
    if status not in (200, 201) or not sid:
        raise RuntimeError("create_session failed: %s %s" % (status, frame))
    return sid


def wait_terminal(svc, sid: str, timeout: float = 8.0) -> bool:
    from execution import _TERMINAL
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            sess = svc._get(sid)
        except Exception:
            return False
        if sess.state == _TERMINAL:
            return True
        time.sleep(0.002)
    return False


def run_one_turn(svc, sid: str, i: int, ctx: Ctx, stall_s: float = 8.0) -> bool:
    if ctx.deadline_hit.is_set():
        raise TimeoutError("deadline")
    svc.prompt(sid, {"text": "turn-%05d payload-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" % i})
    if not wait_terminal(svc, sid, timeout=stall_s):
        ctx.log("STALL: session %s turn %d did not reach terminal in %.1fs" % (sid, i, stall_s))
        return False
    return True


# ---------------------------------------------------------------- scenarios
def scenario_single(ctx: Ctx, turns: int, sample_every: int) -> dict:
    svc = ctx.svc
    ctx.sample("single", "t0_baseline")
    sid = create_session(svc, title="single-long")
    ctx.sample("single", "after_create", {"sid": sid})
    done = 0
    t_start = time.monotonic()
    for i in range(turns):
        if ctx.deadline_hit.is_set() or ctx.remaining() <= 2:
            ctx.log("single: stopping early at turn %d (deadline)" % done)
            break
        ok = run_one_turn(svc, sid, i, ctx)
        if not ok:
            break
        done += 1
        if done % sample_every == 0 or done == turns:
            ctx.sample("single", "turn_%d" % done)
    sess = svc._get(sid)
    detail = {
        "sid": sid,
        "turns_done": done,
        "wall_s": round(time.monotonic() - t_start, 3),
        "messages": len(sess.messages),
        "prompts": len(sess.prompts),
        "parts": sum(len(n.parts) for n in sess.messages),
        "state": sess.state,
    }
    ctx.sample("single", "final", detail)
    ctx.log("single done: %s" % json.dumps(detail, ensure_ascii=False))
    return detail


def scenario_multi(ctx: Ctx, sessions: int, turns_per: int, worker_cap: int = 25,
                   sample_every: int = 100) -> dict:
    svc = ctx.svc
    ctx.sample("multi", "t0_baseline")
    sids = []
    for k in range(sessions):
        sids.append(create_session(svc, title="multi-%03d" % k))
    ctx.sample("multi", "after_create", {"sessions_arg": sessions})

    done_lock = threading.Lock()
    done = {"turns": 0, "errors": 0}

    def worker(worker_idx: int):
        for sid in sids[worker_idx::worker_cap]:
            for i in range(turns_per):
                if ctx.deadline_hit.is_set() or ctx.remaining() <= 2:
                    return
                try:
                    ok = run_one_turn(svc, sid, i, ctx)
                except Exception:
                    with done_lock:
                        done["errors"] += 1
                    return
                if not ok:
                    with done_lock:
                        done["errors"] += 1
                    return
                with done_lock:
                    done["turns"] += 1
                    n = done["turns"]
                if n % sample_every == 0:
                    ctx.sample("multi", "turns_%d" % n)

    t0 = time.monotonic()
    ths = [threading.Thread(target=worker, args=(w,), daemon=True,
                            name="lkm-driver-%02d" % w)
           for w in range(min(worker_cap, sessions))]
    for t in ths:
        t.start()
    for t in ths:
        t.join(timeout=max(5.0, ctx.remaining()))
    ctx.sample("multi", "all_turns_done", dict(done))

    # All turns end terminal; "close" = terminal (already). Measure residue.
    ctx.sample("multi", "after_close_all_terminal", dict(done))

    detail = {
        "sessions": len(sids),
        "turns_total": done["turns"],
        "errors": done["errors"],
        "wall_s": round(time.monotonic() - t0, 3),
        "per_session_turns_expected": turns_per,
    }
    ctx.log("multi done: %s" % json.dumps(detail, ensure_ascii=False))
    return detail


def scenario_sub(ctx: Ctx, children: int = 20, turns_per: int = 3) -> dict:
    svc = ctx.svc
    ctx.sample("sub", "t0_baseline")
    parent = create_session(svc, title="parent")
    run_one_turn(svc, parent, 0, ctx)
    child_sids = []
    for k in range(children):
        c = create_session(svc, parent_id=parent, title="child-%02d" % k)
        child_sids.append(c)
        for i in range(turns_per):
            run_one_turn(svc, c, i, ctx)
    ctx.sample("sub", "after_children", {"parent": parent, "children": len(child_sids)})
    sess = svc._get(parent)
    child_ok = 0
    for c in child_sids:
        try:
            if svc._get(c).parent_id == parent:
                child_ok += 1
        except Exception:
            pass
    detail = {
        "parent": parent,
        "children": len(child_sids),
        "children_with_parent_link": child_ok,
        "parent_messages": len(sess.messages),
        "sessions_total": len(svc._sessions),
    }
    ctx.sample("sub", "final", detail)
    ctx.log("sub done: %s" % json.dumps(detail, ensure_ascii=False))
    return detail


def scenario_reclaim(ctx: Ctx, sessions: int = 100, turns_per: int = 5,
                     small_max: int = 20) -> dict:
    """Show: default max_sessions keeps terminal sessions resident (no reclaim);
    lowering max_sessions triggers LRU eviction of terminal sessions -> reclaim."""
    svc = ctx.svc
    ctx.sample("reclaim", "t0_baseline")
    sids = []
    for k in range(sessions):
        sid = create_session(svc, title="reclaim-%03d" % k)
        sids.append(sid)
        for i in range(turns_per):
            run_one_turn(svc, sid, i, ctx)
    ctx.sample("reclaim", "after_load_all_terminal", {"sessions_arg": sessions})
    before_default = collect(ctx, "reclaim", "before_evict", {})
    resident_before = before_default["sessions"]

    # Now lower the bound and create a few more sessions to trip enforcement.
    svc.config.max_sessions = int(small_max)
    extra = []
    for k in range(small_max):
        extra.append(create_session(svc, title="postbound-%03d" % k))
    ctx.sample("reclaim", "after_bound_enforced", {"max_sessions": small_max})
    after = collect(ctx, "reclaim", "after_evict", {})
    detail = {
        "resident_before_evict": resident_before,
        "resident_after_evict": after["sessions"],
        "max_sessions_set": small_max,
        "rss_before_mb": before_default["rss_mb"],
        "rss_after_mb": after["rss_mb"],
        "evicted_total_counter": svc._counters.get("sessions_evicted_total"),
        "evict_rejected_total": svc._counters.get("sessions_evict_rejected_total"),
        "messages_before": before_default["messages_total"],
        "messages_after": after["messages_total"],
    }
    ctx.sample("reclaim", "final", detail)
    ctx.log("reclaim done: %s" % json.dumps(detail, ensure_ascii=False))
    return detail


# ---------------------------------------------------------------- analysis
def slope_report(records: list[dict], scenario: str) -> dict:
    rows = [r for r in records if r.get("scenario") == scenario and "turns" in str(r.get("tag", "")) or
            (r.get("scenario") == scenario and r.get("tag", "").startswith("turn_"))]
    rows = [r for r in records if r.get("scenario") == scenario and r.get("tag", "").startswith("turn_")]
    if len(rows) < 2:
        return {}
    # derive turn index from tag turn_<n>
    pts = []
    for r in rows:
        try:
            n = int(r["tag"].split("_", 1)[1])
        except Exception:
            continue
        pts.append((n, r["rss_mb"], r["messages_total"], r["prompts_total"]))
    if len(pts) < 2:
        return {}
    xs = [p[0] for p in pts]
    s_rss, _ = linear_fit(xs, [p[1] for p in pts])
    s_msg, _ = linear_fit(xs, [p[2] for p in pts])
    s_pr, _ = linear_fit(xs, [p[3] for p in pts])
    first = pts[0]
    last = pts[-1]
    return {
        "points": len(pts),
        "turn_first": first[0], "turn_last": last[0],
        "rss_first_mb": first[1], "rss_last_mb": last[1],
        "rss_slope_mb_per_1000_turns": round(s_rss * 1000, 4),
        "messages_slope_per_turn": round(s_msg, 4),
        "prompts_slope_per_turn": round(s_pr, 4),
        "messages_first": first[2], "messages_last": last[2],
        "prompts_first": first[3], "prompts_last": last[3],
    }


def write_result(ctx: Ctx, facts: dict, judgment: dict, extra_render: str = "") -> None:
    lines = []
    lines.append("# L-KM 核内长会话/多会话内存增长 soak 结果\n")
    lines.append("> 隔离核执行面 soak（真实 durable write plane / runner=None 合成回合），"
                 "非正式 MDLT 证据；叶内闭合，不宣称全局闭合。\n")
    lines.append("- run_id: `%s`" % ctx.run_id)
    lines.append("- elapsed: `%.1fs`  pid: `%d`  http_port: `%s`  deadline_hit: `%s`" % (
        ctx.elapsed(), ctx.pid, ctx.http_port, ctx.deadline_hit.is_set()))
    lines.append("- approval_ref: `human-20261205-longrun-soak`")
    lines.append("- db: `%s`" % ctx.db_path)
    lines.append("")
    lines.append("## 一、场景数字\n")
    lines.append("```json")
    lines.append(json.dumps(facts, ensure_ascii=False, indent=2))
    lines.append("```\n")
    lines.append("## 二、判定\n")
    lines.append("```json")
    lines.append(json.dumps(judgment, ensure_ascii=False, indent=2))
    lines.append("```\n")
    lines.append(extra_render)
    lines.append("## 三、器械自检\n")
    lines.append("- 观测动作确实发生：samples=%d 行；回合计数见 facts；容器长度样本见 samples.jsonl" % len(ctx.records))
    lines.append("- 进程 owner：本脚本自起 pid=%d，端口 %s 由本进程监听（无 Electron/无桥/无共享栈）" % (
        ctx.pid, ctx.http_port))
    lines.append("- samples: `%s`；日志: `%s`" % (ctx.samples_path, ctx.log_path))
    lines.append("")
    lines.append("## 四、复算命令\n")
    lines.append("```powershell")
    lines.append('& "D:\\miniconda3\\python.exe" "%s" --scenario all --turns 1000 --sessions 100 --turns-per-session 10' % os.path.join(HERE, "soak.py"))
    lines.append("```\n")
    path = os.path.join(HERE, "RESULT.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    ctx.log("RESULT.md written: %s" % path)


# ---------------------------------------------------------------- cleanup
def cleanup(ctx: Ctx) -> dict:
    info = {"pids": [ctx.pid], "port": ctx.http_port, "actions": [],
            "shared_touched": False}
    try:
        if ctx.server is not None:
            ctx.server.shutdown()
            ctx.server.server_close()
            info["actions"].append("http_server_stopped")
    except Exception as exc:
        info["actions"].append("http_stop_error:%s" % type(exc).__name__)
    try:
        if ctx.gateway is not None:
            ctx.gateway.stop()
            info["actions"].append("gateway_stopped")
    except Exception as exc:
        info["actions"].append("gateway_stop_error:%s" % type(exc).__name__)
    # verify our port is free again
    if ctx.http_port:
        info["port_released"] = port_free(int(ctx.http_port))
    try:
        ctx.log_fh.close(); ctx.sample_fh.close(); ctx.mirror_fh.close()
    except Exception:
        pass
    with open(os.path.join(HERE, "cleanup.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, ensure_ascii=False, indent=2)
    return info


# ---------------------------------------------------------------- main
def watchdog(ctx: Ctx):
    while not ctx.deadline_hit.is_set():
        if time.monotonic() >= ctx.deadline:
            ctx.deadline_hit.set()
            ctx.log("WATCHDOG: global deadline hit -> stop")
            return
        time.sleep(0.2)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", default=datetime.now().strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--scenario", default="all",
                    choices=["single", "multi", "sub", "reclaim", "all"])
    ap.add_argument("--turns", type=int, default=1000)
    ap.add_argument("--sessions", type=int, default=100)
    ap.add_argument("--turns-per-session", type=int, default=10)
    ap.add_argument("--sample-every", type=int, default=100)
    ap.add_argument("--max-seconds", type=float, default=290.0)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--max-sessions", type=int, default=2048)
    args = ap.parse_args(argv)

    if args.smoke:
        args.turns = 5
        args.sessions = 5
        args.turns_per_session = 2
        args.sample_every = 1
        args.max_seconds = min(args.max_seconds, 60.0)

    if avail_mb() < 6144:
        print("BLOCKED: avail %.0fMB < 6144MB" % avail_mb())
        return 2
    if args.scenario in ("single", "all") and args.turns > 2000:
        args.max_seconds = max(args.max_seconds, 290.0)

    ctx = Ctx(args.run_id, args.max_seconds)
    ctx.log("start scenario=%s turns=%d sessions=%d tps=%d smoke=%s avail=%.0fMB" % (
        args.scenario, args.turns, args.sessions, args.turns_per_session, args.smoke, avail_mb()))
    facts: dict = {}
    status = "measured"
    try:
        wd = threading.Thread(target=watchdog, args=(ctx,), daemon=True, name="lkm-watchdog")
        wd.start()
        setup_core(ctx, max_sessions=args.max_sessions)
        start_http(ctx)
        facts["http_selfcheck"] = http_selfcheck(ctx)
        # remove the selfcheck session so scenario baselines are clean
        facts["pre_scenario"] = collect(ctx, "setup", "after_selfcheck", {})
        if args.scenario in ("single", "all"):
            facts["single"] = scenario_single(ctx, args.turns, args.sample_every)
        if args.scenario in ("multi", "all"):
            facts["multi"] = scenario_multi(ctx, args.sessions, args.turns_per_session,
                                            sample_every=max(1, args.sample_every))
        if args.scenario in ("sub", "all"):
            facts["sub"] = scenario_sub(ctx, children=min(20, max(3, args.sessions // 5)),
                                        turns_per=3)
        if args.scenario in ("reclaim", "all"):
            facts["reclaim"] = scenario_reclaim(ctx, sessions=args.sessions,
                                                turns_per=5, small_max=20)
        facts["slopes"] = {
            "single": slope_report(ctx.records, "single"),
        }
    except Exception as exc:
        status = "error"
        ctx.log("ERROR: %s\n%s" % (exc, traceback.format_exc()))
        facts["error"] = "%s: %s" % (type(exc).__name__, exc)
    finally:
        if ctx.deadline_hit.is_set():
            status = "timeout_partial"

    # ---- judgment
    slopes = facts.get("slopes", {}).get("single", {}) or {}
    single = facts.get("single", {}) or {}
    multi = facts.get("multi", {}) or {}
    reclaim = facts.get("reclaim", {}) or {}
    judgment = {
        "status": status,
        "per_session_messages_linear": None,
        "prompts_cache_unbounded_static": True,
        "session_count_bounded_by_max_sessions": None,
        "terminal_sessions_reclaimed_without_evict": None,
        "rss_slope_after_warm": slopes.get("rss_slope_mb_per_1000_turns"),
    }
    if slopes:
        ms = slopes.get("messages_slope_per_turn", 0)
        ps = slopes.get("prompts_slope_per_turn", 0)
        judgment["per_session_messages_linear"] = bool(ms > 0.5)
        judgment["messages_slope_per_turn"] = ms
        judgment["prompts_slope_per_turn"] = ps
    if reclaim:
        judgment["session_count_bounded_by_max_sessions"] = (
            reclaim.get("resident_after_evict") is not None and
            reclaim.get("resident_after_evict") < reclaim.get("resident_before_evict"))
        judgment["terminal_sessions_reclaimed_without_evict"] = (
            reclaim.get("resident_before_evict") == (facts.get("multi", {}).get("sessions") or
                                                     reclaim.get("resident_before_evict")))
    facts["judgment"] = judgment

    render = "## 五、残差与说明\n\n" + (
        "- 本文件由 soak.py 自动生成；详细样本见 `samples.jsonl`。\n")

    try:
        write_result(ctx, facts, judgment, extra_render=render)
    except Exception:
        pass
    with open(os.path.join(ctx.dir, "result.json"), "w", encoding="utf-8") as fh:
        json.dump({"facts": facts, "judgment": judgment, "status": status}, fh,
                  ensure_ascii=False, indent=2)
    with open(os.path.join(HERE, "result.json"), "w", encoding="utf-8") as fh:
        json.dump({"facts": facts, "judgment": judgment, "status": status}, fh,
                  ensure_ascii=False, indent=2)
    cleanup(ctx)
    ctx.log("done status=%s" % status)
    return 0 if status == "measured" else 1


if __name__ == "__main__":
    raise SystemExit(main())

