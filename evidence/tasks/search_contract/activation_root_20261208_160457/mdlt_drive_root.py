"""根修正复跑：对 workspace_root=D:/eureka_agent 会话发 prompt，取证真实 tool.result。

- 会话已建：ses_sfdsl3haohqjgqk6d4vh7akv（workspace_root=D:/eureka_agent，已验证）。
- prompt 经桥 POST /api/session/:id/prompt（产品链 bridge->kernel）。
- 轮询核 truth DB：工具调用/结果、universe.base、state/claim/next_action、目标是否由 glob/list 结构搜索 FOUND。
- 关键：universe 根 = D:/eureka_agent（含目标）→ 若结构搜索返回 ABSENT 即【真事故假 ABSENT】。
- 只读 DB/页面；不改代码；不重启共享栈。
"""
import asyncio, json, sqlite3, sys, time, urllib.request, traceback
import websockets
if hasattr(sys.stdout,"reconfigure"):
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

EVD=r"d:\eureka_agent\test_reports\search_contract\activation_root_20261208_160457"
DB=r"d:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
SID="ses_sfdsl3haohqjgqk6d4vh7akv"
PROMPT="找下，115次会议的文件在哪里"
TARGET="彗星计划第115次会议(marp验证).md"
BRIDGE="http://127.0.0.1:8770"; KERNEL="http://127.0.0.1:23336"; CDP="http://127.0.0.1:9333"
POLL_BUDGET_S=150.0; STEP=3.0

def wj(name,obj):
    open(EVD+"\\"+name,"w",encoding="utf-8").write(json.dumps(obj,ensure_ascii=False,indent=1))

def post(url, body, timeout=20):
    data=json.dumps(body).encode("utf-8")
    req=urllib.request.Request(url,data=data,method="POST",headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=timeout) as r: return r.status, r.read().decode("utf-8","replace")
    except urllib.error.HTTPError as e: return e.code, e.read().decode("utf-8","replace")
    except Exception as e: return None, f"{type(e).__name__}: {e}"

def gj(url,timeout=8):
    try:
        with urllib.request.urlopen(url,timeout=timeout) as r: return r.status, r.read().decode("utf-8","replace")
    except Exception as e: return None, f"{type(e).__name__}: {e}"

def db_capture(sid):
    c=sqlite3.connect(DB); out={"session":None,"parts":[],"events":[]}
    try:
        r=list(c.execute("SELECT session_id,state,agent,terminal_reason,updated_at_ms FROM rm_session WHERE session_id=?",(sid,)))
        out["session"]=r[0] if r else None
        for x in c.execute("SELECT part_id,message_id,seq,type,data FROM rm_part WHERE session_id=? ORDER BY seq",(sid,)):
            d=x[4]
            try: dj=json.loads(d) if isinstance(d,str) else d
            except Exception: dj=d
            out["parts"].append({"part_id":x[0],"message_id":x[1],"seq":x[2],"type":x[3],"data":dj})
        for x in c.execute("SELECT seq,type,data,appended_at_ms FROM event WHERE aggregate_id=? ORDER BY seq",(sid,)):
            d=x[2]
            try: dj=json.loads(d) if isinstance(d,str) else d
            except Exception: dj=d
            out["events"].append({"seq":x[0],"type":x[1],"data":dj,"ts":x[3]})
    finally: c.close()
    return out

def analyze(cap):
    parts=cap["parts"]; calls={}
    for p in parts:
        d=p.get("data") or {}
        if p.get("type")=="tool_call":
            a=d.get("arguments")
            try: aj=json.loads(a) if isinstance(a,str) else a
            except Exception: aj=a
            calls[d.get("tool_call_id")]={"tool":d.get("name"),"args":aj,"seq":p.get("seq")}
    tools=[]
    first_tool=None
    structure_found=False
    struct_absent_over_root=[]
    for p in parts:
        d=p.get("data") or {}
        if p.get("type")!="tool_result": continue
        cid=d.get("tool_call_id"); call=calls.get(cid,{})
        tool=call.get("tool"); args=call.get("args")
        if first_tool is None: first_tool=tool
        content=d.get("content")
        rec={"seq":p.get("seq"),"tool":tool,"args":args,"ok":d.get("ok"),"error_code":d.get("error_code")}
        if isinstance(content,dict):
            rec["state"]=content.get("state"); rec["claim"]=content.get("claim")
            rec["next_action"]=content.get("next_action"); rec["count"]=content.get("count")
            cov=content.get("coverage") if isinstance(content.get("coverage"),dict) else {}
            rec["coverage"]={k:cov.get(k) for k in ("path_complete","content_complete","scanned","candidates","stop_reason")}
            u=cov.get("universe") if isinstance(cov.get("universe"),dict) else {}
            rec["universe_base"]=u.get("base")
            # paths
            paths=[]
            def dig(o):
                if isinstance(o,dict):
                    for v in o.values(): dig(v)
                elif isinstance(o,list):
                    for v in o: dig(v)
                elif isinstance(o,str):
                    if o.endswith(".md") or "/" in o and len(o)<240: paths.append(o)
            dig(content)
            uniq=[]
            for x in paths:
                if x not in uniq: uniq.append(x)
            rec["paths_sample"]=uniq[:12]
            hit=[x for x in uniq if TARGET in x or ("彗星计划第115次" in x)]
            rec["has_target_path"]=bool(hit)
            if hit and tool in ("glob","list"): structure_found=True
            # 真事故假 ABSENT：结构搜索在根 universe 返回 ABSENT
            if tool in ("glob","list","grep") and rec["state"]=="ABSENT":
                struct_absent_over_root.append({"seq":p.get("seq"),"tool":tool,"args":args,"universe_base":rec.get("universe_base"),"coverage":rec.get("coverage")})
        tools.append(rec)
    return {"first_tool":first_tool,"tools":tools,"structure_search_found":structure_found,
            "absent_over_root":struct_absent_over_root,
            "states":[t.get("state") for t in tools if t.get("state")],
            "has_search_incomplete": any(str(t.get("error_code"))=="search_incomplete" or t.get("state")=="INCOMPLETE" for t in tools)}

PROBE_DOM="""(()=>{const r=[...document.querySelectorAll('[data-search-receipt],[data-search-receipt-state],[data-search-receipt-coverage]')];return JSON.stringify({url:location.href,n_receipt:r.length,text:(document.body?document.body.innerText:'').slice(-900)});})()"""
async def dom_probe():
    try:
        tabs=json.loads(urllib.request.urlopen(CDP+"/json/list",timeout=5).read())
        pg=[t for t in tabs if t.get("type")=="page" and "5173" in t.get("url","")]
        if not pg: return {"err":"no_page"}
        async with websockets.connect(pg[0]["webSocketDebuggerUrl"],max_size=20*1024*1024) as ws:
            await ws.send(json.dumps({"id":1,"method":"Runtime.evaluate","params":{"expression":PROBE_DOM,"returnByValue":True}}))
            while True:
                m=json.loads(await ws.recv())
                if m.get("id")==1: return m["result"]["result"].get("value")
    except Exception as e:
        return {"err":f"{type(e).__name__}: {e}"}

def main():
    t0=time.time()
    # preflight snapshot
    pf={"ts":time.strftime("%Y-%m-%dT%H:%M:%S"),"kernel":gj(KERNEL+"/healthz")[0],
        "bridge":gj(BRIDGE+"/healthz")[0],"madoka":gj(BRIDGE+"/api/madoka/state")[0]}
    # verify session root
    ks,kt=gj(KERNEL+f"/session/{SID}")
    try: sess=json.loads(kt)
    except Exception: sess={"raw":kt}
    pf["session_workspace_root"]=((sess.get("metadata") or {}).get("workspace_root"))
    wj("preflight.json",pf)
    rec={"sid":SID,"prompt":PROMPT,"session_state_before":sess.get("state"),"timeline":[]}
    # send prompt
    st,txt=post(BRIDGE+f"/api/session/{SID}/prompt",{"prompt":{"text":PROMPT},"agent":"eureka"})
    rec["prompt_post"]={"http":st,"resp":txt[:400],"t":round(time.time()-t0,2)}
    rec["timeline"].append({"t":round(time.time()-t0,2),"ev":"prompt_post","http":st})
    pre_seqs=set()
    deadline=time.time()+POLL_BUDGET_S
    lastcap=None; it=0
    while time.time()<deadline:
        it+=1; time.sleep(STEP)
        cap=db_capture(SID); lastcap=cap
        sessrow=cap["session"]
        state=sessrow[1] if sessrow else None; term=sessrow[3] if sessrow else None
        a=analyze(cap)
        rec["timeline"].append({"t":round(time.time()-t0,2),"it":it,"n_parts":len(cap["parts"]),
            "term_state":state,"term_reason":term,"first_tool":a["first_tool"],
            "states":a["states"],"structure_found":a["structure_search_found"]})
        if sessrow and (state=="terminal" or term):
            rec["timeline"].append({"t":round(time.time()-t0,2),"ev":"terminal","state":state,"reason":term})
            break
    cap=lastcap if lastcap else db_capture(SID)
    wj("db_capture.json",cap)
    a=analyze(cap)
    # session.created event workspace_root
    created=None
    for e in cap["events"]:
        if isinstance(e,dict) and e.get("type")=="session.created":
            dd=e.get("data") or {}
            created={"workspace_root":dd.get("workspace_root"),"info_metadata":((dd.get("info") or {}).get("metadata"))}
    rec["session_created"]=created
    # timings
    tset=[e for e in cap["events"] if isinstance(e,dict) and "tool" in (e.get("type") or "").lower()]
    if tset:
        b=tset[0]["ts"]
        rec["tool_timeline"]=[{"t_plus_s":round((e["ts"]-b)/1000.0,3),"type":e["type"],"seq":e.get("seq"),
            "snippet":(json.dumps(e.get("data"),ensure_ascii=False) if not isinstance(e.get("data"),str) else e.get("data"))[:180]} for e in tset]
        rec["tool_span_s"]=round((tset[-1]["ts"]-tset[0]["ts"])/1000.0,2)
    rec["dom"]=asyncio.run(dom_probe())
    rec["analysis"]=a
    rec["total_s"]=round(time.time()-t0,2)
    wj("result_raw.json",rec)
    # verdict
    root_ok = (created and created.get("workspace_root")=="D:/eureka_agent")
    sf=a["structure_search_found"]; absent=a["absent_over_root"]; inc=a["has_search_incomplete"]
    if not root_ok:
        verdict="BLOCKED"; reason="session.workspace_root != D:/eureka_agent"
    elif absent:
        verdict="FAIL"; reason=f"结构搜索在 D:/eureka_agent 根 universe 返回 ABSENT（真事故假 ABSENT）：{len(absent)} 处"
    elif sf:
        verdict="PASS"; reason="目标由 glob/list 结构搜索在 D:/eureka_agent 根 FOUND；无根 ABSENT"
    elif inc:
        verdict="FAIL" if a["first_tool"] in ("glob","list","grep") else "UNDECIDABLE"
        reason=f"结构搜索 INCOMPLETE/search_incomplete，未证实 FOUND；first_tool={a['first_tool']}"
    else:
        verdict="UNDECIDABLE"; reason=f"未由结构搜索 FOUND；first_tool={a['first_tool']}（可能 bash 兜底）"
    summary={"verdict":verdict,"reason":reason,"session_id":SID,"session_created":created,
             "structure_search_found":sf,"absent_over_root_n":len(absent),"has_search_incomplete":inc,
             "first_tool":a["first_tool"],"states":a["states"],"total_s":rec["total_s"],"tool_span_s":rec.get("tool_span_s")}
    wj("result.json",summary)
    print("VERDICT:",json.dumps(summary,ensure_ascii=False))

if __name__=="__main__":
    try: main()
    except Exception:
        traceback.print_exc(); wj("error.json",{"tb":traceback.format_exc()})
