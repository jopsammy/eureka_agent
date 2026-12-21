import json, sys, time, requests
K="http://127.0.0.1:23336"; sid=sys.argv[1]
r=requests.get(K+"/session/%s/message?limit=50"%sid,timeout=10)
print("status",r.status_code)
d=r.json()
for m in d.get("messages",[]):
    print("ROLE",m.get("role"),"seq",m.get("seq"),"content_len",len(m.get("content") or ""))
    print("  DATA",json.dumps(m.get("data"),ensure_ascii=False)[:600])
    parts=m.get("parts") or []
    print("  NPARTS",len(parts),[p.get("type") for p in parts])
print("--- SSE replay 3s ---")
try:
    rr=requests.get(K+"/api/event?session_id=%s&after_seq=-1"%sid,stream=True,timeout=(8,6))
    print("sse status",rr.status_code, "cursor",rr.headers.get("X-Eureka-Sse-Cursor-Mode"))
    t0=time.monotonic(); last=t0
    for raw in rr.iter_lines(decode_unicode=False):
        if time.monotonic()-t0>3: break
        if raw is None: continue
        line=raw.decode("utf-8","replace")
        if line.startswith("event:") or line.startswith("data:"):
            print(round((time.monotonic()-t0)*1000,0),"ms",line[:180])
    rr.close()
except Exception as e:
    print("SSE ERR",repr(e))
