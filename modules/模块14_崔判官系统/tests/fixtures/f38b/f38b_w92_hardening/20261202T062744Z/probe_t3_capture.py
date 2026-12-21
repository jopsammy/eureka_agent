import http.client, json, socket, time, sys
from urllib.parse import quote

BRIDGE = "http://127.0.0.1:8770"
sid = sys.argv[1]
out = sys.argv[2]
c = http.client.HTTPConnection("127.0.0.1", 8770, timeout=8)
path = "/api/event?session_id=" + quote(sid, safe="") + "&after_seq=-1"
c.request("GET", path, headers={"Accept": "text/event-stream"})
r = c.getresponse()
bufs = []
frames = []
deadline = time.monotonic() + 12
while time.monotonic() < deadline:
    try:
        line = r.readline()
    except (socket.timeout, TimeoutError, OSError):
        break
    if not line:
        break
    line = line.decode("utf-8", "replace").rstrip("\r\n")
    if line == "":
        if bufs:
            payload = "\n".join(bufs); bufs = []
            try:
                frames.append(json.loads(payload))
            except Exception:
                pass
        continue
    if line.startswith("data:"):
        bufs.append(line[len("data:"):].lstrip())
    elif line.startswith((":", "event:", "id:", "retry:")):
        continue
    else:
        bufs.append(line)
r.close(); c.close()

with open(out, "w", encoding="utf-8") as fh:
    for fr in frames:
        fh.write(json.dumps(fr, ensure_ascii=False) + "\n")

# analysis
types = {}
tool_frames = []
for fr in frames:
    t = str(fr.get("type") or "")
    types[t] = types.get(t, 0) + 1
    if t in ("tool.call", "tool.result", "session.next.tool.called", "session.next.tool.success"):
        tool_frames.append(fr)

print("frames", len(frames), "types", json.dumps(types, ensure_ascii=False))
print("tool_frames", len(tool_frames))
for fr in tool_frames:
    d = fr.get("data") or {}
    print(" -", fr.get("type"), "| keys:", sorted(d.keys()))
    print("     name=", d.get("name"), "ok=", d.get("ok"), "error_code=", d.get("error_code"),
          "content_keys=", sorted((d.get("content") or {}).keys()) if isinstance(d.get("content"), dict) else type(d.get("content")).__name__)
