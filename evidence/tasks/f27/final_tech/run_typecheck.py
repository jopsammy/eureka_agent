# -*- coding: utf-8 -*-
"""f27 技术收尾 tsgo 类型检查 runner（web / node）。

纪律：内建 deadline=280s（§4.16）；无窗旗标（§4.15）；cwd = cherry realpath。
用法：python run_typecheck.py <web|node> <out_file>
"""
import glob
import os
import subprocess
import sys

CHERRY = os.path.realpath(r"D:\eureka_agent\cherry-studio-v1.9")
PROJECTS = {"web": "tsconfig.web.json", "node": "tsconfig.node.json"}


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
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    project, out_path = sys.argv[1], sys.argv[2]
    cmd = [find_tsgo(), "--noEmit", "-p", PROJECTS[project], "--composite", "false"]
    print("[f27-final-tech_tsgo] " + " ".join(cmd))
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
