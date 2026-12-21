#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交付2：subagent(task) 往返分段实测（只读；不改产品代码）。

发强制触发 task 工具的 prompt，n>=3 轮。父会话订阅 live SSE；child 事件从 truth DB 读。
分段（相对 t_send，epoch ms）：
  child_created      = child session.created.appended - t_send   (DB, 真相)
  child_first_token  = child 首条 part.* appended - child session.created.appended (DB)
  child_terminal     = child session.terminal.appended - t_send (DB)
  parent_recover     = 父第2条 message.assistant.appended - child terminal (DB) 或 - tool.result
  parent_turn2_recv  = 客户端首见父第2条 message.assistant (SSE)
child 可见延迟（0.5s discovery 节流）：
  db_created_epoch -> 轮询 GET /session 列表里首次出现 child sid 的 wall epoch（差）
约束：单 run <=120s；avail>=6144；密钥不打印。
"""
import argparse, ctypes, json, os, sqlite3, threading, time
import requests

DEFAULT_BASE = "http://127.0.0.1:23336"
DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
MODEL = "deepseek-flash"; PROVIDER = "Cherry-deepseek"
STREAM_TYPES = ("part.text", "part.text.started", "part.text.delta",
                "part.reasoning", "part.reasoning.started", "part.reasoning.delta")
PROMPT = "请使用 task 工具（subagent_type=general）让一个子代理计算 1+1 等于几，等它返回结果后，你只回复它给出的数字。"


def ems():
    return time.time() * 1000.0


def avail_mb():
    class M(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = M(); m.dwLength = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return int(m.ullAvailPhys // (1024 * 1024))


def pct(v, p):
    s = sorted(x for x in v if isinstance(x, (int, float)))
    if not s:
        return None
    if len(s) == 1:
        return float(s[0])
    k = (len(s) - 1) * p / 100.0
    f = int(k); c = min(f + 1, len(s) - 1)
    return float(s[f]) if f == c else float(s[f] + (s[c] - s[f]) * (k - f))


def stats(v):
    s = [x for x in v if isinstance(x, (int, float))]
    if not s:
        return {"n": 0}
    import statistics
    return {"n": len(s), "mean": round(statistics.fmean(s), 1),
            "p50": round(pct(s, 50), 1), "p95": round(pct(s, 95), 1),
            "min": round(min(s), 1), "max": round(max(s), 1)}


def sid_of(p):
    if not isinstance(p, dict):
        return None
    for k in ("session_id", "id"):
        if isinstance(p.get(k), str):
            return p[k]
    d = p.get("data") or {}
    for k in ("session_id", "id"):
        if isinstance(d.get(k), str):
            return d[k]
    return None


def db_events(sid, types=None):
    c = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)
    try:
        q = "SELECT type, seq, appended_at_ms, data FROM event WHERE aggregate_id=? ORDER BY seq"
        return [[r[0], r[1], r[2], r[3]] for r in c.execute(q, (sid,))]
    finally:
        c.close()


def db_find_child(parent_sid):
    c = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)
    try:
        for r in c.execute("SELECT aggregate_id, appended_at_ms, data FROM event "
                           "WHERE type='session.created' ORDER BY seq DESC LIMIT 400"):
            try:
                d = json.loads(r[2] or "{}")
            except Exception:  # noqa: BLE001
                d = {}
            if str(d.get("parentID") or "") == parent_sid and r[0] != parent_sid:
                return r[0], int(r[1]), d
    finally:
        c.close()
    return None, None, None


class Reader(threading.Thread):
    def __init__(self, base, sid, deadline):
        super().__init__(daemon=True)
        self.base = base; self.sid = sid; self.deadline = deadline
        self.frames = []; self.lock = threading.Lock(); self.done = threading.Event()

    def run(self):
        url = "%s/api/event?session_id=%s&after_seq=-1" % (self.base, self.sid)
        cur = {}
        try:
            r = requests.get(url, stream=True, timeout=(8, 30))
            for raw in r.iter_lines(decode_unicode=False):
                if time.monotonic() > self.deadline:
                    break
                if raw is None:
                    continue
                line = raw.decode("utf-8", "replace").rstrip("\r")
                if line == "":
                    if cur:
                        recv = ems()
                        try:
                            row = json.loads(cur.get("data") or "{}")
                        except Exception:  # noqa: BLE001
                            row = {}
                        d = row.get("data") or {}
                        fr = {"type": cur.get("type"), "seq": row.get("seq"),
                              "appended_at_ms": row.get("appended_at_ms"), "recv_epoch_ms": round(recv, 1)}
                        if cur.get("type") == "tool.call":
                            fr["tool_name"] = d.get("name")
                        if cur.get("type") == "tool.result":
                            fr["tool_name"] = d.get("name"); fr["ok"] = d.get("ok")
                            cc = d.get("content")
                            if isinstance(cc, dict):
                                fr["child_session_id"] = cc.get("child_session_id")
                        if cur.get("type") == "message.assistant":
                            fr["ttft_ms"] = d.get("ttft_ms")
                        with self.lock:
                            self.frames.append(fr)
                        if fr.get("type") == "session.terminal":
                            self.done.set(); break
                    cur = {}
                    continue
                if line.startswith("event:"):
                    cur["type"] = line[6:].strip()
                elif line.startswith("data:"):
                    cur["data"] = cur.get("data", "") + line[5:].strip()
            r.close()
        except Exception as e:  # noqa: BLE001
            with self.lock:
                self.frames.append({"_err": repr(e)})
        finally:
            self.done.set()


def list_session_ids(base):
    try:
        r = requests.get(base + "/session?limit=200", timeout=(4, 6))
        j = r.json()
        return {row.get("session_id") for row in (j.get("sessions") or []) if isinstance(row, dict)}
    except Exception:  # noqa: BLE001
        return set()


class VisibilityPoller(threading.Thread):
    """轮询 /session 列表，记录 child sid 首次可见的 wall epoch（检验 0.5s discovery 节流）。"""
    def __init__(self, base, parent_sid, deadline):
        super().__init__(daemon=True)
        self.base = base; self.parent_sid = parent_sid; self.deadline = deadline
        self.first_seen = {}   # sid -> wall epoch ms
        self.samples = 0
        self.done = threading.Event()

    def run(self):
        while time.monotonic() < self.deadline and not self.done.is_set():
            ids = list_session_ids(self.base)
            now = ems()
            for sid in ids:
                if sid and sid != self.parent_sid and sid not in self.first_seen:
                    self.first_seen[sid] = now
            self.samples += 1
            time.sleep(0.03)


def one_round(base, prompt, deadline):
    rec = {}
    cr = requests.post(base + "/session", json={"agent": "eureka",
                       "model": {"provider": PROVIDER, "model_id": MODEL},
                       "title": "leafT_subagent"}, timeout=(8, 20))
    sid = sid_of(cr.json()); rec["parent_sid"] = sid
    if not sid:
        rec["error"] = "no_sid"; return rec
    reader = Reader(base, sid, deadline); reader.start()
    vis = VisibilityPoller(base, sid, deadline); vis.start()
    time.sleep(0.15)
    t_send = ems(); rec["t_send_epoch_ms"] = round(t_send, 1)
    pr = requests.post(base + "/session/%s/prompt" % sid, json={"text": prompt}, timeout=(8, 30))
    rec["prompt_status"] = pr.status_code
    if pr.status_code >= 400:
        rec["error"] = "prompt_http_%d" % pr.status_code
        reader.done.wait(timeout=5); return rec
    dl = min(deadline, time.monotonic() + 108)
    while time.monotonic() < dl:
        if reader.done.is_set():
            break
        try:
            st = requests.get(base + "/session/" + sid, timeout=(5, 8)).json().get("state")
            if st == "terminal":
                time.sleep(0.4); break
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.1)
    reader.done.wait(timeout=2.0)
    vis.done.set(); vis.join(timeout=1.0)
    with reader.lock:
        frames = sorted(reader.frames, key=lambda f: (f.get("seq") if isinstance(f.get("seq"), int) else 1 << 60))
    rec["n_frames"] = len(frames)
    rec["frame_types"] = [f.get("type") for f in frames]
    rec["frames"] = [{k: f.get(k) for k in ("type", "seq", "appended_at_ms", "recv_epoch_ms",
                                            "tool_name", "ok", "child_session_id", "ttft_ms")} for f in frames]

    def rel(fr):
        a = fr.get("appended_at_ms")
        return round(a - t_send, 1) if isinstance(a, (int, float)) else None

    assistants = [f for f in frames if f.get("type") == "message.assistant"]
    toolcalls = [f for f in frames if f.get("type") == "tool.call"]
    toolresults = [f for f in frames if f.get("type") == "tool.result"]
    a1 = assistants[0] if assistants else None
    a2 = assistants[1] if len(assistants) > 1 else None
    tc = toolcalls[0] if toolcalls else None
    tr = toolresults[0] if toolresults else None
    rec["parent_turn1_assistant"] = rel(a1) if a1 else None
    rec["parent_tool_call"] = rel(tc) if tc else None
    rec["parent_tool_call_name"] = tc.get("tool_name") if tc else None
    if tc:
        rec["parent_tool_call_delivery"] = round(tc["recv_epoch_ms"] - tc["appended_at_ms"], 1) if isinstance(tc.get("appended_at_ms"), (int, float)) else None
    rec["parent_tool_result"] = rel(tr) if tr else None
    if tr:
        rec["parent_tool_result_delivery"] = round(tr["recv_epoch_ms"] - tr["appended_at_ms"], 1) if isinstance(tr.get("appended_at_ms"), (int, float)) else None
        rec["parent_tool_result_ok"] = tr.get("ok")
    rec["parent_turn2_assistant"] = rel(a2) if a2 else None
    if a2:
        rec["parent_turn2_delivery"] = round(a2["recv_epoch_ms"] - a2["appended_at_ms"], 1) if isinstance(a2.get("appended_at_ms"), (int, float)) else None

    # 从 DB 找 child 并分段
    child_sid = tr.get("child_session_id") if tr else None
    if not child_sid:
        child_sid, _, _ = db_find_child(sid)
    rec["child_sid"] = child_sid
    if child_sid:
        evs = db_events(child_sid)
        created = next((e for e in evs if e[0] == "session.created"), None)
        first_part = next((e for e in evs if e[0] in STREAM_TYPES and isinstance(e[2], int)), None)
        child_term = next((e for e in evs if e[0] == "session.terminal"), None)
        child_assist = [e for e in evs if e[0] == "message.assistant"]
        if created:
            rec["child_created_rel"] = round(created[2] - t_send, 1)
        if created and first_part:
            rec["child_first_token_rel"] = round(first_part[2] - created[2], 1)
            rec["child_first_token_from_send"] = round(first_part[2] - t_send, 1)
        if created and child_term:
            rec["child_run_rel"] = round(child_term[2] - created[2], 1)
        if child_term:
            rec["child_terminal_rel"] = round(child_term[2] - t_send, 1)
            rec["child_terminal_reason"] = json.loads(child_term[3]).get("reason") if child_term[3] else None
        # parent 恢复 = 父第2条 assistant.appended - child terminal.appended
        if child_term and a2 and isinstance(a2.get("appended_at_ms"), (int, float)):
            rec["parent_recover_from_child_term"] = round(a2["appended_at_ms"] - child_term[2], 1)
        if a2 and tr and isinstance(a2.get("appended_at_ms"), (int, float)) and isinstance(tr.get("appended_at_ms"), (int, float)):
            rec["parent_recover_from_toolresult"] = round(a2["appended_at_ms"] - tr["appended_at_ms"], 1)
        # child 可见延迟（列表首次可见 wall - child created appended）
        seen_epoch = vis.first_seen.get(child_sid)
        if seen_epoch and created:
            rec["child_visible_lag_ms"] = round(seen_epoch - created[2], 1)
        rec["vis_samples"] = vis.samples
    rec["all_seen_sids"] = list(vis.first_seen.keys())
    return rec


def run(args):
    t0 = time.monotonic(); deadline = t0 + args.deadline_s
    rows = []
    for i in range(args.n):
        if time.monotonic() > deadline:
            rows.append({"i": i, "aborted": "deadline"}); break
        if avail_mb() < 6144:
            rows.append({"i": i, "aborted": "avail<6144"}); break
        try:
            rec = one_round(args.base, args.prompt, deadline)
        except Exception as e:  # noqa: BLE001
            rec = {"error": repr(e)}
        rec["i"] = i; rows.append(rec)
        print("[sub %d] child_created=%s child_tok=%s child_term=%s recover=%s vis_lag=%s t2=%s err=%s"
              % (i, rec.get("child_created_rel"), rec.get("child_first_token_rel"),
                 rec.get("child_terminal_rel"), rec.get("parent_recover_from_child_term"),
                 rec.get("child_visible_lag_ms"), rec.get("parent_turn2_assistant"), rec.get("error")), flush=True)

    def col(k):
        return [r.get(k) for r in rows]
    summary = {k: stats(col(k)) for k in (
        "child_created_rel", "child_first_token_rel", "child_first_token_from_send",
        "child_run_rel", "child_terminal_rel", "parent_recover_from_child_term",
        "parent_recover_from_toolresult", "child_visible_lag_ms",
        "parent_turn2_assistant", "parent_turn2_delivery", "parent_tool_call_delivery",
        "parent_tool_result_delivery")}
    summary["n"] = len(rows)
    summary["task_called"] = sum(1 for r in rows if r.get("parent_tool_call_name") == "task")
    out = {"base": args.base, "prompt": args.prompt, "avail_mb_start": avail_mb(),
           "rows": rows, "summary": summary}
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("WROTE " + args.out)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--prompt", default=PROMPT)
    ap.add_argument("--deadline-s", type=float, default=118.0)
    ap.add_argument("--out", required=True)
    run(ap.parse_args())


if __name__ == "__main__":
    main()
