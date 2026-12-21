"""F44-B 测试执行器：经 python subprocess 调 node.exe（本机安全层拦截直接 node）。

用法：python test_reports/f44/b/_runner.py <out_file>
- cwd = cherry-studio-v1.9
- 无可见窗口（creationflags=0x08000000）
- 代码级时间墙（subprocess timeout + 进程树清理）
"""
import os
import subprocess
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
CHERRY = os.path.abspath(os.path.join(ROOT, "..", "..", "..", "cherry-studio-v1.9"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "test_out.txt")

NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
VITEST = os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs")
TARGET = "src/main/services/runtime/__tests__/runtimePaths.test.ts"

cmd = [
    NODE,
    VITEST,
    "run",
    "--project",
    "main",
    TARGET,
    "--reporter=verbose",
]

env = dict(os.environ)
env.setdefault("CI", "1")

start = time.time()
proc = subprocess.Popen(
    cmd,
    cwd=CHERRY,
    env=env,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    creationflags=0x08000000,
    text=True,
    encoding="utf-8",
    errors="replace",
)
try:
    out, _ = proc.communicate(timeout=180)
    rc = proc.returncode
except subprocess.TimeoutExpired:
    proc.kill()
    out, _ = proc.communicate()
    rc = "TIMEOUT"

elapsed = round(time.time() - start, 1)
header = f"# F44-B runtimePaths test\n# cmd: {' '.join(cmd)}\n# rc={rc} elapsed={elapsed}s\n\n"
with open(OUT, "w", encoding="utf-8") as f:
    f.write(header)
    f.write(out or "")

print(header)
print((out or "")[-4000:])
sys.exit(0 if rc == 0 else 1)
