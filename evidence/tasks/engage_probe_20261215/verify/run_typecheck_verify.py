# -*- coding: utf-8 -*-
"""Independent V-B typecheck (tsconfig.node.json); asserts task files have 0 errors."""
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CWD = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.EXE"
TSGO = os.path.join(CWD, "node_modules", "@typescript", "native-preview", "bin", "tsgo.js")
TASK_FILES = [
    "src/main/services/eurekaEngageProbe.ts",
    "src/main/index.ts",
    "src/main/services/EurekaRuntimeManager.ts",
    "src/main/services/agents/services/SessionService.ts",
    "src/main/services/__tests__/eurekaEngageProbe.test.ts",
    "src/main/services/agents/services/__tests__/SessionService.probeGuard.test.ts",
]
cmd = [NODE, TSGO, "--noEmit", "-p", "tsconfig.node.json", "--composite", "false"]
print(">>>", " ".join(cmd), flush=True)
flags = 0x08000000 if os.name == "nt" else 0
env = dict(os.environ)
env.setdefault("GOMEMLIMIT", "450MiB")
env.setdefault("GOGC", "10")
start = time.monotonic()
proc = subprocess.Popen(cmd, cwd=CWD, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, encoding="utf-8", errors="replace", creationflags=flags, env=env)
assert proc.stdout is not None
lines = []
last_beat = 0
while True:
    line = proc.stdout.readline()
    if line:
        lines.append(line)
    elif proc.poll() is not None:
        break
    else:
        elapsed = int(time.monotonic() - start)
        if elapsed // 5 > last_beat:
            last_beat = elapsed // 5
            print(f"PROGRESS typecheck elapsed={time.monotonic() - start:.1f}s", flush=True)
        time.sleep(0.2)
rc = proc.wait(timeout=10)
task_errors = []
total_errors = 0
for line in lines:
    if "error TS" in line:
        total_errors += 1
        norm = line.replace("/", "\\")
        if any(f.replace("/", "\\") in norm for f in TASK_FILES):
            task_errors.append(line.rstrip())
print("TYPECHECK_RC=", rc)
print("TOTAL_ERROR_LINES=", total_errors)
print("TASK_FILE_ERRORS=", len(task_errors))
for line in task_errors:
    print("TASK_ERROR:", line)
sys.exit(0 if not task_errors else 1)
