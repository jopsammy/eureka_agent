# -*- coding: utf-8 -*-
"""f27 WP-F 基准 runner（node --expose-gc --import tsx）。

纪律：
- Python subprocess 调 node.exe（AGENTS.md 工具链约束）。
- 内建 deadline：subprocess timeout=240s（§4.16 单次 ≤5min）；脚本自身另有 120s deadline。
- 无窗旗标：creationflags=0x08000000。
- cwd = cherry realpath（tsx 解析 + 防盘符大小写路径分裂）。

用法：python test_reports/f27/wp-f/run_bench.py
"""
import os
import subprocess
import sys

CHERRY = os.path.realpath(r"D:\eureka_agent\cherry-studio-v1.9")
SCRIPT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bench.ts"))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bench.log")


def main() -> None:
    cmd = ["node.exe", "--expose-gc", "--import", "tsx", SCRIPT]
    print("[f27-wp-f_bench] " + " ".join(cmd))
    sys.stdout.flush()
    try:
        p = subprocess.run(
            cmd,
            cwd=CHERRY,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=240,
            creationflags=(0x08000000 if os.name == "nt" else 0),
        )
        exit_code = p.returncode
        text = (p.stdout or "") + "\n[stderr]\n" + (p.stderr or "")
    except subprocess.TimeoutExpired as e:
        exit_code = "TIMEOUT(240s)"
        text = "[timeout 240s] deadline 触发，已停手（§4.16）\n" + str(e)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("# cmd: " + " ".join(cmd) + "\n# exit=" + str(exit_code) + "\n\n" + text)
    print("exit=%s -> %s" % (exit_code, OUT))
    for line in [x for x in text.splitlines() if x.strip()][-30:]:
        try:
            print(line)
        except Exception:
            pass


if __name__ == "__main__":
    main()
