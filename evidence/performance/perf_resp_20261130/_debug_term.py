import json, time, requests
K="http://127.0.0.1:23336"
def replay(sid, after, win=0.6):
    frames=[]; cur={}
    try:
        r=requests.get(K+"/api/event?session_id=%s&after_seq=%d"%(sid,after),stream=True,timeout=(6,win))
        for raw in r.iter_lines(decode_unicode=False):
            if raw is None: continue
            line=raw.decode("utf-8","replace").rstrip("\r")
            if line=="":
                if cur:
                    try: row=json.loads(cur.get("data") or "{}")
                    except: row={}
                    frames.append((cur.get("type"),row.get("seq"))); cur={}
                    if frames[-1][0]=="session.terminal": break
                continue
            if line.startswith("event:"): cur["type"]=line[6:].strip()
            elif line.startswith("data:"): cur["data"]=line[5:].strip()
    except Exception: pass
    return frames
cb={"agent":"eureka","model":{"provider":"Cherry-deepseek","model_id":"deepseek-flash"},"title":"perf_dbg_term"}
sid=requests.post(K+"/session",json=cb,timeout=10).json().get("session_id")
t0=time.time()*1000
requests.post(K+"/session/%s/prompt"%sid,json={"text":"用一句话回答：1+1=? 只给出结果。"},timeout=(8,30))
# wait terminal
while True:
    st=requests.get(K+"/session/%s"%sid,timeout=6).json().get("state")
    if st=="terminal": break
    time.sleep(0.05)
tterm=time.time()*1000
print("client_terminal_ms",round(tterm-t0,1))
# find max seq via replay(-1)
f=replay(sid,-1,1.0); seqs=[s for _,s in f if isinstance(s,int)]; mx=max(seqs) if seqs else -1
print("initial frames",f,"maxseq",mx)
first=None
for i in range(25):
    g=replay(sid,mx,0.4)
    if any(t=="session.terminal" for t,_ in g):
        first=time.time()*1000
        print("TERMINAL visible after client_terminal +",round(first-tterm,1),"ms ; extra frames",g)
        break
    time.sleep(0.3)
if first is None: print("terminal not visible within ~7.5s")
