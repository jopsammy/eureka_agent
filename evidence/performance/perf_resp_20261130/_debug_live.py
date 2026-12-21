import json, sys, time, threading, queue, requests
K="http://127.0.0.1:23336"
PROMPT="用一句话回答：1+1=? 只给出结果。"
cb={"agent":"eureka","model":{"provider":"Cherry-deepseek","model_id":"deepseek-flash"},"title":"perf_dbg_live"}
t0=time.monotonic()
c=requests.post(K+"/session",json=cb,timeout=10); c.raise_for_status()
sid=c.json().get("session_id") or c.json().get("id")
print("sid",sid,"create_ms",round((time.monotonic()-t0)*1000,1))
time.sleep(0.5)
q=queue.Queue(); stop=threading.Event()
def reader():
    try:
        r=requests.get(K+"/api/event?session_id=%s&after_seq=-1"%sid,stream=True,timeout=(10,60))
        cur={}
        for raw in r.iter_lines(decode_unicode=False):
            if stop.is_set(): break
            if raw is None: continue
            line=raw.decode("utf-8","replace").rstrip("\r"); now=time.monotonic()
            if line=="":
                if cur: q.put((now,cur)); cur={}
                continue
            if line.startswith(":"): continue
            if line.startswith("event:"): cur["type"]=line[6:].strip()
            elif line.startswith("data:"): cur["data"]=line[5:].strip()
    except Exception as e:
        q.put((time.monotonic(),{"type":"__ERR__","data":repr(e)}))
th=threading.Thread(target=reader,daemon=True); th.start()
# wait session.created
while True:
    t,fr=q.get(timeout=5)
    print("PRE",fr.get("type"),round((t-t0)*1000,1))
    if fr.get("type")=="session.created": break
ts=time.monotonic(); print("SEND_PROMPT")
p=requests.post(K+"/session/%s/prompt"%sid,json={"text":PROMPT},timeout=(8,30)); print("prompt_status",p.status_code)
while True:
    try:
        t,fr=q.get(timeout=30)
    except queue.Empty:
        print("TIMEOUT waiting frame"); break
    typ=fr.get("type"); rel=round((t-ts)*1000,1)
    extra=""
    if typ in ("message.assistant","part.text"):
        try:
            d=json.loads(fr.get("data") or "{}")
            dd=d.get("data",{})
            extra=" data_keys="+",".join(sorted(dd.keys()))+" chunks="+str(dd.get("chunks"))+" lat="+str(dd.get("latency_ms"))+" ttft="+str(dd.get("ttft_ms"))+" textlen="+str(len((dd.get("text") or "")))
        except Exception as e: extra=" parse_err "+repr(e)
    print(rel,"ms",typ,extra)
    if typ=="session.terminal" or typ=="__ERR__":
        break
stop.set()
print("TOTAL_TURN_MS",round((time.monotonic()-ts)*1000,1))
