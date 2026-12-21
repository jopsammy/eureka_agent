# E9R3b 证据校验器：文件独立复算 + stdout 解析 + 核 DB 侦察（只读）
import hashlib
import io
import json
import os
import re
import sqlite3
import sys

BASE = r"D:\eureka_agent\test_reports\f19_live"
DB = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")

label = sys.argv[1]
targets = sys.argv[2:]

print("=" * 72)
print("LABEL:", label)
print("=" * 72)

print("\n--- [1] target file independent recompute ---")
for t in targets:
    if os.path.exists(t):
        h = hashlib.sha256(open(t, "rb").read()).hexdigest().upper()
        content = open(t, "rb").read()
        print("EXISTS  %s  size=%d  sha256=%s" % (t, os.path.getsize(t), h))
        print("        content=%r" % content[:200])
    else:
        print("ABSENT  %s" % t)

print("\n--- [2] stdout jsonl parse ---")
p = os.path.join(BASE, "e9r3b_explore_%s.stdout.jsonl" % label)
lines = io.open(p, encoding="utf-8", errors="ignore").read().splitlines()
types = {}
sessions = []
texts = []
tool_uses = []
for ln in lines:
    ln = ln.strip()
    if not ln:
        continue
    try:
        ev = json.loads(ln)
    except Exception:
        continue
    t = ev.get("type")
    types[t] = types.get(t, 0) + 1
    s = json.dumps(ev, ensure_ascii=False)
    for m in re.finditer(r"ses_[A-Za-z0-9]+", s):
        if m.group(0) not in sessions:
            sessions.append(m.group(0))
    if t == "text":
        texts.append((ev.get("part") or {}).get("text", ""))
    if t == "tool_use":
        part = ev.get("part") or {}
        tool_uses.append({"tool": part.get("tool"), "state": (part.get("state") or {}).get("status"),
                          "input": str((part.get("state") or {}).get("input"))[:300]})
print("event_types:", types)
print("sessions_in_stream:", sessions)
print("texts:")
for x in texts:
    print("  ", repr(x)[:500])
print("tool_uses:")
for x in tool_uses:
    print("  ", x)

print("\n--- [3] kernel DB recon (read-only) ---")
con = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
for sid in sessions:
    row = con.execute("SELECT agent, parent_id, title FROM session WHERE id=?", (sid,)).fetchone()
    print("[session]", sid, "->", row)
    parts = con.execute("SELECT data FROM part WHERE session_id=? ORDER BY time_created", (sid,)).fetchall()
    for (d,) in parts:
        try:
            part = json.loads(d)
        except Exception:
            continue
        typ = part.get("type")
        if typ == "tool":
            st = part.get("state") or {}
            inp = st.get("input") or {}
            out = st.get("output")
            out_s = out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)
            print("   [tool] %s status=%s keys=%s" % (part.get("tool"), st.get("status"), list(inp.keys())))
            if part.get("tool") in ("write", "edit", "bash", "task"):
                for k in ("filePath", "content", "command", "subagent_type", "description"):
                    if k in inp:
                        print("      %s=%r" % (k, str(inp[k])[:220]))
                if part.get("tool") == "task":
                    print("      task_out_tail=%r" % (out_s[-600:],))
                if part.get("tool") == "bash":
                    print("      bash_out_tail=%r" % (out_s[-300:],))
        elif typ == "text":
            print("   [text] %r" % (part.get("text", "")[:400],))
        elif typ == "tool-invocation":
            print("   [tool-invocation] %r" % (str(part)[:200],))
con.close()

print("\n--- [4] injection content searchable in kernel DB ---")
con = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
needle = "E9R3B_%s" % label.upper()
hits = con.execute("SELECT session_id FROM part WHERE data LIKE ? LIMIT 5", ("%" + needle + "%",)).fetchall()
print("needle:", needle, "-> hit sessions:", hits)
con.close()
print("\nDONE")
