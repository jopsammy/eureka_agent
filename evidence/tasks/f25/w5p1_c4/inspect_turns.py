# -*- coding: utf-8 -*-
import json, os, sqlite3, pathlib
DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
ROOT = pathlib.Path(r"D:\eureka_agent")
OUT = ROOT / "test_reports" / "f25" / "w5p1_c4"


def parts_of(c, mid):
    out = []
    for (pd,) in c.execute("SELECT data FROM part WHERE message_id=? ORDER BY time_created", (mid,)).fetchall():
        try:
            out.append(json.loads(pd))
        except Exception:
            pass
    return out


def msg_text(parts):
    return "".join(p.get("text", "") for p in parts if isinstance(p, dict) and p.get("type") == "text")


c = sqlite3.connect(DB)
b2 = json.loads((OUT / "b2_continue.json").read_text(encoding="utf-8"))
sid = b2["kernel_session"]["id"]
nonce = b2["nonce"]
seen = False
tools = {}
writes = []
for mid, data, ts in c.execute("SELECT id,data,time_created FROM message WHERE session_id=? ORDER BY time_created", (sid,)).fetchall():
    try:
        inf = json.loads(data)
    except Exception:
        continue
    ps = parts_of(c, mid)
    if inf.get("role") == "user" and nonce in msg_text(ps):
        seen = True
    if not seen:
        continue
    for p in ps:
        if isinstance(p, dict) and p.get("type") == "tool":
            t = (p.get("tool") or "").lower()
            st = p.get("state") or {}
            inp = st.get("input") or {}
            tools[t] = tools.get(t, 0) + 1
            fp = str(inp.get("filePath") or inp.get("path") or "")
            if t in ("write", "edit", "multiedit", "apply_patch", "patch"):
                writes.append({"tool": t, "path": fp, "status": st.get("status")})
print("EUREKA tools after b2:", json.dumps(tools, ensure_ascii=True))
print("EUREKA writes after b2:", json.dumps(writes, ensure_ascii=False))

# GN-004 sessions created in window
print("--- GN-004 sessions ---")
rows = c.execute("SELECT id,title,time_created,parent_id FROM session WHERE agent='GN-004' ORDER BY time_created DESC LIMIT 10").fetchall()
for gid, title, created, parent in rows:
    if created < 1794087000000:
        continue
    msgs = c.execute("SELECT id,data FROM message WHERE session_id=? ORDER BY time_created", (gid,)).fetchall()
    first_user = ""
    for mid, data in msgs:
        try:
            inf = json.loads(data)
        except Exception:
            continue
        if inf.get("role") == "user":
            first_user = msg_text(parts_of(c, mid))
            break
    print(gid, title, "parent=", parent)
    print("  first_user:", first_user[:260].replace("\n", " | "))
c.close()

# submission ledger
print("--- f25-plan-landed submissions ---")
p = ROOT / "modules" / "模块3_控制面闸门" / "data" / "submission_events.jsonl"
ids = {}
for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
    if "f25-plan-landed" not in line:
        continue
    try:
        ev = json.loads(line)
    except Exception:
        continue
    ids.setdefault(ev.get("submission_id"), []).append(ev.get("event_type"))
for k, v in ids.items():
    print(k, v)
