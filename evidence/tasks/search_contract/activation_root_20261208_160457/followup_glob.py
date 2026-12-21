"""追加复跑（同一会话 root=D:/eureka_agent）：强制模型只用 glob/list 结构搜索，取证其覆盖仓库根/无假 ABSENT。"""
import json,sqlite3,sys,time,urllib.request,traceback
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
EVD=r"d:\eureka_agent\test_reports\search_contract\activation_root_20261208_160457"
DB=r"d:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
SID="ses_sfdsl3haohqjgqk6d4vh7akv"
TARGET="彗星计划第115次会议(marp验证).md"
PROMPT=("请【仅使用内置文件匹配工具 glob 与目录列举工具 list】，禁止使用 bash / powershell / cmd 等任何 shell 命令。"
        "在当前仓库根（path='.'）：\n"
        "1) 用 glob 匹配 `**/*115*`（必要时翻页拿到全部）；\n"
        "2) 用 list 列举 `.`（depth=2）。\n"
        "然后明确报告：命中完整路径是否包含 `彗星计划第115次会议(marp验证).md`；并逐一给出每个工具返回的 state / coverage / next_action。")
BRIDGE="http://127.0.0.1:8770"

def post(url,body,timeout=20):
    data=json.dumps(body).encode(); req=urllib.request.Request(url,data=data,method="POST",headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=timeout) as r: return r.status,r.read().decode("utf-8","replace")
    except urllib.error.HTTPError as e: return e.code,e.read().decode("utf-8","replace")
    except Exception as e: return None,f"{type(e).__name__}: {e}"

def cap(sid):
    c=sqlite3.connect(DB); out={"session":None,"parts":[],"events":[]}
    try:
        r=list(c.execute("SELECT session_id,state,terminal_reason FROM rm_session WHERE session_id=?",(sid,)))
        out["session"]=r[0] if r else None
        for x in c.execute("SELECT seq,type,data FROM rm_part WHERE session_id=? ORDER BY seq",(sid,)):
            d=x[2]
            try: dj=json.loads(d) if isinstance(d,str) else d
            except: dj=d
            out["parts"].append({"seq":x[0],"type":x[1],"data":dj})
        for x in c.execute("SELECT seq,type,data,appended_at_ms FROM event WHERE aggregate_id=? ORDER BY seq",(sid,)):
            d=x[2]
            try: dj=json.loads(d) if isinstance(d,str) else d
            except: dj=d
            out["events"].append({"seq":x[0],"type":x[1],"data":dj,"ts":x[3]})
    finally: c.close()
    return out

def main():
    t0=time.time()
    pre=cap(SID); premax=max([p["seq"] for p in pre["parts"]] or [0])
    st,txt=post(BRIDGE+f"/api/session/{SID}/prompt",{"prompt":{"text":PROMPT},"agent":"eureka"})
    print("prompt_post",st,txt[:200])
    base_ev=len(pre["events"])
    deadline=time.time()+150; last=None
    while time.time()<deadline:
        time.sleep(3)
        c=cap(SID); last=c
        s=c["session"]; state=s[1] if s else None; term=s[2] if s else None
        newparts=[p for p in c["parts"] if p["seq"]>premax]
        print("poll t=%.1f state=%s term=%s new_parts=%d"%(time.time()-t0,state,term,len(newparts)))
        if s and (state=="terminal" or term):
            break
    open(EVD+r"\db_capture_glob.json","w",encoding="utf-8").write(json.dumps(last,ensure_ascii=False,indent=1))
    # analyze new tool results (glob/list) after premax
    calls={}
    for p in last["parts"]:
        d=p.get("data") or {}
        if p.get("type")=="tool_call":
            a=d.get("arguments")
            try: aj=json.loads(a) if isinstance(a,str) else a
            except: aj=a
            calls[d.get("tool_call_id")]={"tool":d.get("name"),"args":aj,"seq":p.get("seq")}
    report={"sid":SID,"premax":premax,"tools":[],"glob_list_used":False,"structure_found":False,"absent_over_root":[],"search_incomplete":[]}
    for p in last["parts"]:
        if p["seq"]<=premax or p.get("type")!="tool_result": continue
        d=p.get("data") or {}; cid=d.get("tool_call_id"); call=calls.get(cid,{})
        tool=call.get("tool"); content=d.get("content")
        rec={"seq":p["seq"],"tool":tool,"args":call.get("args"),"ok":d.get("ok"),"error_code":d.get("error_code")}
        if isinstance(content,dict):
            rec["state"]=content.get("state"); rec["claim"]=content.get("claim"); rec["next_action"]=content.get("next_action")
            rec["count"]=content.get("count") or content.get("returned")
            cov=content.get("coverage") if isinstance(content.get("coverage"),dict) else {}
            rec["coverage"]={k:cov.get(k) for k in ("path_complete","content_complete","scanned","candidates","stop_reason","stale")}
            u=cov.get("universe") if isinstance(cov.get("universe"),dict) else {}
            rec["universe_base"]=u.get("base")
            # collect paths (glob/list entries)
            ps=[]
            def dig(o):
                if isinstance(o,dict):
                    for v in o.values(): dig(v)
                elif isinstance(o,list):
                    for v in o: dig(v)
                elif isinstance(o,str):
                    if o.endswith(".md") or o.endswith("/") or ("/" in o and len(o)<240): ps.append(o)
            dig(content)
            uniq=[]
            for x in ps:
                if x not in uniq: uniq.append(x)
            rec["paths_sample"]=uniq[:20]
            rec["has_target"]=any(TARGET in x or "彗星计划第115次" in x for x in uniq)
            if tool in ("glob","list"): report["glob_list_used"]=True
            if rec["has_target"] and tool in ("glob","list"): report["structure_found"]=True
            if tool in ("glob","list","grep") and rec["state"]=="ABSENT":
                report["absent_over_root"].append(rec)
            if rec["state"]=="INCOMPLETE" or str(rec.get("error_code"))=="search_incomplete":
                report["search_incomplete"].append(rec)
        report["tools"].append(rec)
    report["total_s"]=round(time.time()-t0,2)
    open(EVD+r"\result_glob.json","w",encoding="utf-8").write(json.dumps(report,ensure_ascii=False,indent=1))
    print("=== GLOB/LIST REPORT ===")
    for t in report["tools"]:
        print("seq",t.get("seq"),"tool",t.get("tool"),"ok",t.get("ok"),"state",t.get("state"),"count",t.get("count"),"univ",t.get("universe_base"),"cov",t.get("coverage"),"has_target",t.get("has_target"))
        if t.get("paths_sample"): print("   paths:",t["paths_sample"][:8])
    print("glob_list_used=",report["glob_list_used"],"structure_found=",report["structure_found"],
          "absent_over_root=",len(report["absent_over_root"]),"search_incomplete=",len(report["search_incomplete"]))
try: main()
except Exception:
    traceback.print_exc()
