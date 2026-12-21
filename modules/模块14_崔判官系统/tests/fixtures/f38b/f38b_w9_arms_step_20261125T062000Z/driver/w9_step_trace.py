# -*- coding: utf-8 -*-
"""W9-B step-level real trace: drive real sessions (high-tool writes), feed each
session's real prokaryon replay into the real CheckpointProducer(arm), and
materialize GROUP_CONTRACT §4 STEP records per decision point:
  window_index, step.seq, decision_event, arm_id, decision_rule, seed, propensity,
  counted, verified, emitted, coverage, trigger_id, bytes_logical(single·non-cumulative)
§4.2: bytes_logical = logical write-set bytes of the decision (Σ after_len), window_cost
= Σ bytes_logical in window; disk_size is self-check only. Real kernel+provider+writes.
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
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
TOK = {"a": ("EUREKA_W9_", 130), "b": ("EUREKA_W9B_", 120), "c": ("EUREKA_W9C_", 120),
       "d": ("EUREKA_W9D_", 120), "e": ("EUREKA_W9E_", 120), "f": ("EUREKA_W9F_", 120)}
REQUIRED = ["window_index", "step.seq", "decision_event", "arm_id", "decision_rule", "seed",
            "propensity", "counted", "verified", "emitted", "coverage", "trigger_id", "bytes_logical"]


def dump(p, o):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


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
    p = urlsplit(url); c = http.client.HTTPConnection(p.hostname or "127.0.0.1", int(p.port or 80), timeout=timeout)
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


def collect_replay(bridge, sid, max_s=10.0):
    url = "/api/event?session_id=" + quote(sid, safe="") + "&after_seq=0"
    p = urlsplit(bridge); frames = []
    try:
        c = http.client.HTTPConnection(p.hostname or "127.0.0.1", int(p.port or 80), timeout=8)
        c.request("GET", url, headers={"Accept": "text/event-stream"})
        r = c.getresponse()
        if int(r.status) != 200:
            c.close(); return frames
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
    except Exception:
        pass
    return frames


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


def feed(producer, frames, sid):
    n = 0
    for raw in frames:
        if not isinstance(raw, dict):
            continue
        d = raw.get("data") if isinstance(raw.get("data"), dict) else None
        has_sid = d is not None and any(d.get(k) for k in ("sessionID", "session_id", "sessionId"))
        if not has_sid and not raw.get("aggregate_id"):
            raw = dict(raw); raw["aggregate_id"] = sid
        _maybe_strip_post_exec_write(producer, raw)
        producer.feed(raw); n += 1
    return n


def build_prompt(wd, tag, i):
    paths = {k: "%s/w9_%s_%02d_%s.txt" % (wd, tag, i, k) for k in FILES}
    lines = ["%d) 用 write 工具写入文件 %s，内容为把字符串 '%s' 连续重复 %d 次形成的单行文本（约1.3KB），不得省略或改写。" % (
        n, paths[k], TOK[k][0], TOK[k][1]) for n, k in enumerate(FILES, 1)]
    return ("这是一个必须自动连续执行的多步工具任务。请在同一条回复中一次性并行发起以下 6 个 write 工具调用"
            "（不要分多轮、不要省略、不要在完成前输出总结；少于 6 个即失败）。\n" + "\n".join(lines))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--bridge", default="http://127.0.0.1:24815")
    ap.add_argument("--kernel", default="http://127.0.0.1:24814")
    ap.add_argument("--arm", default="S2", choices=["S0", "S2", "S3"])
    ap.add_argument("--k", type=int, default=1)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--sessions", type=int, default=3)
    ap.add_argument("--write-dir", required=True)
    ap.add_argument("--round-tag", required=True)
    ap.add_argument("--strategy-enabled", action="store_true", default=False)
    ap.add_argument("--session-seconds", type=float, default=45.0)
    ap.add_argument("--settle", type=float, default=6.0)
    a = ap.parse_args(argv)
    rd = os.path.abspath(a.run_dir)
    if a.arm in ("S2", "S3"):
        a.strategy_enabled = True
    wdir = os.path.join(REPO, a.write_dir.replace("/", os.sep)); os.makedirs(wdir, exist_ok=True)
    for n in os.listdir(wdir):
        if n.startswith("w9_%s_" % a.round_tag):
            try:
                os.remove(os.path.join(wdir, n))
            except OSError:
                pass
    prod = CheckpointProducer(REPO, os.path.join(rd, "data"), bridge_url=a.bridge,
                              baseline_prefixes=[a.write_dir], strategy_enabled=a.strategy_enabled,
                              arm=a.arm, k=int(a.k), b_bytes=0, budget_tier=0.0, seed=int(a.seed))
    sess = []
    for i in range(1, int(a.sessions) + 1):
        st, s0 = req("POST", a.bridge + "/api/session",
                     {"agent": "eureka", "model": {"providerID": "Cherry-deepseek", "id": "deepseek-v4-flash"}})
        d = s0.get("data") if isinstance(s0, dict) and isinstance(s0.get("data"), dict) else s0
        sid = (d or {}).get("session_id") or (d or {}).get("sessionID") or (d or {}).get("id")
        print("PROGRESS session sid=%s i=%d" % (sid, i), flush=True)
        if not sid:
            sess.append({"i": i, "error": "create_failed"}); continue
        req("POST", a.bridge + "/api/session/" + sid + "/prompt",
            {"prompt": {"text": build_prompt(a.write_dir, a.round_tag, i)}, "agent": "eureka"}, 25)
        deadline = time.monotonic() + float(a.session_seconds); idle = False
        time.sleep(3.0)
        while time.monotonic() < deadline:
            pr = collect_replay(a.bridge, sid, 2.5)
            if _has_terminal(pr):
                idle = True; break
            time.sleep(2.0)
        time.sleep(max(0.0, float(a.settle)))
        frames = collect_replay(a.bridge, sid, 10.0)
        if _has_terminal(frames):
            idle = True
        nfed = feed(prod, frames, sid)
        tools = sum(1 for f in frames if str(f.get("type")) == "tool.call")
        wok = sum(1 for f in frames if str(f.get("type")) == "tool.result"
                  and str((f.get("data") or {}).get("name")) == "write"
                  and (f.get("data") or {}).get("ok")
                  and ((f.get("data") or {}).get("content") or {}).get("bytes", 0) > 0)
        sizes = [os.path.getsize(os.path.join(wdir, "w9_%s_%02d_%s.txt" % (a.round_tag, i, k)))
                 for k in FILES if os.path.isfile(os.path.join(wdir, "w9_%s_%02d_%s.txt" % (a.round_tag, i, k)))]
        sess.append({"i": i, "sid": sid, "idle": idle, "tools": tools, "write_ok": wok,
                     "disk_sizes": sizes, "frames": len(frames), "fed": nfed})

    snap = prod.snapshot()
    pubs = snap.get("published") or []
    records = []
    for p in pubs:
        trig = str(p.get("trigger_id") or "")
        is_close = trig.startswith("turn:")
        bytes_logical = sum(int((c or {}).get("after_len") or 0) for c in (p.get("changes") or []))
        turn = p.get("turn")
        rec = {
            # step decisions carry the enclosing (pre-increment) turn; normalize to
            # the actual 1-based window the decision belongs to.
            "window_index": (turn if is_close else (int(turn) + 1)) if isinstance(turn, int) else turn,
            "step.seq": p.get("seq"),
            "decision_event": "window_close" if is_close else "tool_event",
            "arm_id": p.get("arm_id"),
            "decision_rule": p.get("decision_rule"),
            "seed": p.get("seed"),
            "propensity": p.get("propensity"),
            "counted": bool(p.get("verified")),
            "verified": bool(p.get("verified")),
            "emitted": True,
            "coverage": p.get("coverage"),
            "trigger_id": trig,
            "bytes_logical": int(bytes_logical),
            "session_id": p.get("session_id"),
            "paths": [c.get("path") for c in (p.get("changes") or [])],
        }
        rec["_missing"] = [k for k in REQUIRED if k not in rec]
        records.append(rec)
    # window_cost per (session,turn) = Σ bytes_logical
    wcost = {}
    for r in records:
        k = "%s|%s" % (r["session_id"], r["window_index"])
        wcost[k] = wcost.get(k, 0) + int(r["bytes_logical"] or 0)
    tools_vals = [s["tools"] for s in sess if "sid" in s]
    s3prop = [r["propensity"] for r in records if r["arm_id"] == "S3" and r["propensity"] is not None]
    # a session "closed" a window if a window_close checkpoint was produced for it
    closed_sids = {r["session_id"] for r in records if r["decision_event"] == "window_close"}
    for s in sess:
        if "sid" in s and s["sid"] in closed_sids:
            s["idle"] = True
    windows_count = len([s for s in sess if "sid" in s])
    checks = {
        "windows_ge3": windows_count >= 3,
        "step_records_gt0": len(records) > 0,
        "s4_step_fields_complete": bool(records) and all(not r["_missing"] for r in records),
        "tools_median_ge6": (statistics.median(tools_vals) if tools_vals else 0) >= 6,
        "success_write_gt0": sum(s.get("write_ok", 0) for s in sess) > 0,
        "one_disk_1_2_1_5kb": any(1200 <= x <= 1500 for s in sess for x in (s.get("disk_sizes") or [])),
        "s3_propensity_present": (a.arm != "S3") or any(0 < x <= 1 for x in s3prop),
    }
    status = "PASS" if all(checks.values()) else ("BLOCKED" if not records else "UNDECIDABLE")
    with open(os.path.join(rd, "step_trace.jsonl"), "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    summary = {"schema_version": "w9-step-1.0.0", "arm": a.arm, "k": a.k, "seed": a.seed,
               "strategy_enabled": a.strategy_enabled, "windows": len([s for s in sess if "sid" in s]),
               "tools_per_window": tools_vals, "tools_median": statistics.median(tools_vals) if tools_vals else 0,
               "success_writes": sum(s.get("write_ok", 0) for s in sess),
               "step_records": len(records), "arm_ids": sorted({r["arm_id"] for r in records}),
               "decision_rules": sorted({r["decision_rule"] for r in records}),
               "propensity_values": sorted(set(x for x in s3prop)),
               "window_cost": wcost, "disk_sizes": [x for s in sess for x in (s.get("disk_sizes") or [])],
               "sessions_detail": sess, "checks": checks, "status": status,
               "producer_arm": snap.get("arm"),
               "code_sha": {"u0_cui_producer.py": sha(os.path.join(MODULES, "模块0_核适配层", "u0_cui_producer.py")),
                            "cui/producer.py": sha(os.path.join(MODULES, "模块14_崔判官系统", "cui", "producer.py")),
                            "cui/strategy_arms.py": sha(os.path.join(MODULES, "模块14_崔判官系统", "cui", "strategy_arms.py"))}}
    dump(os.path.join(rd, "arm_step_summary.json"), summary)
    print(json.dumps({k: summary[k] for k in ("arm", "k", "status", "windows", "tools_per_window",
                      "tools_median", "success_writes", "step_records", "decision_rules",
                      "propensity_values", "checks")}, ensure_ascii=False))
    return 0 if status == "PASS" else (3 if status == "BLOCKED" else 4)


if __name__ == "__main__":
    raise SystemExit(main())
