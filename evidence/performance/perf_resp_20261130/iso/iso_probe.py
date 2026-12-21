#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""隔离核 delta_sink OFF vs ON 实测探针（不碰共享栈）。

用法（每次调用起一个隔离核、跑 n 轮、写 JSON、精确清理自身 PID 树后退出）：
  python iso_probe.py --mode off|on_default|on_aggr --n 8 --deadline-s 110 \
      --port 23350 --db <tmp.db> --out <out.json>

约束：代码级 deadline（默认 110s）、avail>=6144MB 门、无窗子进程、
只按自身 PID 树精确清理（先 psutil 记录后代 PID，禁按名杀）。
密钥只从 ~/.config/opencode/opencode.json 读取，不打印/不落盘。
"""
import argparse
import ctypes
import json
import os
import signal
import sqlite3
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone

import psutil
import requests

ROOT = r"D:\eureka_agent"
MODULE_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon")
SERVER = os.path.join(MODULE_DIR, "session", "server.py")
CONTRACT = os.path.join(MODULE_DIR, "contracts", "provider_contract.json")
PROVIDER = "Cherry-deepseek"
MODEL = "deepseek-flash"
MODEL_REF = "Cherry-deepseek/deepseek-v4-flash"
KERNEL_DEFAULT_MODEL = "deepseek:deepseek-flash"
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
TEXT_TYPES = ("part.text", "part.text.started", "part.text.delta", "part.text.ended")
REASON_TYPES = ("part.reasoning", "part.reasoning.started", "part.reasoning.delta",
                "part.reasoning.ended")
VIS_TYPES = TEXT_TYPES + REASON_TYPES

PROMPT_LONG = "请用约150个字介绍光合作用原理。"
PROMPT_SHORT = "1+1=? 只给出结果。"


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


def build_env(mode, port, db, api_key):
    env = {k: v for k, v in os.environ.items()}
    for k in ("EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG"):
        env.pop(k, None)
    env.update({
        "EUREKA_KERNEL_BACKEND": "prokaryon",
        "EUREKA_KERNEL_PORT": str(port),
        "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:%d" % port,
        "EUREKA_TRUTH_DB": db,
        "EUREKA_MODEL_RUNNER": "active",
        "F701_MODEL_STREAM": "1",
        "EUREKA_MODEL_REF": MODEL_REF,
        "EUREKA_PROVIDER_CONTRACT": CONTRACT,
        "EUREKA_KERNEL_DEFAULT_MODEL": KERNEL_DEFAULT_MODEL,
        "EUREKA_KERNEL_MIRROR_LEGACY_LIMIT": "200",
        "PYTHONPATH": os.path.join(ROOT, "modules"),
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
        "NO_PROXY": "*",
        "DEEPSEEK_API_KEY": api_key,
        # 隔离实例：避免继承任何共享实例偏移/寻址
        "EUREKA_GATEWAY_WRITE_URL": "",
        "EUREKA_PROKARYON_WRITE_TOKEN": "",
        # 隔离稳态：禁用自动扩缩（否则空载会缩容 drain 分片，打断在飞 turn）
        "EUREKA_AUTOSCALE": "0",
        "AEP_MIN": "1",
        "AEP_MAX": "1",
    })
    if mode == "on_default":
        env["EUREKA_DELTA_SINK"] = "1"
    elif mode == "on_aggr":
        env.update({
            "EUREKA_DELTA_SINK": "1",
            "EUREKA_DELTA_START_MS": "0",
            "EUREKA_DELTA_START_CHARS": "1",
        })
    return env


def wait_ready(base, deadline_mono, proc):
    while time.monotonic() < deadline_mono:
        if proc.poll() is not None:
            return {"ready": False, "reason": "proc_exited rc=%s" % proc.returncode}
        try:
            r = requests.get(base + "/healthz", timeout=(2, 3)).json()
            if r.get("ok") and r.get("ready"):
                return {"ready": True, "health": r}
        except Exception:
            pass
        time.sleep(0.2)
    return {"ready": False, "reason": "deadline"}


def _parse_frame(cur):
    try:
        row = json.loads(cur.get("data") or "{}")
    except Exception:
        row = {}
    fr = {"type": cur.get("type"), "seq": row.get("seq"),
          "appended_at_ms": row.get("appended_at_ms")}
    data = row.get("data") or {}
    if cur.get("type") == "message.assistant":
        fr["usage"] = data.get("usage")
        m = data.get("model")
        fr["model"] = {"ttft_ms": data.get("ttft_ms"), "latency_ms": data.get("latency_ms"),
                       "chunks": data.get("chunks"), "stream": data.get("stream"),
                       "text_len": len(data.get("text") or "") if isinstance(data.get("text"), str) else None}
        fr["usage2"] = {"completion_tokens": data.get("completion_tokens"),
                        "prompt_tokens": data.get("prompt_tokens")}
        fr["reasoning_len"] = len(data.get("reasoning") or "") if isinstance(data.get("reasoning"), str) else None
        fr["_data_keys"] = sorted(data.keys())
    if cur.get("type") in VIS_TYPES:
        t = data.get("text")
        fr["text_len"] = len(t) if isinstance(t, str) else None
        if cur.get("type") in ("part.text.ended", "part.reasoning.ended"):
            fr["ended_text_len"] = len(t) if isinstance(t, str) else None
    if cur.get("type") == "session.terminal":
        fr["reason"] = data.get("reason")
        fr["error_code"] = data.get("error_code")
    return fr


def replay(base, sid, window_s=2.5, after_seq=-1):
    url = "%s/api/event?session_id=%s&after_seq=%d" % (base, sid, after_seq)
    frames, cur = [], {}
    t0 = time.monotonic()
    try:
        r = requests.get(url, stream=True, timeout=(8, window_s))
        for raw in r.iter_lines(decode_unicode=False):
            if raw is None:
                continue
            line = raw.decode("utf-8", "replace").rstrip("\r")
            if line == "":
                if cur:
                    fr = _parse_frame(cur)
                    if fr and fr.get("type"):
                        frames.append(fr)
                    cur = {}
                    if fr and fr.get("type") == "session.terminal":
                        break
                continue
            if line.startswith("event:"):
                cur["type"] = line[6:].strip()
            elif line.startswith("data:"):
                cur["data"] = line[5:].strip()
            if time.monotonic() - t0 > window_s + 5:
                break
    except Exception as e:
        frames.append({"_err": repr(e)})
    return frames


def wait_terminal(base, sid, deadline_mono):
    while time.monotonic() < deadline_mono:
        try:
            st = requests.get(base + "/session/" + sid, timeout=(3, 6)).json().get("state")
            if st == "terminal":
                return True
        except Exception:
            pass
        time.sleep(0.06)
    return False


def one_turn(base, prompt, deadline_mono):
    rec = {}
    try:
        created = requests.post(base + "/session", json={
            "agent": "eureka",
            "model": {"provider": PROVIDER, "model_id": MODEL},
            "title": "iso_probe"}, timeout=(6, 12)).json()
    except Exception as e:
        rec["error"] = "create:" + repr(e)
        return rec
    sid = None
    for k in ("session_id", "id"):
        if isinstance(created.get(k), str):
            sid = created[k]
            break
    if sid is None and isinstance(created.get("data"), dict):
        sid = created["data"].get("session_id") or created["data"].get("id")
    rec["session_id"] = sid
    if not sid:
        rec["error"] = "no_sid:" + json.dumps(created, ensure_ascii=False)[:200]
        return rec
    t_send = epoch_ms()
    rec["t_send_ms"] = round(t_send, 1)
    try:
        pr = requests.post(base + "/session/%s/prompt" % sid, json={"text": prompt},
                           timeout=(8, 30))
        rec["prompt_status"] = pr.status_code
    except Exception as e:
        rec["error"] = "prompt:" + repr(e)
        return rec
    if pr.status_code >= 400:
        rec["error"] = "prompt_http_%d:%s" % (pr.status_code, pr.text[:200])
        return rec
    ok = wait_terminal(base, sid, deadline_mono)
    rec["terminal_ok"] = ok
    if not ok:
        rec["aborted"] = "deadline_wait_terminal"
    frames = replay(base, sid)
    clean = [f for f in frames if "_err" not in f and f.get("type")]
    if not any(f.get("type") == "session.terminal" for f in clean):
        seqs = [f.get("seq") for f in clean if isinstance(f.get("seq"), int)]
        if seqs:
            time.sleep(0.2)
            extra = replay(base, sid, window_s=1.6, after_seq=max(seqs))
            have = {f.get("seq") for f in clean}
            for f in extra:
                if "_err" in f or not f.get("type"):
                    continue
                if f.get("seq") not in have:
                    clean.append(f)
    rec["frame_types"] = [f.get("type") for f in clean]
    rec["n_frames"] = len(clean)

    vis = [f for f in clean if f.get("type") in VIS_TYPES and f.get("appended_at_ms")]
    first = vis[0] if vis else None
    rec["first_visible_type"] = first.get("type") if first else None
    rec["first_visible_ms"] = round(first["appended_at_ms"] - t_send, 1) if first else None
    term = [f for f in clean if f.get("type") == "session.terminal" and f.get("appended_at_ms")]
    rec["total_ms"] = round(term[-1]["appended_at_ms"] - t_send, 1) if term else None
    rec["terminal_reason"] = term[-1].get("reason") if term else None
    rec["terminal_error"] = term[-1].get("error_code") if term else None

    # counts
    def cnt(prefix):
        return sum(1 for t in rec["frame_types"] if t.startswith(prefix))
    rec["n_text_rows"] = cnt("part.text")
    rec["n_reason_rows"] = cnt("part.reasoning")
    rec["n_delta_rows"] = sum(1 for t in rec["frame_types"] if t.endswith(".delta")
                              or t.endswith(".started") or t.endswith(".ended"))

    # token / length
    asst = [f for f in clean if f.get("type") == "message.assistant"]
    if asst:
        a = asst[-1]
        rec["assistant_usage"] = a.get("usage")
        rec["assistant_model"] = a.get("model")
        rec["assistant_reasoning_len"] = a.get("reasoning_len")
    ended_text = [f for f in clean if f.get("type") in ("part.text.ended", "part.text")]
    rec["text_lens"] = [f.get("text_len") for f in ended_text]
    rec["text_total_len"] = sum(x for x in rec["text_lens"] if isinstance(x, int)) or None
    ended_reason = [f for f in clean if f.get("type") in ("part.reasoning.ended", "part.reasoning")]
    rec["reason_lens"] = [f.get("text_len") for f in ended_reason]
    return rec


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
    # 断言自身树已清
    still = []
    for pid in [proc.pid] + pids:
        if psutil.pid_exists(pid):
            try:
                still.append(pid)
            except Exception:
                pass
    log["still_alive_after_cleanup"] = still


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["off", "on_default", "on_aggr"], required=True)
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--n-short", type=int, default=3)
    ap.add_argument("--deadline-s", type=float, default=110.0)
    ap.add_argument("--port", type=int, default=23350)
    ap.add_argument("--db", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--prompt-long", default=PROMPT_LONG)
    args = ap.parse_args()

    deadline_mono = time.monotonic() + args.deadline_s
    out = {"mode": args.mode, "started_at": now_iso(), "port": args.port, "db": args.db,
           "avail_before_mb": avail_mb(), "model": MODEL, "provider": PROVIDER,
           "prompt_long": args.prompt_long, "prompt_short": PROMPT_SHORT, "rows_long": [],
           "rows_short": [], "cleanup": {}}
    if avail_mb() < 6144:
        out["error"] = "avail_guard_before_launch"
        _write(args.out, out)
        return 2

    os.makedirs(os.path.dirname(args.db), exist_ok=True)
    api_key, key_src = read_api_key()
    out["credential_source"] = key_src
    env = build_env(args.mode, args.port, args.db, api_key)
    out["delta_env"] = {k: v for k, v in env.items()
                        if k.startswith("EUREKA_DELTA") or k == "F701_MODEL_STREAM"}
    stdout_path = args.out + ".stdout.log"
    stderr_path = args.out + ".stderr.log"
    so = open(stdout_path, "wb")
    se = open(stderr_path, "wb")
    proc = subprocess.Popen(
        [sys.executable, SERVER, "--host", "127.0.0.1", "--port", str(args.port),
         "--db", args.db],
        cwd=MODULE_DIR, env=env, stdout=so, stderr=se,
        creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
    out["kernel_pid"] = proc.pid
    base = "http://127.0.0.1:%d" % args.port
    cleanup = out["cleanup"]
    try:
        ready = wait_ready(base, min(deadline_mono, time.monotonic() + 45), proc)
        out["ready"] = ready
        if not ready.get("ready"):
            out["error"] = "not_ready:" + str(ready.get("reason"))
        else:
            for i in range(args.n):
                if time.monotonic() > deadline_mono - 6:
                    out["rows_long"].append({"i": i, "aborted": "deadline"})
                    break
                if avail_mb() < 6144:
                    out["rows_long"].append({"i": i, "aborted": "avail_guard"})
                    break
                rec = one_turn(base, args.prompt_long, min(deadline_mono, time.monotonic() + 45))
                out["rows_long"].append(rec)
                print("[%s long %d/%d] first_visible=%s total=%s frames=%s n_text=%s n_reason=%s"
                      % (args.mode, i + 1, args.n, rec.get("first_visible_ms"),
                         rec.get("total_ms"), rec.get("n_frames"),
                         rec.get("n_text_rows"), rec.get("n_reason_rows")), flush=True)
            for i in range(args.n_short):
                if time.monotonic() > deadline_mono - 6:
                    out["rows_short"].append({"i": i, "aborted": "deadline"})
                    break
                if avail_mb() < 6144:
                    out["rows_short"].append({"i": i, "aborted": "avail_guard"})
                    break
                rec = one_turn(base, PROMPT_SHORT, min(deadline_mono, time.monotonic() + 30))
                out["rows_short"].append(rec)
                print("[%s short %d/%d] first_visible=%s total=%s streaming=%s"
                      % (args.mode, i + 1, args.n_short, rec.get("first_visible_ms"),
                         rec.get("total_ms"),
                         any(t in ("part.text.started", "part.text.delta")
                             for t in (rec.get("frame_types") or []))), flush=True)
    finally:
        so.close()
        se.close()
        kill_tree(proc, cleanup)
        out["finished_at"] = now_iso()
        out["avail_after_mb"] = avail_mb()
        # DB 权威复核（避开 SSE terminal data 行投递异常；DB 为真相源）
        try:
            augment_rows_from_db(args.db, out)
        except Exception as e:
            out["db_augment_error"] = repr(e)
        # summaries
        L = out["rows_long"]
        S = out["rows_short"]
        out["summary_long"] = {
            "first_visible_ms": stats([_pick(r, "first_visible_ms", "db_first_visible_ms") for r in L]),
            "total_ms": stats([_pick(r, "total_ms", "db_total_ms") for r in L]),
            "n_frames": stats([_pick(r, "n_frames", "db_n_frames") for r in L]),
            "n_text_rows": stats([_pick(r, "n_text_rows", "db_n_text_rows") for r in L]),
            "n_reason_rows": stats([_pick(r, "n_reason_rows", "db_n_reason_rows") for r in L]),
            "streaming_turns": sum(1 for r in L if any(
                t in ("part.text.started", "part.text.delta", "part.reasoning.started",
                      "part.reasoning.delta") for t in (_pick(r, "frame_types", "db_frame_types") or []))),
            "n_turns": len([r for r in L if r.get("session_id")]),
        }
        out["summary_short"] = {
            "first_visible_ms": stats([_pick(r, "first_visible_ms", "db_first_visible_ms") for r in S]),
            "total_ms": stats([_pick(r, "total_ms", "db_total_ms") for r in S]),
            "n_frames": stats([_pick(r, "n_frames", "db_n_frames") for r in S]),
            "streaming_turns": sum(1 for r in S if any(
                t in ("part.text.started", "part.text.delta") for t in (_pick(r, "frame_types", "db_frame_types") or []))),
            "n_turns": len([r for r in S if r.get("session_id")]),
        }
        _write(args.out, out)
    return 0


def augment_rows_from_db(db, out):
    """从真相 DB 权威复核每轮首可见/总时长/帧形状/usage（避开 SSE terminal data 行投递异常）。"""
    rows = list(out.get("rows_long") or []) + list(out.get("rows_short") or [])
    sids = [r.get("session_id") for r in rows if r.get("session_id")]
    if not sids:
        return
    conn = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
    conn.row_factory = sqlite3.Row
    q = ("select aggregate_id, seq, type, data, appended_at_ms from event "
         "where aggregate_id in (%s) order by aggregate_id, seq" % ",".join("?" * len(sids)))
    events = {}
    for r in conn.execute(q, sids):
        events.setdefault(r["aggregate_id"], []).append(dict(r))
    conn.close()
    for rec in rows:
        sid = rec.get("session_id")
        evs = events.get(sid)
        if not evs:
            rec["db_error"] = "no_events"
            continue
        t_send = rec.get("t_send_ms")
        types = [e["type"] for e in evs]
        rec["db_frame_types"] = types
        rec["db_n_frames"] = len(evs)
        rec["db_n_text_rows"] = sum(1 for t in types if t.startswith("part.text"))
        rec["db_n_reason_rows"] = sum(1 for t in types if t.startswith("part.reasoning"))
        rec["db_n_delta_rows"] = sum(1 for t in types if t.endswith(".delta")
                                     or t.endswith(".started") or t.endswith(".ended"))
        vis = [e for e in evs if e["type"] in VIS_TYPES and e.get("appended_at_ms")]
        if vis and isinstance(t_send, (int, float)):
            first = vis[0]
            rec["db_first_visible_ms"] = round(first["appended_at_ms"] - t_send, 1)
            rec["db_first_visible_type"] = first["type"]
        term = [e for e in evs if e["type"] == "session.terminal" and e.get("appended_at_ms")]
        if term and isinstance(t_send, (int, float)):
            t = term[-1]
            rec["db_total_ms"] = round(t["appended_at_ms"] - t_send, 1)
            try:
                td = json.loads(t.get("data") or "{}")
            except Exception:
                td = {}
            rec["db_terminal_reason"] = td.get("reason")
            rec["db_terminal_cause"] = td.get("cause")
            rec["db_terminal_error"] = td.get("error_code")
        asst = [e for e in evs if e["type"] == "message.assistant"]
        if asst:
            try:
                ad = json.loads(asst[-1].get("data") or "{}")
            except Exception:
                ad = {}
            rec["db_assistant_usage"] = ad.get("usage")
            rec["db_assistant_model"] = {"ttft_ms": ad.get("ttft_ms"),
                                         "latency_ms": ad.get("latency_ms"),
                                         "chunks": ad.get("chunks"),
                                         "stream": ad.get("stream")}
            rt = ad.get("reasoning")
            rec["db_assistant_reasoning_len"] = len(rt) if isinstance(rt, str) else None
            txt = ad.get("text")
            rec["db_assistant_text_len"] = len(txt) if isinstance(txt, str) else None
        ended = [e for e in evs if e["type"] == "part.text.ended"]
        single = [e for e in evs if e["type"] == "part.text"]
        rec["db_text_total_len"] = _sum_text(ended or single)
        rended = [e for e in evs if e["type"] == "part.reasoning.ended"]
        rsingle = [e for e in evs if e["type"] == "part.reasoning"]
        rec["db_reason_total_len"] = _sum_text(rended or rsingle)


def _sum_text(evs):
    total = 0
    got = False
    for e in evs:
        try:
            d = json.loads(e.get("data") or "{}")
        except Exception:
            continue
        t = d.get("text")
        if isinstance(t, str):
            total += len(t)
            got = True
    return total if got else None


def _pick(rec, base_key, db_key):
    v = rec.get(db_key)
    return v if v is not None else rec.get(base_key)


def _write(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    raise SystemExit(main())
