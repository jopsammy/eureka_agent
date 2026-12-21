# -*- coding: utf-8 -*-
"""f23 E5b-3 基线对照：以快照（改前）版 3 文件重建模块副本，运行同批失败测试。

目的：证明 4 个失败（bridge_errors/timing/http_bridge 两例）与 E5b-3 改动无关
（= 改前同红）。副本落 test_reports/f23/e5b3_baseline_check/modules/模块0_核适配层/。
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"d:\eureka_agent")
SNAP = ROOT / "test_reports" / "f23" / "snapshots" / "E5b3_pre" / "modules" / "模块0_核适配层"
DST_PKG = ROOT / "test_reports" / "f23" / "e5b3_baseline_check" / "modules" / "模块0_核适配层"
CUR_PKG = ROOT / "modules" / "模块0_核适配层"

REVERT = ["u0_kernel_adapter.py", "u0_http_bridge.py", "__init__.py"]


def main() -> int:
    if DST_PKG.exists():
        shutil.rmtree(DST_PKG)
    DST_PKG.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(CUR_PKG, DST_PKG, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "data"))
    # 用快照（改前）版覆盖我改过的 3 个文件
    for name in REVERT:
        shutil.copy2(SNAP / name, DST_PKG / name)
        print(f"reverted: {name}")
    # 校验：快照版 u0_http_bridge.py 与当前副本（刚覆盖）相等
    for name in REVERT:
        a = (SNAP / name).read_bytes()
        b = (DST_PKG / name).read_bytes()
        assert a == b, name
    print("baseline package ready:", DST_PKG)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
