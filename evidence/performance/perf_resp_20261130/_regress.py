# -*- coding: utf-8 -*-
import psutil, os, time, sqlite3, json
kp = 31548
try:
    ct = psutil.Process(kp).create_time()
    print("kernel31548 create=", time.strftime("%H:%M:%S", time.localtime(ct)))
except Exception as e:
    print("kernel err", e)
for f in [r"D:/eureka_agent/modules/模块i_EurekaProkaryon/session/prompt_assembly.py",
          r"D:/eureka_agent/modules/模块0_核适配层/kernel_guardian.py"]:
    print(os.path.basename(f), "mtime=", time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(f))))
db = r"D:/eureka_agent/modules/模块i_EurekaProkaryon/data/truth_eureka.db"
c = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
print("--- recent message.assistant usage ---")
rows = c.execute("SELECT aggregate_id,data,appended_at_ms FROM event WHERE type='message.assistant' ORDER BY appended_at_ms DESC LIMIT 8").fetchall()
for agg, data, ap in rows:
    try:
        d = json.loads(data); dd = d.get("data", d)
    except Exception:
        dd = {}
    u = dd.get("usage") or {}
    print("agg=", str(agg)[:24], "text_len=", len(dd.get("text") or ""),
          "prompt_tokens=", u.get("prompt_tokens"), "clone=", u.get("completion_tokens"),
          "cache=", u.get("cache"))
