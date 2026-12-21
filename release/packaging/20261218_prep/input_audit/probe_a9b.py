import os, re, glob, json

C = r"D:\eureka_agent\cherry-studio-v1.9"
pnpm = os.path.join(C, "node_modules", ".pnpm")

print("=== tesseract.js-core index.js ===")
print(open(os.path.join(pnpm, "tesseract.js-core@6.1.2", "node_modules", "tesseract.js-core", "index.js"), encoding="utf-8").read())
print("=== tesseract-core-simd-lstm.js head 600 ===")
p = os.path.join(pnpm, "tesseract.js-core@6.1.2", "node_modules", "tesseract.js-core", "tesseract-core-simd-lstm.js")
print(open(p, encoding="utf-8", errors="replace").read()[:600])
print("=== does simd-lstm.js reference which files ===")
txt = open(p, encoding="utf-8", errors="replace").read()
for m in set(re.findall(r"[A-Za-z0-9_.-]+\.(?:wasm|js|data)", txt)):
    print(m)

print("=== out/main require() top-level externals ===")
main = os.path.join(C, "out", "main", "index.js")
s = open(main, encoding="utf-8", errors="replace").read()
reqs = sorted(set(re.findall(r'require\("([^"]+)"\)', s)))
print(len(reqs))
for r in reqs:
    if not r.startswith('.'):
        print(r)

print("=== out/main mentions tavily / js-tiktoken / mammoth / tesseract-core ===")
for kw in ["tavily", "js-tiktoken", "tiktoken", "mammoth", "tesseract-core", "pdf-parse", "pdf.js"]:
    print(kw, s.count(kw))

print("=== out/renderer tesseract worker refs ===")
for f in glob.glob(os.path.join(C, "out", "renderer", "assets", "*.js")):
    t = open(f, encoding="utf-8", errors="replace").read()
    for kw in ["tesseract-core", "tesseract.js", "pdf-parse", "js-tiktoken"]:
        if kw in t:
            print(os.path.basename(f), kw, t.count(kw))

print("=== electron-builder / app-builder-lib pnpm mentions ===")
for pat in ["app-builder-lib@26.8.1*", "electron-builder@26.8.1*"]:
    for d in glob.glob(os.path.join(pnpm, pat)):
        print("PKG", d)
        base = os.path.join(d, "node_modules")
        for root, dirs, files in os.walk(base):
            dirs[:] = [x for x in dirs if x not in ("node_modules",)]
            for f in files:
                if f.endswith((".js", ".ts")) and ("node-module" in f.lower() or "module" in f.lower() or "pnpm" in f.lower()):
                    fp = os.path.join(root, f)
                    try:
                        t = open(fp, encoding="utf-8", errors="replace").read()
                    except Exception:
                        continue
                    if "pnpm" in t.lower() or "nodeModulesCollector" in t or "collectNodeModules" in t or "getNodeModules" in t:
                        print("HIT", os.path.relpath(fp, base), "pnpm", t.lower().count("pnpm"))

print("=== electron-builder pnpm hits content ===")
for d in glob.glob(os.path.join(pnpm, "app-builder-lib@26.8.1*")):
    base = os.path.join(d, "node_modules", "app-builder-lib")
    for root, dirs, files in os.walk(base):
        for f in files:
            if f.endswith(".js"):
                fp = os.path.join(root, f)
                t = open(fp, encoding="utf-8", errors="replace").read()
                if "pnpm" in t.lower():
                    print("FILE", os.path.relpath(fp, base))
                    for m in re.finditer("pnpm", t, re.I):
                        a = max(0, m.start()-100); b = min(len(t), m.start()+140)
                        print("  ...", t[a:b].replace("\n", " "))
                        break
