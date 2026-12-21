#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断：区分「事件不可读（数据/锁）」vs「流投递饥饿（SSE 写/读）」。
同时开两条通道：
  A) live SSE 流（记录每帧 recv epoch）
  B) 高频 fresh GET /api/event?after_seq=<last> 轮询（记录每个新事件“可被新请求读到”的时间）
若 B 早于 A 很多 -> SSE 流投递饥饿；若 B≈A 且都晚 -> 读路径/数据被阻塞。
单 run <=120s。
"""
import json, os, threading, time
import requests

BASE = "http://127.0.0.1:23336"
MODEL = "deepseek-flash"; PROVIDER = "Cherry-deepseek"
PROMPT = "请使用 bash 工具执行命令 `echo hi`，拿到工具返回结果后，只回复 ok。"


def ems():
    return time.time() * 1000.0


def extract_sid(p):
    if not isinstance(p, dict):
        return None
    for k in ("session_id", "id"):
        if isinstance(p.get(k), str):
            return p[k]
    d = p.get("data")
    if isinstance(d, dict):
        for k in ("session_id", "id"):
            if isinstance(d.get(k), str):
                return d[k]
    return None


def parse_sse(raw_lines, cur, out):
    pass


def stream_reader(sid, t_send, frames, stop):
    url = "%s/api/event?session_id=%s&after_seq=-1" % (BASE, sid)
    cur = {}
    try:
        r = requests.get(url, stream=True, timeout=(8, 30))
        for raw in r.iter_lines(decode_unicode=False):
            if stop.is_set():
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
                    att = row.get("appended_at_ms")
                    frames.append({"type": cur.get("type"), "seq": row.get("seq"),
                                   "appended_rel": round(att - t_send, 1) if isinstance(att, (int, float)) else None,
                                   "recv_rel": round(recv - t_send, 1),
                                   "delivery": round(recv - att, 1) if isinstance(att, (int, float)) else None})
                    cur = {}
                continue
            if line.startswith("event:"):
                cur["type"] = line[6:].strip()
            elif line.startswith("data:"):
                cur["data"] = cur.get("data", "") + line[5:].strip()
        r.close()
    except Exception as e:  # noqa: BLE001
        frames.append({"_err": repr(e)})


def poller(sid, t_send, seen, stop):
    cursor = -1
    while not stop.is_set():
        try:
            r = requests.get(BASE + "/api/event?session_id=%s&after_seq=%d" % (sid, cursor),
                             stream=True, timeout=(4, 2))
            got = False
            cur = {}
            for raw in r.iter_lines(decode_unicode=False):
                if raw is None:
                    continue
                line = raw.decode("utf-8", "replace").rstrip("\r")
                if line == "":
                    if cur:
                        try:
                            row = json.loads(cur.get("data") or "{}")
                        except Exception:  # noqa: BLE001
                            row = {}
                        seq = row.get("seq")
                        if isinstance(seq, int) and seq > cursor:
                            cursor = seq
                            got = True
                            att = row.get("appended_at_ms")
                            seen.append({"type": cur.get("type"), "seq": seq,
                                         "appended_rel": round(att - t_send, 1) if isinstance(att, (int, float)) else None,
                                         "fetchable_rel": round(ems() - t_send, 1)})
                            if cur.get("type") == "session.terminal":
                                stop.set()
                                r.close(); return
                    cur = {}
                    continue
                if line.startswith("event:"):
                    cur["type"] = line[6:].strip()
                elif line.startswith("data:"):
                    cur["data"] = cur.get("data", "") + line[5:].strip()
            r.close()
            if not got:
                time.sleep(0.03)
        except Exception:  # noqa: BLE001
            time.sleep(0.05)


def main():
    t_start = time.monotonic()
    create = requests.post(BASE + "/session", json={"agent": "eureka",
                          "model": {"provider": PROVIDER, "model_id": MODEL},
                          "title": "leafT_delivery_diag"}, timeout=(8, 20))
    sid = extract_sid(create.json())
    print("sid", sid)
    t_send = ems()
    frames, seen = [], []
    stop = threading.Event()
    th1 = threading.Thread(target=stream_reader, args=(sid, t_send, frames, stop), daemon=True)
    th2 = threading.Thread(target=poller, args=(sid, t_send, seen, stop), daemon=True)
    th1.start(); th2.start()
    time.sleep(0.12)
    requests.post(BASE + "/session/%s/prompt" % sid, json={"text": PROMPT}, timeout=(8, 30))
    # 等待 terminal（poller 会 set stop）或 deadline
    dl = t_start + 110
    while time.monotonic() < dl and not stop.is_set():
        time.sleep(0.1)
    stop.set()
    th1.join(timeout=2); th2.join(timeout=2)
    out = {"session_id": sid, "t_send": round(t_send, 1),
           "stream_frames": frames, "poll_seen": seen}
    os.makedirs("run_diag", exist_ok=True)
    with open("run_diag/delivery_diag.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("STREAM:")
    for f in frames:
        print("  ", f.get("type"), "app", f.get("appended_rel"), "recv", f.get("recv_rel"), "deliv", f.get("delivery"))
    print("POLL(fetchable):")
    for s in seen:
        print("  ", s.get("type"), "app", s.get("appended_rel"), "fetchable", s.get("fetchable_rel"))
    print("WROTE run_diag/delivery_diag.json elapsed", round(time.monotonic() - t_start, 1))


if __name__ == "__main__":
    main()
