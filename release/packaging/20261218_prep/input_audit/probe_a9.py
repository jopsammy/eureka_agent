import os, json, glob, sys

C = r"D:\eureka_agent\cherry-studio-v1.9"
pnpm = os.path.join(C, "node_modules", ".pnpm")

def listdir(p, limit=60):
    if not os.path.exists(p):
        return ["<missing> " + p]
    names = sorted(os.listdir(p))
    out = []
    for n in names[:limit]:
        fp = os.path.join(p, n)
        sz = os.path.getsize(fp) if os.path.isfile(fp) else 0
        out.append(f"{n}\t{sz if os.path.isfile(fp) else '<dir>'}")
    if len(names) > limit:
        out.append(f"... {len(names)-limit} more")
    return out

print("=== tesseract.js-core@6.1.2 files ===")
print("\n".join(listdir(os.path.join(pnpm, "tesseract.js-core@6.1.2", "node_modules", "tesseract.js-core"))))

print("=== tesseract.js-core package.json ===")
pj = os.path.join(pnpm, "tesseract.js-core@6.1.2", "node_modules", "tesseract.js-core", "package.json")
if os.path.exists(pj):
    print(open(pj, encoding="utf-8").read()[:2000])

print("=== tesseract.js node getCore.js ===")
gc = os.path.join(C, "node_modules", "tesseract.js", "src", "worker-script", "node", "getCore.js")
print(open(gc, encoding="utf-8").read())

print("=== js-tiktoken@1.0.21 files ===")
print("\n".join(listdir(os.path.join(pnpm, "js-tiktoken@1.0.21", "node_modules", "js-tiktoken"))))

print("=== pdf-parse@1.1.1 files ===")
base = os.path.join(pnpm, "pdf-parse@1.1.1_patch_hash=_cda20d001c1c1aa5087b19799b4c0048", "node_modules", "pdf-parse")
if os.path.exists(base):
    for root, dirs, files in os.walk(base):
        rel = os.path.relpath(root, base)
        for f in files:
            print(os.path.join(rel, f), os.path.getsize(os.path.join(root, f)))
else:
    print("missing", base)
    # find
    for d in glob.glob(os.path.join(pnpm, "pdf-parse@1.1.1*")):
        print("candidate", d)
        for root, dirs, files in os.walk(os.path.join(d, "node_modules", "pdf-parse")):
            for f in files[:30]:
                print(os.path.join(root, f))

print("=== pdf-parse@2.4.5 has lib/pdf.js? ===")
p2 = os.path.join(pnpm, "pdf-parse@2.4.5", "node_modules", "pdf-parse")
print("exists lib/pdf.js:", os.path.exists(os.path.join(p2, "lib", "pdf.js")))
print("top-level node_modules/pdf-parse ->", os.path.realpath(os.path.join(C, "node_modules", "pdf-parse")))
print("top-level version:", json.load(open(os.path.join(C, "node_modules", "pdf-parse", "package.json"), encoding="utf-8")).get("version"))

print("=== who depends on js-tiktoken in .pnpm ===")
hits = []
for d in glob.glob(os.path.join(pnpm, "*", "node_modules")):
    # check package.json of packages in node_modules dir
    try:
        names = os.listdir(d)
    except Exception:
        continue
    for n in names:
        if n.startswith('.'):
            continue
        p = os.path.join(d, n, "package.json")
        if os.path.isfile(p):
            try:
                txt = open(p, encoding="utf-8").read()
            except Exception:
                continue
            if '"js-tiktoken"' in txt:
                hits.append((os.path.basename(os.path.dirname(d)), n))
print(hits[:60])

print("=== @tavily in .pnpm ===")
for d in glob.glob(os.path.join(pnpm, "*tavily*")):
    print(os.path.basename(d))
    for root, dirs, files in os.walk(d):
        for f in files:
            if f.endswith("js-tiktoken"):
                print("found", root)
    # list top
print(sorted([os.path.basename(d) for d in glob.glob(os.path.join(pnpm, "*tavily*"))]))

print("=== mammoth in .pnpm ===")
for d in glob.glob(os.path.join(pnpm, "mammoth@*")):
    print(os.path.basename(d), listdir(os.path.join(d, "node_modules", "mammoth"))[:20])

print("=== node_modules top-level non-dot (first 40) ===")
nm = os.path.join(C, "node_modules")
names = [n for n in sorted(os.listdir(nm)) if not n.startswith(".")]
print("\n".join(names[:40]))
print("total non-dot top-level:", len(names))
