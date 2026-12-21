"""Phase-2 A: capture bridge SSE frames for a real turn to prove whether
reasoning frames are emitted and under which `type`. Read-only, code-level
deadline, single-shot, no child procs. Does NOT touch human Cherry session.

Writes frames.jsonl + summary.json next to this file.
"""
import json, os, sys, threading, time, urllib.request

BRIDGE = os.environ.get("EUREKA_BRIDGE", "http://127.0.0.1:8770").rstrip("/")
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(OUT_DIR, "frames.jsonl")
SUMMARY = os.path.join(OUT_DIR, "summary.json")
PROMPT = os.environ.get("EUREKA_PROBE_PROMPT",
                        "一个笼子里有鸡和兔共35个头、94只脚，请先简要推理，再给出鸡和兔各几只。")
CAPTURE_S = float(os.environ.get("EUREKA_PROBE_CAPTURE_S", "40"))
DEADLINE = 110.0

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
        frames.append({"ev": "__error__", "data": json.dumps({"err": str(e)}), "ts": time.time()-t0})
        stop.set(); return
    cur_event = ""; last = time.time(); start = time.time()
    while not stop.is_set():
        if time.time() - start > CAPTURE_S or time.time() - t0 > DEADLINE:
            break
        if time.time() - last > 30:  # stall window
            frames.append({"ev": "__stall__", "data": "", "ts": round(time.time()-t0,4)})
            break
        line = resp.readline()
        if not line:
            if time.time() - last > 2: break
            time.sleep(0.02); continue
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
                frames.append({"ev": cur_event, "data": data, "ts": round(time.time()-t0,4)})
            cur_event = ""
    try: resp.close()
    except Exception: pass

def main():
    t0 = time.time()
    created = post_json("/api/session", {"agent": "eureka",
                                         "model": {"id": "deepseek-flash", "providerID": "Cherry-deepseek"}})
    sid = parse_sid(created)
    if not sid:
        print(json.dumps({"phase":"create_failed","resp":created[:400]})); return 1
    frames = []; stop = threading.Event()
    th = threading.Thread(target=sse_reader, args=(sid, frames, stop, t0), daemon=True); th.start()
    time.sleep(0.6)
    t_prompt = time.time() - t0
    try:
        post_json("/api/session/%s/prompt" % sid, {"prompt": {"text": PROMPT}})
    except Exception as e:
        stop.set(); print(json.dumps({"phase":"prompt_failed","err":str(e),"sid":sid})); return 2
    th.join(timeout=CAPTURE_S + 8)
    stop.set()
    with open(FRAMES, "w", encoding="utf-8") as f:
        for fr in frames:
            f.write(json.dumps({"ev":fr["ev"],"data":fr["data"],"ts":fr["ts"]}, ensure_ascii=False)+"\n")
    types = {}
    reasoning = []; text = []
    for fr in frames:
        try: v = json.loads(fr["data"]) if fr["data"] else {}
        except Exception: v = {}
        ty = str(v.get("type") or v.get("event") or fr["ev"] or "")
        types[ty] = types.get(ty, 0) + 1
        low = ty.lower()
        if "reasoning" in low: reasoning.append({"type":ty,"ts":fr["ts"]})
        if "text" in low and "delta" in low: text.append({"type":ty,"ts":fr["ts"]})
    summary = {
        "bridge": BRIDGE, "session_id": sid, "prompt": PROMPT,
        "total_frames": len(frames), "prompt_post_ts": round(t_prompt,3),
        "type_histogram": types,
        "reasoning_frames": len(reasoning), "reasoning_first_ts": reasoning[0]["ts"] if reasoning else None,
        "reasoning_sample_types": sorted({r["type"] for r in reasoning}),
        "text_delta_frames": len(text), "text_first_ts": text[0]["ts"] if text else None,
        "text_sample_types": sorted({t["type"] for t in text}),
        "capture_wall_s": round(time.time()-t0,2),
    }
    with open(SUMMARY, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
