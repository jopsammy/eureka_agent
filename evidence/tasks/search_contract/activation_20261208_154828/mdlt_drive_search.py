"""激活验证 · 真实产品入口活测（通道B · CDP UI 驱动 + 核 truth DB 交叉取证）。

- 经真实 Cherry/eureka UI（5173 #/agents）注入提示词并发送；
- 从核 truth DB（rm_session/rm_message/rm_part/event）读取真实 tool.call / tool.result；
- 判据：WPD state/coverage/next_action 是否出现；目标文件是否被定位(FOUND)；有无假 ABSENT。
- 只读 DB/页面；不改生产代码。全程落 utf-8 证据文件。
"""
import asyncio, json, sqlite3, sys, time, urllib.request, traceback
import websockets

if hasattr(sys.stdout, "reconfigure"):
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

EVD = r"d:\eureka_agent\test_reports\search_contract\activation_20261208_154828"
DB = r"d:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
PROMPT = "找下，115次会议的文件在哪里"
TARGET_BASENAME = "彗星计划第115次会议(marp验证).md"
CDP = "http://127.0.0.1:9333"
BRIDGE = "http://127.0.0.1:8770"
KERNEL = "http://127.0.0.1:23336"
POLL_BUDGET_S = 150.0
POLL_STEP_S = 3.0

def wjson(name, obj):
    with open(EVD + "\\" + name, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)

def http_json(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

def preflight():
    out = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "checks": {}}
    # avail
    try:
        import ctypes
        class MS(ctypes.Structure):
            _fields_=[("dwLength",ctypes.c_ulong),("dwMemoryLoad",ctypes.c_ulong),("ullTotalPhys",ctypes.c_ulonglong),("ullAvailPhys",ctypes.c_ulonglong),("ullTotalPageFile",ctypes.c_ulonglong),("ullAvailPageFile",ctypes.c_ulonglong),("ullTotalVirtual",ctypes.c_ulonglong),("ullAvailVirtual",ctypes.c_ulonglong),("ullAvailExtendedVirtual",ctypes.c_ulonglong)]
        m=MS(); m.dwLength=ctypes.sizeof(MS); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        out["avail_mb"]=round(m.ullAvailPhys/1048576,1)
    except Exception as e:
        out["avail_mb"]=f"ERR {e}"
    out["kernel_healthz"]=http_json(KERNEL+"/healthz")
    out["bridge_healthz"]=http_json(BRIDGE+"/healthz", timeout=6)
    out["madoka_state"]=http_json(BRIDGE+"/api/madoka/state")
    return out

def db_sessions_recent(limit=8):
    c=sqlite3.connect(DB)
    try:
        rows=list(c.execute("SELECT session_id,state,agent,created_at_ms,updated_at_ms,terminal_reason FROM rm_session ORDER BY updated_at_ms DESC LIMIT ?",(limit,)))
    except Exception as e:
        rows=[f"ERR {e}"]
    finally: c.close()
    return rows

def db_all_session_ids():
    c=sqlite3.connect(DB)
    try:
        return set(r[0] for r in c.execute("SELECT session_id FROM rm_session"))
    except Exception:
        return set()
    finally:
        c.close()

def db_parts(session_id):
    c=sqlite3.connect(DB)
    out={"messages":[], "parts":[], "events":[]}
    try:
        for r in c.execute("SELECT message_id,role,seq,created_at_ms,content FROM rm_message WHERE session_id=? ORDER BY seq",(session_id,)):
            out["messages"].append({"message_id":r[0],"role":r[1],"seq":r[2],"created_at_ms":r[3],"content":r[4]})
        for r in c.execute("SELECT part_id,message_id,seq,type,data FROM rm_part WHERE session_id=? ORDER BY seq",(session_id,)):
            data=r[4]
            try: dataj=json.loads(data) if isinstance(data,str) else data
            except Exception: dataj=data
            out["parts"].append({"part_id":r[0],"message_id":r[1],"seq":r[2],"type":r[3],"data":dataj})
        # event stream for this aggregate
        try:
            for r in c.execute("SELECT seq,type,data,appended_at_ms FROM event WHERE aggregate_id=? ORDER BY seq",(session_id,)):
                data=r[2]
                try: dataj=json.loads(data) if isinstance(data,str) else data
                except Exception: dataj=data
                out["events"].append({"seq":r[0],"type":r[1],"data":dataj,"appended_at_ms":r[3]})
        except Exception as e:
            out["events"]=[f"ERR {e}"]
    finally: c.close()
    return out

PROBE_DOM = """(() => {
  const ta = [...document.querySelectorAll('textarea')].filter(e=>!!(e.offsetWidth||e.offsetHeight));
  const txt = document.body ? document.body.innerText : '';
  return JSON.stringify({url:location.href, nTextarea:ta.length, taPlaceholder: ta[0]?(ta[0].getAttribute('placeholder')||''):null, bodyLen: txt.length, bodyTail: txt.slice(-1500)});
})()"""

FILL = """(() => {
  const tas = [...document.querySelectorAll('textarea')].filter(e=>!!(e.offsetWidth||e.offsetHeight));
  if (!tas.length) return 'NO_TEXTAREA';
  let ta = tas.find(e=>/消息|输入|发送|问|search|ask|message/i.test(e.getAttribute('placeholder')||'')) || tas[0];
  ta.focus();
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
  setter.call(ta, %s);
  ta.dispatchEvent(new Event('input',{bubbles:true}));
  return 'FILLED:'+ta.value.length;
})()""" % json.dumps(PROMPT)

FIRE = """(() => {
  const tas = [...document.querySelectorAll('textarea')].filter(e=>!!(e.offsetWidth||e.offsetHeight));
  if (!tas.length) return 'NO_TEXTAREA';
  let ta = tas.find(e=>/消息|输入|发送|问|search|ask|message/i.test(e.getAttribute('placeholder')||'')) || tas[0];
  const ev = new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true,cancelable:true});
  ta.dispatchEvent(ev);
  return 'ENTER_SENT';
})()"""

async def call(ws, id_, expr):
    await ws.send(json.dumps({"id":id_,"method":"Runtime.evaluate","params":{"expression":expr,"awaitPromise":True,"returnByValue":True}}))
    while True:
        msg=json.loads(await ws.recv())
        if msg.get("id")==id_:
            res=msg["result"]
            if "exceptionDetails" in res:
                return "EXC:"+json.dumps(res["exceptionDetails"],ensure_ascii=False)[:300]
            return res["result"].get("value")

def find_page():
    tabs=json.loads(urllib.request.urlopen(CDP+"/json/list",timeout=5).read())
    ps=[t for t in tabs if t.get("type")=="page" and "5173" in t.get("url","")]
    return ps[0] if ps else None

def analyze(dbparts):
    """从 rm_part/event 提炼 tool 结果与 WPD 字段。"""
    rep={"tool_parts":[], "tool_events":[], "states":[], "target_found":False, "false_absent":[], "search_incomplete":[]}
    target_kw="115"
    for p in dbparts.get("parts",[]):
        t=p.get("type") or ""
        d=p.get("data")
        if isinstance(d,dict) and ("tool" in t.lower() or d.get("tool") or d.get("toolName") or d.get("name") in ("glob","grep","list","read")):
            dumps=json.dumps(d,ensure_ascii=False)
            state=None
            claim=None
            next_action=None
            coverage=None
            # content may be nested
            def dig(obj):
                nonlocal state,claim,next_action,coverage
                if isinstance(obj,dict):
                    if "state" in obj and obj.get("state") in ("FOUND","ABSENT","INCOMPLETE"): state=obj.get("state")
                    if "claim" in obj: claim=obj.get("claim")
                    if "next_action" in obj: next_action=obj.get("next_action")
                    if "coverage" in obj: coverage=obj.get("coverage")
                    if "error_code" in obj and obj.get("error_code")=="search_incomplete": rep["search_incomplete"].append(dumps[:200])
                    for v in obj.values(): dig(v)
                elif isinstance(obj,list):
                    for v in obj: dig(v)
            dig(d)
            rep["tool_parts"].append({"seq":p.get("seq"),"type":t,"tool":d.get("tool") or d.get("toolName") or d.get("name"),"state":state,"claim":claim,"next_action":next_action,"coverage":coverage,"has_target":TARGET_BASENAME in dumps or ("115" in dumps),"has_state_field":("state" in dumps),"snippet":dumps[:600]})
            if state: rep["states"].append(state)
            if TARGET_BASENAME in dumps or (TARGET_BASENAME.split("(")[0] in dumps): rep["target_found"]=True
            if state=="ABSENT" and ("115" in dumps):
                rep["false_absent"].append(dumps[:300])
    # events
    for e in dbparts.get("events",[]):
        if isinstance(e,dict):
            ty=(e.get("type") or "")
            if "tool" in ty.lower():
                d=e.get("data")
                rep["tool_events"].append({"seq":e.get("seq"),"type":ty,"ts":e.get("appended_at_ms"),"snippet":json.dumps(d,ensure_ascii=False)[:400] if not isinstance(d,str) else d[:400]})
    return rep

async def main():
    t_start=time.time()
    wjson("preflight.json", preflight())
    page=find_page()
    if not page:
        wjson("result.json", {"verdict":"BLOCKED","reason":"no_cdp_page"}); print("BLOCKED no cdp page"); return
    record={"page_id":page["id"],"page_url":page["url"],"prompt":PROMPT,"timeline":[],"dom":{},"session_id":None}
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=80*1024*1024) as ws:
        record["dom_pre"]=await call(ws,1,PROBE_DOM)
        fid=100
        record["timeline"].append({"t":round(time.time()-t_start,2),"ev":"pre","dom":record["dom_pre"][:300] if isinstance(record["dom_pre"],str) else record["dom_pre"]})
        fill=await call(ws,2,FILL)
        record["timeline"].append({"t":round(time.time()-t_start,2),"ev":"fill","ret":fill})
        await asyncio.sleep(0.4)
        fire=await call(ws,3,FIRE)
        t_fire=time.time()
        record["timeline"].append({"t":round(t_fire-t_start,2),"ev":"fire","ret":fire})
        pre_ids=db_all_session_ids()
        record["pre_session_ids"]=list(pre_ids)
        # poll
        last_dom=None
        session_id=None
        deadline=time.time()+POLL_BUDGET_S
        iter_i=0
        while time.time()<deadline:
            iter_i+=1
            await asyncio.sleep(POLL_STEP_S)
            dom=await call(ws,2000+iter_i,PROBE_DOM)
            # DB: newest session (the UI creates it)
            sess=db_sessions_recent(8)
            newid=None
            # 优先取发送前不存在的新会话
            for s in sess:
                if isinstance(s,(list,tuple)) and s[0] and s[0] not in pre_ids:
                    newid=s[0]; break
            if not newid:
                for s in sess:
                    if isinstance(s,(list,tuple)) and s[0]:
                        newid=s[0]; break
            if newid and not session_id:
                session_id=newid; record["session_id"]=newid
            term=None
            tparts=None
            if session_id:
                dbp=db_parts(session_id)
                rep=analyze(dbp)
                terminal=[s for s in sess if isinstance(s,(list,tuple)) and s[0]==session_id]
                term=terminal[0] if terminal else None
                tparts=len(rep["tool_parts"])
                record["timeline"].append({"t":round(time.time()-t_start,2),"ev":"poll","iter":iter_i,"n_parts":len(dbp["parts"]),"n_tools":tparts,"states":rep["states"],"term_state":term[1] if term else None,"term_reason":term[5] if term else None,"domLen":len(dom or "")})
                # stop when terminal
                if term and (term[1]=="terminal" or term[5]):
                    record["timeline"].append({"t":round(time.time()-t_start,2),"ev":"terminal_seen","state":term[1],"reason":term[5]})
                    break
            else:
                record["timeline"].append({"t":round(time.time()-t_start,2),"ev":"poll","iter":iter_i,"note":"no session yet","domLen":len(dom or "")})
            last_dom=dom
        record["dom_post"]=last_dom
        record["t_fire_abs"]=t_fire
        # final DB capture
        if session_id:
            dbp=db_parts(session_id)
            wjson("db_capture.json", dbp)
            record["analysis"]=analyze(dbp)
            record["sessions_recent"]=db_sessions_recent(5)
        else:
            record["sessions_recent"]=db_sessions_recent(5)
    record["total_s"]=round(time.time()-t_start,2)
    wjson("result_raw.json", record)
    # verdict
    a=record.get("analysis",{})
    states=a.get("states",[]) if isinstance(a,dict) else []
    target_found=a.get("target_found") if isinstance(a,dict) else None
    false_absent=a.get("false_absent",[]) if isinstance(a,dict) else []
    inc=a.get("search_incomplete",[]) if isinstance(a,dict) else []
    if not record.get("session_id"):
        verdict="UNDECIDABLE"; reason="no_session_created(UI drive may not have fired)"
    elif target_found and not false_absent:
        verdict="PASS"; reason=f"target located; states={states}; false_absent=0"
    elif false_absent:
        verdict="FAIL"; reason=f"false ABSENT detected: {len(false_absent)}"
    elif "FOUND" in states:
        verdict="PASS"; reason=f"FOUND present; states={states}"
    elif "ABSENT" in states and not target_found:
        verdict="FAIL"; reason="ABSENT claimed but target exists (false ABSENT)"
    elif inc:
        verdict="UNDECIDABLE"; reason="only INCOMPLETE(no FOUND); target located?="+str(target_found)
    else:
        verdict="UNDECIDABLE"; reason=f"no conclusive tool result; states={states}"
    summary={"verdict":verdict,"reason":reason,"session_id":record.get("session_id"),"total_s":record["total_s"],
             "n_tool_parts":len(a.get("tool_parts",[])) if isinstance(a,dict) else 0,
             "states":states,"target_found":target_found,"false_absent_n":len(false_absent) if isinstance(false_absent,list) else 0,
             "search_incomplete_n":len(inc) if isinstance(inc,list) else 0,
             "dom_pre":record.get("dom_pre"),"dom_post":record.get("dom_post")}
    wjson("result.json", summary)
    print("VERDICT:", json.dumps(summary,ensure_ascii=False))

if __name__=="__main__":
    try:
        asyncio.run(main())
    except Exception:
        traceback.print_exc()
        wjson("error.json", {"traceback":traceback.format_exc()})
