import subprocess, time, json, os
NO = 0x08000000
def run(cmd):
    t = time.time()
    cp = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                        errors="replace", creationflags=NO, timeout=90)
    return cp, time.time() - t

ps_full = ("Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,"
           "Name,ExecutablePath,CommandLine | ConvertTo-Json -Compress")
ps_filt = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe' "
           "OR Name='node.exe' OR Name='electron.exe' OR Name='bun.exe' OR Name='deno.exe' "
           "OR Name LIKE '%cherry%'\" | Select-Object ProcessId,ParentProcessId,Name,"
           "ExecutablePath,CommandLine | ConvertTo-Json -Compress")

for label, ps in [("cim_full", ps_full), ("cim_filtered", ps_filt)]:
    for i in range(2):
        cp, dt = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps])
        try:
            data = json.loads(cp.stdout) if cp.stdout.strip() else []
            if isinstance(data, dict): data = [data]
            n = len(data)
        except Exception:
            n = -1
        print(label, i, round(dt * 1000, 1), "ms", "stdout_len", len(cp.stdout), "items", n)

# psutil variants
import psutil
for variant in (["pid"], ["pid","name"], ["pid","ppid","name"]):
    t = time.time()
    c = 0
    for p in psutil.process_iter(variant):
        c += 1
    print("psutil", variant, round((time.time()-t)*1000,1), "ms", "count", c)
