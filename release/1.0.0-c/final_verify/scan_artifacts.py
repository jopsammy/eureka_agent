import os, sys, json, hashlib, re
root = r"D:\eureka_agent"
cherry = os.path.join(root, "cherry-studio-v1.9")
dist = os.path.join(cherry, "dist")
wu = os.path.join(dist, "win-unpacked")
res = {}
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(1<<20), b""): h.update(b)
    return h.hexdigest()
def scan_bytes(p, needles):
    data=open(p,"rb").read()
    out={}
    for n in needles:
        b=n.encode("utf-8")
        out[n]=(b in data)
    return out
# manifest components
man=json.load(open(os.path.join(wu,"resources","runtime","manifest.json"),encoding="utf-8"))
bg=man.get("components",{}).get("bridge_guardian")
bgfile=os.path.join(wu,"resources","runtime","bridge_guardian.py")
res["manifest_bridge_guardian"]={"entry":bg,"file_exists":os.path.exists(bgfile),"file_size":os.path.getsize(bgfile),"file_sha256":sha(bgfile),"manifest_sha256":sha(os.path.join(wu,"resources","runtime","manifest.json"))}
# pycache/pyc/test_context under win-unpacked resources/runtime
pycache=0; pyc=0; testctx=[]
rt=os.path.join(wu,"resources","runtime")
for dp,dn,fn in os.walk(rt):
    if "__pycache__" in dn: pycache+=1
    for f in fn:
        if f.endswith((".pyc",".pyo")): pyc+=1
        if f.startswith("test_context_"): testctx.append(os.path.join(dp,f))
res["runtime_pollution"]={"pycache_dirs":pycache,"pyc_files":pyc,"test_context":testctx}
# provider contract (search within resources)
pc=[]
needle="dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155"
for dp,dn,fn in os.walk(os.path.join(wu,"resources")):
    if "provider_contract.json" in fn:
        p=os.path.join(dp,"provider_contract.json")
        d=json.load(open(p,encoding="utf-8"))
        ctx=d.get("context_window") or d.get("contextWindow") or d.get("context_length")
        pc.append({"path":os.path.relpath(p,wu),"sha256":sha(p),"context":ctx,"keys":list(d.keys())[:12]})
res["provider_contracts"]=pc
# TUI
tui=os.path.join(wu,"resources","eureka-tui","eureka-tui.exe")
if not os.path.exists(tui):
    cands=[]
    for dp,dn,fn in os.walk(os.path.join(wu,"resources","eureka-tui")):
        for f in fn: cands.append(os.path.join(dp,f))
    res["tui_dir"]=[os.path.relpath(c,wu) for c in cands][:10]
else:
    res["tui"]={"size":os.path.getsize(tui),"sha256":sha(tui)}
# KEEP
keep=[]
for dp,dn,fn in os.walk(os.path.join(rt,"git")):
    if "KEEP.txt" in fn:
        p=os.path.join(dp,"KEEP.txt"); keep.append({"path":os.path.relpath(p,wu),"size":os.path.getsize(p),"sha256":sha(p)})
res["git_keep"]=keep
# openapi
for cand in [os.path.join(cherry,"openapi-spec.json"), os.path.join(root,"openapi-spec.json")]:
    if os.path.exists(cand): res.setdefault("openapi",[]).append({"path":cand,"sha256":sha(cand)})
# session three files source vs win
pairs={"execution.py":("modules/模块i_EurekaProkaryon/aep/execution.py"),"model_runner.py":("modules/模块i_EurekaProkaryon/aep/model_runner.py"),"provider_runner_pool.py":("modules/模块i_EurekaProkaryon/aep/provider_runner_pool.py")}
sess={}
for name,rel in pairs.items():
    s=os.path.join(root,rel)
    w=os.path.join(wu,"resources","runtime","modules",rel.split("/",2)[2]) if False else os.path.join(wu,"resources","runtime",rel)
    sess[name]={"src_sha":sha(s) if os.path.exists(s) else None,"win_exists":os.path.exists(w),"win_sha":sha(w) if os.path.exists(w) else None}
res["session_files"]=sess
# asar & out/main raw scan
needles=["eureka-diagnostics:export","Eureka-Diagnostics","EurekaDiagnostics","导出诊断包","预热未完成","resource_tight","model_context_overflow","EUREKA_SPAWN_UNSUPPORTED_PACKAGED"]
res["app_asar"]={"path":os.path.join(wu,"resources","app.asar"),"size":os.path.getsize(os.path.join(wu,"resources","app.asar")),"sha256":sha(os.path.join(wu,"resources","app.asar")),"scan":scan_bytes(os.path.join(wu,"resources","app.asar"),needles)}
outmain=os.path.join(cherry,"out","main","index.js")
res["out_main"]={"path":outmain,"size":os.path.getsize(outmain),"sha256":sha(outmain),"scan":scan_bytes(outmain,needles)}
# renderer bundle hits
outren=os.path.join(cherry,"out","renderer")
ren={}
if os.path.isdir(outren):
    for dp,dn,fn in os.walk(outren):
        for f in fn:
            if f.endswith(".js"):
                p=os.path.join(dp,f)
                try:
                    data=open(p,"rb").read()
                except Exception: continue
                hits=[n for n in ["导出诊断包","预热未完成","resource_tight","model_context_overflow","诊断"] if n.encode("utf-8") in data]
                if hits: ren[os.path.relpath(p,outren)]=hits
res["renderer_hits"]=ren
# also check renderer inside asar? app.asar contains out/renderer likely; skip
# pth
pth=os.path.join(wu,"resources","runtime","python","python313._pth")
res["pth"]={"content":open(pth,encoding="utf-8").read(),"sha256":sha(pth)}
json.dump(res,open(os.path.join(root,"test_reports","release_1_0_0_c","final_verify","scan_artifacts.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print(json.dumps(res,ensure_ascii=True,indent=1)[:6000])