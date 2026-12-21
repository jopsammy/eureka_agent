import os
C = r"D:\eureka_agent\cherry-studio-v1.9"
pnpm = os.path.join(C, "node_modules", ".pnpm")
print("app-builder-lib dirs:", [d for d in os.listdir(pnpm) if d.startswith("app-builder-lib@")])
for d in [d for d in os.listdir(pnpm) if d.startswith("app-builder-lib@")]:
    base = os.path.join(pnpm, d, "node_modules", "app-builder-lib", "out")
    if not os.path.isdir(base):
        print("no out", base); continue
    for root, dirs, files in os.walk(base):
        for f in files:
            if f == "config.js":
                fp = os.path.join(root, f)
                print("FOUND", fp)
                for i, line in enumerate(open(fp, encoding="utf-8"), 1):
                    if "forceCodeSigning" in line or 'output:' in line or "output :" in line:
                        print(" ", i, line.rstrip())
    # search forceCodeSigning across out
    for root, dirs, files in os.walk(base):
        for f in files:
            if f.endswith(".js"):
                fp = os.path.join(root, f)
                t = open(fp, encoding="utf-8", errors="replace").read()
                if "forceCodeSigning" in t and f not in ("config.js",):
                    for i, line in enumerate(t.splitlines(), 1):
                        if "forceCodeSigning" in line:
                            print("HIT", os.path.relpath(fp, base), i, line.strip()[:180])
    break
