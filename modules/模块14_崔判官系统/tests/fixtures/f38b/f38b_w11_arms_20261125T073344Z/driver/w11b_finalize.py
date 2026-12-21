# -*- coding: utf-8 -*-
import hashlib, json, os, sqlite3, sys
RD = sys.argv[1]; M = r"D:\eureka_agent\modules"
def sha(p):
    try:
        h=hashlib.sha256()
        with open(p,"rb") as f:
            for c in iter(lambda:f.read(1<<20),b""): h.update(c)
        return "sha256:"+h.hexdigest()
    except Exception as e: return "ERR:%s"%e
print("code_sha", json.dumps({
 "cui/producer.py": sha(os.path.join(M,"模块14_崔判官系统","cui","producer.py")),
 "u0_cui_producer.py": sha(os.path.join(M,"模块0_核适配层","u0_cui_producer.py")),
 "kernel/server.py": sha(os.path.join(M,"模块i_EurekaProkaryon","session","server.py")),
 "bridge/u0_bridge_standalone.py": sha(os.path.join(M,"模块0_核适配层","u0_bridge_standalone.py")),
}, ensure_ascii=False))
for sub in ("s0","s2k1","s3"):
    p=os.path.join(RD,sub,"step_trace.jsonl")
    print(sub,"lines", sum(1 for _ in open(p,encoding="utf-8-sig")) if os.path.isfile(p) else 0)
for sub in ("s0","s2k1","s3"):
    p=os.path.join(RD,"adapter",{"s0":"s0","s2k1":"s2k1b","s3":"s3"}[sub],"summary.json")
    if os.path.isfile(p):
        d=json.load(open(p,encoding="utf-8-sig")); print("adapter",sub,d.get("exit_code"),d.get("counts"))
db=os.path.join(RD,"kernel","truth_eureka.db"); rows={}
if os.path.isfile(db):
    c=sqlite3.connect(db); tabs=[x[0] for x in c.execute("select name from sqlite_master where type='table'")]
    for t in tabs:
        try: rows[t]=c.execute('select count(*) from "%s"'%t).fetchone()[0]
        except: pass
    c.close()
print("db_rows", rows)
