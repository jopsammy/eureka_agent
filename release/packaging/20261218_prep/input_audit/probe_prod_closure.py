import os, json, glob

C = r"D:\eureka_agent\cherry-studio-v1.9"
NM = os.path.join(C, "node_modules")

pkg = json.load(open(os.path.join(C, "package.json"), encoding="utf-8"))
prod = {}
prod.update(pkg.get("dependencies") or {})
prod.update(pkg.get("optionalDependencies") or {})

def resolve_pkg(name, from_dir):
    """resolve package.json for name starting at from_dir using node resolution incl .pnpm realpath"""
    cur = from_dir
    for _ in range(30):
        cand = os.path.join(cur, "node_modules", *name.split("/"))
        if os.path.exists(cand):
            return os.path.realpath(cand)
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return None

seen = {}
def walk(name, from_dir, chain):
    key_dir = resolve_pkg(name, from_dir)
    if not key_dir:
        seen.setdefault(name, {"dir": None, "chains": []})["chains"].append(chain)
        return
    pj = os.path.join(key_dir, "package.json")
    try:
        data = json.load(open(pj, encoding="utf-8"))
    except Exception:
        data = {}
    ver = data.get("version")
    k = f"{name}@{ver}"
    rec = seen.setdefault(k, {"dir": key_dir, "chains": []})
    if len(rec["chains"]) < 3:
        rec["chains"].append(chain)
    if rec.get("done"):
        return
    rec["done"] = True
    for dn in list((data.get("dependencies") or {}).keys()) + list((data.get("optionalDependencies") or {}).keys()):
        walk(dn, key_dir, chain + [k])

for n in sorted(prod):
    walk(n, C, [])

print("=== PROD closure size:", len(seen), "===")
for kw in ["tesseract", "tiktoken", "tavily", "pdf-parse", "mammoth", "selection-hook", "node-pty"]:
    print("---", kw)
    for k, v in sorted(seen.items()):
        if kw in k:
            print(" ", k, "| dir:", v["dir"])
            for ch in v["chains"]:
                print("     chain:", " -> ".join(ch[-6:]))

print("=== tesseract.js package main/index ===")
d = glob.glob(os.path.join(C, "node_modules", "tesseract.js"))
if d:
    pj = json.load(open(os.path.join(C, "node_modules", "tesseract.js", "package.json"), encoding="utf-8"))
    print("main:", pj.get("main"), "version:", pj.get("version"))
for rel in ["index.js", "src/index.js"]:
    p = os.path.join(C, "node_modules", "tesseract.js", rel)
    if os.path.exists(p):
        print("---", rel)
        print(open(p, encoding="utf-8").read()[:1200])

print("=== tesseract patch ===")
for p in glob.glob(os.path.join(C, "patches", "tesseract*")):
    print(open(p, encoding="utf-8", errors="replace").read()[:3000])

print("=== selection-hook files ===")
sh = os.path.realpath(os.path.join(C, "node_modules", "selection-hook"))
print(sh)
for root, dirs, files in os.walk(sh):
    if "node_modules" in dirs:
        dirs.remove("node_modules")
    depth = os.path.relpath(root, sh).count(os.sep)
    if depth > 3:
        continue
    for f in files:
        print(os.path.relpath(os.path.join(root, f), sh))

print("=== mammoth pkg main ===")
for d in glob.glob(os.path.join(NM, ".pnpm", "mammoth@*", "node_modules", "mammoth")):
    pj = json.load(open(os.path.join(d, "package.json"), encoding="utf-8"))
    print(d, "main:", pj.get("main"), "browser:", pj.get("browser"))
