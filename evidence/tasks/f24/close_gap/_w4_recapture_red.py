# -*- coding: utf-8 -*-
"""W4 红侧复采：临时恢复 presnap 旧 config → 跑 pytest 采红（干净编码）→ 恢复新 config → 校验哈希。

只动自己写面内的 GN-004_config.json（拷入/拷回），结束后恢复本批新配置并断言哈希。
"""
import hashlib
import os
import shutil
import subprocess
import sys

ROOT = r"D:\eureka_agent"
CG = os.path.join(ROOT, "test_reports", "f24", "close_gap")
NEW = os.path.join(CG, "_w4_gn004_config_new.json")
TARGET = os.path.join(ROOT, "modules", "模块5_独立评测调度", "agent_config", "GN-004", "GN-004_config.json")
OLD = os.path.join(CG, "presnap", "modules__模块5_独立评测调度__agent_config__GN-004__GN-004_config.json")
OUT = os.path.join(CG, "_w4_red_first.txt")

NEW_SHA = "045030db23afcda68622c809e0ba2ad31be30c1e877f22825002f7a8b21d9c91"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


assert sha(NEW) == NEW_SHA, "新配置副本哈希异常"
try:
    shutil.copy2(OLD, TARGET)  # 临时恢复旧配置（红侧复采）
    assert sha(TARGET) == "9d5fc81f936006d21a084fcc73af415fbdf19300824c045bb032a0221c1aee36", "旧配置恢复异常"
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "pytest", "modules/模块5_独立评测调度", "-q"],
        cwd=ROOT, capture_output=True, env=env, timeout=240,
    )
    with open(OUT, "wb") as fh:
        fh.write(proc.stdout)
        fh.write(b"\n[stderr]\n")
        fh.write(proc.stderr)
    print("red run rc =", proc.returncode)
    print(proc.stdout.decode("utf-8", "replace").strip().splitlines()[-1])
finally:
    shutil.copy2(NEW, TARGET)
    assert sha(TARGET) == NEW_SHA, "恢复新配置失败——哈希不符！"
    print("new config restored, sha =", sha(TARGET))
