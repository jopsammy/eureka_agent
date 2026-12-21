# -*- coding: utf-8 -*-
"""W92 Task1 (live): create ONE real session on the SHARED bridge/kernel, send a
trivial prompt, attach a CheckpointProducer to the shared bridge session replay
face, and verify turn_start(decision_rule=turn_start, pre_exec=True) is produced on
the shared path, with S0 idle/terminal boundary also present (fixed points superset).
Read-only producer attach; does NOT restart shared kernel/bridge; bounded deadline.
"""
from __future__ import annotations
import os, sys, json, socket, time, tempfile, http.client
from urllib.parse import quote, urlsplit

MODULES = r"D:\eureka_agent\modules"
if MODULES not in sys.path:
    sys.path.insert(0, MODULES)
from 模块14_崔判官系统.cui.producer import CheckpointProducer

BRIDGE = "http://127.0.0.1:8770"
WINDOW = float(sys.argv[1]) if len(sys.argv) > 1 else 90.0
EVID = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="w92_t1_live_")


def http_post(path, body):
    p = urlsplit(BRIDGE)
    c = http.client.HTTPConnection(p.hostname, p.port, timeout=20)
    c.request("POST", path, body=json.dumps(body).encode("utf-8"),
              headers={"Content-Type": "application/json", "Accept": "application/json"})
    r = c.getresponse()
    data = r.read().decode("utf-8", "replace")
    c.close()
    return r.status, data


def sse_open(url, timeout):
    p = urlsplit(url)
    c = http.client.HTTPConnection(p.hostname or "127.0.0.1", p.port, timeout=timeout)
    c.request("GET", p.path + ("?" + p.query if p.query else ""),
              headers={"Accept": "text/event-stream", "Cache-Control": "no-cache"})
    return c, c.getresponse()


def main():
    os.makedirs(EVID, exist_ok=True)
    report = {"bridge": BRIDGE, "window_s": WINDOW}
    st, body = http_post("/api/session", {"agent": "eureka"})
    report["create_status"] = st
    report["create_body"] = body[:500]
    try:
        sid = (json.loads(body).get("data") or json.loads(body)).get("id") or \
              (json.loads(body).get("data") or json.loads(body)).get("session_id")
    except Exception:
        sid = None
    report["session_id"] = sid
    if not sid:
        print(json.dumps(report, ensure_ascii=False, indent=2)); return

    tmp = tempfile.mkdtemp(prefix="w92_t1_ws_")
    ws = os.path.join(tmp, "ws"); dd = os.path.join(tmp, "dd"); os.makedirs(ws); os.makedirs(dd)
    producer = CheckpointProducer(ws, dd, bridge_url=BRIDGE + "/api/event")

    pst, pbody = http_post("/api/session/%s/prompt" % sid, {"prompt": {"text": "请只回复一个字：好。不要调用任何工具。"}})
    report["prompt_status"] = pst
    report["prompt_body"] = pbody[:500]

    url = BRIDGE + "/api/event?session_id=" + quote(sid, safe="") + "&after_seq=-1"
    conn, resp = sse_open(url, 8.0)
    report["sse_status"] = resp.status
    deadline = time.monotonic() + WINDOW
    raw_types = {}
    frames = 0
    bufs = []
    start = time.monotonic()
    raw_log = open(os.path.join(EVID, "raw_frames.jsonl"), "w", encoding="utf-8")
    try:
        while time.monotonic() < deadline:
            try:
                line = resp.readline()
            except (socket.timeout, TimeoutError, OSError):
                break
            if not line:
                break
            line = line.decode("utf-8", "replace").rstrip("\r\n")
            if line == "":
                if bufs:
                    payload = "\n".join(bufs); bufs = []
                    frames += 1
                    try:
                        raw = json.loads(payload)
                    except Exception:
                        continue
                    et = str(raw.get("type") or "")
                    raw_types[et] = raw_types.get(et, 0) + 1
                    raw_log.write(json.dumps(raw, ensure_ascii=False) + "\n"); raw_log.flush()
                    producer.feed(raw)
                    if et == "session.terminal":
                        break
                continue
            if line.startswith("data:"):
                bufs.append(line[len("data:"):].lstrip())
            elif line.startswith((":", "event:", "id:", "retry:")):
                continue
            else:
                bufs.append(line)
    finally:
        raw_log.close()
        resp.close(); conn.close()

    snap = producer.snapshot()
    turns = producer.turn_starts
    sess = (snap.get("sessions") or {}).get(sid) or {}
    hist = snap.get("history") or []
    report.update({
        "elapsed_s": round(time.monotonic() - start, 3),
        "frames": frames,
        "raw_types": raw_types,
        "message_user_seen": raw_types.get("message.user", 0),
        "turn_starts": turns,
        "turn_start_count": len(turns),
        "s0_boundary_turn_counter": sess.get("turn_counter"),
        "s0_idle_terminal_seen": raw_types.get("session.terminal", 0) + raw_types.get("session.idle", 0),
        "history_kinds": sorted({h.get("kind") for h in hist}),
        "all_decision_rules": sorted({t.get("decision_rule") for t in turns}),
        "all_pre_exec": sorted({t.get("pre_exec") for t in turns}),
        "fixed_points_superset_s0": bool(turns) and (raw_types.get("session.terminal", 0) + raw_types.get("session.idle", 0)) >= 1,
    })
    with open(os.path.join(EVID, "task1_live.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("EVID", EVID)


if __name__ == "__main__":
    main()
