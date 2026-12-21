#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Leaf-T 只读测量探针：核 23336 上的 工具往返 / subagent 往返 / P0 回归。
不改产品代码。证据落 wave2/leafT/<run>/。

时间源：
  - 服务端 appended_at_ms（DB truth / SSE row 内嵌，epoch ms 同时钟）
  - 客户端接收 epoch（SSE iter_lines 帧到达时 time.time()*1000）
分段全部在「回合结束后」用 DB truth（完整、权威）计算；
delivery lag = 客户端首见 epoch - appended_at_ms（按 event_id join）。
"""
import argparse, ctypes, glob, json, os, sqlite3, statistics, threading, time
from datetime import datetime
import requests

CORE = "http://127.0.0.1:23336"
BRIDGE = "http://127.0.0.1:8770"
MODEL = "deepseek-flash"
PROVIDER = "Cherry-deepseek"
DB = glob.glob(r"D:\eureka_agent\modules\*\data\truth_eureka.db")[0]

PROMPT_TOOL_FAST = ("请使用 bash 工具执行命令：echo hi 。"
                    "命令执行完成后，只回复两个字母 ok，不要其它内容。")
PROMPT_TOOL_SLOW = ("请使用 bash 工具原样执行命令：ping -n 3 127.0.0.1 。"
                    "命令执行完成后，只回复两个字母 ok，不要其它内容。")
PROMPT_SUBAGENT = ("请使用 task 工具（subagent_type=general）创建一个子任务，"
                   "让子代理回答『1+1 等于几』只返回数字，然后你把子代理的结果汇总后只回复 ok。")
PROMPT_LONG = "请用大约150个字，简明介绍光合作用的原理与两个阶段。"

TEXT_KINDS = ("part.text", "part.text.started", "part.text.delta", "part.text.ended")
REASON_KINDS = ("part.reasoning", "part.reasoning.started", "part.reasoning.delta", "part.reasoning.ended")


def epoch_ms():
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
    s = sorted(v)
    if not s:
        return None
    if len(s) == 1:
        return float(s[0])
    k = (len(s) - 1) * p / 100.0
    f = int(k); c = min(f + 1, len(s) - 1)
    return float(s[f]) if f == c else float(s[f] + (s[c] - s[f]) * (k - f))


def stats(vals):
    v = [x for x in vals if isinstance(x, (int, float))]
    if not v:
        return {"n": 0}
    return {"n": len(v), "mean": round(statistics.fmean(v), 1),
            "p50": round(pct(v, 50), 1), "p95": round(pct(v, 95), 1),
            "min": round(min(v), 1), "max": round(max(v), 1)}


def db_conn():
    c = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True, timeout=10)
    c.row_factory = sqlite3.Row
    return c


def db_max_seq(sid):
    c = db_conn()
    try:
        r = c.execute("select max(seq) from event where aggregate_id=?", (sid,)).fetchone()
        return r[0] if r and r[0] is not None else None
    finally:
        c.close()


def db_events(sid, after_seq=-1):
    c = db_conn()
    try:
        rows = c.execute(
            "select event_id,seq,type,appended_at_ms,data from event "
            "where aggregate_id=? and seq>? order by seq", (sid, after_seq)).fetchall()
        out = []
        for r in rows:
            try:
                d = json.loads(r["data"])
            except Exception:
                d = {}
            out.append({"event_id": r["event_id"], "seq": r["seq"], "type": r["type"],
                        "appended_at_ms": r["appended_at_ms"], "data": d})
        return out
    finally:
        c.close()


def db_children_of(parent_sid, since_ms):
    c = db_conn()
    try:
        rows = c.execute(
            "select event_id,aggregate_id,seq,type,appended_at_ms,data from event "
            "where type='session.created' and appended_at_ms>=? order by appended_at_ms",
            (since_ms,)).fetchall()
        out = []
        for r in rows:
            try:
                d = json.loads(r["data"])
            except Exception:
                d = {}
            if str(d.get("parentID") or "") == parent_sid:
                out.append({"event_id": r["event_id"], "child_sid": r["aggregate_id"],
                            "appended_at_ms": r["appended_at_ms"], "data": d})
        return out
    finally:
        c.close()


def create_session():
    body = {"agent": "eureka", "model": {"provider": PROVIDER, "model_id": MODEL},
            "title": "perf_leafT"}
    r = requests.post(CORE + "/session", json=body, timeout=(8, 20))
    r.raise_for_status()
    j = r.json()
    for k in ("session_id", "id"):
        if isinstance(j.get(k), str):
            return j[k]
    d = j.get("data")
    if isinstance(d, dict):
        for k in ("session_id", "id"):
            if isinstance(d.get(k), str):
                return d[k]
    raise RuntimeError("no session_id in %r" % j)


def send_prompt(sid, prompt, rec):
    rec["t_send_epoch_ms"] = round(epoch_ms(), 1)
    try:
        r = requests.post(CORE + "/session/%s/prompt" % sid,
                          json={"text": prompt}, timeout=(8, 40))
        rec["prompt_status"] = r.status_code
    except Exception as e:  # noqa: BLE001
        rec["prompt_status"] = "ERR:" + repr(e)[:120]


class LiveSSE:
    """后台线程订阅 per-session SSE，记录每帧首见 epoch。"""
    def __init__(self, sid, after_seq):
        self.sid = sid
        self.after_seq = after_seq
        self.frames = {}   # event_id -> {recv_epoch_ms, recv_mono, seq, type}
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.resp = None
        self.err = None
        self.t = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self.t.start()

    def _run(self):
        url = "%s/api/event?session_id=%s&after_seq=%d" % (CORE, self.sid, self.after_seq)
        try:
            self.resp = requests.get(url, stream=True, timeout=(8, 40))
            cur = {}
            for raw in self.resp.iter_lines(decode_unicode=False):
                if self.stop.is_set():
                    break
                if raw is None:
                    continue
                line = raw.decode("utf-8", "replace").rstrip("\r")
                if line == "":
                    if cur:
                        self._flush(cur)
                        cur = {}
                    continue
                if line.startswith("id:"):
                    cur["id"] = line[3:].strip()
                elif line.startswith("event:"):
                    cur["type"] = line[6:].strip()
                elif line.startswith("data:"):
                    cur["data"] = line[5:].strip()
                    # 数据行到达即记首见时间（帧末空行前）
                    if "id" in cur and "recv" not in cur:
                        cur["recv"] = epoch_ms(); cur["recv_mono"] = time.monotonic()
                elif line.startswith(":") :
                    cur.setdefault("_hb", 0)
            # 收尾：残留
            if cur:
                self._flush(cur)
        except Exception as e:  # noqa: BLE001
            self.err = repr(e)[:160]
        finally:
            try:
                if self.resp is not None:
                    self.resp.close()
            except Exception:
                pass

    def _flush(self, cur):
        eid = cur.get("id")
        if not eid:
            return
        try:
            row = json.loads(cur.get("data") or "{}")
        except Exception:
            row = {}
        with self.lock:
            if eid not in self.frames:
                self.frames[eid] = {"recv_epoch_ms": cur.get("recv", epoch_ms()),
                                    "recv_mono": cur.get("recv_mono", time.monotonic()),
                                    "seq": row.get("seq"), "type": cur.get("type") or row.get("type")}

    def stop_and_join(self, timeout=10):
        self.stop.set()
        try:
            if self.resp is not None:
                self.resp.close()
        except Exception:
            pass
        self.t.join(timeout=timeout)


class ListPoller:
    """轮询 core /session 与 bridge /api/session，记录 id 集合变化快照（发现可见性）。"""
    def __init__(self, interval_s=0.10):
        self.interval_s = interval_s
        self.stop = threading.Event()
        self.snaps = []   # list of {epoch_ms, mono, core:set, bridge:set}
        self.lock = threading.Lock()
        self.t = threading.Thread(target=self._run, daemon=True)
        self.last = (frozenset(), frozenset())

    def start(self):
        self.t.start()

    def _run(self):
        while not self.stop.is_set():
            core_ids = self._get_ids(CORE + "/session?limit=200", "sessions", "session_id")
            br_ids = self._get_ids(BRIDGE + "/api/session?limit=200", None, "session_id")
            cur = (frozenset(core_ids), frozenset(br_ids))
            if cur != self.last:
                with self.lock:
                    self.snaps.append({"epoch_ms": round(epoch_ms(), 1), "mono": time.monotonic(),
                                       "core": set(core_ids), "bridge": set(br_ids)})
                self.last = cur
            time.sleep(self.interval_s)

    @staticmethod
    def _get_ids(url, data_key, id_key):
        try:
            r = requests.get(url, timeout=(3, 6))
            if r.status_code != 200:
                return []
            j = r.json()
            if data_key and isinstance(j.get(data_key), list):
                arr = j[data_key]
            elif isinstance(j.get("data"), dict) and isinstance(j["data"].get("sessions"), list):
                arr = j["data"]["sessions"]
            elif isinstance(j.get("sessions"), list):
                arr = j["sessions"]
            else:
                return []
            out = []
            for s in arr:
                if isinstance(s, dict):
                    v = s.get(id_key) or s.get("id")
                    if isinstance(v, str):
                        out.append(v)
            return out
        except Exception:
            return []

    def first_seen(self, sid):
        """返回 (core_first_epoch, bridge_first_epoch)。"""
        core_t = bridge_t = None
        with self.lock:
            for sn in self.snaps:
                if core_t is None and sid in sn["core"]:
                    core_t = sn["epoch_ms"]
                if bridge_t is None and sid in sn["bridge"]:
                    bridge_t = sn["epoch_ms"]
                if core_t is not None and bridge_t is not None:
                    break
        return core_t, bridge_t

    def stop_and_join(self, timeout=6):
        self.stop.set()
        self.t.join(timeout=timeout)


def wait_terminal_state(sid, deadline_mono):
    while time.monotonic() < deadline_mono:
        try:
            st = requests.get(CORE + "/session/" + sid, timeout=(4, 6)).json().get("state")
            if st == "terminal":
                return st
        except Exception:
            pass
        time.sleep(0.06)
    return None


def run_turn(prompt, deadline_mono, max_wait_s, want_slow=False):
    rec = {"prompt": prompt}
    if avail_mb() < 6144:
        rec["aborted"] = "avail_guard"; return rec
    sid = create_session()
    rec["session_id"] = sid
    time.sleep(0.05)
    start_after = db_max_seq(sid)
    if start_after is None:
        start_after = -1
    rec["sse_after_seq"] = start_after
    live = LiveSSE(sid, start_after)
    live.start()
    sender = threading.Thread(target=send_prompt, args=(sid, prompt, rec), daemon=True)
    time.sleep(0.20)   # 让 SSE 先连上
    sender.start()
    # 主线程阻塞直到 session.terminal 由 SSE 送达 / 状态转 terminal / 超时
    t_wait0 = time.monotonic()
    got_terminal = False
    last_event = time.monotonic()
    while True:
        time.sleep(0.05)
        with live.lock:
            types = {f["type"] for f in live.frames.values()}
            n = len(live.frames)
        if "session.terminal" in types:
            got_terminal = True
            break
        # 兜底：状态轮询（SSE 漏投时也能收敛）
        if time.monotonic() - t_wait0 > 0.5:
            try:
                st = requests.get(CORE + "/session/" + sid, timeout=(3, 5)).json().get("state")
                if st == "terminal":
                    got_terminal = True
                    break
            except Exception:
                pass
        if time.monotonic() - t_wait0 > max_wait_s:
            rec["aborted"] = "run_timeout"
            break
        if time.monotonic() > deadline_mono:
            rec["aborted"] = "deadline"
            break
    # 收尾：等 sender + 小 settle 再关流
    sender.join(timeout=45)
    time.sleep(0.25)
    live.stop_and_join()
    rec["got_terminal"] = got_terminal
    rec["sse_err"] = live.err
    rec["live_frame_types"] = sorted(set(f["type"] for f in live.frames.values()))
    rec["t_send_epoch_ms"] = rec.get("t_send_epoch_ms")
    rec["client_recv"] = {eid: f["recv_epoch_ms"] for eid, f in live.frames.items()}
    rec["_live_frames"] = live.frames
    # DB truth
    frames = db_events(sid)
    rec["n_db_frames"] = len(frames)
    rec["db_frame_types"] = [f["type"] for f in frames]
    return rec


def parse_turn(rec, t_send):
    """从 DB truth 帧计算工具回合分段；返回 dict 或 error。"""
    out = {"session_id": rec.get("session_id"), "aborted": rec.get("aborted")}
    frames = db_events(rec["session_id"]) if rec.get("session_id") else []
    if not frames:
        out["error"] = "no_db_frames"; return out
    live = rec.get("_live_frames") or {}

    def rel(ms):
        return round(ms - t_send, 1) if isinstance(ms, (int, float)) and t_send else None

    def first_appended(kinds, after_ms=-1):
        c = [f for f in frames if f["type"] in kinds and f["appended_at_ms"] > after_ms]
        return c[0]["appended_at_ms"] if c else None

    assistants = [f for f in frames if f["type"] == "message.assistant"]
    calls = [f for f in frames if f["type"] == "tool.call"]
    results = [f for f in frames if f["type"] == "tool.result"]
    terminal = [f for f in frames if f["type"] == "session.terminal"]

    a1 = assistants[0] if assistants else None
    a2 = assistants[1] if len(assistants) > 1 else None
    tc = calls[0] if calls else None
    tr = results[0] if results else None

    out["n_assistants"] = len(assistants)
    out["n_tool_calls"] = len(calls)
    out["n_tool_results"] = len(results)
    out["tool_name"] = (tc["data"].get("name") if tc else None)
    # tool.call 输入（arguments）与 tool.result 输出（content）
    out["tool_call_args_len"] = len(json.dumps(tc["data"].get("arguments"))) if tc else None
    out["tool_call_args_preview"] = (json.dumps(tc["data"].get("arguments"), ensure_ascii=False)[:180] if tc else None)
    out["tool_result_ok"] = (tr["data"].get("ok") if tr else None)
    out["tool_result_content_preview"] = (json.dumps(tr["data"].get("content"), ensure_ascii=False)[:180] if tr else None)

    # ① turn1 模型 TTFT
    #   真实首 token：assistant#1 之前最近的 part.*.delta
    if a1:
        out["turn1_assistant_append_rel"] = rel(a1["appended_at_ms"])
        d = a1["data"]
        out["turn1_ttft_ms"] = d.get("ttft_ms")
        out["turn1_latency_ms"] = d.get("latency_ms")
        out["turn1_stream"] = d.get("stream")
        out["turn1_usage"] = d.get("usage")
        out["turn1_has_tool_calls"] = bool(d.get("tool_calls"))
        pre = [f for f in frames if f["type"] in REASON_KINDS + TEXT_KINDS
               and f["appended_at_ms"] <= a1["appended_at_ms"]]
        if pre:
            out["turn1_first_delta_rel"] = rel(pre[0]["appended_at_ms"])
    # 工具段
    if tc:
        out["tool_call_append_rel"] = rel(tc["appended_at_ms"])
    if a1 and tc:
        out["a1_to_toolcall_ms"] = round(tc["appended_at_ms"] - a1["appended_at_ms"], 1)
    if tc and tr:
        out["exec_seg_ms"] = round(tr["appended_at_ms"] - tc["appended_at_ms"], 1)
        out["tool_call_before_result"] = tc["appended_at_ms"] < tr["appended_at_ms"]
    if tr:
        out["tool_result_append_rel"] = rel(tr["appended_at_ms"])
    # ② turn2 TTFT
    if tr and a2:
        out["turn2_assistant_append_after_result_ms"] = round(a2["appended_at_ms"] - tr["appended_at_ms"], 1)
        out["turn2_ttft_ms"] = a2["data"].get("ttft_ms")
        out["turn2_has_tool_calls"] = bool(a2["data"].get("tool_calls"))
        post = [f for f in frames if f["type"] in REASON_KINDS + TEXT_KINDS
                and tr["appended_at_ms"] < f["appended_at_ms"] <= a2["appended_at_ms"]]
        if post:
            out["turn2_first_delta_after_result_ms"] = round(post[0]["appended_at_ms"] - tr["appended_at_ms"], 1)
    # 客户端投递量化
    def dl(frame):
        if not frame:
            return None
        lf = live.get(frame["event_id"])
        if not lf:
            return None
        return round(lf["recv_epoch_ms"] - frame["appended_at_ms"], 1)
    out["deliver_turn1_assistant_ms"] = dl(a1)
    out["deliver_tool_call_ms"] = dl(tc)
    out["deliver_tool_result_ms"] = dl(tr)
    out["deliver_turn2_assistant_ms"] = dl(a2)
    # tool.call 投递 vs 执行：客户端首见 tool.call 与 tool.result appended 的差
    if tc and tr and tc["event_id"] in live and tr["event_id"] in live:
        out["client_toolcall_seen_before_result_append_ms"] = round(
            tr["appended_at_ms"] - live[tc["event_id"]]["recv_epoch_ms"], 1)
        out["client_gap_call_to_result_recv_ms"] = round(
            live[tr["event_id"]]["recv_epoch_ms"] - live[tc["event_id"]]["recv_epoch_ms"], 1)
    # terminal / P0
    if terminal:
        td = terminal[-1]["data"]
        out["terminal_reason"] = td.get("reason")
        out["terminal_cause"] = td.get("cause")
        out["terminal_error_code"] = td.get("error_code")
        out["terminal_append_rel"] = rel(terminal[-1]["appended_at_ms"])
    # streaming 证据
    types = [f["type"] for f in frames]
    out["stream_delta_types"] = [t for t in types if t.endswith(".started") or t.endswith(".delta")]
    # 紧凑时间线（用于证据：appended_rel + recv_lag）
    tl = []
    for f in frames:
        lf = live.get(f["event_id"])
        tl.append({"seq": f["seq"], "type": f["type"],
                   "app_rel": rel(f["appended_at_ms"]),
                   "recv_lag": (round(lf["recv_epoch_ms"] - f["appended_at_ms"], 1) if lf else None)})
    out["timeline"] = tl
    return out


def stream_p0(rec_frames):
    """长答流式 P0：首可见 vs total。"""
    frames = rec_frames
    types = [f["type"] for f in frames]
    return {
        "has_text_started": "part.text.started" in types,
        "has_text_delta": "part.text.delta" in types,
        "has_reason_started": "part.reasoning.started" in types,
        "has_reason_delta": "part.reasoning.delta" in types,
    }


def core_alive():
    try:
        r = requests.get(CORE + "/session?limit=1", timeout=(3, 5))
        return r.status_code == 200
    except Exception:
        return False


def wait_core_alive(max_wait_s=45.0, deadline_mono=None):
    tw = time.monotonic()
    while time.monotonic() - tw < max_wait_s:
        if deadline_mono is not None and time.monotonic() > deadline_mono:
            return False
        if core_alive():
            return True
        time.sleep(2.0)
    return core_alive()


def safe_run(prompt, deadline_mono, run_timeout_s):
    try:
        return run_turn(prompt, deadline_mono, run_timeout_s)
    except Exception as e:  # noqa: BLE001
        return {"aborted": "exception", "error": repr(e)[:200]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["smoke", "tool", "subagent", "long", "all"])
    ap.add_argument("--n-tool", type=int, default=5)
    ap.add_argument("--n-tool-slow", type=int, default=1)
    ap.add_argument("--n-sub", type=int, default=3)
    ap.add_argument("--n-long", type=int, default=2)
    ap.add_argument("--deadline-s", type=float, default=285.0)
    ap.add_argument("--run-timeout-s", type=float, default=110.0)
    ap.add_argument("--outdir", required=True)
    args = ap.parse_args()

    t_start = time.monotonic()
    deadline = t_start + args.deadline_s
    os.makedirs(args.outdir, exist_ok=True)
    meta = {"core": CORE, "bridge": BRIDGE, "model": MODEL, "provider": PROVIDER,
            "db": DB, "avail_mb_start": avail_mb(),
            "started": datetime.now().isoformat(), "mode": args.mode}
    result = {"meta": meta}

    tool_rows, tool_slow_rows, sub_rows, long_rows = [], [], [], []

    if args.mode in ("smoke", "tool", "all"):
        n = 1 if args.mode == "smoke" else args.n_tool
        got = 0; attempts = 0
        while got < n and attempts < n * 6 and time.monotonic() < deadline and avail_mb() >= 6144:
            attempts += 1
            if not core_alive():
                if not wait_core_alive(45, deadline):
                    tool_rows.append({"i": attempts, "aborted": "core_down_after_wait", "valid": False}); break
            rec = safe_run(PROMPT_TOOL_FAST, deadline, args.run_timeout_s)
            ok = bool(rec.get("session_id")) and bool(rec.get("got_terminal"))
            if ok:
                parsed = parse_turn(rec, rec.get("t_send_epoch_ms"))
                parsed.update({k: rec.get(k) for k in
                               ("got_terminal", "sse_err", "n_db_frames", "live_frame_types", "prompt_status")})
                parsed["i"] = got; parsed["attempt"] = attempts; parsed["valid"] = True
                tool_rows.append(parsed); got += 1
                print("[tool %d (att %d)] a1=%s tc=%s exec=%s a2=%s term=%s frames=%s"
                      % (got - 1, attempts, parsed.get("turn1_first_delta_rel") or parsed.get("turn1_assistant_append_rel"),
                         parsed.get("tool_call_append_rel"), parsed.get("exec_seg_ms"),
                         parsed.get("turn2_first_delta_after_result_ms") or parsed.get("turn2_assistant_append_after_result_ms"),
                         parsed.get("terminal_reason"), parsed.get("n_db_frames")), flush=True)
            else:
                tool_rows.append({"i": attempts, "attempt": attempts, "aborted": rec.get("aborted"),
                                  "error": rec.get("error"), "sse_err": rec.get("sse_err"), "valid": False})
                print("[tool attempt %d] FAILED aborted=%s err=%s" % (attempts, rec.get("aborted"),
                      (rec.get("error") or rec.get("sse_err"))), flush=True)
                if not core_alive():
                    if not wait_core_alive(45, deadline):
                        break

    if args.mode in ("tool", "all") and args.n_tool_slow > 0:
        for i in range(args.n_tool_slow):
            if time.monotonic() > deadline or avail_mb() < 6144 or not core_alive():
                tool_slow_rows.append({"i": i, "aborted": "deadline_avail_or_core_down"}); break
            rec = safe_run(PROMPT_TOOL_SLOW, deadline, args.run_timeout_s)
            parsed = parse_turn(rec, rec.get("t_send_epoch_ms"))
            parsed.update({k: rec.get(k) for k in ("got_terminal", "sse_err", "n_db_frames", "live_frame_types")})
            parsed["i"] = i
            tool_slow_rows.append(parsed)
            print("[tool-slow %d] exec=%s call_before_result=%s client_toolcall_seen_before_result_append_ms=%s"
                  % (i, parsed.get("exec_seg_ms"), parsed.get("tool_call_before_result"),
                     parsed.get("client_toolcall_seen_before_result_append_ms")), flush=True)

    if args.mode in ("subagent", "all"):
        for i in range(args.n_sub):
            if time.monotonic() > deadline or avail_mb() < 6144 or not core_alive():
                sub_rows.append({"i": i, "aborted": "deadline_avail_or_core_down"}); break
            poller = ListPoller(interval_s=0.10)
            poller.start()
            rec = safe_run(PROMPT_SUBAGENT, deadline, args.run_timeout_s)
            time.sleep(0.2)
            poller.stop_and_join()
            row = {"i": i}
            row.update({k: rec.get(k) for k in
                        ("session_id", "got_terminal", "sse_err", "prompt_status",
                         "t_send_epoch_ms", "n_db_frames", "live_frame_types", "aborted", "error")})
            parent_sid = rec.get("session_id")
            t_send = rec.get("t_send_epoch_ms")
            if parent_sid:
                frames = db_events(parent_sid)
                # 父回合工具段（task）
                pf = parse_turn(rec, t_send)
                for k in ("turn1_first_delta_rel", "turn1_assistant_append_rel", "turn1_ttft_ms",
                          "tool_name", "tool_call_append_rel", "tool_result_append_rel",
                          "tool_result_ok", "turn2_first_delta_after_result_ms",
                          "turn2_assistant_append_after_result_ms", "turn2_ttft_ms",
                          "terminal_reason", "terminal_append_rel",
                          "client_toolcall_seen_before_result_append_ms", "deliver_tool_result_ms"):
                    row["parent_" + k] = pf.get(k)
                # child 发现（DB）
                kids = db_children_of(parent_sid, (t_send or epoch_ms()) - 3000)
                row["n_children_db"] = len(kids)
                if kids:
                    child = kids[0]
                    csid = child["child_sid"]
                    cframes = db_events(csid)
                    row["child_sid"] = csid
                    row["child_created_appended_ms"] = child["appended_at_ms"]
                    row["t_prompt_to_child_created_ms"] = round(child["appended_at_ms"] - t_send, 1) if t_send else None
                    # child 首 token
                    cfirst = [f for f in cframes if f["type"] in REASON_KINDS + TEXT_KINDS]
                    cfirst_assist = [f for f in cframes if f["type"] == "message.assistant"]
                    if cfirst:
                        row["child_first_delta_after_created_ms"] = round(
                            cfirst[0]["appended_at_ms"] - child["appended_at_ms"], 1)
                        row["child_first_token_append_rel"] = round(cfirst[0]["appended_at_ms"] - t_send, 1) if t_send else None
                    elif cfirst_assist:
                        row["child_first_token_append_rel"] = round(cfirst_assist[0]["appended_at_ms"] - t_send, 1) if t_send else None
                        row["child_first_delta_after_created_ms"] = round(
                            cfirst_assist[0]["appended_at_ms"] - child["appended_at_ms"], 1)
                    cterm = [f for f in cframes if f["type"] == "session.terminal"]
                    ct_ms = cterm[-1]["appended_at_ms"] if cterm else None
                    row["child_terminal_appended_ms"] = ct_ms
                    if ct_ms:
                        row["child_duration_ms"] = round(ct_ms - child["appended_at_ms"], 1)
                        row["child_terminal_reason"] = cterm[-1]["data"].get("reason")
                        # parent 恢复：child terminal -> 父下一帧 assistant append
                        pa = [f for f in frames if f["type"] == "message.assistant"
                              and f["appended_at_ms"] > ct_ms]
                        if pa:
                            row["parent_recover_after_child_terminal_ms"] = round(pa[0]["appended_at_ms"] - ct_ms, 1)
                            row["parent_recover_append_rel"] = round(pa[0]["appended_at_ms"] - t_send, 1) if t_send else None
                        # 父 tool.result（async 合成）append vs child terminal
                        ptr = [f for f in frames if f["type"] == "tool.result" and f["appended_at_ms"] >= ct_ms - 50]
                        if ptr:
                            row["parent_toolresult_after_child_terminal_ms"] = round(ptr[0]["appended_at_ms"] - ct_ms, 1)
                    # 客户端可见：list 轮询首见 child
                    core_t, bridge_t = poller.first_seen(csid)
                    row["child_visible_core_epoch_ms"] = core_t
                    row["child_visible_bridge_epoch_ms"] = bridge_t
                    if core_t:
                        row["child_visible_core_delay_ms"] = round(core_t - child["appended_at_ms"], 1)
                    if bridge_t:
                        row["child_visible_bridge_delay_ms"] = round(bridge_t - child["appended_at_ms"], 1)
                row["poller_snapshots"] = len(poller.snaps)
            sub_rows.append(row)
            print("[sub %d] child_created=%s child_first=%s parent_recover=%s core_vis=%s bridge_vis=%s kids=%s"
                  % (i, row.get("t_prompt_to_child_created_ms"), row.get("child_first_token_append_rel"),
                     row.get("parent_recover_after_child_terminal_ms"), row.get("child_visible_core_delay_ms"),
                     row.get("child_visible_bridge_delay_ms"), row.get("n_children_db")), flush=True)

    if args.mode in ("long", "all"):
        for i in range(args.n_long):
            if time.monotonic() > deadline or avail_mb() < 6144 or not core_alive():
                long_rows.append({"i": i, "aborted": "deadline_avail_or_core_down"}); break
            rec = safe_run(PROMPT_LONG, deadline, args.run_timeout_s)
            frames = db_events(rec.get("session_id")) if rec.get("session_id") else []
            p = parse_turn(rec, rec.get("t_send_epoch_ms"))
            p["i"] = i
            p.update(stream_p0(frames))
            # total & 首可见
            ts = rec.get("t_send_epoch_ms")
            vis = [f for f in frames if f["type"] in REASON_KINDS + TEXT_KINDS]
            term = [f for f in frames if f["type"] == "session.terminal"]
            p["first_visible_rel"] = round(vis[0]["appended_at_ms"] - ts, 1) if vis and ts else None
            p["total_rel"] = round(term[-1]["appended_at_ms"] - ts, 1) if term and ts else None
            a = [f for f in frames if f["type"] == "message.assistant"]
            if a:
                p["usage"] = a[-1]["data"].get("usage")
                p["ttft_ms"] = a[-1]["data"].get("ttft_ms")
            long_rows.append(p)
            print("[long %d] fv=%s total=%s stream=%s usage=%s"
                  % (i, p.get("first_visible_rel"), p.get("total_rel"),
                     bool(p.get("has_text_delta") or p.get("has_reason_delta")), p.get("usage")), flush=True)

    # ---- 聚合 ----
    def col(rows, k):
        return [r.get(k) for r in rows if isinstance(r.get(k), (int, float))]

    summary = {}
    if tool_rows:
        summary["tool"] = {
            "n": len([r for r in tool_rows if r.get("session_id")]),
            "turn1_first_delta_ms": stats(col(tool_rows, "turn1_first_delta_rel")),
            "turn1_assistant_append_ms": stats(col(tool_rows, "turn1_assistant_append_rel")),
            "turn1_ttft_ms": stats(col(tool_rows, "turn1_ttft_ms")),
            "a1_to_toolcall_ms": stats(col(tool_rows, "a1_to_toolcall_ms")),
            "tool_call_append_rel_ms": stats(col(tool_rows, "tool_call_append_rel")),
            "exec_seg_ms": stats(col(tool_rows, "exec_seg_ms")),
            "turn2_first_delta_after_result_ms": stats(col(tool_rows, "turn2_first_delta_after_result_ms")),
            "turn2_assistant_after_result_ms": stats(col(tool_rows, "turn2_assistant_append_after_result_ms")),
            "turn2_ttft_ms": stats(col(tool_rows, "turn2_ttft_ms")),
            "deliver_turn1_assistant_ms": stats(col(tool_rows, "deliver_turn1_assistant_ms")),
            "deliver_tool_call_ms": stats(col(tool_rows, "deliver_tool_call_ms")),
            "deliver_tool_result_ms": stats(col(tool_rows, "deliver_tool_result_ms")),
            "deliver_turn2_assistant_ms": stats(col(tool_rows, "deliver_turn2_assistant_ms")),
            "all_tool_call_before_result": all(r.get("tool_call_before_result") for r in tool_rows if r.get("tool_call_before_result") is not None),
        }
    if tool_slow_rows:
        summary["tool_slow"] = {
            "n": len([r for r in tool_slow_rows if r.get("session_id")]),
            "exec_seg_ms": stats(col(tool_slow_rows, "exec_seg_ms")),
            "client_toolcall_seen_before_result_append_ms": stats(col(tool_slow_rows, "client_toolcall_seen_before_result_append_ms")),
            "client_gap_call_to_result_recv_ms": stats(col(tool_slow_rows, "client_gap_call_to_result_recv_ms")),
            "all_tool_call_before_result": all(r.get("tool_call_before_result") for r in tool_slow_rows if r.get("tool_call_before_result") is not None),
        }
    if sub_rows:
        summary["subagent"] = {
            "n": len([r for r in sub_rows if r.get("child_sid")]),
            "t_prompt_to_child_created_ms": stats(col(sub_rows, "t_prompt_to_child_created_ms")),
            "child_first_delta_after_created_ms": stats(col(sub_rows, "child_first_delta_after_created_ms")),
            "child_first_token_append_rel_ms": stats(col(sub_rows, "child_first_token_append_rel")),
            "child_duration_ms": stats(col(sub_rows, "child_duration_ms")),
            "parent_recover_after_child_terminal_ms": stats(col(sub_rows, "parent_recover_after_child_terminal_ms")),
            "parent_recover_append_rel_ms": stats(col(sub_rows, "parent_recover_append_rel")),
            "parent_toolresult_after_child_terminal_ms": stats(col(sub_rows, "parent_toolresult_after_child_terminal_ms")),
            "child_visible_core_delay_ms": stats(col(sub_rows, "child_visible_core_delay_ms")),
            "child_visible_bridge_delay_ms": stats(col(sub_rows, "child_visible_bridge_delay_ms")),
            "parent_terminal_ms": stats(col(sub_rows, "parent_terminal_append_rel")),
        }
    if long_rows:
        summary["long"] = {
            "n": len([r for r in long_rows if r.get("session_id")]),
            "first_visible_ms": stats(col(long_rows, "first_visible_rel")),
            "total_ms": stats(col(long_rows, "total_rel")),
            "ttft_ms": stats(col(long_rows, "ttft_ms")),
            "stream_text_delta": sum(1 for r in long_rows if r.get("has_text_delta")),
            "stream_reason_delta": sum(1 for r in long_rows if r.get("has_reason_delta")),
            "terminal_reasons": [r.get("terminal_reason") for r in long_rows],
        }

    result.update({"tool_rows": tool_rows, "tool_slow_rows": tool_slow_rows,
                   "sub_rows": sub_rows, "long_rows": long_rows, "summary": summary,
                   "avail_mb_end": avail_mb(), "elapsed_s": round(time.monotonic() - t_start, 1)})
    # 去掉 live frames（体积大，已抽取必要字段）
    for r in tool_rows + tool_slow_rows + sub_rows:
        r.pop("_live_frames", None)
        r.pop("client_recv", None)

    tag = args.mode
    outp = os.path.join(args.outdir, "leafT_%s.json" % tag)
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("WROTE", outp)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()


