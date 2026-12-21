import subprocess, sys, json, re, os

NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
BEFORE = r"D:\eureka_agent\cherry-studio-v1.9\scripts\before-pack.js"
BRIDGE = r"D:\eureka_agent\modules\模块0_核适配层\u0_http_bridge.py"
TARGET = "模块5_独立评测调度"

out = {"node_check": None, "in_runtime_modules": None, "bridge_import": None, "errors": []}

# 1) node --check (语法)
try:
    r = subprocess.run([NODE, "--check", BEFORE], capture_output=True, text=True, timeout=60,
                       encoding="utf-8", errors="replace")
    out["node_check"] = {"rc": r.returncode, "stdout": r.stdout.strip(), "stderr": r.stderr.strip()}
    if r.returncode != 0:
        out["errors"].append("node --check rc!=0")
except Exception as e:
    out["node_check"] = {"rc": None, "error": repr(e)}
    out["errors"].append("node --check exception")

# 2) static: RUNTIME_MODULES contains target
src = open(BEFORE, encoding="utf-8").read()
m = re.search(r"const RUNTIME_MODULES\s*=\s*\[(.*?)\]", src, re.S)
if m:
    body = m.group(1)
    entries = re.findall(r"'([^']+)'", body)
    out["runtime_modules_entries"] = entries
    out["in_runtime_modules"] = TARGET in entries
    if TARGET not in entries:
        out["errors"].append("target not in RUNTIME_MODULES")
else:
    out["in_runtime_modules"] = False
    out["errors"].append("RUNTIME_MODULES block not found")

# 3) bridge bare import name match
bsrc = open(BRIDGE, encoding="utf-8").read()
bm = re.search(r"from\s+(模块5_独立评测调度)\s+import\s+u5_review_scheduler", bsrc)
out["bridge_import"] = {"found": bool(bm), "name": bm.group(1) if bm else None}
if not bm:
    out["errors"].append("bridge import not found / name mismatch")
elif bm.group(1) != TARGET:
    out["errors"].append("bridge import name mismatch")

out["ok"] = (out["node_check"] and out["node_check"].get("rc") == 0
             and out["in_runtime_modules"] is True
             and out["bridge_import"]["found"] is True
             and not out["errors"])

print(json.dumps(out, ensure_ascii=False, indent=2))
sys.exit(0 if out["ok"] else 1)
