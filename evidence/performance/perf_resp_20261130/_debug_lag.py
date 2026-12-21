import json, time, requests
K="http://127.0.0.1:23336"
def hz():
    try:
        h=requests.get(K+"/healthz",timeout=6).json()
        return h.get("counters",{}).get("event_append_lag_ms"), h.get("counters",{}).get("events_appended_total")
    except Exception as e: return ("ERR",str(e))
print("lag0",hz()); time.sleep(3); print("lag1",hz())
cb={"agent":"eureka","model":{"provider":"Cherry-deepseek","model_id":"deepseek-flash"},"title":"perf_dbg_lag"}
c=requests.post(K+"/session",json=cb,timeout=10); c.raise_for_status()
sid=c.json().get("session_id") or c.json().get("id")
print("sid",sid)
t0=time.monotonic()
# prompt immediately
p=requests.post(K+"/session/%s/prompt"%sid,json={"text":"用一句话回答：1+1=? 只给出结果。"},timeout=(8,30))
print("prompt",p.status_code)
for i in range(20):
    el=round(time.monotonic()-t0,1)
    st=None; msgs=None
    try:
        st=requests.get(K+"/session/%s"%sid,timeout=6).json().get("state")
    except Exception as e: st="ERR:"+repr(e)
    try:
        mm=requests.get(K+"/session/%s/message?limit=50"%sid,timeout=6).json().get("messages",[])
        msgs=[(m.get("role"),m.get("seq")) for m in mm]
    except Exception as e: msgs="ERR"
    # SSE replay window check
    got=[]
    try:
        r=requests.get(K+"/api/event?session_id=%s&after_seq=-1"%sid,stream=True,timeout=(6,1))
        cur=None
        tt=time.monotonic()
        for raw in r.iter_lines(decode_unicode=False):
            if time.monotonic()-tt>0.6: break
            if raw is None: continue
            line=raw.decode("utf-8","replace")
            if line.startswith("event:"): got.append(line[6:].strip())
        r.close()
    except Exception as e:
        got=["ERR:"+type(e).__name__]
    print(f"t+{el}s state={st} msgs={msgs} sse={got} lag={hz()[0]}")
    if st=="terminal" and got and got[-1] in ("session.terminal",): break
    time.sleep(1.5)
