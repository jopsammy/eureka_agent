# -*- coding: utf-8 -*-
"""Read-only bounded capture of bridge /api/event replay for a completed session.
Captures frame types in arrival order; stops after N bytes or timeout. Does NOT disturb bridge.
"""
import json, socket, sys, time

HOST, PORT = "127.0.0.1", 8770
SID = sys.argv[1] if len(sys.argv) > 1 else "ses_7twusixqewqnzjddhuf2vg"
path = f"/api/event?session_id={SID}"
OUT = r"D:\eureka_agent\test_reports\final_reply_drop_20261209\run_20261209_2002\bridge_replay.txt"

req = (f"GET {path} HTTP/1.1\r\nHost: {HOST}:{PORT}\r\nAccept: text/event-stream\r\n"
       f"Connection: close\r\n\r\n")
buf = b""
deadline = time.time() + 12  # bounded
frames = []  # (arrival_idx, type, brief)
try:
    s = socket.create_connection((HOST, PORT), timeout=5)
    s.sendall(req.encode())
    s.settimeout(3)
    while time.time() < deadline and len(buf) < 3_000_000:
        try:
            chunk = s.recv(65536)
        except socket.timeout:
            continue
        if not chunk:
            break
        buf += chunk
        # parse complete SSE data frames accumulated
    s.close()
except Exception as e:
    print("conn note:", e)

# parse all "data: {json}" lines
text = buf.decode("utf-8", "replace")
idx = 0
for line in text.split("\n"):
    line = line.strip()
    if not line.startswith("data:"):
        continue
    payload = line[5:].strip()
    if not payload:
        continue
    try:
        ev = json.loads(payload)
    except Exception:
        continue
    idx += 1
    t = ev.get("type", "?")
    d = ev.get("data", {}) if isinstance(ev.get("data"), dict) else {}
    brief = ""
    if t.endswith("text.ended") or t.endswith("text.delta") or t == "part.text.ended":
        brief = f"text_len={len(d.get('text') or ev.get('text') or '')}"
    elif t in ("session.terminal", "session.idle"):
        brief = f"reason={d.get('reason') or ev.get('reason')} src={ev.get('source_type')}"
    elif t.endswith("step.ended"):
        brief = f"finish={ev.get('finish') or d.get('finish')}"
    frames.append((idx, t, brief))

# summarize: only show text/step/terminal/idle/message frames in order, plus total
rel = [(i,t,b) for (i,t,b) in frames if any(k in t for k in ("text","step.ended","terminal","idle","message.assistant"))]
with open(OUT, "w", encoding="utf-8") as f:
    f.write(f"# total data frames parsed: {len(frames)}\n")
    f.write(f"# bytes: {len(buf)}\n\n")
    for i,t,b in rel:
        f.write(f"frame#{i:<4} {t:<26} {b}\n")
print("parsed frames:", len(frames), "-> rel:", len(rel), "wrote", OUT)
