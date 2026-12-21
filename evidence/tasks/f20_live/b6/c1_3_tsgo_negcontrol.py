# -*- coding: utf-8 -*-
"""c1_3 tsgo 器械负控：证明 tsgo 确实对本批文件求值（观测动作发生性）。

步骤：读文件原字节 → 追加一行类型错误 → tsgo 期望非 0 且错误行含本文件名 →
      恢复原字节 → 校验 SHA256 与改前一致 → 复跑 tsgo 期望 0。
"""
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

CHERRY = Path(r"d:\eureka_agent\cherry-studio-v1.9")
TARGET = CHERRY / "src/main/services/agents/services/EurekaAgentService.ts"
OUT = Path(r"d:\eureka_agent\test_reports\f20_live\b6")
pnpm = shutil.which("pnpm.cmd")

# 装置无窗（E1）：spawn 一律带 CREATE_NO_WINDOW（禁可见 console 窗）。
NO_WINDOW = 0x08000000

before = TARGET.read_bytes()
sha_before = hashlib.sha256(before).hexdigest()

try:
    with TARGET.open("ab") as fh:
        fh.write(b"\nconst __c13_tsgo_probe: number = 'not-a-number'\n")
    r = subprocess.run(
        [pnpm, "exec", "tsgo", "--noEmit", "-p", "tsconfig.node.json", "--composite", "false"],
        cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace",
        creationflags=NO_WINDOW
    )
    neg_exit = r.returncode
    neg_out = (r.stdout or "") + (r.stderr or "")
finally:
    TARGET.write_bytes(before)

sha_after = hashlib.sha256(TARGET.read_bytes()).hexdigest()

r2 = subprocess.run(
    [pnpm, "exec", "tsgo", "--noEmit", "-p", "tsconfig.node.json", "--composite", "false"],
    cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace",
    creationflags=NO_WINDOW
)

lines = [
    "# c1_3 tsgo 器械负控（观测动作发生性）",
    f"# target: {TARGET}",
    f"# sha256 before: {sha_before}",
    f"# sha256 after restore: {sha_after}",
    f"# restore identical: {sha_before == sha_after}",
    f"# negative control exit: {neg_exit} (expected != 0)",
    f"# negative control mentions target file: {'EurekaAgentService.ts' in neg_out}",
    f"# negative control error line: {next((l for l in neg_out.splitlines() if 'EurekaAgentService.ts' in l), '<none>')}",
    f"# restored clean rerun exit: {r2.returncode} (expected 0)",
    "",
    "# ---- negative control output (excerpt) ----",
    "\n".join(neg_out.splitlines()[:12]),
    "",
    "# ---- restored rerun output ----",
    (r2.stdout or "") + (r2.stderr or ""),
]
(OUT / "c1_3_tsgo_node_negcontrol.txt").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines[:8]))
sys.exit(0 if (neg_exit != 0 and sha_before == sha_after and r2.returncode == 0) else 1)
