import json, os, re

ROOT = r"D:\eureka_agent"
rows = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rows_raw.json"), encoding="utf-8"))

LIVE_MARKERS = ["connect_over_cdp", "playwright", "CDP", "9333", "start_dev", "subprocess", "Popen",
                "localhost:9", "127.0.0.1:9", "requests.post", "http://127.0.0.1", "http://localhost",
                "kernel", "8770", "4096", "agents.db", "sqlite", "pyautogui", "SessionService"]
OFFLINE_MARKERS = ["json.load", "open(", "recalc", "verdict", "selftest", "count", "assert"]


def first_script(cmd):
    m = re.search(r"`python ([^`]+)`", cmd)
    if not m:
        return None
    tok = m.group(1).strip().split(" ")[0].strip('"').strip("'")
    return tok


out = []
for x in rows:
    sp = first_script(x["cmd"])
    rec = {"id": x["id"], "script": sp, "exists": None, "markers": [], "lines": None}
    if sp:
        cand = sp.replace("/", os.sep)
        p = cand if os.path.isabs(cand) else os.path.join(ROOT, cand)
        rec["exists"] = os.path.exists(p)
        if rec["exists"]:
            t = open(p, encoding="utf-8", errors="replace").read()
            rec["lines"] = t.count("\n")
            rec["markers"] = sorted({k for k in LIVE_MARKERS if k in t})
            rec["offline"] = sorted({k for k in OFFLINE_MARKERS if k in t})
    out.append(rec)

json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts_probe.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("no-script rows:", [r["id"] for r in out if not r.get("script")])
print("missing scripts:", [(r["id"], r["script"]) for r in out if r.get("script") and not r["exists"]])
for r in out:
    if r.get("script"):
        print("%-10s %-52s exists=%s markers=%s" % (r["id"], os.path.basename(r["script"]), r["exists"], ",".join(r["markers"])[:80]))
