# -*- coding: utf-8 -*-
"""补采 v2：zug2cxon8 精确行 + 桥日志/核日志中级联与 abort 证据。"""
import json, os, sys, sqlite3, time
sys.stdout.reconfigure(encoding="utf-8")

db = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
con = sqlite3.connect(db)
r = con.execute("SELECT id, agent_session_id, parent_session_id, updated_at FROM sessions WHERE id='session_1791205786247_zug2cxon8'").fetchall()
print("zug2cxon8 row:", r)
r2 = con.execute("SELECT id, agent_session_id, parent_session_id, updated_at FROM sessions WHERE agent_session_id IN ('ses_ef3d0a6a1ffewXBa7Y4eSuWBrD','ses_ef3d07c2bffenhp1duojeAef3Y','ses_ef3d082edffeQI8jPPaPNkpSmD','ses_ef3d088bcffeBPbFtbgZiCWNtB')").fetchall()
print("kernel-id-mapped rows:")
for x in r2:
    print("  ", x)
con.close()

KIDS = ["ses_ef3d07c2bffenhp1duojeAef3Y", "ses_ef3d082edffeQI8jPPaPNkpSmD", "ses_ef3d088bcffeBPbFtbgZiCWNtB"]
MAIN = "ses_ef3d0a6a1ffewXBa7Y4eSuWBrD"

# 桥日志尾 8MB 搜
BL = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log"
sz = os.path.getsize(BL)
with open(BL, "rb") as f:
    f.seek(max(0, sz - 8_000_000))
    tail = f.read().decode("utf-8", errors="replace")
lines = tail.splitlines()
hits = [l for l in lines if any(k in l for k in KIDS)]
print("bridge log hits:", len(hits))
for l in hits[:40]:
    print("  [B]", l[:220])

# 核 opencode.log 尾 4MB 搜 abort/session.updated
KL = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "log", "opencode.log")
sz2 = os.path.getsize(KL)
with open(KL, "rb") as f:
    f.seek(max(0, sz2 - 4_000_000))
    ktail = f.read().decode("utf-8", errors="replace")
khits = [l for l in ktail.splitlines() if ("abort" in l.lower()) and ("21:0" in l or "21:1" in l or "13:0" in l or time.strftime("%Y-%m-%d") in l)]
print("kernel log abort-ish hits:", len(khits))
for l in khits[:30]:
    print("  [K]", l[:220])
