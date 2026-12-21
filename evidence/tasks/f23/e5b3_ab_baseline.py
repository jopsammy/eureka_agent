# -*- coding: utf-8 -*-
"""f23 E5b-3 基线 A/B：临时回退 3 个改动文件到 E5b3_pre 快照 → 跑 4 个失败用例 → 还原。

try/finally 保证还原；还原后逐字节校验（= 运行前副本）。
全部路径仅 modules/ 与 test_reports/（不含保护面）。
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"d:\eureka_agent")
PKG = ROOT / "modules" / "模块0_核适配层"
SNAP = ROOT / "test_reports" / "f23" / "snapshots" / "E5b3_pre" / "modules" / "模块0_核适配层"
TMP = ROOT / "test_reports" / "f23" / "e5b3_ab_tmp"

FILES = ["u0_kernel_adapter.py", "u0_http_bridge.py", "__init__.py"]
TESTS = [
    "modules/模块0_核适配层/test_u0_bridge_errors.py::TestBridgeHistoryThreeValue::test_g2_kernel_unreachable_maps_502",
    "modules/模块0_核适配层/test_u0_http_bridge.py::TestBridgeErrorMapping::test_kernel_unreachable_maps_502",
    "modules/模块0_核适配层/test_u0_http_bridge.py::TestBridgeConfig::test_sse_kernel_unreachable_returns_500",
    "modules/模块0_核适配层/test_u0_timing.py::TestT17BridgeSseReconnect::test_stream_reconnects_after_kernel_eof",
]


def main() -> int:
    TMP.mkdir(parents=True, exist_ok=True)
    # 1. 保存当前版本
    for name in FILES:
        shutil.copy2(PKG / name, TMP / name)
    try:
        # 2. 回退到快照
        for name in FILES:
            shutil.copy2(SNAP / name, PKG / name)
        for name in FILES:
            assert (PKG / name).read_bytes() == (SNAP / name).read_bytes(), f"revert failed: {name}"
        print("== reverted to snapshot; running 4 failing tests ==", flush=True)
        # 3. 跑 4 用例
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", *TESTS, "-q"],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600,
        )
        # 留档日志（先落盘再回显摘要——console 为 GBK，中文输出仅入文件）
        dest = ROOT / "test_reports" / "f23" / "e5b3_ab_baseline_revert.log"
        with dest.open("w", encoding="utf-8") as fh:
            fh.write("# E5b-3 A/B：3 文件回退快照后同批 4 用例（字节级改前对照）\n")
            fh.write(f"# exit={proc.returncode}\n\n")
            fh.write(proc.stdout or "")
            fh.write("\n# stderr\n")
            fh.write(proc.stderr or "")
        tail = "\n".join((proc.stdout or "").splitlines()[-7:])
        sys.stdout.buffer.write(f"exit={proc.returncode} -> {dest}\n".encode("utf-8"))
        sys.stdout.buffer.write(tail.encode("utf-8", errors="replace") + b"\n")
    finally:
        # 4. 还原当前版本
        for name in FILES:
            shutil.copy2(TMP / name, PKG / name)
        ok = all((PKG / name).read_bytes() == (TMP / name).read_bytes() for name in FILES)
        print("restored:", ok)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
