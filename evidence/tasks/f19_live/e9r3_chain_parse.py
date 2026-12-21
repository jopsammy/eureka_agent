import json, re, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

path = sys.argv[1]
lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
print("total_events:", len(lines))
types = {}
sessions = []
texts_all = []
sha_lines = set()
markers = set()
for ln in lines:
    if not ln.strip():
        continue
    try:
        ev = json.loads(ln)
    except Exception:
        print("PARSE_FAIL:", ln[:120])
        continue
    s = json.dumps(ev, ensure_ascii=False)
    t = ev.get("type")
    # some streams nest type under event/data
    if t is None:
        d = ev.get("data") or ev.get("event") or {}
        t = d.get("type") if isinstance(d, dict) else "?"
    types[t] = types.get(t, 0) + 1
    for m in re.finditer(r'"sessionID":"(ses_[A-Za-z0-9_]+)"', s):
        if m.group(1) not in sessions:
            sessions.append(m.group(1))
    for m in re.finditer(r'"parentID":"(ses_[A-Za-z0-9_]+)"', s):
        pass
    for m in re.finditer(r"PATH=\S{0,140}|SIZE=\d+|SHA256=[A-Fa-f0-9]{64}|TOOLS=[A-Za-z0-9_,./ \\-]{0,90}", s):
        sha_lines.add(m.group(0).rstrip("\\\""))
    for m in re.finditer(r"TODOWRITE_AVAILABLE=(YES|NO)|task tool|no task|not available|unknown tool|[Nn]o such tool", s):
        markers.add(m.group(0))
    texts_all.append(s)

print("event_types:", types)
print("sessions_seen:", sessions)
print()
print("=== PATH/SIZE/SHA256/TOOLS lines ===")
for x in sorted(sha_lines):
    print(x)
print()
print("=== negative/counterfactual markers ===")
for x in sorted(markers):
    print(x)
print()
print("=== sessions + parents (parentID context) ===")
for ln in lines:
    try:
        ev = json.loads(ln)
    except Exception:
        continue
    s = json.dumps(ev, ensure_ascii=False)
    if '"parentID"' in s:
        for m in re.finditer(r'"id":"(ses_[A-Za-z0-9_]+)","[^}]{0,80}?"parentID":"(ses_[A-Za-z0-9_]+)"', s):
            print("CHILD:", m.group(1), "PARENT:", m.group(2))
