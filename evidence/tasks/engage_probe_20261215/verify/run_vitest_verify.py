# -*- coding: utf-8 -*-
"""Independent V-B rerun of engage-probe tests + adjacent regressions via pnpm/vitest."""
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CWD = r"D:\eureka_agent\cherry-studio-v1.9"
FILES = [
    "src/main/services/__tests__/eurekaEngageProbe.test.ts",
    "src/main/services/agents/services/__tests__/SessionService.probeGuard.test.ts",
    "src/main/services/__tests__/RuntimeEngageProviders.test.ts",
    "src/main/services/__tests__/EurekaRuntimeManager.test.ts",
    "src/main/services/agents/services/__tests__/SessionService.e19.test.ts",
    "src/main/services/agents/services/__tests__/SessionService.test.ts",
    "src/main/services/agents/services/__tests__/EurekaAgentService.kernelMirror.test.ts",
    "src/main/services/agents/services/__tests__/EurekaAgentService.kernelMirrorR17.test.ts",
    "src/main/services/agents/services/__tests__/EurekaAgentService.kernelMirrorRetry.test.ts",
]
FILES = sys.argv[1:] or FILES
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.EXE"
cmd = [NODE, os.path.join(CWD, "node_modules", "vitest", "vitest.mjs"), "run", "--project", "main", "--maxWorkers=1", "--minWorkers=1", *FILES]
print(">>>", " ".join(cmd), flush=True)
flags = 0x08000000 if os.name == "nt" else 0
proc = subprocess.Popen(cmd, cwd=CWD, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, encoding="utf-8", errors="replace", creationflags=flags)
assert proc.stdout is not None
for line in proc.stdout:
    print(line, end="", flush=True)
rc = proc.wait(timeout=20)
print(f"\nVITEST_EXIT_CODE={rc}", flush=True)
sys.exit(rc)
