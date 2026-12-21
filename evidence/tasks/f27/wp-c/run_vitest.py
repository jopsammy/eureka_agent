# -*- coding: utf-8 -*-
"""f27 WP-C（B2/IS2）vitest runner（renderer-browser）。

纪律：
- Python subprocess 调 node.exe（AGENTS.md 工具链约束：PS 直调 node.exe 被安全层拦）。
- 内建 deadline：subprocess timeout=240s（§4.16 单次测试 ≤5min）。
- 无窗旗标：creationflags=0x08000000（§4.15 测试装置禁可见窗）。
- cwd 固定 cherry realpath（防小写盘符类路径分裂）。

用法：
  python run_vitest.py <out_name> [vitest 追加参数...]
例：
  python run_vitest.py run1_red_browser src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.test.tsx
"""
import os
import subprocess
import sys

CHERRY = os.path.realpath(r"D:\eureka_agent\cherry-studio-v1.9")
OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    out_name = sys.argv[1]
    tail = sys.argv[2:]
    cmd = [
        "node.exe",
        os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs"),
        "run",
        "--project",
        "renderer-browser",
        *tail,
    ]
    print("[f27-wp-c_vitest] " + " ".join(cmd[2:]))
    sys.stdout.flush()
    out_path = os.path.join(OUT_DIR, out_name + ".log")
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
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("# cmd: " + " ".join(cmd) + "\n# exit=" + str(exit_code) + "\n\n" + text)
    print("exit=%s -> %s" % (exit_code, out_path))
    for line in [x for x in text.splitlines() if x.strip()][-30:]:
        try:
            print(line)
        except Exception:
            pass


if __name__ == "__main__":
    main()
