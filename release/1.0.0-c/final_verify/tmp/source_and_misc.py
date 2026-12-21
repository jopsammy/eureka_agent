import json, hashlib, os, glob
root = r"D:\eureka_agent"
def sha(p):
    return hashlib.sha256(open(p,"rb").read()).hexdigest()
out={}
sp=os.path.join(root,"modules","模块i_EurekaProkaryon","contracts","provider_contract.json")
d=json.load(open(sp,encoding="utf-8"))
prov=d["providers"]
out["src_provider_contract"]={"sha256":sha(sp),"deepseek_flash":prov["deepseek"]["models"].get("deepseek-flash")}
wp=os.path.join(root,"cherry-studio-v1.9","dist","win-unpacked","resources","runtime","modules","模块i_EurekaProkaryon","contracts","provider_contract.json")
out["win_provider_contract_sha"]=sha(wp)
for cand in [os.path.join(root,"cherry-studio-v1.9","openapi-spec.json"), os.path.join(root,"openapi-spec.json")]:
    if os.path.exists(cand): out["openapi"]={"path":cand,"sha256":sha(cand)}
sel=[]
wu=os.path.join(root,"cherry-studio-v1.9","dist","win-unpacked")
for dp,dn,fn in os.walk(wu):
    for f in fn:
        if f=="selection-hook.node":
            p=os.path.join(dp,f); sel.append({"path":os.path.relpath(p,wu),"size":os.path.getsize(p),"sha256":sha(p)})
out["selection_hook"]=sel
print(json.dumps(out,ensure_ascii=True,indent=1))