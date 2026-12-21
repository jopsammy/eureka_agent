# -*- coding: utf-8 -*-
"""L-MSG soak bench: bounded hot window vs unbounded (D-LKM-2).

Isolated kernel execution surface, disk durable (sqlite WriteGateway + gateway HTTP
event port) so durable history does NOT live in process memory. Deterministic fake
model runner (no real model, no external network).

Per phase (one process for clean RSS): single session, grow messages, sample resident
state cheaply every 100 turns (trajectory) and do heavy correctness checkpoints at
target milestones. Records:
  - len(sess.messages) / mem_messages_json_bytes   (resident message memory)
  - messages_evicted_upto_seq / messages_window_evicted_total
  - process RSS / system avail
  - history_count + history_digest (page get_history; completeness)
  - model_digest (_model_messages roles+contents; prompt equivalence)
  - hot_read_p95_ms / cold_read_p95_ms / full_page_scan_ms

Usage:
  python bench.py --phase bounded   --max-hot 100 --targets 1000,2000 --run-id cmp
  python bench.py --phase unbounded --max-hot 0   --targets 1000,2000 --run-id cmp
  python bench.py --aggregate bench_bounded_cmp.json bench_unbounded_cmp.json
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone

REPO = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
SESSION_DIR = os.path.join(REPO, "modules", "\u6a21\u5757i_EurekaProkaryon", "session")
AEP_DIR = os.path.join(REPO, "modules", "\u6a21\u5757i_EurekaProkaryon", "aep")
for _p in (SESSION_DIR, AEP_DIR, REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


class _M(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def avail_mb():
    try:
        import psutil
        return psutil.virtual_memory().available / 1048576.0
    except Exception:
        pass
    m = _M(); m.dwLength = ctypes.sizeof(_M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 1048576.0


def rss_mb():
    try:
        import psutil
        return psutil.Process(os.getpid()).memory_info().rss / 1048576.0
    except Exception:
        pass
    class PMC(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    p = PMC(); p.cb = ctypes.sizeof(PMC)
    ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(p), p.cb)
    return p.WorkingSetSize / 1048576.0


class _FixedRunner:
    stream = False

    def __init__(self, text="answer"):
        self._text = text

    def status(self):
        return {"mode": "active", "blocked_reason": None, "stream": False}

    def chat(self, messages, *, tools=None, tool_choice=None, cancel=None):
        from model_runner import ModelResponse
        return ModelResponse(text=self._text, tool_calls=[],
                             usage={"prompt_tokens": 1, "completion_tokens": len(self._text),
                                    "total_tokens": 1 + len(self._text)},
                             latency_ms=0, http_status=200, model="stub",
                             ttft_ms=0, stream=False, chunks=1)


def _digest(msgs):
    payload = json.dumps([{"role": m.get("role"), "content": m.get("content")} for m in msgs],
                         ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()


def _p95(vals):
    if not vals:
        return None
    s = sorted(vals)
    idx = min(len(s) - 1, int(round(0.95 * (len(s) - 1))))
    return round(s[idx], 3)


def setup(cap, db_path, run_id, runner_kind="fixed"):
    from config import ExecConfig
    from controller import AepController
    from event_port import ENV_GATEWAY_WRITE_URL, ENV_WRITE_TOKEN, load_event_port
    from execution import ExecutionService
    from modules.模块i_EurekaProkaryon.event import WriteGateway
    from pool import Pool, PoolConfig

    empty_repo = os.path.join(HERE, "empty_repo")
    os.makedirs(empty_repo, exist_ok=True)

    token = "tok-%s" % uuid.uuid4().hex
    gw = WriteGateway(db_path, token=token)
    gw.start()
    env = {ENV_GATEWAY_WRITE_URL: gw.write_url, ENV_WRITE_TOKEN: token}
    port = load_event_port(env=env)
    os.environ[ENV_GATEWAY_WRITE_URL] = gw.write_url
    os.environ[ENV_WRITE_TOKEN] = token
    cfg = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1", "EUREKA_TURN_STEP_MS": "0",
        "EUREKA_INSTANCE_ID": "lmsg-%s" % run_id, "EUREKA_AEP_CONTROL": "0",
        "EUREKA_SESSION_MESSAGES_HOT_MAX": str(cap),
        "EUREKA_SYSTEM_HINT": "off",
        "EUREKA_REPO_ROOT": empty_repo,
    })
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1,
                           target_sessions_per_shard=10_000_000), manage_processes=False)
    controller = AepController(port, executor_id="lmsg-exec", pool=pool,
                               lease_ttl_ms=cfg.lease_ttl_ms)
    svc = ExecutionService(port=port, pool=pool, controller=controller,
                           config=cfg, runner=(None if runner_kind == "none" else _FixedRunner()))
    return svc, gw, cfg


def wait_terminal(svc, sid, timeout=10.0):
    from execution import _TERMINAL
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if svc._get(sid).state == _TERMINAL:
                return True
        except Exception:
            return False
        time.sleep(0.001)
    return False


def page_history(svc, sid, page=200):
    all_msgs = []
    after = -1
    pages = 0
    t0 = time.perf_counter()
    while True:
        r = svc.messages(sid, after, page)
        all_msgs.extend(r["messages"])
        pages += 1
        nxt = r.get("next_cursor")
        if not nxt or pages > 100000:
            break
        after = int(nxt)
    return all_msgs, (time.perf_counter() - t0) * 1000.0, pages


def checkpoint(svc, sid, target, phase, cap):
    import gc
    from execution import _TERMINAL
    sess = svc._get(sid)
    hist, scan_ms, pages = page_history(svc, sid)
    mm = svc._model_messages(sess)
    hot_after = -1
    if sess.messages:
        recent = sess.messages[max(0, len(sess.messages) - 30)]
        hot_after = int(recent.seq) - 1
    hot_vals = []
    for _ in range(7):
        t = time.perf_counter()
        svc.messages(sid, hot_after, 200)
        hot_vals.append((time.perf_counter() - t) * 1000.0)
    cold_vals = []
    for _ in range(7):
        t = time.perf_counter()
        svc.messages(sid, -1, 200)
        cold_vals.append((time.perf_counter() - t) * 1000.0)
    hist_bytes = len(json.dumps(hist, ensure_ascii=False).encode("utf-8"))
    mem_bytes = len(json.dumps([n.to_dict() for n in sess.messages],
                               ensure_ascii=False).encode("utf-8"))
    gc.collect()
    return {
        "ts": now_iso(), "phase": phase, "cap": cap, "target_messages": target,
        "rss_mb": round(rss_mb(), 2), "avail_mb": round(avail_mb(), 1),
        "mem_messages": len(sess.messages),
        "mem_messages_json_bytes": mem_bytes,
        "history_json_bytes": hist_bytes,
        "evicted_upto_seq": int(sess.messages_evicted_upto_seq),
        "evicted_total": int(svc._counters.get("messages_window_evicted_total", 0)),
        "history_count": len(hist),
        "history_digest": _digest(hist),
        "model_digest": _digest(mm),
        "model_count": len(mm),
        "full_page_scan_ms": round(scan_ms, 3),
        "history_pages": pages,
        "hot_read_p95_ms": _p95(hot_vals),
        "cold_read_p95_ms": _p95(cold_vals),
        "state": sess.state,
        "is_terminal": sess.state == _TERMINAL,
    }


def _light_sample(svc, sid):
    import gc
    sess = svc._get(sid)
    gc.collect()
    mem_bytes = len(json.dumps([n.to_dict() for n in sess.messages],
                               ensure_ascii=False).encode("utf-8"))
    return {
        "mem_messages": len(sess.messages),
        "mem_messages_json_bytes": mem_bytes,
        "evicted_upto_seq": int(sess.messages_evicted_upto_seq),
        "rss_mb": round(rss_mb(), 2),
        "avail_mb": round(avail_mb(), 1),
    }


def run_phase(phase, cap, targets, run_id, deadline_s, *, db_path=None,
              session_id=None, start_turns=0, runner_kind="fixed"):
    if db_path is None:
        db_path = os.path.join(HERE, "bench_%s_%s.db" % (phase, run_id))
    resume = session_id is not None
    if not resume and os.path.exists(db_path):
        os.remove(db_path)
    svc, gw, cfg = setup(cap, db_path, run_id, runner_kind)
    records = []
    trajectory = []
    sid = session_id
    start = time.monotonic()
    try:
        if sid is None:
            status, frame = svc.create_session({
                "agent": "eureka", "model": {"provider": "stub", "model_id": "stub-1"}})
            sid = frame["session_id"]
        else:
            svc._get_for_write(sid)
        turns = int(start_turns)
        for target in targets:
            while turns * 2 < target:
                if time.monotonic() - start > deadline_s:
                    print("DEADLINE hit at turns=%d (phase=%s)" % (turns, phase), flush=True)
                    break
                svc.prompt(sid, {"text": "turn-%06d-payload" % turns})
                if not wait_terminal(svc, sid):
                    raise RuntimeError("turn %d not terminal" % turns)
                turns += 1
                if turns % 100 == 0:
                    s = _light_sample(svc, sid)
                    s["turns"] = turns
                    trajectory.append(s)
                    print("  phase=%s turns=%d mem=%d rss=%.1fMB avail=%.0fMB" % (
                        phase, turns, len(svc._get(sid).messages), rss_mb(), avail_mb()), flush=True)
            if time.monotonic() - start > deadline_s:
                break
            rec = checkpoint(svc, sid, target, phase, cap)
            rec["turns"] = turns
            records.append(rec)
            print("CHECKPOINT %s target=%d -> %s" % (
                phase, target, json.dumps({k: rec[k] for k in (
                    "mem_messages", "mem_messages_json_bytes", "evicted_upto_seq",
                    "history_count", "rss_mb", "hot_read_p95_ms", "cold_read_p95_ms",
                    "full_page_scan_ms")}, ensure_ascii=False)), flush=True)
    finally:
        try:
            gw.stop()
        except Exception:
            pass
    return {"phase": phase, "cap": cap, "run_id": run_id, "runner": runner_kind,
            "session_id": sid, "db_path": db_path, "records": records,
            "trajectory": trajectory, "wall_s": round(time.monotonic() - start, 2)}


def aggregate(bounded_path, unbounded_path):
    with open(bounded_path, "r", encoding="utf-8") as f:
        b = json.load(f)
    with open(unbounded_path, "r", encoding="utf-8") as f:
        u = json.load(f)

    def by_target(phase):
        return {r["target_messages"]: r for r in phase["records"]}

    def slope(phase, key):
        pts = [(s["turns"], s[key]) for s in phase.get("trajectory", [])
               if s.get("turns") is not None]
        if len(pts) < 2:
            return None
        n = len(pts)
        sx = sum(p[0] for p in pts); sy = sum(p[1] for p in pts)
        sxx = sum(p[0] * p[0] for p in pts); sxy = sum(p[0] * p[1] for p in pts)
        den = n * sxx - sx * sx
        return round((n * sxy - sx * sy) / den * 1000.0, 4) if den else None

    bm, um = by_target(b), by_target(u)
    out = {"generated_at": now_iso(), "bounded": b, "unbounded": u, "compare": [],
           "trajectory_slope_per_1000turns": {
               "bounded_mem_messages": slope(b, "mem_messages"),
               "unbounded_mem_messages": slope(u, "mem_messages"),
               "bounded_mem_json_bytes": slope(b, "mem_messages_json_bytes"),
               "unbounded_mem_json_bytes": slope(u, "mem_messages_json_bytes"),
               "bounded_rss_mb": slope(b, "rss_mb"),
               "unbounded_rss_mb": slope(u, "rss_mb"),
           }}
    for target in sorted(set(bm) & set(um)):
        rb, ru = bm[target], um[target]
        out["compare"].append({
            "target_messages": target,
            "mem_messages_bounded": rb["mem_messages"],
            "mem_messages_unbounded": ru["mem_messages"],
            "mem_json_bytes_bounded": rb["mem_messages_json_bytes"],
            "mem_json_bytes_unbounded": ru["mem_messages_json_bytes"],
            "rss_mb_bounded": rb["rss_mb"],
            "rss_mb_unbounded": ru["rss_mb"],
            "history_count_bounded": rb["history_count"],
            "history_count_unbounded": ru["history_count"],
            "history_digest_equal": rb["history_digest"] == ru["history_digest"],
            "model_digest_equal": rb["model_digest"] == ru["model_digest"],
            "cold_read_p95_bounded_ms": rb["cold_read_p95_ms"],
            "cold_read_p95_unbounded_ms": ru["cold_read_p95_ms"],
            "hot_read_p95_bounded_ms": rb["hot_read_p95_ms"],
            "hot_read_p95_unbounded_ms": ru["hot_read_p95_ms"],
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["bounded", "unbounded"])
    ap.add_argument("--max-hot", type=int, default=100)
    ap.add_argument("--targets", default="1000,10000")
    ap.add_argument("--run-id", default="r1")
    ap.add_argument("--deadline-s", type=float, default=270.0)
    ap.add_argument("--runner", choices=["fixed", "none"], default="fixed")
    ap.add_argument("--db")
    ap.add_argument("--session-id")
    ap.add_argument("--start-turns", type=int, default=0)
    ap.add_argument("--aggregate", nargs=2)
    args = ap.parse_args()

    if args.aggregate:
        out = aggregate(args.aggregate[0], args.aggregate[1])
        dst = os.path.join(HERE, "bench_before_after.json")
        with open(dst, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print("aggregated -> %s" % dst)
        print(json.dumps(out["compare"], ensure_ascii=False, indent=2))
        print(json.dumps(out["trajectory_slope_per_1000turns"], ensure_ascii=False, indent=2))
        return

    targets = [int(x) for x in args.targets.split(",") if x.strip()]
    result = run_phase(args.phase, args.max_hot, targets, args.run_id, args.deadline_s,
                       db_path=args.db, session_id=args.session_id,
                       start_turns=args.start_turns, runner_kind=args.runner)
    dst = os.path.join(HERE, "bench_%s_%s%s.json" % (
        args.phase, args.run_id, "" if args.runner == "fixed" else "_" + args.runner))
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("phase=%s -> %s\n%s" % (args.phase, dst, json.dumps(result, ensure_ascii=False)))


if __name__ == "__main__":
    main()
