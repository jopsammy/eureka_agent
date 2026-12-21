# -*- coding: utf-8 -*-
"""D-3a v3 复验：受影响单测三件复跑（python subprocess → pnpm.cmd vitest）。"""
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

TESTS = [
    "src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.snapshotLoop.test.tsx",
    "src/renderer/src/pages/agents/__tests__/AgentChat.test.tsx",
    "src/renderer/src/pages/agents/__tests__/DelegationDrilldownE2E.test.tsx",
]

cmd = ["pnpm.cmd", "vitest", "run", "--project", "renderer-browser"] + TESTS
print("CMD:", " ".join(cmd))
r = subprocess.run(cmd, cwd=r"d:\eureka_agent\cherry-studio-v1.9", capture_output=True,
                   text=True, encoding="utf-8", errors="replace", timeout=900)
out = (r.stdout or "") + "\n=== STDERR ===\n" + (r.stderr or "")
print(out)
with open(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\d3a_reverify"
          r"\v3_unittests.txt", "w", encoding="utf-8") as f:
    f.write("CMD: " + " ".join(cmd) + "\n\n" + out)
print("EXIT:", r.returncode)
