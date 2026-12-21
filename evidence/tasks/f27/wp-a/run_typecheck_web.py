# -*- coding: utf-8 -*-
"""f27 WP-A 补充证据：tsgo web 全量类型检查（经 Python subprocess 直调 tsgo.exe）。

纪律：不裸调 node.exe（AGENTS.md 工具链约束）；内建 deadline=280s（§4.16）；无窗旗标（§4.15）。
用法：python run_typecheck_web.py <out_file>
"""
import glob
import os
import subprocess
import sys

CHERRY = os.path.realpath(r"D:\eureka_agent\cherry-studio-v1.9")


def find_tsgo() -> str:
    hits = glob.glob(
        os.path.join(
            CHERRY,
            "node_modules",
            ".pnpm",
            "@typescript+native-preview-win32-x64*",
            "node_modules",
            "@typescript",
            "native-preview-win32-x64",
            "lib",
            "tsgo.exe",
        )
    )
    if not hits:
        raise SystemExit("tsgo.exe not found")
    return hits[0]


def main() -> None:
    out_path = sys.argv[1]
    cmd = [find_tsgo(), "--noEmit", "-p", "tsconfig.web.json", "--composite", "false"]
    print("[f27-wp-a_tsgo] " + " ".join(cmd))
    sys.stdout.flush()
    try:
        p = subprocess.run(
            cmd,
            cwd=CHERRY,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=280,
            creationflags=(0x08000000 if os.name == "nt" else 0),
        )
        exit_code = p.returncode
        text = (p.stdout or "") + "\n[stderr]\n" + (p.stderr or "")
    except subprocess.TimeoutExpired as e:
        exit_code = "TIMEOUT(280s)"
        text = "[timeout 280s] deadline 触发（§4.16）\n" + str(e)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(text)
    print("exit=%s" % exit_code)
    for line in [x for x in text.splitlines() if x.strip()][-30:]:
        try:
            print(line)
        except Exception:
            pass


if __name__ == "__main__":
    main()
