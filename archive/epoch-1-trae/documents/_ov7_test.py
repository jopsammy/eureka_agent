import os
import shutil
import subprocess

BASE = "d:/eureka_agent/"
TMP = BASE + ".trae/specs/_ov7_tmp"
SCAN = BASE + ".trae/skills/anchor-purification/scripts/purify_scan.py"

if os.path.isdir(TMP):
    shutil.rmtree(TMP)
os.makedirs(TMP)

# 场景 1：单原子文件目录 + 单文件内不同行极性对立（小体量，正常会落 SKIP）
open(TMP + "/spec.md", "w", encoding="utf-8").write(
    "# 小样本\n\n- spec 状态：草稿\n\n" + ("填充行\n" * 40) +
    "\n## 九、交接状态\n\n- (2) 交接状态：**编码已完成（全部闭合）**\n"
)

# 场景 2：同目录再加一份同原子文件，触发 cross-anchor
open(TMP + "/checklist.md", "w", encoding="utf-8").write(
    "# Checklist\n\n- [ ] 未完成项\n" + ("填充行\n" * 40)
)

r = subprocess.run(["python", SCAN, "--root", ".trae/specs/_ov7_tmp", "--min-bytes", "1"],
                   cwd=BASE, capture_output=True, text=True, encoding="utf-8")
print(r.stdout)
print("rc =", r.returncode)

shutil.rmtree(TMP)
print("cleaned:", not os.path.exists(TMP))
