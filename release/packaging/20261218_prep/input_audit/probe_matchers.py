import os, glob, re

base = r"D:\eureka_agent\cherry-studio-v1.9\node_modules\.pnpm\app-builder-lib@26.8.1_dmg-_0d3d1be713e47174c93fb8852dafbdd3\node_modules\app-builder-lib\out"
for root, dirs, files in os.walk(base):
    for f in files:
        if not f.endswith(".js"):
            continue
        fp = os.path.join(root, f)
        t = open(fp, encoding="utf-8", errors="replace").read()
        for kw in ["getMainFileMatchers", "computeFileSets(", "getNodeModuleFileMatcher("]:
            if kw in t:
                for m in re.finditer(re.escape(kw), t):
                    a = max(0, m.start()-160); b = min(len(t), m.end()+260)
                    print("###", os.path.relpath(fp, base), kw)
                    print(t[a:b].replace("\n", " "))
                    print()
                    break
