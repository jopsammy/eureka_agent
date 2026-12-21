# -*- coding: utf-8 -*-
"""W13-BC driver: read-only turn hardening + raw replay + window-continuity check.

Planned turns = ['W','R','W','W'] (write, read-only(hardened, <=1 retry), write, write).
Saves raw_replay/<case>.jsonl. Verifies (a) read-only turn write_ok==0, (b) window
continuity: producer turn_counter == replay-derived expected advances (I2/I5).
Emits step_trace.jsonl (window_index per turn, bytes_logical single) + arm_step_summary.json.
"""
from __future__ import annotations
import argparse, hashlib, http.client, json, os, sys, time
from urllib.parse import quote, urlsplit
REPO = r"D:\eureka_agent"; MODULES = os.path.join(REPO, "modules")
if MODULES not in sys.path: sys.path.insert(0, MODULES)
from 模块14_崔判官系统.cui.producer import CheckpointProducer  # noqa
from 模块0_核适配层.u0_cui_producer import _maybe_strip_post_exec_write  # noqa
FILES = "abcdef"
TOK = {"a": ("EUREKA_W13B_", 128), "b": ("EUREKA_W13BB_", 120), "c": ("EUREKA_W13BC_", 120),
       "d": ("EUREKA_W13BD_", 120), "e": ("EUREKA_W13BE_", 120), "f": ("EUREKA_W13BF_", 120)}
REQ = ["window_index","step.seq","decision_event","arm_id","decision_rule","seed","propensity","counted","verified","emitted","coverage","trigger_id","bytes_logical"]
PLAN = ["W","R","W","W"]


def dump(p, o):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def sha(p):
    try:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
        return "sha256:" + h.hexdigest()
    except Exception as e: return "ERR:%s" % e


def req(m, u, b=None, t=20):
    p = urlsplit(u); c = http.client.HTTPConnection(p.hostname or "127.0.0.1", int(p.port or 80), timeout=t)
    path = p.path or "/"; path += ("?" + p.query) if p.query else ""
    pl = json.dumps(b).encode() if b is not None else None; h = {"Accept": "application/json"}
    if pl: h["Content-Type"] = "application/json"
    c.request(m, path, body=pl, headers=h); r = c.getresponse(); raw = r.read(); c.close()
    try: return r.status, json.loads(raw)
    except Exception: return r.status, raw[:200]


def rp(bridge, sid, max_s=8.0):
    url = "/api/event?session_id=" + quote(sid, safe="") + "&after_seq=0"; p = urlsplit(bridge); fr = []
    try:
        c = http.client.HTTPConnection(p.hostname or "127.0.0.1", int(p.port or 80), timeout=8)
        c.request("GET", url, headers={"Accept": "text/event-stream"}); r = c.getresponse()
        if int(r.status) != 200: c.close(); return fr
        buf = []; t0 = time.monotonic()
        while time.monotonic() - t0 < max_s:
            try: line = r.fp.readline()
            except Exception: break
            if not line: break
            s = line.decode("utf-8", "replace").rstrip("\r\n")
            if s == "":
                if buf:
                    try: fr.append(json.loads("\n".join(buf)))
                    except Exception: pass
                    buf = []
                continue
            if s.startswith("data:"): buf.append(s[5:].lstrip())
        if buf:
            try: fr.append(json.loads("\n".join(buf)))
            except Exception: pass
        c.close()
    except Exception: pass
    return fr


def isb(f):
    t = str(f.get("type"))
    if t in ("session.idle", "session.terminal"): return True
    if t == "session.status":
        d = f.get("data") or {}
        if str(d.get("status") or d.get("state") or "") in ("idle", "terminal"): return True
    return False


def nb(fr): return sum(1 for f in fr if isb(f))


def write_count(fr):
    n = 0
    for f in fr:
        if str(f.get("type")) == "tool.result":
            d = f.get("data") or {}
            if str(d.get("name")) in ("write", "edit") and d.get("ok") is not False and not d.get("error_code"): n += 1
        elif str(f.get("type")) == "tool.call":
            d = f.get("data") or {}
            if str(d.get("name")) in ("write", "edit") and False: pass
    return n


def bash_count(fr):
    return sum(1 for f in fr if str(f.get("type")) == "tool.call" and str((f.get("data") or {}).get("name")) == "bash")


def feed(prod, fr, sid):
    for raw in fr:
        if not isinstance(raw, dict): continue
        d = raw.get("data") if isinstance(raw.get("data"), dict) else None
        hs = d is not None and any(d.get(k) for k in ("sessionID", "session_id", "sessionId"))
        if not hs and not raw.get("aggregate_id"): raw = dict(raw); raw["aggregate_id"] = sid
        _maybe_strip_post_exec_write(prod, raw); prod.feed(raw)


def wprompt(wd, tag, t):
    paths = {k: "%s/w13b_%s_t%d_%s.txt" % (wd, tag, t, k) for k in FILES}
    lines = ["%d) write 工具写文件 %s（把 '%s' 重复 %d 次，约1.3KB）" % (n, paths[k], TOK[k][0], TOK[k][1]) for n, k in enumerate(FILES, 1)]
    return ("第%d轮：本条回复内一次性并行发起 6 个 write（新文件 _t%d_*；少于6失败）：\n" % (t, t)) + "\n".join(lines)


def rprompt(wd, tag, attempt):
    reads = ["%d) read 工具读取 %s/w13b_%s_t1_%s.txt" % (n, wd, tag, k) for n, k in enumerate(FILES, 1)]
    return ("第2轮（读-only 硬化，attempt=%d）：本条回复内**只**并行发起 6 个 read 工具调用读取下列文件；"
            "**严禁调用任何 write / edit / bash / 其他工具，不得创建、修改、写入任何文件**：\n" % attempt) + "\n".join(reads)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True); ap.add_argument("--case", required=True)
    ap.add_argument("--bridge", default="http://127.0.0.1:24815"); ap.add_argument("--kernel", default="http://127.0.0.1:24814")
    ap.add_argument("--arm", default="S2", choices=["S0", "S2", "S3"]); ap.add_argument("--k", type=int, default=1)
    ap.add_argument("--seed", type=int, default=7); ap.add_argument("--write-dir", required=True)
    ap.add_argument("--round-tag", required=True); ap.add_argument("--strategy-enabled", action="store_true", default=False)
    ap.add_argument("--max-ro-attempts", type=int, default=2)
    a = ap.parse_args(argv); rd = os.path.abspath(rd_path(a.run_dir))
    if a.arm in ("S2", "S3"): a.strategy_enabled = True
    wd = os.path.join(REPO, a.write_dir.replace("/", os.sep)); os.makedirs(wd, exist_ok=True)
    for n in os.listdir(wd):
        if n.startswith("w13b_%s_" % a.round_tag):
            try: os.remove(os.path.join(wd, n))
            except OSError: pass
    prod = CheckpointProducer(REPO, os.path.join(rd, "data"), bridge_url=a.bridge, baseline_prefixes=[a.write_dir],
        strategy_enabled=a.strategy_enabled, arm=a.arm, k=int(a.k), b_bytes=0, budget_tier=0.0, seed=int(a.seed))
    st, s0 = req("POST", a.bridge + "/api/session", {"agent": "eureka", "model": {"providerID": "Cherry-deepseek", "id": "deepseek-v4-flash"}})
    d = s0.get("data") if isinstance(s0, dict) and isinstance(s0.get("data"), dict) else s0
    sid = (d or {}).get("session_id") or (d or {}).get("sessionID") or (d or {}).get("id")
    print("PROGRESS sid", sid, flush=True)
    prev = nb(rp(a.bridge, sid, 2.5)); turn_info = []
    ro_ok = ro_retry = ro_unavail = 0
    for t, typ in enumerate(PLAN, 1):
        if typ == "W":
            text = wprompt(a.write_dir, a.round_tag, t); attempts = 1; ro_ok_this = True
            req("POST", a.bridge + "/api/session/" + sid + "/prompt", {"prompt": {"text": text}, "agent": "eureka"}, 25)
            t0 = time.monotonic(); time.sleep(8.0)
            while time.monotonic() - t0 < 50:
                n = nb(rp(a.bridge, sid, 1.8))
                if n > prev and time.monotonic() - t0 >= 12: prev = n; break
                time.sleep(1.2)
            fr = rp(a.bridge, sid, 2.5); wnow = write_count(fr); rnow = sum(1 for f in fr if str(f.get("type")) == "tool.result" and str((f.get("data") or {}).get("name")) == "read")
            turn_info.append({"turn": t, "type": "W", "attempts": 1, "writes_so_far": wnow, "reads_so_far": rnow, "read_only_ok": True})
            print("PROGRESS turn", t, "W writes", wnow, "reads", rnow, flush=True)
        else:  # R (read-only hardened)
            attempts = 0; ro_ok_this = False; wbase = write_count(rp(a.bridge, sid, 2.0)); bbase = bash_count(rp(a.bridge, sid, 2.0))
            while attempts < a.max_ro_attempts and not ro_ok_this:
                attempts += 1
                req("POST", a.bridge + "/api/session/" + sid + "/prompt", {"prompt": {"text": rprompt(a.write_dir, a.round_tag, attempts)}, "agent": "eureka"}, 25)
                t0 = time.monotonic(); time.sleep(8.0)
                while time.monotonic() - t0 < 50:
                    n = nb(rp(a.bridge, sid, 1.8))
                    if n > prev and time.monotonic() - t0 >= 12: prev = n; break
                    time.sleep(1.2)
                fr = rp(a.bridge, sid, 2.5)
                dw = write_count(fr) - wbase; db = bash_count(fr) - bbase; dr = sum(1 for f in fr if str(f.get("type")) == "tool.result" and str((f.get("data") or {}).get("name")) == "read")
                if dw == 0 and db == 0 and dr > 0:
                    ro_ok_this = True
                wbase = write_count(fr); bbase = bash_count(fr)
                print("PROGRESS turn", t, "R attempt", attempts, "delta_writes", dw, "reads", dr, "ok", ro_ok_this, flush=True)
            if ro_ok_this:
                ro_ok += 1
                if attempts > 1: ro_retry += 1
            else:
                ro_unavail += 1
            turn_info.append({"turn": t, "type": "R", "attempts": attempts, "read_only_ok": ro_ok_this,
                              "note": "" if ro_ok_this else "unavailable_for_read_only"})
    time.sleep(1.0)
    full = rp(a.bridge, sid, 12.0)
    # save raw replay
    rr = os.path.abspath(os.path.join(a.run_dir, "raw_replay", a.case + ".jsonl"))
    os.makedirs(os.path.dirname(rr), exist_ok=True)
    with open(rr, "w", encoding="utf-8") as fh:
        for f in full: fh.write(json.dumps(f, ensure_ascii=False) + "\n")
    # producer feed + continuity from replay
    feed(prod, full, sid); snap = prod.snapshot(); pubs = snap.get("published") or []
    counter = int(prod._sessions[sid].turn_counter) if sid in prod._sessions else 0
    # expected advances from replay (I2/I5 spec replication)
    act = False; expected = 0; bounds = 0
    for f in full:
        t = str(f.get("type")); d = f.get("data") or {}
        if t == "tool.call" or t == "tool.result": act = True
        elif isb(f):
            bounds += 1
            if act: expected += 1
            act = False
    recs = []
    for p in pubs:
        trig = str(p.get("trigger_id") or ""); isc = trig.startswith("turn:"); turn = p.get("turn")
        bl = sum(int((c or {}).get("after_len") or 0) for c in (p.get("changes") or []))
        recs.append({"window_index": (turn if isc else (int(turn) + 1)) if isinstance(turn, int) else turn,
                     "step.seq": p.get("seq"), "decision_event": "window_close" if isc else "tool_event",
                     "arm_id": p.get("arm_id"), "decision_rule": p.get("decision_rule"), "seed": p.get("seed"),
                     "propensity": p.get("propensity"), "counted": bool(p.get("verified")), "verified": bool(p.get("verified")),
                     "emitted": True, "coverage": p.get("coverage"), "trigger_id": trig, "bytes_logical": int(bl),
                     "session_id": p.get("session_id")})
    with open(os.path.join(rd, "step_trace.jsonl"), "w", encoding="utf-8") as fh:
        for r in recs: fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    step_wi = sorted({int(r["window_index"]) for r in recs if r["decision_event"] == "tool_event" and isinstance(r["window_index"], int)})
    contiguous = (counter == expected) and all(1 <= w <= counter for w in step_wi)
    summary = {"schema_version": "w13bc-1.0.0", "arm": a.arm, "k": a.k, "seed": a.seed, "sid": sid,
               "turns": len(turn_info), "boundaries": bounds, "expected_advances": expected,
               "producer_turn_counter": counter, "window_contiguous": bool(contiguous),
               "step_window_set": step_wi, "disaster_trials": sum(1 for r in recs if r["decision_event"] == "tool_event"),
               "step_records": len(recs), "decision_rules": sorted({r["decision_rule"] for r in recs}),
               "propensity_values": sorted({r["propensity"] for r in recs if r["arm_id"] == "S3" and r["propensity"] is not None}),
               "read_only": {"ok": ro_ok, "retried": ro_retry, "unavailable": ro_unavail, "max_attempts": a.max_ro_attempts},
               "turn_info": turn_info, "raw_replay": os.path.relpath(rr, rd),
               "code_sha": {"producer.py": sha(os.path.join(MODULES, "模块14_崔判官系统", "cui", "producer.py"))}}
    dump(os.path.join(rd, "arm_step_summary.json"), summary)
    print(json.dumps({"case": a.case, "arm": a.arm, "k": a.k, "contiguous": contiguous, "counter": counter,
                      "expected": expected, "bounds": bounds, "step_wi": step_wi, "ro_ok": ro_ok, "ro_retried": ro_retry,
                      "ro_unavail": ro_unavail}, ensure_ascii=False))
    return 0


def rd_path(p):
    return os.path.abspath(p)


if __name__ == "__main__":
    raise SystemExit(main())
