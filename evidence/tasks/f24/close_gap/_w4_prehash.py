# -*- coding: utf-8 -*-
"""W4 前置：presnap 对照 + 本批 4 文件改前 SHA256。只读。"""
import hashlib
import os

ROOT = r"D:\eureka_agent"
CG = os.path.join(ROOT, "test_reports", "f24", "close_gap")
PRESNAP = os.path.join(CG, "presnap")

PAIRS = [
    ("modules/模块5_独立评测调度/agent_config/GN-004/GN-004_config.json",
     "modules__模块5_独立评测调度__agent_config__GN-004__GN-004_config.json"),
    ("modules/模块5_独立评测调度/test_gn004_config.py",
     "modules__模块5_独立评测调度__test_gn004_config.py"),
    ("modules/模块5_独立评测调度/test_gn004_permissions.py",
     "modules__模块5_独立评测调度__test_gn004_permissions.py"),
]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


manifest = dict(
    line.rsplit("|", 1) for line in
    open(os.path.join(PRESNAP, "MANIFEST.txt"), encoding="utf-8").read().splitlines()
)
print("== presnap 对照 ==")
for rel, snap_name in PAIRS:
    cur = sha(os.path.join(ROOT, rel.replace("/", os.sep)))
    snap = sha(os.path.join(PRESNAP, snap_name))
    man = manifest.get(rel.strip(), "").strip()
    print(f"{rel}\n  current={cur}\n  presnap={snap}\n  manifest={man}\n  match_current={'YES' if cur == snap == man else 'NO'}")

extra = "modules/模块5_独立评测调度/test_s3b_e2e.py"
print("== test_s3b_e2e.py（presnap 无快照，记录当前）==")
print(f"{extra}\n  current={sha(os.path.join(ROOT, extra.replace('/', os.sep)))}")
print("== 其余文件（只读确认不在本批写面）==")
for p in ("modules/模块3_控制面闸门/a3_declaration.py",
          "cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts"):
    print(f"{p}\n  current={sha(os.path.join(ROOT, p.replace('/', os.sep)))}")
