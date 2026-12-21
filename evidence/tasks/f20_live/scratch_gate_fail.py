# -*- coding: utf-8 -*-
import json, sqlite3, os, time, urllib.request, glob, sys
sys.stdout.reconfigure(encoding="utf-8")

# 1) cherry db 最近会话行
db = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
con = sqlite3.connect(db)
cols = [r[1] for r in con.execute("PRAGMA table_info(sessions)").fetchall()]
print("cols:", cols[:12])
rows = con.execute("SELECT id, agent_session_id, title, updated_at FROM sessions ORDER BY updated_at DESC LIMIT 6").fetchall()
for r in rows:
    print("cherry_row:", r)
con.close()

# 2) kernel 最近 15min 创建的 session
body = json.loads(urllib.request.urlopen("http://127.0.0.1:4096/session", timeout=10).read())
now = int(time.time() * 1000)
for s in body:
    c = (s.get("time") or {}).get("created") or 0
    if now - c < 15 * 60 * 1000:
        print("kernel_recent:", s.get("id"), "parent=", s.get("parentID"), "agent=", s.get("agent"), "ago_s=", (now - c) // 1000)

# 3) 主进程日志尾部错误/send 痕迹
logdir = os.path.expandvars(r"%APPDATA%\cherrystudioDev\logs")
f = max(glob.glob(os.path.join(logdir, "app.*.log")), key=os.path.getmtime)
lines = open(f, encoding="utf-8", errors="replace").read().splitlines()[-60:]
for l in lines:
    try:
        j = json.loads(l)
        m = str(j.get("message", ""))[:160]
        lvl = j.get("level", "")
        if any(k in m for k in ("wpueu2fxe", "error", "Error", "send", "Send", "interrupt", "eureka")):
            print("log:", lvl, "|", m)
    except Exception:
        pass
