#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""响应延迟基线测量（只读）。不修改核/桥/UI 产品代码。

方法（避免 SSE 实时投递抖动）：
  - 客户端记录 t_send_epoch（发 prompt 前）。
  - 发 prompt（202）后轮询 GET /session/:id 直至 terminal（客户端观测完成时刻）。
  - 完成后再做一次 SSE 回放 GET /api/event?session_id=<id>&after_seq=-1，取全部帧；
    每帧带服务端 appended_at_ms（epoch ms）→ 用服务端时间戳做逐跳归因（同机时钟可比）。
  - delta_sink 判定：回放帧类型中是否出现 part.text.started/part.text.delta。

子命令: direct | kernel | bridge | all | selftest
约束: 单次 <=120s（代码级 deadline）、资源门 avail>=6144MB、不重启共享栈。
密钥只从 env DEEPSEEK_API_KEY 或 ~/.config/opencode/opencode.json 读取，绝不打印/落盘。
红先证: classify_stream() 对合成 ON/OFF 帧自检 detector_selftest()。
"""
import argparse
import ctypes
import json
import os
import statistics
import sys
import time
from datetime import datetime, timezone

import requests

ROOT = r"D:\eureka_agent"
OUT_BASE = os.path.join(ROOT, "test_reports", "perf_resp_20261130")
KERNEL = "http://127.0.0.1:23336"
BRIDGE = "http://127.0.0.1:8770"
MODEL = "deepseek-flash"
PROVIDER = "Cherry-deepseek"
PROMPT = "用一句话回答：1+1=? 只给出结果。"
TEXT_TYPES = ("part.text", "part.text.started", "part.text.delta", "part.text.ended")
DELTA_TYPES = ("part.text.started", "part.text.delta")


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


def read_credentials():
    key = os.environ.get("DEEPSEEK_API_KEY")
    if key:
        return key, os.environ.get("F701_MODEL_BASE", "https://api.deepseek.com/v1"), "env:DEEPSEEK_API_KEY"
    with open(os.path.expanduser("~/.config/opencode/opencode.json"), "r", encoding="utf-8") as f:
        d = json.load(f)
    opt = (d.get("provider", {}).get(PROVIDER, {}) or {}).get("options", {}) or {}
    key = opt.get("apiKey")
    base = opt.get("baseURL") or "https://api.deepseek.com/v1"
    if not key:
        raise SystemExit("no api key in env or opencode.json")
    return key, base, "opencode.json:" + PROVIDER


def http_json(method, url, **kw):
    kw.setdefault("timeout", (8, 30))
    r = requests.request(method, url, **kw)
    r.raise_for_status()
    return r.json()


def healthz(base):
    try:
        return http_json("GET", base + "/healthz")
    except Exception as e:  # noqa: BLE001
        return {"_error": repr(e)}


# ---------------------------------------------------------------- detector (red-first)
def classify_stream(frame_types):
    types = list(frame_types)
    has_started = "part.text.started" in types
    has_delta = "part.text.delta" in types
    has_single = "part.text" in types
    n_text = sum(1 for t in types if t in TEXT_TYPES)
    return {"streaming": bool(has_started or has_delta), "has_started": has_started,
            "has_delta": has_delta, "has_single_text": has_single, "n_text_frames": n_text}


def detector_selftest():
    off = ["message.user", "session.status", "message.assistant", "part.text", "session.terminal"]
    on = ["message.user", "session.status", "part.text.started", "part.text.delta",
          "part.text.delta", "part.text.ended", "session.terminal"]
    r_off, r_on = classify_stream(off), classify_stream(on)
    assert r_off["streaming"] is False and r_off["has_single_text"] is True, r_off
    assert r_on["streaming"] is True, r_on
    return {"pass": True, "off_case": r_off, "on_case": r_on,
            "note": "反事实: 整段 part.text -> streaming=False; started/delta -> streaming=True"}


# ---------------------------------------------------------------- direct
def measure_direct(n, deadline_s, key, base):
    url = base.rstrip("/") + "/chat/completions"
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    rows = []
    t_start = time.monotonic()
    for i in range(n):
        if time.monotonic() - t_start > deadline_s:
            rows.append({"i": i, "aborted": "deadline"})
            break
        if avail_mb() < 6144:
            rows.append({"i": i, "aborted": "avail_guard"})
            break
        body = {"model": MODEL, "messages": [{"role": "user", "content": PROMPT}],
                "stream": True, "stream_options": {"include_usage": True},
                "temperature": 0, "max_tokens": 64}
        t0 = time.monotonic()
        rec = {"i": i}
        try:
            first_any = first_content = None
            chunks = 0
            parts = []
            usage = None
            with requests.post(url, headers=headers, json=body, stream=True, timeout=(10, 60)) as r:
                r.raise_for_status()
                for line in r.iter_lines(decode_unicode=True):
                    if time.monotonic() - t0 > 60:
                        rec["aborted"] = "turn_timeout"
                        break
                    if not line or not line.startswith("data:"):
                        continue
                    payload = line[5:].strip()
                    if payload == "[DONE]":
                        break
                    try:
                        obj = json.loads(payload)
                    except Exception:  # noqa: BLE001
                        continue
                    if obj.get("usage"):
                        usage = obj["usage"]
                    delta = (obj.get("choices") or [{}])[0].get("delta") or {}
                    now = time.monotonic()
                    if (delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning")) \
                            and first_any is None:
                        first_any = now - t0
                    if delta.get("content"):
                        if first_content is None:
                            first_content = now - t0
                        parts.append(delta["content"])
                    if delta:
                        chunks += 1
            total = time.monotonic() - t0
            rec.update({"ttft_any_ms": round(first_any * 1000, 1) if first_any is not None else None,
                        "ttft_content_ms": round(first_content * 1000, 1) if first_content is not None else None,
                        "total_ms": round(total * 1000, 1), "chunks": chunks,
                        "text_len": len("".join(parts)), "usage": usage})
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)
            rec["total_ms"] = round((time.monotonic() - t0) * 1000, 1)
        rows.append(rec)
    return {"group": "direct", "target": url, "model": MODEL, "prompt": PROMPT,
            "wall_s": round(time.monotonic() - t_start, 1), "rows": rows,
            "summary": {"ttft_any_ms": stats([r.get("ttft_any_ms") for r in rows]),
                        "ttft_content_ms": stats([r.get("ttft_content_ms") for r in rows]),
                        "total_ms": stats([r.get("total_ms") for r in rows])}}


# ---------------------------------------------------------------- kernel/bridge
def read_events_replay(base, sid, window_s=2.5, after_seq=-1):
    """回放 session 的事件；返回帧列表（含服务端 appended_at_ms）。"""
    url = "%s/api/event?session_id=%s&after_seq=%d" % (base, sid, after_seq)
    frames = []
    cur = {}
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
                    if fr:
                        frames.append(fr)
                    cur = {}
                    if fr and fr["type"] == "session.terminal":
                        break
                continue
            if line.startswith("event:"):
                cur["type"] = line[6:].strip()
            elif line.startswith("data:"):
                cur["data"] = line[5:].strip()
            if time.monotonic() - t0 > window_s + 5:
                break
    except Exception as e:  # noqa: BLE001
        frames.append({"_stream_error": repr(e)})
    return frames


def _parse_frame(cur):
    try:
        row = json.loads(cur.get("data") or "{}")
    except Exception:  # noqa: BLE001
        row = {}
    fr = {"type": cur.get("type"), "seq": row.get("seq"),
          "appended_at_ms": row.get("appended_at_ms")}
    data = row.get("data") or {}
    if cur.get("type") == "message.assistant":
        fr["model"] = {"ttft_ms": data.get("ttft_ms"), "latency_ms": data.get("latency_ms"),
                       "chunks": data.get("chunks"), "stream": data.get("stream"),
                       "model": data.get("model"), "usage": data.get("usage"),
                       "text_len": len(data.get("text") or ""),
                       "tool_intent": data.get("tool_intent")}
    if cur.get("type") in TEXT_TYPES:
        fr["text_len"] = len(data.get("text") or "")
    return fr


def wait_terminal(sid, deadline_mono):
    """统一以核状态为准（核为权威；桥路由后同会话在核侧可见）。"""
    last = None
    while time.monotonic() < deadline_mono:
        try:
            st = requests.get(KERNEL + "/session/" + sid, timeout=(5, 8)).json().get("state")
            last = st
            if st == "terminal":
                return epoch_ms(), st
        except Exception as e:  # noqa: BLE001
            last = "ERR:" + type(e).__name__
        time.sleep(0.06)
    return None, last


def one_turn(base, prefix, session_id, prompt, deadline_mono):
    rec = {"session_id": session_id}
    t_send = epoch_ms()
    rec["t_send_epoch_ms"] = round(t_send, 1)
    body = {"text": prompt} if prefix == "" else {"prompt": {"text": prompt}}
    pr = requests.post(base + prefix + "/session/%s/prompt" % session_id, json=body,
                       timeout=(8, 30))
    rec["prompt_status"] = pr.status_code
    rec["prompt_ack_epoch_ms"] = round(epoch_ms(), 1)
    if pr.status_code >= 400:
        rec["prompt_body"] = pr.text[:400]
        rec["error"] = "prompt_http_%d" % pr.status_code
        return rec
    t_term_client, st = wait_terminal(session_id, deadline_mono)
    rec["state_last"] = st
    rec["t_terminal_client_ms"] = round(t_term_client - t_send, 1) if t_term_client else None
    if t_term_client is None:
        rec["aborted"] = "deadline_wait_terminal"

    frames = read_events_replay(base, session_id)
    clean = [f for f in frames if "_stream_error" not in f]
    # 终端事件在 read-model 可能略滞后：若无 session.terminal，则按已见最大 seq 补一次回放。
    if not any(f.get("type") == "session.terminal" for f in clean):
        seqs = [f.get("seq") for f in clean if isinstance(f.get("seq"), int)]
        if seqs:
            time.sleep(0.2)
            extra = read_events_replay(base, session_id, window_s=1.6, after_seq=max(seqs))
            have = {f.get("seq") for f in clean}
            for f in extra:
                if "_stream_error" in f:
                    rec.setdefault("sse_stream_errors", []).append(f["_stream_error"])
                    continue
                if f.get("seq") not in have:
                    clean.append(f)
    stream_err = next((f["_stream_error"] for f in frames if "_stream_error" in f), None)
    rec["sse_stream_error"] = stream_err
    rec["frame_types"] = [f.get("type") for f in clean]
    rec["classify"] = classify_stream(rec["frame_types"])
    rec["n_frames"] = len(clean)
    rec["frames"] = [{"type": f.get("type"), "seq": f.get("seq"),
                      "appended_at_ms": f.get("appended_at_ms"),
                      "text_len": f.get("text_len")} for f in clean]

    # 服务端时间戳相对 t_send 的毫秒
    def rel(ftype, first=False, pred=None):
        cand = [f for f in clean if f.get("type") == ftype and f.get("appended_at_ms")]
        if pred:
            cand = [f for f in cand if pred(f)]
        if not cand:
            return None
        f = cand[0] if first else cand[-1]
        return round(f["appended_at_ms"] - t_send, 1)

    text_frames = [f for f in clean if f.get("type") in TEXT_TYPES and f.get("appended_at_ms")]
    first_text = text_frames[0] if text_frames else None
    rec["server_message_user_ms"] = rel("message.user", first=True)
    rec["server_status_busy_ms"] = rel("session.status", first=True,
                                       pred=lambda f: True)
    rec["server_first_text_ms"] = (round(first_text["appended_at_ms"] - t_send, 1)
                                   if first_text else None)
    rec["server_terminal_ms"] = rel("session.terminal", first=False)
    rec["first_text_type"] = first_text.get("type") if first_text else None

    assistants = [f for f in clean if f.get("type") == "message.assistant" and f.get("model")]
    if assistants:
        rec["model"] = assistants[-1]["model"]
    return rec


def _extract_sid(created):
    if not isinstance(created, dict):
        return None
    for k in ("session_id", "id"):
        if isinstance(created.get(k), str):
            return created[k]
    data = created.get("data")
    if isinstance(data, dict):
        for k in ("session_id", "id"):
            if isinstance(data.get(k), str):
                return data[k]
    return None


def measure_group(group, n, deadline_s):
    base = KERNEL if group == "kernel" else BRIDGE
    prefix = "" if group == "kernel" else "/api"
    create_body = {"agent": "eureka", "model": {"provider": PROVIDER, "model_id": MODEL},
                   "title": "perf_resp_baseline_" + group}
    hz_before = healthz(base)
    rows = []
    t_start = time.monotonic()
    for i in range(n):
        elapsed = time.monotonic() - t_start
        if elapsed > deadline_s:
            rows.append({"i": i, "aborted": "group_deadline"})
            break
        if avail_mb() < 6144:
            rows.append({"i": i, "aborted": "avail_guard"})
            break
        rec = {"i": i}
        try:
            created = http_json("POST", base + prefix + "/session", json=create_body)
            sid = _extract_sid(created)
            rec["session_id"] = sid
            if not sid:
                rec["error"] = "no_session_id:" + json.dumps(created, ensure_ascii=False)[:200]
            else:
                rec.update(one_turn(base, prefix, sid, PROMPT, t_start + deadline_s))
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)
        rows.append(rec)
        print("[%s %d/%d] sid=%s server_first_text=%s server_terminal=%s model_ttft=%s model_lat=%s stream_frames=%s text_frames=%s"
              % (group, i + 1, n, rec.get("session_id"), rec.get("server_first_text_ms"),
                 rec.get("server_terminal_ms"), (rec.get("model") or {}).get("ttft_ms"),
                 (rec.get("model") or {}).get("latency_ms"),
                 rec.get("classify", {}).get("streaming"), rec.get("classify", {}).get("n_text_frames")),
              flush=True)
    hz_after = healthz(base)
    return {"group": group, "target": base, "model": MODEL, "provider": PROVIDER, "prompt": PROMPT,
            "wall_s": round(time.monotonic() - t_start, 1),
            "healthz_before": hz_before, "healthz_after": hz_after, "rows": rows,
            "summary": {
                "server_first_text_ms": stats([r.get("server_first_text_ms") for r in rows]),
                "server_terminal_ms": stats([r.get("server_terminal_ms") for r in rows]),
                "server_message_user_ms": stats([r.get("server_message_user_ms") for r in rows]),
                "client_terminal_ms": stats([r.get("t_terminal_client_ms") for r in rows]),
                "model_ttft_ms": stats([(r.get("model") or {}).get("ttft_ms") for r in rows]),
                "model_latency_ms": stats([(r.get("model") or {}).get("latency_ms") for r in rows]),
            }}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("group", choices=["direct", "kernel", "bridge", "all", "selftest"])
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--deadline-s", type=float, default=100.0)
    ap.add_argument("--run-id", default=None)
    args = ap.parse_args()
    if args.group == "selftest":
        print(json.dumps(detector_selftest(), ensure_ascii=False, indent=2))
        return
    run_id = args.run_id or datetime.now().strftime("%Y%m%dT%H%M%S")
    outdir = os.path.join(OUT_BASE, "run-" + run_id)
    os.makedirs(outdir, exist_ok=True)
    meta = {"run_id": run_id, "started_at": now_iso(), "avail_mb": avail_mb(),
            "kernel_healthz": healthz(KERNEL), "bridge_healthz": healthz(BRIDGE),
            "prompt": PROMPT, "model": MODEL, "provider": PROVIDER,
            "detector_selftest": detector_selftest()}
    outputs = {}
    groups = ["direct", "kernel", "bridge"] if args.group == "all" else [args.group]
    for g in groups:
        if g == "direct":
            key, base, src = read_credentials()
            meta["credential_source"] = src
            meta["direct_base_url"] = base
            res = measure_direct(args.n, args.deadline_s, key, base)
        else:
            res = measure_group(g, args.n, args.deadline_s)
        outputs[g] = res
        with open(os.path.join(outdir, g + ".json"), "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
    meta["finished_at"] = now_iso()
    meta["avail_mb_end"] = avail_mb()
    with open(os.path.join(outdir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "summaries": {k: v.get("summary") for k, v in outputs.items()}},
                  f, ensure_ascii=False, indent=2)
    print("WROTE " + outdir)
    print(json.dumps({k: v.get("summary") for k, v in outputs.items()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
