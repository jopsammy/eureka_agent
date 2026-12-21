import json,os,sys,psutil
run=sys.argv[1]
rr=json.load(open(os.path.join(run,"sandbox_result.json"),encoding="utf-8"))
tok=rr["token"]; left=[]
for p in psutil.process_iter(["pid","name","cmdline"]):
    try: cmd=" ".join(p.info.get("cmdline") or [])
    except Exception: continue
    if tok in cmd: left.append([p.info.get("pid"),p.info.get("name")])
print("LINGERING_SANDBOX_PROCS:",left)
json.dump({"token":tok,"lingering":left},open(os.path.join(run,"leftover_check.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
