import os, glob, hashlib, re
from datetime import datetime

C = r"D:\eureka_agent\cherry-studio-v1.9"
ROOT = r"D:\eureka_agent"

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()

for rel in ["out/main/index.js", "out/renderer/assets/tuiTerminal-CogJeKV5.js", "out/preload/index.js",
            "build/beta-cleanup/EurekaBetaCleanup.exe", "scripts/win-sign.js", "scripts/notarize.js",
            "electron-builder.yml", "build/nsis-installer.nsh", "package.json"]:
    p = os.path.join(C, *rel.split("/"))
    st = os.stat(p)
    print(f"{rel}\t{st.st_size}\t{datetime.fromtimestamp(st.st_mtime)} \t{sha256(p)[:16]}")

print("=== cherry build/config files modified since 12-16 (excl src/out/resources/out-offset/test_reports/node_modules/dist/.git) ===")
cut = datetime(2026, 12, 16, 0, 0, 0)
skip = {"src", "out", "resources", "node_modules", "dist", ".git", "test_reports", "evidence", "playwright-report", "sandbox", ".context", "vitest-r15-tmp"}
for name in sorted(os.listdir(C)):
    if name in skip or name.startswith("out-offset-"):
        continue
    p = os.path.join(C, name)
    if os.path.isfile(p):
        mt = datetime.fromtimestamp(os.path.getmtime(p))
        if mt > cut:
            print("FILE", name, os.path.getsize(p), mt)
    elif os.path.isdir(p):
        for root, dirs, files in os.walk(p):
            dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "target", "__pycache__")]
            for f in files:
                fp = os.path.join(root, f)
                try:
                    mt = datetime.fromtimestamp(os.path.getmtime(fp))
                except Exception:
                    continue
                if mt > cut:
                    print("FILE", os.path.relpath(fp, C).replace("\\", "/"), os.path.getsize(fp), mt)

print("=== app-builder-lib config.js lines ===")
for root, dirs, files in os.walk(os.path.join(C, "node_modules", ".pnpm")):
    dirs[:] = [d for d in dirs if d.startswith("app-builder-lib@") or d == "node_modules"]
    # avoid depth explosion: locate app-builder-lib package dirs
    break
for d in glob.glob(os.path.join(C, "node_modules", ".pnpm", "app-builder-lib@*")):
    fp = os.path.join(d, "node_modules", "app-builder-lib", "out", "config.js")
    if os.path.exists(fp):
        print("config.js:", fp)
        for i, line in enumerate(open(fp, encoding="utf-8"), 1):
            if "forceCodeSigning" in line or "output:" in line or "directories" in line:
                print(f"  {i}: {line.rstrip()}")
        break
