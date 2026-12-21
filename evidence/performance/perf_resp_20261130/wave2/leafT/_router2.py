import glob,re
rt=glob.glob(r"D:\eureka_agent\modules\*\session\router.py")[0]
src=open(rt,encoding="utf-8",errors="replace").read()
for kw in ["def discover_shard_sessions","_discovery_interval_s","def list_sessions","def sessions","discover"]:
    print("=====",kw)
    for m in re.finditer(re.escape(kw), src):
        s=max(0,m.start()-120); print("  ...",src[s:m.start()+160].replace("\n"," ")[:280])
        break
