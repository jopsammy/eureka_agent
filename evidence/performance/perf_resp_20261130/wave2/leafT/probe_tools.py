#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交付1：工具调用往返分段实测（只读；不改产品代码）。

对共享核 127.0.0.1:23336 发强制触发工具（bash echo hi）的 prompt，n>=5 轮。
每轮：先建会话 -> 开 live SSE 订阅（after_seq=-1 含 replay）-> 发 prompt -> 读到 terminal。
同时记录 (a) 服务端 appended_at_ms  (b) 客户端逐帧 receive epoch -> 投递量化。

分段：
  turn1_ttft   = 首条流式 part（text/reasoning）appended - t_send  (真首 token)
  turn1_ttft_field = message.assistant.ttft_ms（模型自报）
  tool_call    = 首条 tool.call appended - t_send
  tool_result  = 首条 tool.result appended - t_send
  exec_span    = tool.result.appended - tool.call.appended  (含 bash spawn)
  turn2_ttft   = tool.result 之后首条流式 part appended - tool.result.appended
  turn2_model  = 第2条 message.assistant appended - tool.result.appended
客户端投递量化 = recv_epoch - appended_at_ms（tool.call / tool.result / turn1 assistant）

约束：单 run <=120s 代码级 deadline；avail>=6144；stall 30s；密钥不打印/落盘。
"""
import argparse, ctypes, json, os, statistics, threading, time
import requests

DEFAULT_BASE = "http://127.0.0.1:23336"
MODEL = "deepseek-flash"
PROVIDER = "Cherry-deepseek"
STREAM_TYPES = ("part.text", "part.text.started", "part.text.delta",
                "part.reasoning", "part.reasoning.started", "part.reasoning.delta")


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


def pct(vals, p):
    s = sorted(v for v in vals if isinstance(v, (int, float)))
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


def _extract_sid(payload):
    if not isinstance(payload, dict):
        return None
    for k in ("session_id", "id"):
        if isinstance(payload.get(k), str):
            return payload[k]
    d = payload.get("data")
    if isinstance(d, dict):
        for k in ("session_id", "id"):
            if isinstance(d.get(k), str):
                return d[k]
    return None


class LiveStream(threading.Thread):
    """后台读 SSE，逐帧记录 recv epoch 与服务端 appended_at_ms。"""
    def __init__(self, base, sid, deadline_mono):
        super().__init__(daemon=True)
        self.base = base
        self.sid = sid
        self.deadline = deadline_mono
        self.frames = []
        self.lock = threading.Lock()
        self.done = threading.Event()
        self.error = None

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
                        fr = self._parse(cur)
                        if fr:
                            with self.lock:
                                self.frames.append(fr)
                            if fr.get("type") == "session.terminal":
                                self.done.set()
                                break
                    cur = {}
                    continue
                if line.startswith("event:"):
                    cur["type"] = line[6:].strip()
                elif line.startswith("data:"):
                    cur["data"] = (cur.get("data", "") + line[5:].strip())
                elif line.startswith("id:"):
                    cur["id"] = line[3:].strip()
            r.close()
        except Exception as e:  # noqa: BLE001
            self.error = repr(e)
        finally:
            self.done.set()

    @staticmethod
    def _parse(cur):
        recv = epoch_ms()
        try:
            row = json.loads(cur.get("data") or "{}")
        except Exception:  # noqa: BLE001
            row = {}
        fr = {"type": cur.get("type"), "seq": row.get("seq"),
              "appended_at_ms": row.get("appended_at_ms"), "recv_epoch_ms": round(recv, 1)}
        d = row.get("data") or {}
        if cur.get("type") == "message.assistant":
            fr["ttft_ms"] = d.get("ttft_ms")
            fr["latency_ms"] = d.get("latency_ms")
            fr["chunks"] = d.get("chunks")
            fr["stream"] = d.get("stream")
            fr["usage"] = d.get("usage")
            fr["text_len"] = len(d.get("text") or "")
            fr["reasoning_len"] = len(d.get("reasoning") or "")
            fr["n_tool_calls"] = len(d.get("tool_calls") or d.get("tools") or [])
        if cur.get("type") in STREAM_TYPES:
            fr["text_len"] = len(d.get("text") or "")
        if cur.get("type") == "tool.call":
            fr["tool_name"] = d.get("name")
            fr["tool_call_id"] = d.get("tool_call_id")
            fr["arguments"] = d.get("arguments")
        if cur.get("type") == "tool.result":
            fr["tool_name"] = d.get("name")
            fr["tool_call_id"] = d.get("tool_call_id")
            fr["ok"] = d.get("ok")
            fr["error_code"] = d.get("error_code")
        if cur.get("type") == "session.terminal":
            fr["reason"] = d.get("reason")
            fr["error_code"] = d.get("error_code")
            fr["usage"] = d.get("usage")
        return fr


def one_round(base, prompt, deadline_mono):
    rec = {}
    body = {"agent": "eureka", "model": {"provider": PROVIDER, "model_id": MODEL},
            "title": "leafT_tools"}
    cr = requests.post(base + "/session", json=body, timeout=(8, 20))
    cr.raise_for_status()
    sid = _extract_sid(cr.json())
    rec["session_id"] = sid
    if not sid:
        rec["error"] = "no_sid"; return rec

    reader = LiveStream(base, sid, deadline_mono)
    reader.start()
    time.sleep(0.15)  # 让订阅先建立（after_seq=-1 会 replay，无丢失风险）
    t_send = epoch_ms()
    rec["t_send_epoch_ms"] = round(t_send, 1)
    pr = requests.post(base + "/session/%s/prompt" % sid, json={"text": prompt}, timeout=(8, 30))
    rec["prompt_status"] = pr.status_code
    if pr.status_code >= 400:
        rec["error"] = "prompt_http_%d" % pr.status_code
        reader.done.wait(timeout=5)
        return rec

    # 等 terminal（流内或轮询兜底）
    deadline = min(deadline_mono, time.monotonic() + 110)
    while time.monotonic() < deadline:
        if reader.done.is_set():
            break
        try:
            st = requests.get(base + "/session/" + sid, timeout=(5, 8)).json().get("state")
            if st == "terminal":
                time.sleep(0.4)  # 让流把尾部帧读完
                break
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.08)
    reader.done.wait(timeout=2.0)
    with reader.lock:
        frames = sorted(reader.frames, key=lambda f: (f.get("seq") if isinstance(f.get("seq"), int) else 1 << 60))
    # 尾部补齐：live 流可能未投递 session.terminal，用一次 replay-tail 补全（标记 via_replay）
    have = {f.get("seq") for f in frames if isinstance(f.get("seq"), int)}
    maxseq = max([s for s in have], default=-1)
    try:
        tail = requests.get(base + "/api/event?session_id=%s&after_seq=%d" % (sid, maxseq),
                            stream=True, timeout=(5, 4))
        cur = {}
        for raw in tail.iter_lines(decode_unicode=False):
            if raw is None:
                continue
            line = raw.decode("utf-8", "replace").rstrip("\r")
            if line == "":
                if cur:
                    fr = LiveStream._parse(cur)
                    if fr and fr.get("seq") not in have:
                        fr["via_replay"] = True
                        frames.append(fr)
                        have.add(fr.get("seq"))
                cur = {}
                continue
            if line.startswith("event:"):
                cur["type"] = line[6:].strip()
            elif line.startswith("data:"):
                cur["data"] = cur.get("data", "") + line[5:].strip()
        tail.close()
    except Exception as e:  # noqa: BLE001
        rec["tail_error"] = repr(e)
    frames = sorted(frames, key=lambda f: (f.get("seq") if isinstance(f.get("seq"), int) else 1 << 60))
    rec["stream_error"] = reader.error
    rec["n_frames"] = len(frames)
    # 原始帧（证据）：type/seq/appended/recv + 关键字段
    rec["frames"] = [{k: f.get(k) for k in ("type", "seq", "appended_at_ms", "recv_epoch_ms",
                                            "ttft_ms", "latency_ms", "chunks", "stream",
                                            "tool_name", "ok", "reason", "error_code", "via_replay")}
                     for f in frames]

    assistants = [f for f in frames if f.get("type") == "message.assistant"]
    toolcalls = [f for f in frames if f.get("type") == "tool.call"]
    toolresults = [f for f in frames if f.get("type") == "tool.result"]
    streams = [f for f in frames if f.get("type") in STREAM_TYPES and isinstance(f.get("appended_at_ms"), (int, float))]

    def rel(fr):
        return round(fr["appended_at_ms"] - t_send, 1) if isinstance(fr.get("appended_at_ms"), (int, float)) else None

    # turn1：首条 message.assistant
    a1 = assistants[0] if assistants else None
    a2 = assistants[1] if len(assistants) > 1 else None
    tc = toolcalls[0] if toolcalls else None
    tr0 = toolresults[0] if toolresults else None

    rec["turn1_assistant"] = rel(a1) if a1 else None
    rec["turn1_ttft_field"] = a1.get("ttft_ms") if a1 else None
    rec["turn1_latency_field"] = a1.get("latency_ms") if a1 else None
    rec["turn1_usage"] = a1.get("usage") if a1 else None
    rec["turn1_stream_flag"] = a1.get("stream") if a1 else None
    rec["turn1_chunks"] = a1.get("chunks") if a1 else None
    # turn1 真首 token = a1 之前首条流式 part
    pre = [s for s in streams if a1 and isinstance(a1.get("seq"), int)
           and isinstance(s.get("seq"), int) and s["seq"] < a1["seq"]]
    rec["turn1_ttft_stream"] = round(pre[0]["appended_at_ms"] - t_send, 1) if pre else None
    # client 投递量化（turn1 assistant）
    if a1 and isinstance(a1.get("appended_at_ms"), (int, float)):
        rec["turn1_assistant_delivery"] = round(a1["recv_epoch_ms"] - a1["appended_at_ms"], 1)

    # tool.call
    rec["tool_call_appended"] = rel(tc) if tc else None
    rec["tool_call_name"] = tc.get("tool_name") if tc else None
    if tc:
        rec["tool_call_delivery"] = round(tc["recv_epoch_ms"] - tc["appended_at_ms"], 1)
        rec["tool_call_before_result"] = bool(
            tr0 and isinstance(tc.get("seq"), int) and isinstance(tr0.get("seq"), int)
            and tc["seq"] < tr0["seq"])
    # tool.result
    rec["tool_result_appended"] = rel(tr0) if tr0 else None
    rec["tool_result_ok"] = tr0.get("ok") if tr0 else None
    rec["tool_result_error_code"] = tr0.get("error_code") if tr0 else None
    if tr0:
        rec["tool_result_delivery"] = round(tr0["recv_epoch_ms"] - tr0["appended_at_ms"], 1)
    # exec_span = result - call（服务端 appended）
    if tc and tr0 and isinstance(tc.get("appended_at_ms"), (int, float)) and isinstance(tr0.get("appended_at_ms"), (int, float)):
        rec["exec_span"] = round(tr0["appended_at_ms"] - tc["appended_at_ms"], 1)
        # client 视角：client 首见 call -> client 首见 result
        rec["exec_span_client"] = round(tr0["recv_epoch_ms"] - tc["recv_epoch_ms"], 1)
    # turn2：tool.result 之后首条流式 part + 第2条 assistant
    if tr0 and isinstance(tr0.get("appended_at_ms"), (int, float)):
        post = [s for s in streams if isinstance(s.get("appended_at_ms"), (int, float))
                and s["appended_at_ms"] >= tr0["appended_at_ms"]]
        rec["turn2_ttft_stream"] = round(post[0]["appended_at_ms"] - tr0["appended_at_ms"], 1) if post else None
        if a2 and isinstance(a2.get("appended_at_ms"), (int, float)):
            rec["turn2_model_end"] = round(a2["appended_at_ms"] - tr0["appended_at_ms"], 1)
            rec["turn2_usage"] = a2.get("usage")
            rec["turn2_ttft_field"] = a2.get("ttft_ms")
            rec["turn2_stream_flag"] = a2.get("stream")
            rec["turn2_delivery"] = round(a2["recv_epoch_ms"] - a2["appended_at_ms"], 1)
    # 帧序硬事实：message.assistant(turn1) < tool.call < tool.result
    if a1 and tc and isinstance(a1.get("seq"), int) and isinstance(tc.get("seq"), int):
        rec["assistant_before_toolcall"] = a1["seq"] < tc["seq"]
    # terminal
    terms = [f for f in frames if f.get("type") == "session.terminal"]
    if terms:
        rec["terminal_reason"] = terms[-1].get("reason")
        rec["terminal_error_code"] = terms[-1].get("error_code")
    rec["frame_types"] = [f.get("type") for f in frames]
    return rec


def run(args):
    t0 = time.monotonic()
    deadline = t0 + args.deadline_s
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
        rec["i"] = i
        rows.append(rec)
        print("[tool %d] t1_ttft=%s tc=%s exec=%s tr=%s t2_ttft=%s term=%s frames=%s err=%s"
              % (i, rec.get("turn1_ttft_stream") or rec.get("turn1_ttft_field"),
                 rec.get("tool_call_appended"), rec.get("exec_span"),
                 rec.get("tool_result_appended"), rec.get("turn2_ttft_stream"),
                 rec.get("terminal_reason"), rec.get("n_frames"), rec.get("error")), flush=True)

    def col(k):
        return [r.get(k) for r in rows]
    summary = {
        "n": len(rows),
        "turn1_ttft_stream": stats(col("turn1_ttft_stream")),
        "turn1_ttft_field": stats(col("turn1_ttft_field")),
        "tool_call_appended": stats(col("tool_call_appended")),
        "tool_result_appended": stats(col("tool_result_appended")),
        "exec_span": stats(col("exec_span")),
        "exec_span_client": stats(col("exec_span_client")),
        "turn2_ttft_stream": stats(col("turn2_ttft_stream")),
        "turn2_ttft_field": stats(col("turn2_ttft_field")),
        "turn2_model_end": stats(col("turn2_model_end")),
        "tool_call_delivery": stats(col("tool_call_delivery")),
        "tool_result_delivery": stats(col("tool_result_delivery")),
        "turn1_assistant_delivery": stats(col("turn1_assistant_delivery")),
    }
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
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--prompt", default='请使用 bash 工具执行命令 `echo hi`，拿到工具返回结果后，只回复 ok。')
    ap.add_argument("--deadline-s", type=float, default=118.0)
    ap.add_argument("--out", required=True)
    run(ap.parse_args())


if __name__ == "__main__":
    main()
