import urllib.request, json, os, sqlite3

ev = r"D:\eureka_agent\test_reports\incident_20261217_restart_delegation\raw"
os.makedirs(ev, exist_ok=True)

targets = [
    ("session_status", "http://127.0.0.1:23336/session/status"),
    ("session_main_state", "http://127.0.0.1:23336/session/ses_k2wqv4ykh6vmzbqhfwrs57py/state"),
    ("session_main", "http://127.0.0.1:23336/session/ses_k2wqv4ykh6vmzbqhfwrs57py"),
    ("sessions_list", "http://127.0.0.1:23336/session"),
    ("bridge_healthz", "http://127.0.0.1:8770/healthz"),
]
for name, url in targets:
    try:
        r = urllib.request.urlopen(url, timeout=10).read().decode("utf-8")
        open(os.path.join(ev, name + ".json"), "w", encoding="utf-8").write(r)
        print(name, len(r))
    except Exception as e:
        print(name, "ERR", repr(e))

# agents.db read-only
db = r"C:\Users\jopsa\AppData\Roaming\EurekaAgent\Data\agents.db"
try:
    c = sqlite3.connect("file:" + db.replace("\\", "/") + "?mode=ro", uri=True)
    out = {}
    out["tables"] = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    try:
        cols = [r[1] for r in c.execute("PRAGMA table_info(sessions)")]
        out["sessions_cols"] = cols
        rows = c.execute("SELECT * FROM sessions WHERE id='session_1797491930006_22ecwt7mt' OR title LIKE '%媒体模块%'").fetchall()
        out["sessions_rows"] = [dict(zip(cols, r)) for r in rows]
        cnt = c.execute("SELECT count(*) FROM sessions").fetchone()[0]
        out["sessions_count"] = cnt
        rows2 = c.execute("SELECT * FROM sessions ORDER BY rowid DESC LIMIT 40").fetchall()
        out["sessions_recent"] = [dict(zip(cols, r)) for r in rows2]
    except Exception as e:
        out["sessions_err"] = repr(e)
    with open(os.path.join(ev, "agents_db_readonly.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, default=str)
    print("agents_db ok", len(out.get("sessions_rows", [])))
except Exception as e:
    print("agents_db ERR", repr(e))
