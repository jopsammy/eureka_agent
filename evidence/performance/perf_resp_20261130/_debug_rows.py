import json, sys, time, requests
K="http://127.0.0.1:23336"; sid=sys.argv[1]
cur={}; out=[]
try:
    r=requests.get(K+"/api/event?session_id=%s&after_seq=-1"%sid,stream=True,timeout=(6,1.2))
    for raw in r.iter_lines(decode_unicode=False):
        if raw is None: continue
        line=raw.decode("utf-8","replace").rstrip("\r")
        if line=="":
            if cur: out.append(cur); cur={}
            continue
        if line.startswith("event:"): cur["type"]=line[6:].strip()
        elif line.startswith("data:"): cur["data"]=line[5:].strip()
except Exception as e:
    pass
for c in out:
    try: d=json.loads(c["data"])
    except Exception: d={}
    print("TYPE",c.get("type"))
    print("  ROW", json.dumps(d,ensure_ascii=False)[:900])
