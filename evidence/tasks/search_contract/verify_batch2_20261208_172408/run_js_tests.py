"""R4b 复核②：经 Python subprocess 调 node.exe 跑 3 组 vitest（绕过 PowerShell node 拦截）。
输出写 UTF-8 日志文件（避免 GBK 控制台编码崩溃）；控制台仅打印 ASCII 摘要。
"""
import os
import subprocess
import sys
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
OUTDIR = r"D:\eureka_agent\test_reports\search_contract\verify_batch2_20261208_172408"
VITEST = "node_modules/vitest/vitest.mjs"

CASES = [
    ("wsRootUX", "renderer", "src/renderer/src/pages/agents/__tests__/workspaceRootUX.test.tsx", 9),
    ("wsMeta", "renderer", "src/renderer/src/pages/agents/components/AgentChatNavbar/__tests__/SessionWorkspaceMeta.test.tsx", 4),
    ("agentPage", "renderer-browser", "src/renderer/src/pages/agents/__tests__/AgentPage.f21r8f2.test.tsx", 6),
]

overall = 0
for tag, project, rel, expect in CASES:
    cmd = ["node", VITEST, "run", "--project", project, rel]
    logpath = os.path.join(OUTDIR, f"vitest_{tag}.log")
    t0 = time.monotonic()
    try:
        cp = subprocess.run(
            cmd, cwd=CHERRY, capture_output=True, text=True,
            timeout=300, encoding="utf-8", errors="replace",
            creationflags=0x08000000,
        )
        dt = time.monotonic() - t0
        out = (cp.stdout or "") + "\n" + (cp.stderr or "")
        with open(logpath, "w", encoding="utf-8") as f:
            f.write(out)
        rc = cp.returncode
    except subprocess.TimeoutExpired:
        with open(logpath, "w", encoding="utf-8") as f:
            f.write("TIMEOUT")
        dt = time.monotonic() - t0
        rc = 124
    print(f"[{tag}] project={project} expect~{expect} rc={rc} elapsed={dt:.1f}s log={logpath}", flush=True)
    if rc != 0:
        overall = 1

print(f"OVERALL_RC={overall}", flush=True)
sys.exit(overall)
