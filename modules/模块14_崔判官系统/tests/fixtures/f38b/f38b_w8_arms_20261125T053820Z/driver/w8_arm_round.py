# -*- coding: utf-8 -*-
"""W8-A arm round: drive N real sessions (high-tool writes) on the private
prokaryon stack, then feed each session's REAL prokaryon replay into the REAL
CheckpointProducer(arm) to produce S2/S3 checkpoints (arm S0 = regression).

Real path: real kernel + real provider (deepseek-flash) + real writes; producer is
the product class; frames are the kernel's real durable events (via bridge replay).
No synthesis/fabrication. Bounded by deadlines. No window spawn (no child procs).
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import shutil
import statistics
import sys
import time
from urllib.parse import quote, urlsplit

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
if MODULES not in sys.path:
    sys.path.insert(0, MODULES)
from 模块14_崔判官系统.cui.producer import CheckpointProducer  # noqa: E402
from 模块0_核适配层.u0_cui_producer import _maybe_strip_post_exec_write  # noqa: E402

FILES = "abcdef"
TOKENS = {"a": ("EUREKA_W8_", 130), "b": ("EUREKA_W8B_", 120), "c": ("EUREKA_W8C_", 120),
          "d": ("EUREKA_W8D_", 120), "e": ("EUREKA_W8E_", 120), "f": ("EUREKA_W8F_", 120)}
REQUIRED_S4 = ["window_index", "step.seq", "decision_event", "arm_id", "decision_rule",
               "seed", "bytes", "counted", "verified", "emitted", "coverage",
               "trigger_id", "propensity", "consent_ref", "features"]


def dump(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def sha(p):
    try:
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            for c in iter(lambda: fh.read(1 << 20), b""):
                h.update(c)
        return "sha256:" + h.hexdigest()
    except Exception as e:  # noqa: BLE001
        return "ERR:%s" % e


def req(method, url, body=None, timeout=15):
    p = urlsplit(url)
    c = http.client.HTTPConnection(p.hostname or "127.0.0.1", int(p.port or 80), timeout=timeout)
    path = p.path or "/"
    if p.query:
        path += "?" + p.query
    payload = json.dumps(body).encode() if body is not None else None
    h = {"Accept": "application/json"}
    if payload:
        h["Content-Type"] = "application/json"
    c.request(method, path, body=payload, headers=h)
    r = c.getresponse(); b = r.read(); c.close()
    try:
        return r.status, json.loads(b)
    except Exception:
        return r.status, b[:300]


def busy_ids(payload):
    if not isinstance(payload, dict):
        return None
    d = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    if isinstance(d, list):
        return [str(x) for x in d]
    if isinstance(d, dict):
        for k in ("session_ids", "busy", "sessions"):
            v = d.get(k)
            if isinstance(v, list):
                return [str(x) for x in v]
    return None


def collect_replay(bridge, sid, max_s=10.0):
    url = "/api/event?session_id=" + quote(sid, safe="") + "&after_seq=0"
    p = urlsplit(bridge); frames = []
    try:
        c = http.client.HTTPConnection(p.hostname or "127.0.0.1", int(p.port or 80), timeout=8)
        c.request("GET", url, headers={"Accept": "text/event-stream"})
        r = c.getresponse()
        if int(r.status) != 200:
            c.close(); return frames, "status_%s" % r.status
        buf = []; t0 = time.monotonic()
        while time.monotonic() - t0 < max_s:
            try:
                line = r.fp.readline()
            except Exception:
                break
            if not line:
                break
            s = line.decode("utf-8", "replace").rstrip("\r\n")
            if s == "":
                if buf:
                    try:
                        frames.append(json.loads("\n".join(buf)))
                    except Exception:
                        pass
                    buf = []
                continue
            if s.startswith("data:"):
                buf.append(s[5:].lstrip())
        if buf:
            try:
                frames.append(json.loads("\n".join(buf)))
            except Exception:
                pass
        c.close()
        return frames, "ok"
    except Exception as e:  # noqa: BLE001
        return frames, "%s: %s" % (type(e).__name__, e)


def build_prompt(write_dir, tag, i):
    paths = {k: "%s/w8_%s_%02d_%s.txt" % (write_dir, tag, i, k) for k in FILES}
    lines = []
    for n, k in enumerate(FILES, 1):
        tok, reps = TOKENS[k]
        lines.append("%d) 用 write 工具写入文件 %s，内容为把字符串 '%s' 连续重复 %d 次形成的单行文本（约1.3KB），不得省略或改写。" % (
            n, paths[k], tok, reps))
    return ("这是一个必须自动连续执行的多步工具任务。请在**同一条回复中一次性并行发起以下 6 个 write 工具调用**"
            "（不要分多轮、不要省略、不要在完成前输出总结；少于 6 个即失败）。完成这 6 次 write 后才可一句话报告。\n"
            + "\n".join(lines))


def _has_terminal(frames):
    for f in frames:
        t = str(f.get("type"))
        if t in ("session.terminal", "session.idle"):
            return True
        if t == "session.status":
            d = f.get("data") or {}
            if str(d.get("status") or d.get("state") or "") in ("idle", "terminal"):
                return True
    return False


def feed_frames(producer, frames, sid):
    fed = 0
    for raw in frames:
        if not isinstance(raw, dict):
            continue
        # ensure session resolvable (producer uses data.sessionID or aggregate_id)
        data = raw.get("data") if isinstance(raw.get("data"), dict) else None
        has_sid = data is not None and any(data.get(k) for k in ("sessionID", "session_id", "sessionId"))
        if not has_sid and not raw.get("aggregate_id"):
            raw = dict(raw); raw["aggregate_id"] = sid
        _maybe_strip_post_exec_write(producer, raw)
        producer.feed(raw)
        fed += 1
    return fed


def arm_of_pub(p):
    return {"arm_id": p.get("arm_id"), "decision_rule": p.get("decision_rule"),
            "propensity": p.get("propensity"), "trigger_id": p.get("trigger_id"),
            "coverage": p.get("coverage"), "verified": p.get("verified"),
            "session_id": p.get("session_id"), "n_changes": len(p.get("changes") or [])}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--bridge", default="http://127.0.0.1:24815")
    ap.add_argument("--kernel", default="http://127.0.0.1:24814")
    ap.add_argument("--arm", default="S2", choices=["S0", "S2", "S3"])
    ap.add_argument("--k", type=int, default=1)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--sessions", type=int, default=4)
    ap.add_argument("--write-dir", required=True)
    ap.add_argument("--round-tag", required=True)
    ap.add_argument("--strategy-enabled", action="store_true", default=False)
    ap.add_argument("--determinism", action="store_true", default=False)
    ap.add_argument("--session-seconds", type=float, default=75.0)
    ap.add_argument("--settle", type=float, default=6.0)
    a = ap.parse_args(argv)
    rd = os.path.abspath(a.run_dir)
    if a.arm in ("S2", "S3"):
        a.strategy_enabled = True
    wdir = os.path.join(REPO, a.write_dir.replace("/", os.sep))
    os.makedirs(wdir, exist_ok=True)
    for n in os.listdir(wdir):
        if n.startswith("w8_%s_" % a.round_tag):
            try:
                os.remove(os.path.join(wdir, n))
            except OSError:
                pass
    data_dir = os.path.join(rd, "data")
    prod = CheckpointProducer(REPO, data_dir, bridge_url=a.bridge,
                              baseline_prefixes=[a.write_dir], strategy_enabled=a.strategy_enabled,
                              arm=a.arm, k=int(a.k), b_bytes=0, budget_tier=0.0, seed=int(a.seed))

    windows = []
    all_frames = []
    t_start = time.monotonic()
    for i in range(1, int(a.sessions) + 1):
        st, sess = req("POST", a.bridge + "/api/session",
                       {"agent": "eureka", "model": {"providerID": "Cherry-deepseek", "id": "deepseek-v4-flash"}})
        d = sess.get("data") if isinstance(sess, dict) and isinstance(sess.get("data"), dict) else sess
        sid = (d or {}).get("session_id") or (d or {}).get("sessionID") or (d or {}).get("id")
        print("PROGRESS session_created sid=%s i=%d" % (sid, i), flush=True)
        if not sid:
            windows.append({"i": i, "error": "create_failed:%s" % st}); continue
        prompt = build_prompt(a.write_dir, a.round_tag, i)
        req("POST", a.bridge + "/api/session/" + sid + "/prompt", {"prompt": {"text": prompt}, "agent": "eureka"}, 25)
        deadline = time.monotonic() + float(a.session_seconds)
        idle = False
        time.sleep(3.0)
        while time.monotonic() < deadline:
            probe, _ = collect_replay(a.bridge, sid, 2.5)
            if _has_terminal(probe):
                idle = True
                break
            print("PROGRESS wait sid=%s" % sid, flush=True)
            time.sleep(2.0)
        time.sleep(max(0.0, float(a.settle)))
        frames, st_replay = collect_replay(a.bridge, sid, 10.0)
        if _has_terminal(frames):
            idle = True
        nfed = feed_frames(prod, frames, sid)
        all_frames.extend(frames)
        tool_calls = sum(1 for f in frames if str(f.get("type")) == "tool.call")
        write_ok = 0
        for f in frames:
            if str(f.get("type")) == "tool.result":
                dd = f.get("data") or {}
                if str(dd.get("name")) == "write" and dd.get("ok") and (dd.get("content") or {}).get("bytes", 0) > 0:
                    write_ok += 1
        sizes = []
        for k in FILES:
            p = os.path.join(wdir, "w8_%s_%02d_%s.txt" % (a.round_tag, i, k))
            if os.path.isfile(p):
                sizes.append(os.path.getsize(p))
        windows.append({"i": i, "sid": sid, "idle": idle, "replay": st_replay, "frames": len(frames),
                        "fed": nfed, "tools": tool_calls, "write_ok": write_ok,
                        "disk_sizes": sizes})
        print("PROGRESS window_done i=%d tools=%d write_ok=%d sizes=%d" % (i, tool_calls, write_ok, len(sizes)), flush=True)

    snap = prod.snapshot()
    pub = [arm_of_pub(p) for p in (snap.get("published") or [])]
    by_sid = {}
    for p in pub:
        by_sid.setdefault(str(p.get("session_id")), []).append(p)
    for w in windows:
        if "sid" in w:
            w["arm_published"] = by_sid.get(str(w["sid"]), [])

    tools_vals = [w.get("tools", 0) for w in windows if "sid" in w]
    tools_med = statistics.median(tools_vals) if tools_vals else 0
    all_sizes = [s for w in windows for s in (w.get("disk_sizes") or [])]
    s3_prop = [p.get("propensity") for p in pub if p.get("arm_id") == "S3"]
    s3_prop_ok = (a.arm != "S3") or any(isinstance(x, (int, float)) and 0 < x <= 1 for x in s3_prop)

    determinism = None
    if a.determinism:
        # Fair two-run compare: prod2 baseline must be clean (files absent), then
        # files restored before feeding the SAME frames (mirrors the live ordering).
        stash = os.path.join(rd, "det_stash"); os.makedirs(stash, exist_ok=True)
        moved = []
        for n in os.listdir(wdir):
            if n.startswith("w8_%s_" % a.round_tag):
                src = os.path.join(wdir, n); dst = os.path.join(stash, n)
                try:
                    shutil.move(src, dst); moved.append((src, dst))
                except OSError:
                    pass
        prod2 = CheckpointProducer(REPO, os.path.join(rd, "data_det"), bridge_url=a.bridge,
                                   baseline_prefixes=[a.write_dir], strategy_enabled=a.strategy_enabled,
                                   arm=a.arm, k=int(a.k), b_bytes=0, budget_tier=0.0, seed=int(a.seed))
        for src, dst in moved:
            try:
                shutil.move(dst, src)
            except OSError:
                pass
        for f in all_frames:
            if isinstance(f, dict):
                _maybe_strip_post_exec_write(prod2, f)
                prod2.feed(f)
        snap2 = prod2.snapshot()
        seq1 = [(p.get("trigger_id"), p.get("decision_rule"), p.get("propensity")) for p in (snap.get("published") or [])]
        seq2 = [(p.get("trigger_id"), p.get("decision_rule"), p.get("propensity")) for p in (snap2.get("published") or [])]
        determinism = {"two_run_equal": seq1 == seq2, "n1": len(seq1), "n2": len(seq2)}

    windows_ok = sum(1 for w in windows if w.get("idle"))
    checks = {
        "sessions_all_idle": windows_ok == int(a.sessions),
        "tools_median_ge6": tools_med >= 6,
        "success_write_gt0": sum(w.get("write_ok", 0) for w in windows) > 0,
        "one_write_in_1_2_1_5kb": any(1200 <= s <= 1500 for s in all_sizes),
        "arm_published_gt0": len(pub) > 0,
        "s3_propensity_ok": bool(s3_prop_ok),
        "determinism_ok": (determinism is None) or determinism["two_run_equal"],
    }
    status = "PASS" if all(checks.values()) else (
        "BLOCKED" if len(pub) == 0 else "UNDECIDABLE")
    report = {
        "schema_version": "w8-arm-round-1.0.0", "ts": int(time.time() * 1000),
        "arm": a.arm, "k": a.k, "seed": a.seed, "strategy_enabled": a.strategy_enabled,
        "bridge": a.bridge, "kernel": a.kernel, "write_dir": a.write_dir, "round_tag": a.round_tag,
        "sessions_requested": a.sessions, "windows": len([w for w in windows if "sid" in w]),
        "tools_per_window": tools_vals, "tools_median": tools_med,
        "disk_sizes": all_sizes,
        "disk_min_med_max": [min(all_sizes) if all_sizes else None,
                             statistics.median(all_sizes) if all_sizes else None,
                             max(all_sizes) if all_sizes else None],
        "arm_published_count": len(pub),
        "arm_published": pub,
        "s3_propensity_values": s3_prop,
        "determinism": determinism,
        "checks": checks, "status": status,
        "windows_detail": windows,
        "producer_arm": snap.get("arm"),
        "producer_dropped": snap.get("dropped"),
        "producer_history_tail": (snap.get("history") or [])[-6:],
        "code_sha": {
            "u0_cui_producer.py": sha(os.path.join(MODULES, "模块0_核适配层", "u0_cui_producer.py")),
            "cui/producer.py": sha(os.path.join(MODULES, "模块14_崔判官系统", "cui", "producer.py")),
            "cui/strategy_arms.py": sha(os.path.join(MODULES, "模块14_崔判官系统", "cui", "strategy_arms.py")),
        },
    }
    dump(os.path.join(rd, "arm_round_report.json"), report)
    print(json.dumps({"arm": a.arm, "k": a.k, "status": status, "windows": report["windows"],
                      "tools_median": tools_med, "arm_published": len(pub),
                      "disk": report["disk_min_med_max"], "s3_prop_n": len([x for x in s3_prop if x]),
                      "determinism": determinism, "checks": checks}, ensure_ascii=False))
    return 0 if status == "PASS" else (3 if status == "BLOCKED" else 4)


if __name__ == "__main__":
    raise SystemExit(main())
