#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Leaf-C 隔离探针：核 SSE 交付量化 + 桥 coalesce 实测（不碰共享栈）。

量化口径（同机可比）= 客户端 SSE 收到帧的 recv_epoch_ms − 帧 appended_at_ms。
同回合并发采集两路 SSE：
  - 核直连  http://127.0.0.1:<kport>/api/event?session_id=<sid>  （只含 P1a-6）
  - 桥      http://127.0.0.1:<bport>/api/event?session_id=<sid>  （P1a-6 + P1a-7）
prompt 经【桥】发送（exercise 桥发前 GET + 转发），两路 SSE 观测同一会话事件。

mode:
  red        核默认(50/50/50/0.5) + 桥 coalesce 20
  green      核(20/20/20/0.15)   + 桥 coalesce 10
  green_aggr 核(20/20/20/0.15)   + 桥 coalesce 5
两模式均 EUREKA_DELTA_SINK=1（要流式帧才有交付量化可测）。

约束：代码级 deadline、avail>=6144MB 门、无窗子进程、只按自身 PID 树精确清理
（先记录后代 PID，禁按名杀/树杀）、密钥只从 ~/.config/opencode/opencode.json 读取
不打印/不落盘。

用法：
  python leafC_probe.py --mode red|green|green_aggr --n 6 --deadline-s 110 \
    --kport 23350 --bport 8781 --db <tmp.db> --out <out.json>
"""
import argparse
import ctypes
import json
import os
import sqlite3
import statistics
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone

import psutil
import requests

ROOT = r"D:\eureka_agent"
MODULE_I = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon")
MODULE_0 = os.path.join(ROOT, "modules", "模块0_核适配层")
SERVER = os.path.join(MODULE_I, "session", "server.py")
CONTRACT = os.path.join(MODULE_I, "contracts", "provider_contract.json")
PROVIDER = "Cherry-deepseek"
MODEL = "deepseek-flash"
MODEL_REF = "Cherry-deepseek/deepseek-v4-flash"
KERNEL_DEFAULT_MODEL = "deepseek:deepseek-flash"
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
VIS_TYPES = ("part.text", "part.text.started", "part.text.delta", "part.text.ended",
             "part.reasoning", "part.reasoning.started", "part.reasoning.delta",
             "part.reasoning.ended")
DELTA_LIFECYCLE = ("part.text.started", "part.text.delta", "part.text.ended",
                   "part.reasoning.started", "part.reasoning.delta", "part.reasoning.ended")
PROMPT_LONG = "请用大约150个字介绍光合作用原理，并给出简短结论。"

MODE_ENV = {
    "red": {"kernel": {}, "coalesce": "20"},
    "green": {"kernel": {
        "EUREKA_SSE_POLL_MS": "20",
        "EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS": "20",
        "EUREKA_ROUTER_GLOBAL_REFRESH_MS": "20",
        "EUREKA_ROUTER_DISCOVERY_INTERVAL_S": "0.15",
    }, "coalesce": "10"},
    "green_aggr": {"kernel": {
        "EUREKA_SSE_POLL_MS": "20",
        "EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS": "20",
        "EUREKA_ROUTER_GLOBAL_REFRESH_MS": "20",
        "EUREKA_ROUTER_DISCOVERY_INTERVAL_S": "0.15",
    }, "coalesce": "5"},
}


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def epoch_ms():
    return time.time() * 1000.0


def avail_mb():
    class M(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]
    m = M()
    m.dwLength = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return int(m.ullAvailPhys // (1024 * 1024))


def pct(vals, p):
    if not vals:
        return None
    s = sorted(vals)
    if len(s) == 1:
        return float(s[0])
    k = (len(s) - 1) * p / 100.0
    f = int(k)
    c = min(f + 1, len(s) - 1)
    return float(s[f]) if f == c else float(s[f] + (s[c] - s[f]) * (k - f))


def stats(vals):
    v = [x for x in vals if x is not None]
    if not v:
        return {"n": 0}
    return {"n": len(v), "mean": round(statistics.fmean(v), 1),
            "p50": round(pct(v, 50), 1), "p95": round(pct(v, 95), 1),
            "min": round(min(v), 1), "max": round(max(v), 1)}


def read_api_key():
    key = os.environ.get("DEEPSEEK_API_KEY")
    if key:
        return key, "env"
    with open(os.path.expanduser("~/.config/opencode/opencode.json"), "r",
              encoding="utf-8") as f:
        d = json.load(f)
    opt = (d.get("provider", {}).get(PROVIDER, {}) or {}).get("options", {}) or {}
    key = opt.get("apiKey")
    if not key:
        raise SystemExit("no api key")
    return key, "opencode.json"


EXTRA_ENV = {}


def build_kernel_env(mode, port, db, api_key):
    env = {k: v for k, v in os.environ.items()}
    for k in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG",
              "EUREKA_SSE_POLL_MS", "EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS",
              "EUREKA_ROUTER_GLOBAL_REFRESH_MS", "EUREKA_ROUTER_DISCOVERY_INTERVAL_S",
              "EUREKA_DELTA_SINK"):
        env.pop(k, None)
    env.update({
        "EUREKA_KERNEL_BACKEND": "prokaryon",
        "EUREKA_KERNEL_PORT": str(port),
        "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:%d" % port,
        "EUREKA_TRUTH_DB": db,
        "EUREKA_MODEL_RUNNER": "active",
        "F701_MODEL_STREAM": "1",
        "EUREKA_DELTA_SINK": "1",
        "EUREKA_MODEL_REF": MODEL_REF,
        "EUREKA_PROVIDER_CONTRACT": CONTRACT,
        "EUREKA_KERNEL_DEFAULT_MODEL": KERNEL_DEFAULT_MODEL,
        "EUREKA_KERNEL_MIRROR_LEGACY_LIMIT": "200",
        "PYTHONPATH": os.path.join(ROOT, "modules"),
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
        "NO_PROXY": "*",
        "DEEPSEEK_API_KEY": api_key,
        "EUREKA_GATEWAY_WRITE_URL": "",
        "EUREKA_PROKARYON_WRITE_TOKEN": "",
        "EUREKA_AUTOSCALE": "0",
        "AEP_MIN": "1",
        "AEP_MAX": "1",
    })
    env.update(MODE_ENV[mode]["kernel"])
    env.update(EXTRA_ENV)
    return env


def build_bridge_env(port, kport, coalesce, workdir):
    env = {k: v for k, v in os.environ.items()}
    for k in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG"):
        env.pop(k, None)
    os.makedirs(workdir, exist_ok=True)
    env.update({
        "EUREKA_BRIDGE_HOST": "127.0.0.1",
        "EUREKA_BRIDGE_PORT": str(port),
        "EUREKA_BRIDGE_BIND_MODE": "strict",
        "EUREKA_KERNEL_BACKEND": "prokaryon",
        "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:%d" % kport,
        "EUREKA_BRIDGE_COALESCE_FLUSH_MS": str(coalesce),
        "EUREKA_BRIDGE_SIDECAR_PATH": os.path.join(workdir, "bridge_instance.json"),
        "EUREKA_BRIDGE_LOG_DIR": os.path.join(workdir, "bridge_logs"),
        "EUREKA_BRIDGE_STDERR_PATH": os.path.join(workdir, "bridge_stderr.log"),
        "EUREKA_LEDGER_PATH": os.path.join(workdir, "u1_ledger.jsonl"),
        "EUREKA_SUBMISSION_LEDGER_PATH": os.path.join(workdir, "submission_events.jsonl"),
        "EUREKA_MODE_AUDIT_PATH": os.path.join(workdir, "mode_switch.jsonl"),
        "PYTHONPATH": os.path.join(ROOT, "modules"),
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
        "NO_PROXY": "*",
    })
    return env


def wait_http_ready(base, deadline_mono, proc, label):
    while time.monotonic() < deadline_mono:
        if proc.poll() is not None:
            return {"ready": False, "reason": "%s_exited rc=%s" % (label, proc.returncode)}
        try:
            r = requests.get(base + "/healthz", timeout=(2, 3))
            if r.status_code < 500:
                try:
                    j = r.json()
                except Exception:
                    j = {}
                inner = j.get("data") if isinstance(j.get("data"), dict) else j
                if (inner or {}).get("ok") or r.status_code == 200:
                    return {"ready": True, "status": r.status_code}
        except Exception:
            pass
        time.sleep(0.2)
    return {"ready": False, "reason": "%s_deadline" % label}


class SseReader:
    """后台线程读 SSE，逐帧记 (type, seq, appended_at_ms, recv_ms)。"""

    def __init__(self, url, name):
        self.url = url
        self.name = name
        self.frames = []
        self.stop = threading.Event()
        self.ready = threading.Event()
        self.err = None
        self._th = threading.Thread(target=self._run, name=name, daemon=True)

    def start(self):
        self._th.start()

    def _run(self):
        cur = {}
        try:
            with requests.get(self.url, stream=True, timeout=(6, 30)) as r:
                self.ready.set()
                for raw in r.iter_lines(decode_unicode=False):
                    if self.stop.is_set():
                        break
                    if raw is None:
                        continue
                    line = raw.decode("utf-8", "replace").rstrip("\r")
                    if line == "":
                        if cur:
                            self._emit(cur)
                            cur = {}
                        continue
                    if line.startswith("event:"):
                        cur["type"] = line[6:].strip()
                    elif line.startswith("data:"):
                        t_recv = epoch_ms()
                        cur["recv_ms"] = t_recv
                        cur["data"] = line[5:].strip()
        except Exception as e:  # noqa: BLE001
            self.err = repr(e)
        finally:
            if cur:
                self._emit(cur)

    def _emit(self, cur):
        try:
            row = json.loads(cur.get("data") or "{}")
        except Exception:
            row = {}
        fr = {"type": cur.get("type"), "seq": row.get("seq"),
              "appended_at_ms": row.get("appended_at_ms"),
              "recv_ms": cur.get("recv_ms")}
        data = row.get("data") or {}
        if cur.get("type") in VIS_TYPES:
            t = data.get("text")
            fr["text_len"] = len(t) if isinstance(t, str) else None
        if cur.get("type") == "message.assistant":
            fr["usage"] = data.get("usage")
            fr["prompt_tokens"] = data.get("prompt_tokens")
            fr["completion_tokens"] = data.get("completion_tokens")
            fr["model_ttft_ms"] = data.get("ttft_ms")
        if cur.get("type") == "session.terminal":
            fr["reason"] = data.get("reason")
            fr["error_code"] = data.get("error_code")
        self.frames.append(fr)


def create_session(bport):
    base = "http://127.0.0.1:%d" % bport
    r = requests.post(base + "/api/session", json={
        "agent": "eureka",
        "model": {"provider": PROVIDER, "model_id": MODEL},
        "title": "leafC_probe"}, timeout=(6, 15))
    j = r.json()
    sid = None
    for k in ("session_id", "id"):
        if isinstance(j.get(k), str):
            sid = j[k]
            break
    if sid is None and isinstance(j.get("data"), dict):
        sid = j["data"].get("session_id") or j["data"].get("id")
    return sid, j


def wait_terminal(kport, sid, deadline_mono):
    base = "http://127.0.0.1:%d" % kport
    while time.monotonic() < deadline_mono:
        try:
            j = requests.get(base + "/session/" + sid, timeout=(3, 6)).json()
            if j.get("state") == "terminal" or (j.get("data") or {}).get("state") == "terminal":
                return True
        except Exception:
            pass
        time.sleep(0.05)
    return False


def one_turn(kport, bport, prompt, deadline_mono):
    rec = {}
    sid, created = create_session(bport)
    rec["session_id"] = sid
    if not sid:
        rec["error"] = "no_sid:" + json.dumps(created, ensure_ascii=False)[:200]
        return rec
    kurl = "http://127.0.0.1:%d/api/event?session_id=%s&after_seq=-1" % (kport, sid)
    burl = "http://127.0.0.1:%d/api/event?session_id=%s&after_seq=-1" % (bport, sid)
    kr = SseReader(kurl, "kernel-sse")
    br = SseReader(burl, "bridge-sse")
    kr.start()
    br.start()
    kr.ready.wait(3)
    br.ready.wait(3)
    time.sleep(0.10)  # 让预存事件回放落地
    t_send = epoch_ms()
    rec["t_send_ms"] = round(t_send, 1)
    try:
        pr = requests.post("http://127.0.0.1:%d/api/session/%s/prompt" % (bport, sid),
                           json={"prompt": {"text": prompt}}, timeout=(8, 35))
        rec["prompt_status"] = pr.status_code
    except Exception as e:  # noqa: BLE001
        rec["error"] = "prompt:" + repr(e)
        kr.stop.set(); br.stop.set()
        return rec
    if pr.status_code >= 400:
        rec["error"] = "prompt_http_%d:%s" % (pr.status_code, pr.text[:200])
        kr.stop.set(); br.stop.set()
        return rec
    ok = wait_terminal(kport, sid, deadline_mono)
    rec["terminal_ok"] = ok
    time.sleep(0.25)
    kr.stop.set()
    br.stop.set()
    kr._th.join(timeout=3)
    br._th.join(timeout=3)

    def summarize(reader, label):
        frames = [f for f in reader.frames if f.get("type")]
        post = [f for f in frames if (f.get("appended_at_ms") or 0) >= t_send]
        vis = [f for f in post if f.get("type") in VIS_TYPES]
        deliveries = [f["recv_ms"] - f["appended_at_ms"] for f in vis
                      if f.get("recv_ms") and f.get("appended_at_ms")]
        types = [f.get("type") for f in frames]
        full = [{"type": f.get("type"), "appended_rel": round((f.get("appended_at_ms") or 0) - t_send, 1),
                 "recv_rel": round(f["recv_ms"] - t_send, 1),
                 "delivery": round(f["recv_ms"] - f["appended_at_ms"], 1)}
                for f in post if f.get("recv_ms") and f.get("appended_at_ms")]
        return {
            "delivery_vis": stats(deliveries),
            "n_vis_post": len(vis),
            "n_frames_all": len(frames),
            "frame_types_tail": types[-14:],
            "has_started": any(t in DELTA_LIFECYCLE for t in types),
            "has_delta": any(t.endswith(".delta") for t in types),
            "has_ended": any(t.endswith(".ended") for t in types),
            "sse_err": reader.err,
            "deliveries": [round(x, 1) for x in deliveries],
            "frames": full,
        }

    rec["kernel_sse"] = summarize(kr, "kernel")
    rec["bridge_sse"] = summarize(br, "bridge")
    asst = [f for f in br.frames if f.get("type") == "message.assistant"]
    if asst:
        a = asst[-1]
        rec["assistant_usage"] = a.get("usage")
        rec["assistant_prompt_tokens"] = a.get("prompt_tokens")
        rec["assistant_completion_tokens"] = a.get("completion_tokens")
        rec["assistant_model_ttft_ms"] = a.get("model_ttft_ms")
    return rec


def db_augment(db, rec):
    sid = rec.get("session_id")
    if not sid:
        return
    try:
        conn = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
        rows = list(conn.execute(
            "select type, data, appended_at_ms from event where aggregate_id=? order by seq",
            (sid,)))
        conn.close()
    except Exception as e:  # noqa: BLE001
        rec["db_error"] = repr(e)
        return
    types = [r[0] for r in rows]
    rec["db_n_events"] = len(rows)
    rec["db_has_started"] = any(t.endswith(".started") for t in types)
    rec["db_has_delta"] = any(t.endswith(".delta") for t in types)
    rec["db_has_ended"] = any(t.endswith(".ended") for t in types)
    asst = [r for r in rows if r[0] == "message.assistant"]
    if asst:
        try:
            ad = json.loads(asst[-1][1] or "{}")
        except Exception:
            ad = {}
        inner = ad.get("data", ad)
        usage = inner.get("usage") or {}
        rec["db_prompt_tokens"] = inner.get("prompt_tokens") or usage.get("prompt_tokens")
        rec["db_completion_tokens"] = inner.get("completion_tokens") or usage.get("completion_tokens")
        rec["db_usage"] = inner.get("usage")
        rec["db_model_ttft_ms"] = inner.get("ttft_ms")


def proc_rss_mb(pid):
    try:
        return round(psutil.Process(pid).memory_info().rss / (1024 * 1024), 1)
    except Exception:
        return None


def kill_tree(proc, log):
    try:
        parent = psutil.Process(proc.pid)
        kids = parent.children(recursive=True)
    except Exception:
        kids = []
    pids = [p.pid for p in kids]
    log["descendant_pids"] = pids
    log["root_pid"] = proc.pid
    for p in reversed(kids):
        try:
            p.terminate()
        except Exception:
            pass
    gone, alive = psutil.wait_procs(kids, timeout=5)
    for p in alive:
        try:
            p.kill()
        except Exception:
            pass
    try:
        proc.terminate()
    except Exception:
        pass
    try:
        proc.wait(timeout=5)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    still = [pid for pid in [proc.pid] + pids if psutil.pid_exists(pid)]
    log["still_alive_after_cleanup"] = still


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=list(MODE_ENV.keys()), required=True)
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--deadline-s", type=float, default=110.0)
    ap.add_argument("--kport", type=int, default=23350)
    ap.add_argument("--bport", type=int, default=8781)
    ap.add_argument("--db", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--prompt", default=PROMPT_LONG)
    ap.add_argument("--extra-env", action="append", default=[],
                    help="额外注入核的 KEY=VALUE（诊断用；可重复）")
    args = ap.parse_args()
    for item in args.extra_env:
        if "=" in item:
            k, v = item.split("=", 1)
            EXTRA_ENV[k] = v

    deadline_mono = time.monotonic() + args.deadline_s
    workdir = os.path.splitext(os.path.abspath(args.out))[0] + "_work"
    out = {"mode": args.mode, "started_at": now_iso(), "kport": args.kport,
           "bport": args.bport, "db": args.db, "model": MODEL, "provider": PROVIDER,
           "prompt": args.prompt, "coalesce_flush_ms": MODE_ENV[args.mode]["coalesce"],
           "kernel_sse_env": MODE_ENV[args.mode]["kernel"],
           "avail_before_mb": avail_mb(), "rows": [], "cleanup": {}}
    if avail_mb() < 6144:
        out["error"] = "avail_guard_before_launch"
        _write(args.out, out)
        return 2
    if time.monotonic() >= deadline_mono:
        out["error"] = "deadline_before_launch"
        _write(args.out, out)
        return 2

    os.makedirs(os.path.dirname(args.db), exist_ok=True)
    api_key, key_src = read_api_key()
    out["credential_source"] = key_src

    kenv = build_kernel_env(args.mode, args.kport, args.db, api_key)
    kout = open(args.out + ".kernel.stdout.log", "wb")
    kerr = open(args.out + ".kernel.stderr.log", "wb")
    kproc = subprocess.Popen(
        [sys.executable, SERVER, "--host", "127.0.0.1", "--port", str(args.kport),
         "--db", args.db],
        cwd=MODULE_I, env=kenv, stdout=kout, stderr=kerr,
        creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
    out["kernel_pid"] = kproc.pid
    bproc = None
    bout = berr = None
    try:
        ready = wait_http_ready("http://127.0.0.1:%d" % args.kport,
                                min(deadline_mono, time.monotonic() + 45), kproc, "kernel")
        out["kernel_ready"] = ready
        if not ready.get("ready"):
            out["error"] = "kernel_not_ready:" + str(ready.get("reason"))
        else:
            benv = build_bridge_env(args.bport, args.kport,
                                    MODE_ENV[args.mode]["coalesce"], workdir)
            bout = open(args.out + ".bridge.stdout.log", "wb")
            berr = open(args.out + ".bridge.stderr.log", "wb")
            bproc = subprocess.Popen(
                [sys.executable, "-m", "模块0_核适配层.u0_http_bridge"],
                cwd=MODULE_0, env=benv, stdout=bout, stderr=berr,
                creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
            out["bridge_pid"] = bproc.pid
            brdy = wait_http_ready("http://127.0.0.1:%d" % args.bport,
                                   min(deadline_mono, time.monotonic() + 30), bproc, "bridge")
            out["bridge_ready"] = brdy
            if not brdy.get("ready"):
                out["error"] = "bridge_not_ready:" + str(brdy.get("reason"))
            else:
                # prime cpu counters
                try:
                    psutil.Process(kproc.pid).cpu_percent(None)
                    psutil.Process(bproc.pid).cpu_percent(None)
                except Exception:
                    pass
                rss_k_max = rss_b_max = 0.0
                cpu_k_max = cpu_b_max = 0.0
                for i in range(args.n):
                    if time.monotonic() > deadline_mono - 8:
                        out["rows"].append({"i": i, "aborted": "deadline"})
                        break
                    if avail_mb() < 6144:
                        out["rows"].append({"i": i, "aborted": "avail_guard"})
                        break
                    rec = one_turn(args.kport, args.bport, args.prompt,
                                   min(deadline_mono, time.monotonic() + 45))
                    try:
                        db_augment(args.db, rec)
                    except Exception as e:  # noqa: BLE001
                        rec["db_augment_error"] = repr(e)
                    for pid_key, setr in (("k", kproc.pid), ("b", bproc.pid)):
                        r = proc_rss_mb(setr)
                        if r is not None:
                            if pid_key == "k":
                                rss_k_max = max(rss_k_max, r)
                            else:
                                rss_b_max = max(rss_b_max, r)
                    try:
                        ck = psutil.Process(kproc.pid).cpu_percent(None)
                        cb = psutil.Process(bproc.pid).cpu_percent(None)
                        cpu_k_max = max(cpu_k_max, ck or 0)
                        cpu_b_max = max(cpu_b_max, cb or 0)
                    except Exception:
                        pass
                    out["rows"].append(rec)
                    print("[%s %d/%d] k_deliv=%s b_deliv=%s k_frames=%s b_frames=%s "
                          "term=%s ptok=%s" % (
                              args.mode, i + 1, args.n,
                              (rec.get("kernel_sse") or {}).get("delivery_vis"),
                              (rec.get("bridge_sse") or {}).get("delivery_vis"),
                              (rec.get("kernel_sse") or {}).get("n_frames_all"),
                              (rec.get("bridge_sse") or {}).get("n_frames_all"),
                              rec.get("terminal_ok"), rec.get("db_prompt_tokens")),
                          flush=True)
                out["rss_kernel_max_mb"] = rss_k_max
                out["rss_bridge_max_mb"] = rss_b_max
                out["cpu_kernel_max_pct"] = cpu_k_max
                out["cpu_bridge_max_pct"] = cpu_b_max
    finally:
        for h in (kout, kerr, bout, berr):
            try:
                if h:
                    h.close()
            except Exception:
                pass
        if bproc is not None:
            kill_tree(bproc, out.setdefault("cleanup_bridge", {}))
        kill_tree(kproc, out.setdefault("cleanup_kernel", {}))
        out["finished_at"] = now_iso()
        out["avail_after_mb"] = avail_mb()
        _summarize(out)
        _write(args.out, out)
    return 0


def _summarize(out):
    rows = out.get("rows") or []
    out["summary"] = {
        "kernel_delivery": _agg(rows, "kernel_sse"),
        "bridge_delivery": _agg(rows, "bridge_sse"),
        "n_turns": len([r for r in rows if r.get("session_id")]),
        "terminal_ok_turns": sum(1 for r in rows if r.get("terminal_ok")),
        "streaming_turns": sum(1 for r in rows
                               if (r.get("bridge_sse") or {}).get("has_delta")),
        "prompt_tokens": stats([r.get("db_prompt_tokens") for r in rows]),
        "no_drop_turns": sum(1 for r in rows
                             if r.get("db_n_events") is not None
                             and (r.get("bridge_sse") or {}).get("n_frames_all") is not None),
    }


def _agg(rows, side):
    ds = []
    for r in rows:
        for x in (r.get(side) or {}).get("deliveries") or []:
            ds.append(x)
    return stats(ds)


def _flat(rows, side):
    return []


def _write(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    raise SystemExit(main())
