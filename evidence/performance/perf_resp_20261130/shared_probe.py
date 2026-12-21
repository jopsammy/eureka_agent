#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""共享栈首可见延迟探针（kernel / bridge，长答+短答）。只测量，不改产品代码。

用法:
  python shared_probe.py --base http://127.0.0.1:23336 --prefix '' --n 6 --n-short 3 --out run-shared-on/kernel.json
  python shared_probe.py --base http://127.0.0.1:8770  --prefix /api --n 4 --n-short 2 --out run-shared-on/bridge.json

口径:
  首可见 = 最早 (part.text.started/delta | part.reasoning.started/delta) 的 appended_at_ms - t_send
  首文本 = 最早 part.text.started/delta 的 appended_at_ms - t_send
  total  = session.terminal appended_at_ms - t_send
约束: 单次 <=120s 代码级 deadline, avail>=6144MB。密钥不打印。
"""
import argparse, ctypes, json, os, statistics, time
from datetime import datetime, timezone
import requests

KERNEL = "http://127.0.0.1:23336"
MODEL = "deepseek-flash"
PROVIDER = "Cherry-deepseek"
PROMPT_LONG = "请用大约150个字，简明介绍光合作用的原理与两个阶段。"
PROMPT_SHORT = "用一句话回答：1+1=? 只给出结果。"
TEXT_TYPES = ("part.text", "part.text.started", "part.text.delta", "part.text.ended")
REASON_TYPES = ("part.reasoning", "part.reasoning.started", "part.reasoning.delta", "part.reasoning.ended")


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
    s = sorted(vals)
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


def http_json(method, url, **kw):
    kw.setdefault("timeout", (8, 30))
    r = requests.request(method, url, **kw)
    r.raise_for_status()
    return r.json()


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


def read_events_replay(base, sid, window_s=3.0, after_seq=-1):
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
            if time.monotonic() - t0 > window_s + 6:
                break
    except Exception as e:  # noqa: BLE001
        frames.append({"_stream_error": repr(e)})
    return frames


def _parse_frame(cur):
    try:
        row = json.loads(cur.get("data") or "{}")
    except Exception:  # noqa: BLE001
        row = {}
    fr = {"type": cur.get("type"), "seq": row.get("seq"), "appended_at_ms": row.get("appended_at_ms")}
    data = row.get("data") or {}
    if cur.get("type") == "message.assistant":
        fr["model"] = {"ttft_ms": data.get("ttft_ms"), "latency_ms": data.get("latency_ms"),
                       "chunks": data.get("chunks"), "stream": data.get("stream"),
                       "usage": data.get("usage"), "text_len": len(data.get("text") or ""),
                       "reasoning_len": len(data.get("reasoning") or "")}
    if cur.get("type") in TEXT_TYPES or cur.get("type") in REASON_TYPES:
        fr["text_len"] = len(data.get("text") or "")
    return fr


def wait_terminal(sid, deadline_mono):
    while time.monotonic() < deadline_mono:
        try:
            st = requests.get(KERNEL + "/session/" + sid, timeout=(5, 8)).json().get("state")
            if st == "terminal":
                return st
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.06)
    return None


def one_turn(base, prefix, prompt, deadline_mono):
    rec = {}
    create_body = {"agent": "eureka", "model": {"provider": PROVIDER, "model_id": MODEL},
                   "title": "perf_shared_probe"}
    created = http_json("POST", base + prefix + "/session", json=create_body)
    sid = _extract_sid(created)
    rec["session_id"] = sid
    t_send = epoch_ms()
    rec["t_send_epoch_ms"] = round(t_send, 1)
    body = {"text": prompt} if prefix == "" else {"prompt": {"text": prompt}}
    pr = requests.post(base + prefix + "/session/%s/prompt" % sid, json=body, timeout=(8, 30))
    rec["prompt_status"] = pr.status_code
    if pr.status_code >= 400:
        rec["error"] = "prompt_http_%d" % pr.status_code
        return rec
    st = wait_terminal(sid, deadline_mono)
    rec["state_last"] = st
    frames = read_events_replay(base, sid)
    clean = [f for f in frames if "_stream_error" not in f]
    if not any(f.get("type") == "session.terminal" for f in clean):
        seqs = [f.get("seq") for f in clean if isinstance(f.get("seq"), int)]
        if seqs:
            time.sleep(0.2)
            extra = read_events_replay(base, sid, window_s=1.8, after_seq=max(seqs))
            have = {f.get("seq") for f in clean}
            clean += [f for f in extra if "_stream_error" not in f and f.get("seq") not in have]
    rec["frame_types"] = [f.get("type") for f in clean]
    rec["n_frames"] = len(clean)

    def first_rel(types):
        c = [f for f in clean if f.get("type") in types and isinstance(f.get("appended_at_ms"), (int, float))]
        return round(c[0]["appended_at_ms"] - t_send, 1) if c else None

    def last_rel(ftype):
        c = [f for f in clean if f.get("type") == ftype and isinstance(f.get("appended_at_ms"), (int, float))]
        return round(c[-1]["appended_at_ms"] - t_send, 1) if c else None

    # first_visible 统一口径（OFF 单条形 + ON 生命周期形都能命中首可见）
    fv_all = ("part.text.started", "part.text.delta", "part.text",
              "part.reasoning.started", "part.reasoning.delta", "part.reasoning")
    rec["first_visible_ms"] = first_rel(fv_all)
    rec["first_text_ms"] = first_rel(("part.text.started", "part.text.delta", "part.text"))
    rec["first_reasoning_ms"] = first_rel(("part.reasoning.started", "part.reasoning.delta", "part.reasoning"))
    rec["terminal_ms"] = last_rel("session.terminal")

    def last_in(types):
        c = [f for f in clean if f.get("type") in types and isinstance(f.get("appended_at_ms"), (int, float))]
        return round(c[-1]["appended_at_ms"] - t_send, 1) if c else None

    # completion proxy（规避 session.terminal data 行投递异常，承 baseline §4.4）
    rec["last_text_ms"] = last_in(("part.text.ended", "part.text.delta", "part.text"))
    rec["last_reasoning_ms"] = last_in(("part.reasoning.ended", "part.reasoning.delta", "part.reasoning"))
    fv = rec["first_visible_ms"]; lt = rec["last_text_ms"] or rec["last_reasoning_ms"]
    rec["stream_window_ms"] = round(lt - fv, 1) if (fv is not None and lt is not None) else None
    rec["streaming"] = bool(("part.text.started" in rec["frame_types"]) or ("part.text.delta" in rec["frame_types"])
                            or ("part.reasoning.started" in rec["frame_types"]) or ("part.reasoning.delta" in rec["frame_types"]))
    # token 正确性：ended/single 长度 vs assistant
    assistants = [f for f in clean if f.get("type") == "message.assistant"]
    if assistants:
        a = assistants[-1].get("model") or {}
        rec["assistant_text_len"] = a.get("text_len")
        rec["assistant_reasoning_len"] = a.get("reasoning_len")
        rec["assistant_ttft_ms"] = a.get("ttft_ms")
        rec["assistant_latency_ms"] = a.get("latency_ms")
        rec["assistant_chunks"] = a.get("chunks")
        rec["assistant_usage"] = a.get("usage")
        end_text = [f for f in clean if f.get("type") in ("part.text.ended", "part.text")]
        if end_text:
            rec["batched_text_len"] = end_text[-1].get("text_len")
        end_reason = [f for f in clean if f.get("type") in ("part.reasoning.ended", "part.reasoning")]
        if end_reason:
            rec["batched_reasoning_len"] = end_reason[-1].get("text_len")
    return rec


def run(args):
    rows = []
    t_start = time.monotonic()
    deadline = t_start + args.deadline_s
    plan = [("long", PROMPT_LONG, args.n), ("short", PROMPT_SHORT, args.n_short)]
    for tag, prompt, cnt in plan:
        for i in range(cnt):
            if time.monotonic() > deadline:
                rows.append({"tag": tag, "i": i, "aborted": "deadline"}); break
            if avail_mb() < 6144:
                rows.append({"tag": tag, "i": i, "aborted": "avail_guard"}); break
            try:
                rec = one_turn(args.base, args.prefix, prompt, deadline)
            except Exception as e:  # noqa: BLE001
                rec = {"error": repr(e)}
            rec["tag"] = tag
            rec["i"] = i
            rows.append(rec)
            print("[%s %s %d] fv=%s text=%s reason=%s total=%s stream=%s frames=%s"
                  % (args.base, tag, i, rec.get("first_visible_ms"), rec.get("first_text_ms"),
                     rec.get("first_reasoning_ms"), rec.get("terminal_ms"), rec.get("streaming"),
                     rec.get("n_frames")), flush=True)
    out = {"base": args.base, "prefix": args.prefix, "prompt_long": PROMPT_LONG,
           "prompt_short": PROMPT_SHORT, "avail_mb_start": avail_mb(), "rows": rows,
           "summary": {
               "long_first_visible_ms": stats([r.get("first_visible_ms") for r in rows if r.get("tag") == "long"]),
               "long_first_text_ms": stats([r.get("first_text_ms") for r in rows if r.get("tag") == "long"]),
               "long_last_text_ms": stats([r.get("last_text_ms") for r in rows if r.get("tag") == "long"]),
               "long_stream_window_ms": stats([r.get("stream_window_ms") for r in rows if r.get("tag") == "long"]),
               "long_terminal_ms": stats([r.get("terminal_ms") for r in rows if r.get("tag") == "long"]),
               "long_model_ttft_ms": stats([r.get("assistant_ttft_ms") for r in rows if r.get("tag") == "long"]),
               "long_model_latency_ms": stats([r.get("assistant_latency_ms") for r in rows if r.get("tag") == "long"]),
               "short_first_visible_ms": stats([r.get("first_visible_ms") for r in rows if r.get("tag") == "short"]),
               "short_terminal_ms": stats([r.get("terminal_ms") for r in rows if r.get("tag") == "short"]),
               "long_streaming_count": sum(1 for r in rows if r.get("tag") == "long" and r.get("streaming")),
               "long_n": sum(1 for r in rows if r.get("tag") == "long"),
           }}
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("WROTE " + args.out)
    print(json.dumps(out["summary"], ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--prefix", default="")
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--n-short", type=int, default=3)
    ap.add_argument("--deadline-s", type=float, default=115.0)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    run(args)


if __name__ == "__main__":
    main()
