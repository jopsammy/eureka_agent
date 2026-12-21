# -*- coding: utf-8 -*-
import os, sys, sqlite3
sys.stdout.reconfigure(encoding="utf-8")
IDS = ["ses_ef3d0a6a1ffewXBa7Y4eSuWBrD", "ses_ef3d07c2bffenhp1duojeAef3Y",
       "ses_ef3d082edffeQI8jPPaPNkpSmD", "ses_ef3d088bcffeBPbFtbgZiCWNtB"]

KL = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "log", "opencode.log")
sz = os.path.getsize(KL)
with open(KL, "rb") as f:
    f.seek(max(0, sz - 6_000_000))
    tail = f.read().decode("utf-8", errors="replace")
lines = tail.splitlines()
hits = [l for l in lines if any(k in l for k in IDS) and ("13:09" in l or "13:10" in l or "13:11" in l or "Aborted" in l or "abort" in l.lower())]
print("kernel hits:", len(hits))
for l in hits[:50]:
    print("[K]", l[:230])

db = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
con = sqlite3.connect(db)
print("== rows updated >= 2026-10-05T13:00Z (21:00 local) ==")
for x in con.execute("SELECT id, agent_session_id, parent_session_id, source, updated_at FROM sessions WHERE updated_at >= '2026-10-05T13:00' ORDER BY updated_at"):
    print("  ", x)
con.close()
