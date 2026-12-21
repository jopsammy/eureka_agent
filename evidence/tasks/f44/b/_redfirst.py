"""F44-B 红先证（两跑制）：
注入两个反事实变异体 -> 期望测试 RED；随后还原原实现。
  M1: resolveProjectRoot 缺省回退为 appRoot（违反 J1）
  M2: system 模式返回 bundled 路径（违反 RD-2）
产物：red_runtimePaths.txt（RED 证据）；还原后由外部再跑 green。
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
CHERRY = os.path.abspath(os.path.join(ROOT, "..", "..", "..", "cherry-studio-v1.9"))
SRC = os.path.join(CHERRY, "src", "main", "services", "runtime", "runtimePaths.ts")
OUT = os.path.join(ROOT, "red_runtimePaths.txt")
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
VITEST = os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs")
TARGET = "src/main/services/runtime/__tests__/runtimePaths.test.ts"

original = open(SRC, encoding="utf-8").read()

M1_OLD = "  throw new Error('resolveProjectRoot: 未提供 projectRoot（J1：拒绝回退为 appRoot）')"
M1_NEW = "  return resolveAppRoot(input) // MUTANT M1: 回退 appRoot（反事实）"
M2_OLD = """  if (input.mode === 'system') {
    return { name, path: systemToolCommand(name, platform), source: 'system', platform }
  }"""
M2_NEW = """  if (input.mode === 'system') {
    return { name, path: bundledToolPath(name, input.runtimeRoot, platform), source: 'system', platform }
  }"""

assert original.count(M1_OLD) == 1, "M1 anchor not unique"
assert original.count(M2_OLD) == 1, "M2 anchor not unique"

mutant = original.replace(M1_OLD, M1_NEW).replace(M2_OLD, M2_NEW)

cmd = [NODE, VITEST, "run", "--project", "main", TARGET, "--reporter=verbose"]
env = dict(os.environ)
env.setdefault("CI", "1")

rc = "?"
out = ""
start = time.time()
try:
    open(SRC, "w", encoding="utf-8").write(mutant)
    proc = subprocess.Popen(
        cmd, cwd=CHERRY, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        creationflags=0x08000000, text=True, encoding="utf-8", errors="replace",
    )
    try:
        out, _ = proc.communicate(timeout=180)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()
        rc = "TIMEOUT"
finally:
    open(SRC, "w", encoding="utf-8").write(original)

elapsed = round(time.time() - start, 1)
# 红先证成立 = 测试进程非 0（确有失败）
red_ok = rc not in (0, "TIMEOUT")
header = (
    "# F44-B RED-first (mutant) run\n"
    f"# mutants: M1 projectRoot->appRoot ; M2 system->bundled\n"
    f"# rc={rc} elapsed={elapsed}s red_first_established={red_ok}\n\n"
)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(header)
    f.write(out or "")

print(header)
print("restored original:", open(SRC, encoding="utf-8").read() == original)
sys.exit(0 if red_ok else 1)
