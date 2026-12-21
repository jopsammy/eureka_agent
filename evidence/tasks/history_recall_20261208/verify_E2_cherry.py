# -*- coding: utf-8 -*-
import datetime as dt, json, os, sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
PROJ = r"D:\eureka_agent"
CUTOFF = dt.datetime(2026, 12, 8, 15, 30, 0)
EXCLUDE = {"node_modules", ".git", "dist", "out", "build", ".vite", "__pycache__", "coverage"}
root = os.path.join(PROJ, "cherry-studio-v1.9", "src")
hits = []
count = 0
for dp, dns, fns in os.walk(root):
    dns[:] = [d for d in dns if d not in EXCLUDE]
    for fn in fns:
        count += 1
        p = os.path.join(dp, fn)
        try:
            t = dt.datetime.fromtimestamp(os.path.getmtime(p))
        except OSError:
            continue
        if t >= CUTOFF:
            hits.append({"path": os.path.relpath(p, PROJ), "mtime": t.strftime("%Y-%m-%d %H:%M:%S")})
hits.sort(key=lambda x: x["mtime"])
print("cherry src files scanned:", count, "recent>=15:30:", len(hits))
for h in hits:
    print("  ", h["mtime"], h["path"])

# also print .trae/documents recent from verify_E
ep = os.path.join(PROJ, "test_reports", "history_recall_20261208", "verify_E_audit.json")
with open(ep, encoding="utf-8") as fh:
    e = json.load(fh)
print("== .trae/documents recent (20261208) ==")
for h in e.get("recent_trae_documents", []):
    print("  ", h["mtime"], h["path"])
