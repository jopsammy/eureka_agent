import json, os, subprocess, sys, time

ROOT = int(sys.argv[1]) if len(sys.argv) > 1 else 26728
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "f4_stop_result.json")

PS_QUERY = (
    "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,"
    "CommandLine | ConvertTo-Json -Compress -Depth 3"
)


def ps(cmd):
    p = subprocess.run(
        ["powershell", "-NoProfile", "-Command", cmd],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
    )
    return p.stdout


def snapshot():
    raw = ps(PS_QUERY).strip()
    if not raw:
        return []
    data = json.loads(raw)
    if isinstance(data, dict):
        data = [data]
    return data


procs = snapshot()
by_parent = {}
for p in procs:
    by_parent.setdefault(int(p.get("ParentProcessId") or 0), []).append(p)

tree = []
stack = [(ROOT, 0)]
while stack:
    pid, depth = stack.pop(0)
    for c in by_parent.get(pid, []):
        cp = int(c["ProcessId"])
        tree.append({"pid": cp, "ppid": pid, "depth": depth + 1,
                     "name": c.get("Name"), "cmd": (c.get("CommandLine") or "")[:200]})
        stack.append((cp, depth + 1))

order = sorted(tree, key=lambda x: -x["depth"])
result = {"root": ROOT, "enumerated": tree, "kill_order": [x["pid"] for x in order],
          "kills": [], "after": {}, "ports": {}}

for node in order:
    pid = node["pid"]
    r = subprocess.run(["taskkill", "/F", "/PID", str(pid)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    result["kills"].append({"pid": pid, "rc": r.returncode,
                            "out": (r.stdout or "").strip(), "err": (r.stderr or "").strip()})

# root last
r = subprocess.run(["taskkill", "/F", "/PID", str(ROOT)],
                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
result["kills"].append({"pid": ROOT, "rc": r.returncode,
                        "out": (r.stdout or "").strip(), "err": (r.stderr or "").strip()})

time.sleep(5)

alive = []
for node in tree + [{"pid": ROOT}]:
    chk = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-Process -Id %d -ErrorAction SilentlyContinue) -ne $null" % node["pid"]],
        capture_output=True, text=True, timeout=30)
    if "True" in (chk.stdout or ""):
        alive.append(node["pid"])
result["still_alive"] = alive

for port in (23336, 8770, 8823, 5251, 23411, 9411, 8779, 5252, 23412):
    ns = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "$c = Get-NetTCPConnection -LocalPort %d -State Listen -ErrorAction SilentlyContinue; "
         "if ($c) { $c | ForEach-Object { \"LISTEN \" + $_.OwningProcess } } else { 'FREE' }" % port],
        capture_output=True, text=True, timeout=30)
    result["ports"][str(port)] = (ns.stdout or "").strip()

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print(json.dumps({k: result[k] for k in ("root", "kill_order", "still_alive", "ports")},
                 ensure_ascii=False, indent=2))
