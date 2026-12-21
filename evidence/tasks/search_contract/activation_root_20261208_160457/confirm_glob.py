import json,sys
sys.stdout.reconfigure(encoding="utf-8",errors="replace")
EVD=r"d:\eureka_agent\test_reports\search_contract\activation_root_20261208_160457"
TARGET="彗星计划第115次会议(marp验证).md"
cap=json.load(open(EVD+r"\db_capture_glob.json",encoding="utf-8"))
raw=json.dumps(cap,ensure_ascii=False)
print("exact target basename present in glob/list capture:", TARGET in raw)
for p in cap["parts"]:
    if p.get("type")!="tool_result": continue
    d=p.get("data") or {}; c=d.get("content")
    if not isinstance(c,dict): continue
    s=json.dumps(c,ensure_ascii=False)
    if TARGET in s:
        print("\n=== tool_result seq",p.get("seq"),"===")
        print("state=",c.get("state"),"claim=",c.get("claim"),"count=",c.get("count") or c.get("returned"))
        cov=c.get("coverage") or {}
        print("universe.base=",(cov.get("universe") or {}).get("base"),"stale=",cov.get("stale"),"path_complete=",cov.get("path_complete"),"content_complete=",cov.get("content_complete"),"stop_reason=",cov.get("stop_reason"))
        # extract exact entries/paths containing target
        found=[]
        def dig(o):
            if isinstance(o,dict):
                for v in o.values(): dig(v)
            elif isinstance(o,list):
                for v in o: dig(v)
            elif isinstance(o,str) and TARGET in o:
                found.append(o)
        dig(c)
        for x in found[:5]: print("  EXACT_PATH:", x[:180])
# also list which tool_call produced seq (map)
calls={}
for p in cap["parts"]:
    d=p.get("data") or {}
    if p.get("type")=="tool_call": calls[d.get("tool_call_id")]=(d.get("name"),p.get("seq"))
for p in cap["parts"]:
    if p.get("type")=="tool_result" and TARGET in json.dumps(p.get("data") or {},ensure_ascii=False):
        cid=(p.get("data") or {}).get("tool_call_id")
        print("  produced_by_tool=",calls.get(cid))
