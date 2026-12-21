# -*- coding: utf-8 -*-
"""叶 T · MDLT P0 evidence recorder (BLOCKED path). 只读；写 preflight_blocked.json。"""
import json, os, subprocess, sys, time, urllib.request, socket

OUT = sys.argv[1] if len(sys.argv) > 1 else r"D:\eureka_agent\test_reports\leafT_stop_idempotent\mdlt\P0\preflight_blocked.json"

def tcp(p):
    try:
        with socket.create_connection(("127.0.0.1", p), timeout=1.5): return True
    except Exception: return False

def status(url, headers=None, timeout=4):
    try:
        req = urllib.request.Request(url, headers=headers or {})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return f"ERR:{type(e).__name__}"

def listeners():
    r = subprocess.run(["powershell","-NoProfile","-Command",
        "Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Select-Object LocalPort,OwningProcess | ConvertTo-Json"],
        capture_output=True, text=True, creationflags=0x08000000)
    try:
        data = json.loads(r.stdout or "[]")
        if isinstance(data, dict): data=[data]
        m={}
        for x in data: m.setdefault(int(x["LocalPort"]), set()).add(int(x["OwningProcess"]))
        return {p: sorted(v) for p,v in m.items()}
    except Exception as e:
        return {"__err__": str(e)}

def electron_rdp():
    r = subprocess.run(["powershell","-NoProfile","-Command",
        "Get-CimInstance Win32_Process -Filter \"name='electron.exe'\" | ForEach-Object { $m=if($_.CommandLine -match 'remote-debugging-port=(\\d+)'){$matches[1]}else{'none'}; \"$($_.ProcessId)\t$m\" }"],
        capture_output=True, text=True, creationflags=0x08000000)
    rows=[]
    for line in (r.stdout or "").splitlines():
        line=line.strip()
        if "\t" in line:
            pid,rdp=line.split("\t",1); rows.append({"pid":int(pid),"remote_debugging_port":rdp})
    return rows

L = listeners()
def owner(port):
    return L.get(port)

# api key
key=None; key_src=None
for d in (r"C:\Users\jopsa\AppData\Roaming\EurekaAgentDev", r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev", r"C:\Users\jopsa\AppData\Roaming\EurekaAgent"):
    f=os.path.join(d,"api-server-config-cache.json")
    if os.path.isfile(f):
        try:
            j=json.load(open(f,encoding="utf-8"))
            if isinstance(j.get("apiKey"),str) and j["apiKey"].strip(): key=j["apiKey"].strip(); key_src=f; break
        except Exception: pass

pf = {
  "recipe_ids": ["ui_stop_idempotent_double","ui_stop_button_toggle"],
  "phase":"P0",
  "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
  "verdict":"BLOCKED",
  "blocked_code":"no_live_dev_ui",
  "reason":"dev-default UI debug surface absent: CDP 9333 not listening; vite 5173 not listening; new electron main has --remote-debugging-port=none (instance relaunched by another party at 15:03:55). Cannot inject real UI without restarting dev-default (forbidden).",
  "checks":{
    "cdp_9333": {"listening": tcp(9333), "owner": owner(9333), "json_version": status("http://127.0.0.1:9333/json/version")},
    "vite_5173": {"listening": tcp(5173), "owner": owner(5173)},
    "api_23333": {"listening": tcp(23333), "owner": owner(23333), "health": status("http://127.0.0.1:23333/health")},
    "api_23333_v1_agents": status("http://127.0.0.1:23333/v1/agents", headers={"x-api-key": key} if key else {}),
    "api_key_source": key_src,
    "kernel_23336": {"listening": tcp(23336), "owner": owner(23336), "healthz": status("http://127.0.0.1:23336/healthz")},
    "bridge_8770": {"listening": tcp(8770), "owner": owner(8770), "healthz": status("http://127.0.0.1:8770/healthz")},
    "electron_cmdline_rdp": electron_rdp(),
    "port_8075": {"listening": tcp(8075), "owner": owner(8075), "json_version": status("http://127.0.0.1:8075/json/version")},
  },
  "notes":[
    "Shared kernel 23336 owner changed to pid 29048 and bridge 8770 to pid 29032 (previously 28368/21992) — shared-surface restart occurred (not by this leaf).",
    "runtime_ports.json was rewritten to {api:23333} at 15:04:05 (previous dev-default lease released).",
    "This leaf did not restart/kill/clear any process; only read-only probes."
  ]
}
pf["ok"]=False
txt=json.dumps(pf,ensure_ascii=False,indent=2)
print(txt)
os.makedirs(os.path.dirname(OUT),exist_ok=True)
open(OUT,"w",encoding="utf-8").write(txt)
print("WROTE",OUT)
# BLOCKED ⇒ 非 PASS：退出码 2（适配器 rc≠产品四值；产品结论以本 JSON 为准，B-106）
sys.exit(2)
