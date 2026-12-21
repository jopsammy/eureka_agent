# -*- coding: utf-8 -*-
"""R1 v3 复盘补采：真实日志格式发现 + FI-1/FI-2/级联 证据再收割 + 映射滞后终值。"""
import json, os, sys, glob, sqlite3, time
sys.stdout.reconfigure(encoding="utf-8")

SUM = json.load(open(r"D:\eureka_agent\test_reports\f20_live\r1\summary.json", encoding="utf-8"))
LOG_DIR = os.path.expandvars(r"%APPDATA%\cherrystudioDev\logs")
f = max(glob.glob(os.path.join(LOG_DIR, "app.*.log")), key=os.path.getmtime)
print("main log:", f)

lines = open(f, encoding="utf-8", errors="replace").read().splitlines()
win = []
for l in lines:
    try:
        j = json.loads(l)
    except Exception:
        continue
    ts = str(j.get("timestamp", "")) or str(j.get("time", ""))
    if "21:09" in ts or "21:10" in ts or "21:11" in ts:
        win.append(j)
print("window lines:", len(win))
kws = ("interrupt", "Interrupt", "stop", "Stop", "abort", "Abort", "cascade", "级联", "governance child", "P1 ", "P2 ", "P3 ")
hits = [j for j in win if any(k in str(j.get("message", "")) for k in kws)]
print("keyword hits:", len(hits))
for j in hits[:80]:
    m = str(j.get("message", ""))[:180]
    print(f"[{str(j.get('level',''))[:1]}] {m}")

print("== p9 busy_timeline ==")
p9 = SUM["phases"].get("p9_post", {})
print(json.dumps(p9.get("busy_timeline", [])[:16], ensure_ascii=False))

print("== fi1 detail ==")
fi1 = SUM["phases"].get("fi1", {})
print(json.dumps({k: fi1.get(k) for k in ("fake_id", "ipc_result", "kernel_status_artifact")}, ensure_ascii=False)[:500])
print("== fi2 detail ==")
fi2 = SUM["phases"].get("fi2", {})
print(json.dumps({k: fi2.get(k) for k in ("fake2", "r1", "r2", "r3", "bridge_down", "bridge_restored", "p1_requested_n", "p1_completed_states")}, ensure_ascii=False)[:600])

print("== mapping now (cherry -> kernel) ==")
cherry_id = SUM["phases"]["p2_fresh"]["active"].get("sessionId")
print("cherry_id:", cherry_id)
db = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
con = sqlite3.connect(db)
r = con.execute("SELECT id, agent_session_id, updated_at FROM sessions WHERE id=? OR agent_session_id=?", (cherry_id, SUM["markers"].get("kernel_sid", "")) or (cherry_id, "ses_ef3d0a6a1ffewXBa7Y4eSuWBrD")).fetchall()
for x in r:
    print(x)
con.close()
print("now:", time.strftime("%H:%M:%S"))
