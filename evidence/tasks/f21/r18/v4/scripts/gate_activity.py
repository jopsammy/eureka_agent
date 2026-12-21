# -*- coding: utf-8 -*-
"""R18 V4 human-activity gate: check kernel DB for recent activity + streaming state.

Window: last 10 minutes. Read-only DB access. No windows (console only).
Exit: 0 = idle (proceed), 3 = human active / streaming (abort, report wait-for-window).
"""
import json
import os
import sqlite3
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
WINDOW_MS = 10 * 60 * 1000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "gate_activity.json")

now_ms = int(time.time() * 1000)
report = {
    "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    "now_ms": now_ms,
    "db": DB,
    "db_mtime": os.path.getmtime(DB),
    "db_mtime_age_s": round(time.time() - os.path.getmtime(DB), 1),
    "window_ms": WINDOW_MS,
}

con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=8)
con.row_factory = sqlite3.Row


def norm_ms(v):
    if v is None:
        return None
    v = int(v)
    return v if v > 10**12 else v * 1000


# --- sessions updated within window ---
sess = []
for r in con.execute(
    "SELECT id, title, agent, time_created, time_updated FROM session ORDER BY time_updated DESC LIMIT 15"
):
    tu = norm_ms(r["time_updated"])
    sess.append({
        "id": r["id"], "title": (r["title"] or "")[:60], "agent": r["agent"],
        "updated_ago_s": round((now_ms - tu) / 1000, 1) if tu else None,
    })
report["recent_sessions"] = sess
report["sessions_in_window"] = [s for s in sess if s["updated_ago_s"] is not None and s["updated_ago_s"] <= WINDOW_MS / 1000]

# --- messages in window ---
msg_rows = con.execute(
    "SELECT session_id, COUNT(*) n, MAX(time_created) mx FROM message GROUP BY session_id ORDER BY mx DESC LIMIT 5"
).fetchall()
report["recent_message_groups"] = [
    {"session_id": m["session_id"], "count": m["n"], "last_ago_s": round((now_ms - norm_ms(m["mx"])) / 1000, 1)}
    for m in msg_rows
]
report["messages_in_window"] = [m for m in report["recent_message_groups"] if m["last_ago_s"] <= WINDOW_MS / 1000]

# --- streaming state: assistant messages without time.completed (last 50 messages) ---
streaming = []
for r in con.execute(
    "SELECT session_id, id, time_created, data FROM message ORDER BY time_created DESC LIMIT 50"
):
    d = json.loads(r["data"] or "{}")
    role = d.get("role")
    tc = (d.get("time") or {}).get("completed")
    if role == "assistant" and not tc:
        streaming.append({
            "session_id": r["session_id"], "message_id": r["id"],
            "created_ago_s": round((now_ms - norm_ms(r["time_created"])) / 1000, 1),
            "finish": d.get("finish"),
        })
report["streaming_candidates"] = streaming

# --- parts in window (busiest indicator) ---
p = con.execute("SELECT MAX(time_created) mx FROM part").fetchone()
report["last_part_ago_s"] = round((now_ms - norm_ms(p["mx"])) / 1000, 1) if p and p["mx"] else None

con.close()

active = bool(report["sessions_in_window"]) or bool(report["messages_in_window"]) or bool(streaming)
report["verdict"] = "HUMAN_ACTIVE_OR_STREAMING" if active else "IDLE"
report["decision"] = "ABORT_WAIT_WINDOW" if active else "PROCEED_WITH_REPLACEMENT"

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
print(json.dumps(report, ensure_ascii=False, indent=1))
sys.exit(3 if active else 0)
