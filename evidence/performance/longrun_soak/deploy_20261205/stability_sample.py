import time, json, urllib.request, subprocess

def health(url, timeout=4):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            b = r.read()
            try:
                j = json.loads(b)
                pid = j.get("pid") or (j.get("data", {}) or {}).get("pid")
            except Exception:
                pid = None
            return {"up": True, "status": r.status, "pid": pid}
    except Exception as e:
        return {"up": False, "error": repr(e)}

def owner(port):
    try:
        out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, timeout=10).stdout
        for line in out.splitlines():
            if ("127.0.0.1:%d" % port) in line and "LISTENING" in line:
                return int(line.split()[-1])
    except Exception:
        pass
    return None

samples = []
N = 4
for i in range(N):
    samples.append({
        "t": time.strftime("%H:%M:%S"),
        "kernel": health("http://127.0.0.1:23336/healthz"),
        "bridge": health("http://127.0.0.1:8770/healthz"),
        "kernel_port_pid": owner(23336),
        "bridge_port_pid": owner(8770),
    })
    if i < N - 1:
        time.sleep(20)

k_pids = {s["kernel"].get("pid") for s in samples}
b_pids = {s["bridge"].get("pid") for s in samples}
k_port = {s["kernel_port_pid"] for s in samples}
b_port = {s["bridge_port_pid"] for s in samples}
allup = all(s["kernel"].get("up") and s["bridge"].get("up") for s in samples)
stable = allup and len(k_pids) == 1 and len(b_pids) == 1 and len(k_port) == 1 and len(b_port) == 1
print(json.dumps({"samples": samples,
                  "kernel_pids": sorted(x for x in k_pids if x),
                  "bridge_pids": sorted(x for x in b_pids if x),
                  "kernel_port_pids": sorted(x for x in k_port if x),
                  "bridge_port_pids": sorted(x for x in b_port if x),
                  "all_up": allup, "stable_no_restart": stable,
                  "window_s": (N-1)*20}, ensure_ascii=True, indent=2))
