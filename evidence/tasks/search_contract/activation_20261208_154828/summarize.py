"""精确摘要：db_capture.json 的 tool_call/tool_result 配对 + paths + WPD 字段。只读。"""
import json, sys
if hasattr(sys.stdout,"reconfigure"):
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
EVD=r"d:\eureka_agent\test_reports\search_contract\activation_20261208_154828"
cap=json.load(open(EVD+r"\db_capture.json",encoding="utf-8"))
parts=cap.get("parts",[])
TARGET="彗星计划第115次会议(marp验证).md"

calls={}
for p in parts:
    d=p.get("data") or {}
    if p.get("type")=="tool_call":
        args=d.get("arguments")
        try: argsj=json.loads(args) if isinstance(args,str) else args
        except Exception: argsj=args
        calls[d.get("tool_call_id")]={"tool":d.get("name"),"args":argsj,"seq":p.get("seq")}

def find_paths(obj, acc):
    # 收集疑似路径字符串（含 .md / / 且 length>3）
    if isinstance(obj,dict):
        for k,v in obj.items(): find_paths(v,acc)
    elif isinstance(obj,list):
        for v in obj: find_paths(v,acc)
    elif isinstance(obj,str):
        if obj.endswith(".md") or ("/" in obj and len(obj)<200 and not obj.startswith("http")):
            acc.append(obj)

print("=== TOOL CALL/RESULT PAIRS ===")
for p in parts:
    d=p.get("data") or {}
    if p.get("type")!="tool_result": continue
    cid=d.get("tool_call_id")
    call=calls.get(cid,{})
    content=d.get("content")
    # 提取 WPD 顶层
    def g(o,k):
        return o.get(k) if isinstance(o,dict) else None
    state=g(content,"state"); claim=g(content,"claim"); nexta=g(content,"next_action"); cov=g(content,"coverage")
    ok=d.get("ok"); err=d.get("error_code")
    count=g(content,"count"); trunc=g(content,"truncated")
    paths=[]; find_paths(content,paths)
    has_t=any(TARGET in x for x in paths)
    print(f"\n--- seq={p.get('seq')} tool={call.get('tool')} cid={cid}")
    print(f"    args={json.dumps(call.get('args'),ensure_ascii=False)[:260]}")
    print(f"    ok={ok} state={state} claim={claim} next_action={nexta} error_code={err} count={count} truncated={trunc}")
    if isinstance(cov,dict):
        print(f"    coverage: path_complete={cov.get('path_complete')} content_complete={cov.get('content_complete')} scanned={cov.get('scanned')} candidates={cov.get('candidates')} skipped={cov.get('skipped')}")
    # 打印前若干 paths
    uniq=[]
    for x in paths:
        if x not in uniq: uniq.append(x)
    print(f"    n_paths={len(uniq)} has_target={has_t}")
    for x in uniq[:12]: print(f"      PATH: {x}")

print("\n=== FOUND / ABSENT 明细 ===")
for p in parts:
    d=p.get("data") or {}
    if p.get("type")!="tool_result": continue
    content=d.get("content")
    if not isinstance(content,dict): continue
    st=content.get("state")
    if st in ("FOUND","ABSENT","INCOMPLETE"):
        cid=d.get("tool_call_id"); call=calls.get(cid,{})
        paths=[]; find_paths(content,paths)
        tp=[x for x in paths if "115" in x]
        print(f"seq={p.get('seq')} tool={call.get('tool')} state={st} claim={content.get('claim')} count={content.get('count')} 115_paths={tp[:6]}")
