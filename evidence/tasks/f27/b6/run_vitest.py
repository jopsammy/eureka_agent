# -*- coding: utf-8 -*-
"""f27 B6 vitest runner（main / renderer-browser / renderer）。

- Python subprocess 调 node.exe（AGENTS 工具链约束）
- deadline=240s（§4.16 单次测试 <=5min）
- 无窗旗标 creationflags=0x08000000（§4.15）
"""
import os
import subprocess
import sys

CHERRY = os.path.realpath(r"D:\eureka_agent\cherry-studio-v1.9")
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECTS = {"main": "main", "browser": "renderer-browser", "renderer": "renderer"}


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    out_name, project_key = sys.argv[1], sys.argv[2]
    tail = sys.argv[3:]
    cmd = [
        "node.exe",
        os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs"),
        "run",
        "--project",
        PROJECTS[project_key],
        *tail,
    ]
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
        text = "[timeout 240s]\n" + str(e)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("# cmd: " + " ".join(cmd) + "\n# exit=" + str(exit_code) + "\n\n" + text)
    print("exit=%s -> %s" % (exit_code, out_path))
    for line in [x for x in text.splitlines() if x.strip()][-25:]:
        try:
            print(line)
        except Exception:
            pass


if __name__ == "__main__":
    main()
