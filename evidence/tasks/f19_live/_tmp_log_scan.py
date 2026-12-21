# -*- coding: utf-8 -*-
import io
import json
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
p = sys.argv[1]
t0 = sys.argv[2]  # HH:MM:SS
t1 = sys.argv[3]
kw = sys.argv[4] if len(sys.argv) > 4 else None
rows = []
for ln in open(p, encoding="utf-8", errors="replace"):
    if '"timestamp":"' not in ln:
        continue
    ts = ln.split('"timestamp":"', 1)[-1].split('"', 1)[0]
    t = ts[-8:]
    if not (t0 <= t <= t1):
        continue
    try:
        j = json.loads(ln)
    except Exception:
        continue
    if kw and kw.lower() not in ln.lower():
        continue
    extra = {k: j[k] for k in ("error", "statusCode", "method", "path", "sessionId", "cause",
                               "result", "state", "level", "message") if k in j}
    rows.append([t, extra.get("level"), (extra.get("message") or "")[:110], extra])
for r in rows[:120]:
    e = r[3]
    slim = {k: v for k, v in e.items() if k not in ("level", "message")}
    print(r[0], "|", r[1], "|", r[2], "|", str(slim)[:220])
print("total", len(rows))
