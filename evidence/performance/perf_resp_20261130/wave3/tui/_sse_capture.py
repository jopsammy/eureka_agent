"""Capture live bridge SSE frames while a real prompt streams, to prove
incremental delta frames arrive over time (real provider = deepseek-flash).

Code-level deadline; short single-shot observation (no long loops). Writes:
  sse_capture_frames.jsonl   # one {"event","data"} per captured frame (session-scoped)
  sse_capture_summary.json   # timing + incremental-growth summary
Only reads the bridge (no keys touched). Cleanup: none needed (no child procs).
"""
import json, os, sys, threading, time, urllib.request, urllib.error

BRIDGE = os.environ.get("EUREKA_BRIDGE", "http://127.0.0.1:8770").rstrip("/")
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(OUT_DIR, "sse_capture_frames.jsonl")
SUMMARY = os.path.join(OUT_DIR, "sse_capture_summary.json")
PROMPT = os.environ.get("EUREKA_PROBE_PROMPT", "请从1数到30，用空格分隔，只输出数字，不要解释。")
CAPTURE_S = float(os.environ.get("EUREKA_PROBE_CAPTURE_S", "20"))

def post_json(path, obj):
    data = json.dumps(obj).encode()
    req = urllib.request.Request(BRIDGE + path, data=data,
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode()

def parse_sid(resp):
    try:
        v = json.loads(resp)
    except Exception:
        return ""
    d = v.get("data", v)
    if isinstance(d, dict):
        return d.get("id", "") or ""
    return v.get("id", "") or ""

def sse_reader(sid, frames, stop, t0):
    try:
        req = urllib.request.Request(BRIDGE + "/api/event", headers={"Accept": "text/event-stream"})
        resp = urllib.request.urlopen(req, timeout=5)
    except Exception as e:
        frames.append({"event": "__error__", "data": json.dumps({"err": str(e)}), "ts": time.time()-t0})
        stop.set()
        return
    cur_event = ""
    buf = []
    last = time.time()
    while not stop.is_set():
        if time.time() - last > CAPTURE_S:
            break
        line = resp.readline()
        if not line:
            if time.time() - last > 2:
                break
            time.sleep(0.02)
            continue
        last = time.time()
        try:
            s = line.decode("utf-8", "replace").rstrip("\r\n")
        except Exception:
            continue
        if s.startswith("event:"):
            cur_event = s[6:].strip()
        elif s.startswith("data:"):
            data = s[5:].strip()
            if sid and sid in data:
                frames.append({"event": cur_event, "data": data, "ts": round(time.time()-t0, 4)})
                buf.append(data)
            cur_event = ""
    try:
        resp.close()
    except Exception:
        pass

def main():
    t0 = time.time()
    created = post_json("/api/session", {"agent": "eureka",
                                          "model": {"id": "deepseek-flash", "providerID": "deepseek"}})
    sid = parse_sid(created)
    if not sid:
        print(json.dumps({"phase": "create_failed", "resp": created[:300]}))
        return 1
    frames = []
    stop = threading.Event()
    th = threading.Thread(target=sse_reader, args=(sid, frames, stop, t0), daemon=True)
    th.start()
    time.sleep(0.6)  # let the SSE subscription attach
    t_prompt = time.time() - t0
    try:
        post_json("/api/session/%s/prompt" % sid, {"prompt": {"text": PROMPT}})
    except Exception as e:
        stop.set()
        print(json.dumps({"phase": "prompt_failed", "err": str(e), "sid": sid}))
        return 2
    # Wait out the capture window (bounded by CAPTURE_S) or until reader ends.
    th.join(timeout=CAPTURE_S + 5)
    stop.set()

    # Persist session-scoped frames for adapter replay.
    with open(FRAMES, "w", encoding="utf-8") as f:
        for fr in frames:
            f.write(json.dumps({"event": fr["event"], "data": fr["data"]}, ensure_ascii=False) + "\n")

    # Incremental summary: how many content frames, spread over time.
    content_types = {}
    delta_ts = []
    for fr in frames:
        try:
            v = json.loads(fr["data"])
        except Exception:
            continue
        ty = str(v.get("type") or v.get("event") or fr["event"] or "")
        content_types[ty] = content_types.get(ty, 0) + 1
        low = ty.lower()
        if "delta" in low or "text" in low or "reasoning" in low or "message" in low or "part" in low:
            delta_ts.append(fr["ts"])
    spread = (max(delta_ts) - min(delta_ts)) if len(delta_ts) >= 2 else 0.0
    summary = {
        "bridge": BRIDGE,
        "provider": "deepseek-flash",
        "session_id": sid,
        "prompt": PROMPT,
        "total_frames": len(frames),
        "content_delta_frames": len(delta_ts),
        "content_first_ts": min(delta_ts) if delta_ts else None,
        "content_last_ts": max(delta_ts) if delta_ts else None,
        "content_spread_s": round(spread, 3),
        "incremental": (len(delta_ts) >= 3 and spread >= 0.5),
        "frame_type_histogram": content_types,
        "capture_window_s": round(time.time()-t0, 2),
        "prompt_post_ts": round(t_prompt, 3),
        "verdict_note": "incremental=true means >=3 content frames spread over >=0.5s => the bridge streamed progressively, not one batch.",
    }
    with open(SUMMARY, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
