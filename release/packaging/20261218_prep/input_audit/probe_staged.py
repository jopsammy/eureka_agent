import os, json, hashlib, glob, re

ROOT = r"D:\eureka_agent"
C = os.path.join(ROOT, "cherry-studio-v1.9")
RT = os.path.join(C, "resources", "runtime")

def walk_files(base):
    out = []
    for root, dirs, files in os.walk(base):
        for f in files:
            out.append(os.path.join(root, f))
    return out

def rel(p, base):
    return os.path.relpath(p, base).replace("\\", "/")

print("=== templates skills diff ===")
s_src = {rel(p, os.path.join(ROOT, ".eureka", "skills")) for p in walk_files(os.path.join(ROOT, ".eureka", "skills"))}
s_dst = {rel(p, os.path.join(RT, "templates", "eureka", "skills")) for p in walk_files(os.path.join(RT, "templates", "eureka", "skills"))}
print("src-only:", sorted(s_src - s_dst))
print("staged-only:", sorted(s_dst - s_src))

print("=== templates agents/rules diff ===")
for sub in ("rules", "agents"):
    a = {rel(p, os.path.join(ROOT, ".eureka", sub)) for p in walk_files(os.path.join(ROOT, ".eureka", sub))}
    b = {rel(p, os.path.join(RT, "templates", "eureka", sub)) for p in walk_files(os.path.join(RT, "templates", "eureka", sub))}
    print(sub, "src-only:", sorted(a - b), "staged-only:", sorted(b - a))

print("=== public diff ===")
a = {rel(p, os.path.join(ROOT, "public")) for p in walk_files(os.path.join(ROOT, "public"))}
b = {rel(p, os.path.join(RT, "public")) for p in walk_files(os.path.join(RT, "public"))}
print("src-only:", sorted(a - b))
print("staged-only:", sorted(b - a))

print("=== staged required paths ===")
req = [
    "python/python.exe", "node/node.exe",
    "modules/模块0_核适配层/u0_http_bridge.py",
    "modules/模块i_EurekaProkaryon/__init__.py",
    "modules/模块i_EurekaProkaryon/session/server.py",
    "modules/模块i_EurekaProkaryon/contracts/provider_contract.json",
    "modules/模块17_anyaforger-system/anyaforger_public.py",
    "modules/模块17_anyaforger-system/state_envelope.py",
    "modules/模块3_控制面闸门/data/capability_semantics.projection.json",
    "modules/模块13_Homura-s-gun锚点契约/ui/dist/index.js",
    "modules/模块14_崔判官系统/cui/native/_cui_native.cp313-win_amd64.pyd",
    "modules/模块14_崔判官系统/cui/f1/snapshots/cold_start_v2.json",
    "llama/cpu/llama-server.exe", "llama/vulkan/llama-server.exe", "llama/cuda/llama-server.exe",
    "models/qwen2.5-0.5b-instruct-q3_k_m.gguf",
    "bin/vc_redist.x64.exe",
    "git/cmd/git.exe", "git/usr/bin/sh.exe", "git/usr/bin/bash.exe", "git/usr/bin/msys-2.0.dll", "git/tmp",
    "manifest.json",
    "templates/eureka/agents/Geass/prompt.md", "templates/eureka/agents/Homura/prompt.md",
    "templates/eureka/agents/GN-004/prompt.md", "templates/eureka/agents/lelouch-a.md",
    "templates/eureka/agents/schneizel-b.md",
]
for r in req:
    p = os.path.join(RT, *r.split("/"))
    print(("OK  " if os.path.exists(p) else "MISS"), r, (os.path.getsize(p) if os.path.isfile(p) else ("dir" if os.path.isdir(p) else "")))

print("=== X6 packaging skill in staged templates/vendor? ===")
hits = [p for p in walk_files(RT) if "X6-eureka-packaging-intent" in p]
print("hits:", hits[:10], "count", len(hits))
print("in .eureka/skills:", os.path.exists(os.path.join(ROOT, ".eureka", "skills", "X6-eureka-packaging-intent")))

print("=== public/templates staged symlinks? ===")
for sub in ("public", "templates/eureka", "modules"):
    base = os.path.join(RT, *sub.split("/"))
    syms = []
    for root, dirs, files in os.walk(base):
        for n in dirs + files:
            fp = os.path.join(root, n)
            if os.path.islink(fp):
                syms.append(fp)
    print(sub, "symlinks:", len(syms), syms[:5])

print("=== manifest modulesMirror ===")
man = json.load(open(os.path.join(RT, "manifest.json"), encoding="utf-8"))
mm = man.get("modulesMirror", {})
print("moduleCount:", mm.get("moduleCount"), "totalFiles:", mm.get("totalFiles"), "totalBytes:", mm.get("totalBytes"))
print("names:", [m["name"] for m in mm.get("modules", [])])
print("tui component:", man.get("components", {}).get("tui"))
print("manifest generatedAt:", man.get("generatedAt"), "platform:", man.get("platform"))

print("=== staged module13 ui/data files ===")
m13 = os.path.join(RT, "modules", "模块13_Homura-s-gun锚点契约", "ui", "data")
if os.path.exists(m13):
    for p in walk_files(m13):
        print(rel(p, m13), os.path.getsize(p))
print("staged module13 ui/react exists:", os.path.exists(os.path.join(RT, "modules", "模块13_Homura-s-gun锚点契约", "ui", "react")))
print("staged module0 data exists:", os.path.exists(os.path.join(RT, "modules", "模块0_核适配层", "data")))
print("staged modulei data exists:", os.path.exists(os.path.join(RT, "modules", "模块i_EurekaProkaryon", "data")))

print("=== module13 new source files staged? ===")
for relp in ["tools/anchor_freeze.py", "validators/anchor_validate.py", "ui/src/constellation.js", "ui/constellation.html", "ui/real_snapshot.py", "ui/src/real_model.js"]:
    src = os.path.join(ROOT, "modules", "模块13_Homura-s-gun锚点契约", *relp.split("/"))
    dst = os.path.join(RT, "modules", "模块13_Homura-s-gun锚点契约", *relp.split("/"))
    hs = hashlib.sha256(open(src, "rb").read()).hexdigest() if os.path.exists(src) else None
    hd = hashlib.sha256(open(dst, "rb").read()).hexdigest() if os.path.exists(dst) else None
    print(relp, "src", os.path.exists(src), "staged", os.path.exists(dst), "match", hs == hd and hs is not None)

print("=== module10/12 dist staged? ===")
for mod in ["模块10_黑盒真相感知", "模块12_集群树可视化"]:
    sdir = os.path.join(ROOT, "modules", mod, "dist", "index.js")
    ddir = os.path.join(RT, "modules", mod, "dist", "index.js")
    print(mod, "src", os.path.exists(sdir), "staged", os.path.exists(ddir),
          "match", os.path.exists(sdir) and os.path.exists(ddir) and hashlib.sha256(open(sdir,'rb').read()).hexdigest() == hashlib.sha256(open(ddir,'rb').read()).hexdigest())

print("=== modulei changed files staged hash match ===")
for relp in ["readmodel/query.py", "readmodel/projector.py", "session/router.py", "session/http_api.py", "session/execution.py", "session/model_runner.py", "session/provider_runner_pool.py", "session/http_keepalive.py", "contracts/provider_contract.json"]:
    src = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", *relp.split("/"))
    dst = os.path.join(RT, "modules", "模块i_EurekaProkaryon", *relp.split("/"))
    if os.path.exists(src):
        hs = hashlib.sha256(open(src, "rb").read()).hexdigest()
        hd = hashlib.sha256(open(dst, "rb").read()).hexdigest() if os.path.exists(dst) else None
        print(relp, "staged", os.path.exists(dst), "match", hs == hd)
for relp in ["u0_http_bridge.py", "u0_kernel_adapter.py", "u0_provider_catalog.py"]:
    src = os.path.join(ROOT, "modules", "模块0_核适配层", relp)
    dst = os.path.join(RT, "modules", "模块0_核适配层", relp)
    hs = hashlib.sha256(open(src, "rb").read()).hexdigest()
    hd = hashlib.sha256(open(dst, "rb").read()).hexdigest() if os.path.exists(dst) else None
    print("模块0/" + relp, "staged", os.path.exists(dst), "match", hs == hd)
