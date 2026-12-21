import subprocess, time, json, os
NO = 0x08000000
ps = ("$OutputEncoding = [System.Text.Encoding]::UTF8; "
      "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
      "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,"
      "ExecutablePath,CommandLine | ConvertTo-Json -Compress")
t = time.time()
cp = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    creationflags=NO, timeout=90)
dt = time.time() - t
print("rc", cp.returncode, "ms", round(dt*1000,1), "stderr_head", cp.stderr[:120])
data = json.loads(cp.stdout)
if isinstance(data, dict): data = [data]
print("items", len(data))
byid = {d["ProcessId"]: d for d in data}
for pid in (10552, 23324, 22848, 27476):
    d = byid.get(pid)
    if not d:
        print(pid, "MISSING"); continue
    cmd = (d.get("CommandLine") or "").lower().replace("/", "\\")
    exe = (d.get("ExecutablePath") or "").lower().replace("/", "\\")
    print(pid, d.get("Name"), "| repo_in_cmd:", "eureka_agent\\modules" in cmd,
          "| tok_u0bridge:", "u0_http_bridge" in cmd,
          "| head:", cmd[:90])
