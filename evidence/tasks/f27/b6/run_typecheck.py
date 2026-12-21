# -*- coding: utf-8 -*-
"""f27 B6 tsgo 类型检查 runner（web / node）。"""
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
        text = "[timeout 280s]\n" + str(e)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(text)
    print("exit=%s -> %s" % (exit_code, out_path))
    for line in [x for x in text.splitlines() if x.strip()][-20:]:
        try:
            print(line)
        except Exception:
            pass


if __name__ == "__main__":
    main()
