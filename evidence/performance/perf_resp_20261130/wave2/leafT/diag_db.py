#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诊断2：DB 真相可见时间 vs API/SSE 可见时间。
并发：(A) SSE 流收帧；(B) 每 ~50ms 只读查 truth_eureka.db 该会话新事件行的最低 appended_at_ms。
用途：若 DB 在 appended_at_ms 附近即可见，而 API 明显更晚 -> 读 API 路径被阻塞（非写入延迟）。
"""
import json, os, sqlite3, threading, time
import requests

BASE = "http://127.0.0.1:23336"
DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
MODEL = "deepseek-flash"; PROVIDER = "Cherry-deepseek"
PROMPT = "请使用 bash 工具执行命令 `echo hi`，拿到工具返回结果后，只回复 ok。"


def ems():
    return time.time() * 1000.0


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


def db_poller(sid, t_send, seen, stop):
    c = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)
    tracked = {}
    while not stop.is_set():
        try:
            for typ, cnt in c.execute(
                    "SELECT type, count(*) FROM event WHERE aggregate_id=? GROUP BY type", (sid,)):
                tracked[typ] = cnt
            now = ems()
            # 记录每个类型“首次在 DB 中出现”的时刻（相对 t_send）
            row = {"t": round(now - t_send, 1), "seen": dict(tracked)}
            seen.append(row)
        except Exception as e:  # noqa: BLE001
            seen.append({"t": round(ems() - t_send, 1), "err": repr(e)})
        time.sleep(0.05)
    c.close()


def main():
    t0 = time.monotonic()
    cr = requests.post(BASE + "/session", json={"agent": "eureka",
                       "model": {"provider": PROVIDER, "model_id": MODEL},
                       "title": "leafT_db_diag"}, timeout=(8, 20))
    sid = sid_of(cr.json())
    print("sid", sid)
    t_send = ems()
    frames, seen = [], []
    stop = threading.Event()
    th1 = threading.Thread(target=stream_reader, args=(sid, t_send, frames, stop), daemon=True)
    th2 = threading.Thread(target=db_poller, args=(sid, t_send, seen, stop), daemon=True)
    th1.start(); th2.start()
    time.sleep(0.12)
    requests.post(BASE + "/session/%s/prompt" % sid, json={"text": PROMPT}, timeout=(8, 30))
    dl = t0 + 110
    while time.monotonic() < dl and not any(f.get("type") == "session.terminal" for f in frames):
        time.sleep(0.1)
    time.sleep(0.3)
    stop.set()
    th1.join(timeout=2); th2.join(timeout=2)

    # 从 DB 轮询序列推出每个类型首次出现时刻
    first_db = {}
    for row in seen:
        if "seen" not in row:
            continue
        for typ, cnt in row["seen"].items():
            if cnt > 0 and typ not in first_db:
                first_db[typ] = row["t"]
    out = {"session_id": sid, "t_send": round(t_send, 1),
           "stream_frames": frames, "first_db_visible_rel": first_db,
           "db_poll_samples": len(seen)}
    os.makedirs("run_diag", exist_ok=True)
    with open("run_diag/db_vs_api_diag.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    # 对照：每个关键类型 stream 首见 vs db 首见
    def first_stream(typ):
        c = [f for f in frames if f.get("type") == typ and f.get("recv_rel") is not None]
        return c[0]["recv_rel"] if c else None
    print("\n%-22s %12s %12s" % ("type", "stream_recv", "db_first"))
    for typ in ("session.created", "message.assistant", "tool.call", "tool.result",
                "part.reasoning.started", "part.text", "session.terminal"):
        print("%-22s %12s %12s" % (typ, first_stream(typ), first_db.get(typ)))
    print("WROTE run_diag/db_vs_api_diag.json elapsed", round(time.monotonic() - t0, 1))


if __name__ == "__main__":
    main()
