import re, os, json

ev = r"D:\eureka_agent\test_reports\incident_20261217_restart_delegation\raw"
os.makedirs(ev, exist_ok=True)

app = r"C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-17.1.log"
pat = re.compile(r"F19|delegation|stream chunk dropped|闸门跳过|restore|backfill|subagent|canonical|interrupted|terminal|resumable|presentation|registerChild|backfill|已登记|会话|restored|resumed|未知", re.I)
lines = []
try:
    with open(app, encoding="utf-8", errors="replace") as f:
        for i, line in enumerate(f, 1):
            if pat.search(line):
                lines.append(f"{i}: {line.rstrip()}")
    with open(os.path.join(ev, "app_log_filtered.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("app lines", len(lines))
except Exception as e:
    print("app ERR", repr(e))

bridge = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log"
bl = []
try:
    with open(bridge, encoding="utf-8", errors="replace") as f:
        for line in f:
            if any(k in line for k in ["after_seq=2626", "after_seq=2627", "ses_k2wqv4ykh6vmzbqhfwrs57py", "ses_vuvcq2khqkvmc4hmoiunxbnb", "ERR", "error", "Error"]):
                bl.append(line.rstrip())
    with open(os.path.join(ev, "bridge_log_filtered.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(bl[-2000:]))
    print("bridge lines", len(bl))
except Exception as e:
    print("bridge ERR", repr(e))

ring_src = r"C:\Users\jopsa\AppData\Roaming\EurekaAgent\blackbox_ring\ring_1797517443134.json"
try:
    with open(ring_src, encoding="utf-8", errors="replace") as f:
        data = f.read()
    with open(os.path.join(ev, "ring_snapshot.json"), "w", encoding="utf-8") as f:
        f.write(data)
    j = json.loads(data)
    print("ring keys", list(j.keys())[:30] if isinstance(j, dict) else type(j))
except Exception as e:
    print("ring ERR", repr(e))
