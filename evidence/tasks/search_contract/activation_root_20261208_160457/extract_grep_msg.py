import json,sqlite3,sys
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
EVD=r"d:\eureka_agent\test_reports\search_contract\activation_root_20261208_160457"
SID="ses_sfdsl3haohqjgqk6d4vh7akv"
cap=json.load(open(EVD+r"\db_capture.json",encoding="utf-8"))
for p in cap["parts"]:
    if p.get("seq")==8:
        c=(p.get("data") or {}).get("content") or {}
        print("grep seq8 content keys:",list(c.keys()))
        for k in ("count","returned","truncated","truncate_reason","matches","files","hits","results"):
            if k in c: print(f"  {k}=",json.dumps(c[k],ensure_ascii=False)[:400])
        raw=json.dumps(c,ensure_ascii=False)
        print("target_basename_in_grep_result:", "彗星计划第115次会议(marp验证).md" in raw)
        print("has_圆桌/115次 in result:", ("115次" in raw))
c2=sqlite3.connect(r"d:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db")
print("=== messages ===")
for r in c2.execute("SELECT role,seq,content FROM rm_message WHERE session_id=? ORDER BY seq",(SID,)):
    cont=r[2]
    print(r[0],"seq",r[1],":",(cont if isinstance(cont,str) else json.dumps(cont,ensure_ascii=False))[:280])
print("=== final text parts ===")
for r in c2.execute("SELECT seq,type,data FROM rm_part WHERE session_id=? AND type IN ('text','reasoning') ORDER BY seq",(SID,)):
    d=r[2]; 
    try: dj=json.loads(d) if isinstance(d,str) else d
    except: dj=d
    t=(dj.get("text") if isinstance(dj,dict) else str(dj)) or ""
    print(r[1],"seq",r[0],":",t[:300])
