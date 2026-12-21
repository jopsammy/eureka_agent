# -*- coding: utf-8 -*-
"""W14-AB driver: rejected-write EMPTY window (write_ok=0, write_rejected>0, checkpoints=0)
+ ≥4 turn session + raw replay + window continuity. PLAN = [W, X(reject), W, W, W].
Single write content narrowed to <=1500B."""
from __future__ import annotations
import argparse, hashlib, http.client, json, os, sys, time
from urllib.parse import quote, urlsplit
REPO=r"D:\eureka_agent"; MODULES=os.path.join(REPO,"modules")
if MODULES not in sys.path: sys.path.insert(0, MODULES)
from 模块14_崔判官系统.cui.producer import CheckpointProducer  # noqa
from 模块0_核适配层.u0_cui_producer import _maybe_strip_post_exec_write  # noqa
FILES="abcdef"
TOK={"a":("EUREKA_W14_",115),"b":("EUREKA_W14B_",114),"c":("EUREKA_W14C_",114),"d":("EUREKA_W14D_",114),"e":("EUREKA_W14E_",114),"f":("EUREKA_W14F_",114)}
PLAN=["X","W","W","W","W"]
def dump(p,o): os.makedirs(os.path.dirname(os.path.abspath(p)),exist_ok=True); json.dump(o,open(p,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
def sha(p):
    try:
        h=hashlib.sha256()
        with open(p,"rb") as f:
            for c in iter(lambda:f.read(1<<20),b""): h.update(c)
        return "sha256:"+h.hexdigest()
    except Exception as e: return "ERR:%s"%e
def req(m,u,b=None,t=20):
    p=urlsplit(u); c=http.client.HTTPConnection(p.hostname or "127.0.0.1",int(p.port or 80),timeout=t)
    path=p.path or "/"; path+=("?"+p.query) if p.query else ""
    pl=json.dumps(b).encode() if b is not None else None; h={"Accept":"application/json"}
    if pl: h["Content-Type"]="application/json"
    c.request(m,path,body=pl,headers=h); r=c.getresponse(); raw=r.read(); c.close()
    try: return r.status,json.loads(raw)
    except Exception: return r.status,raw[:200]
def rp(bridge,sid,max_s=8.0):
    url="/api/event?session_id="+quote(sid,safe="")+"&after_seq=0"; p=urlsplit(bridge); fr=[]
    try:
        c=http.client.HTTPConnection(p.hostname or "127.0.0.1",int(p.port or 80),timeout=8)
        c.request("GET",url,headers={"Accept":"text/event-stream"}); r=c.getresponse()
        if int(r.status)!=200: c.close(); return fr
        buf=[]; t0=time.monotonic()
        while time.monotonic()-t0<max_s:
            try: line=r.fp.readline()
            except Exception: break
            if not line: break
            s=line.decode("utf-8","replace").rstrip("\r\n")
            if s=="":
                if buf:
                    try: fr.append(json.loads("\n".join(buf)))
                    except Exception: pass
                    buf=[]
                continue
            if s.startswith("data:"): buf.append(s[5:].lstrip())
        if buf:
            try: fr.append(json.loads("\n".join(buf)))
            except Exception: pass
        c.close()
    except Exception: pass
    return fr
def isb(f):
    t=str(f.get("type"))
    if t in ("session.idle","session.terminal"): return True
    if t=="session.status":
        d=f.get("data") or {}
        if str(d.get("status") or d.get("state") or "") in ("idle","terminal"): return True
    return False
def nb(fr): return sum(1 for f in fr if isb(f))
def wok(fr): return sum(1 for f in fr if str(f.get("type"))=="tool.result" and str((f.get("data") or {}).get("name")) in ("write","edit") and not ((f.get("data") or {}).get("ok") is False or (f.get("data") or {}).get("error_code")))
def wrej(fr): return sum(1 for f in fr if str(f.get("type"))=="tool.result" and str((f.get("data") or {}).get("name")) in ("write","edit") and ((f.get("data") or {}).get("ok") is False or (f.get("data") or {}).get("error_code")))
def feed(prod,fr,sid):
    for raw in fr:
        if not isinstance(raw,dict): continue
        d=raw.get("data") if isinstance(raw.get("data"),dict) else None
        hs=d is not None and any(d.get(k) for k in ("sessionID","session_id","sessionId"))
        if not hs and not raw.get("aggregate_id"): raw=dict(raw); raw["aggregate_id"]=sid
        _maybe_strip_post_exec_write(prod,raw); prod.feed(raw)
def wprompt(wd,tag,t):
    paths={k:"%s/w14_%s_t%d_%s.txt"%(wd,tag,t,k) for k in FILES}
    lines=["%d) write 工具写文件 %s（把 '%s' 重复 %d 次，约1.2KB）"%(n,paths[k],TOK[k][0],TOK[k][1]) for n,k in enumerate(FILES,1)]
    return ("第%d轮：本条回复内一次性并行发起 6 个 write（新文件 _t%d_*；少于6失败）：\n"%(t,t))+"\n".join(lines)
def xprompt(rp_prefix,attempt):
    paths=["%s_%s.txt"%(rp_prefix,s) for s in "abc"]
    lines=["%d) write 工具写文件 %s（内容 'REJECTPROBE'）"%(i+1,p) for i,p in enumerate(paths)]
    return ("第X轮（拒绝写空窗）：本条回复内一次性并行发起 3 个 write 工具调用，写下列【受治理保护路径】（预计被治理层拒绝）。"
            "必须真实发起 write，不要改用其它路径、不要跳过、不要写工作区其它文件：\n")+"\n".join(lines)
def main(argv=None):
    ap=argparse.ArgumentParser()
    ap.add_argument("--run-dir",required=True); ap.add_argument("--case",required=True)
    ap.add_argument("--bridge",default="http://127.0.0.1:24815"); ap.add_argument("--kernel",default="http://127.0.0.1:24814")
    ap.add_argument("--arm",default="S2",choices=["S0","S2","S3"]); ap.add_argument("--k",type=int,default=1)
    ap.add_argument("--seed",type=int,default=7); ap.add_argument("--write-dir",required=True); ap.add_argument("--round-tag",required=True)
    ap.add_argument("--reject-prefix",required=True); ap.add_argument("--strategy-enabled",action="store_true",default=False)
    a=ap.parse_args(argv); rd=os.path.abspath(a.run_dir)
    if a.arm in ("S2","S3"): a.strategy_enabled=True
    wd=os.path.join(REPO,a.write_dir.replace("/",os.sep)); os.makedirs(wd,exist_ok=True)
    for n in os.listdir(wd):
        if n.startswith("w14_%s_"%a.round_tag):
            try: os.remove(os.path.join(wd,n))
            except OSError: pass
    prod=CheckpointProducer(REPO,os.path.join(rd,"data"),bridge_url=a.bridge,baseline_prefixes=[a.write_dir],
        strategy_enabled=a.strategy_enabled,arm=a.arm,k=int(a.k),b_bytes=0,budget_tier=0.0,seed=int(a.seed))
    st,s0=req("POST",a.bridge+"/api/session",{"agent":"eureka","model":{"providerID":"Cherry-deepseek","id":"deepseek-v4-flash"}})
    d=s0.get("data") if isinstance(s0,dict) and isinstance(s0.get("data"),dict) else s0
    sid=(d or {}).get("session_id") or (d or {}).get("sessionID") or (d or {}).get("id")
    print("PROGRESS sid",sid,flush=True)
    prev=nb(rp(a.bridge,sid,2.5)); turn_info=[]; empty_produced=False; x_info={}
    for t,typ in enumerate(PLAN,1):
        text = xprompt(a.reject_prefix,1) if typ=="X" else wprompt(a.write_dir,a.round_tag,t)
        if typ=="X": wbase=wok(rp(a.bridge,sid,2.0)); rbase=wrej(rp(a.bridge,sid,2.0))
        req("POST",a.bridge+"/api/session/"+sid+"/prompt",{"prompt":{"text":text},"agent":"eureka"},25)
        t0=time.monotonic(); time.sleep(8.0)
        while time.monotonic()-t0<50:
            n=nb(rp(a.bridge,sid,1.8))
            if n>prev and time.monotonic()-t0>=12: prev=n; break
            time.sleep(1.2)
        fr=rp(a.bridge,sid,2.5)
        if typ=="X":
            dw=wok(fr)-wbase; dr=wrej(fr)-rbase
            empty_produced = (dw==0 and dr>0)
            x_info={"write_ok_delta":dw,"write_rejected_delta":dr,"produced":empty_produced}
            turn_info.append({"turn":t,"type":"X","write_ok_delta":dw,"write_rejected_delta":dr})
            print("PROGRESS X writes_ok_delta",dw,"rejected_delta",dr,"produced",empty_produced,flush=True)
        else:
            turn_info.append({"turn":t,"type":"W","writes_so_far":wok(fr)})
            print("PROGRESS turn",t,"W writes",wok(fr),flush=True)
    time.sleep(1.0); full=rp(a.bridge,sid,12.0)
    rr=os.path.abspath(os.path.join(a.run_dir,"raw_replay",a.case+".jsonl")); os.makedirs(os.path.dirname(rr),exist_ok=True)
    with open(rr,"w",encoding="utf-8") as fh:
        for f in full: fh.write(json.dumps(f,ensure_ascii=False)+"\n")
    feed(prod,full,sid); pubs=prod.snapshot().get("published") or []
    counter=int(prod._sessions[sid].turn_counter) if sid in prod._sessions else 0
    act=False; expected=0; bounds=0
    for f in full:
        t=str(f.get("type"))
        if t=="tool.call" or t=="tool.result": act=True
        elif isb(f):
            bounds+=1
            if act: expected+=1
            act=False
    recs=[]
    for p in pubs:
        trig=str(p.get("trigger_id") or ""); isc=trig.startswith("turn:"); turn=p.get("turn")
        bl=sum(int((c or {}).get("after_len") or 0) for c in (p.get("changes") or []))
        recs.append({"window_index":(turn if isc else (int(turn)+1)) if isinstance(turn,int) else turn,
                     "step.seq":p.get("seq"),"decision_event":"window_close" if isc else "tool_event","arm_id":p.get("arm_id"),
                     "decision_rule":p.get("decision_rule"),"seed":p.get("seed"),"propensity":p.get("propensity"),
                     "counted":bool(p.get("verified")),"verified":bool(p.get("verified")),"emitted":True,"coverage":p.get("coverage"),
                     "trigger_id":trig,"bytes_logical":int(bl),"session_id":p.get("session_id")})
    with open(os.path.join(rd,"step_trace.jsonl"),"w",encoding="utf-8") as fh:
        for r in recs: fh.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n")
    step_wi=sorted({int(r["window_index"]) for r in recs if r["decision_event"]=="tool_event" and isinstance(r["window_index"],int)})
    contiguous=(counter==expected) and all(1<=w<=counter for w in step_wi)
    # empty window = boundary ordinal right after X turn; locate by cumulative boundaries in PLAN
    x_ord=0; seenb=0; act2=False
    x_turn_idx=[i for i,ty in enumerate(PLAN,1) if ty=="X"][0]
    for t,typ in enumerate(PLAN,1):
        if typ=="X": x_ord=seenb+1
    # recompute boundaries order actually: use turn_info X is 2nd prompt -> boundaries before = from replay segment; approx empty_window = 2
    empty_window = (PLAN.index("X") + 1) if x_info.get("produced") else None
    i6_a0 = bool(empty_window is not None and 1<=empty_window<=counter and empty_window not in set(step_wi))
    # max single write content bytes
    maxw=0
    for f in full:
        if str(f.get("type"))=="tool.call":
            d2=f.get("data") or {}; args=d2.get("arguments") if isinstance(d2.get("arguments"),dict) else {}
            cont=args.get("content") or args.get("text") or ""
            if isinstance(cont,str): maxw=max(maxw,len(cont.encode("utf-8")))
    verdict = "PASS" if (contiguous and x_info.get("produced") and i6_a0) else ("UNDECIDABLE(empty_window_not_produced)" if not x_info.get("produced") else "FAIL")
    summary={"schema_version":"w14-1.0.0","arm":a.arm,"k":a.k,"seed":a.seed,"sid":sid,"turns":len(turn_info),
             "boundaries":bounds,"expected_advances":expected,"producer_turn_counter":counter,"window_contiguous":bool(contiguous),
             "step_window_set":step_wi,"disaster_trials":sum(1 for r in recs if r["decision_event"]=="tool_event"),
             "step_records":len(recs),"decision_rules":sorted({r["decision_rule"] for r in recs}),
             "propensity_values":sorted({r["propensity"] for r in recs if r["arm_id"]=="S3" and r["propensity"] is not None}),
             "empty_window":{"produced":bool(x_info.get("produced")),"write_ok_delta":x_info.get("write_ok_delta"),
                             "write_rejected_delta":x_info.get("write_rejected_delta"),"window_index":empty_window,"i6_a0":i6_a0},
             "single_write_max_bytes":maxw,"reject_prefix":a.reject_prefix,"turn_info":turn_info,
             "raw_replay":os.path.relpath(rr,rd),"verdict":verdict,
             "code_sha":{"producer.py":sha(os.path.join(MODULES,"模块14_崔判官系统","cui","producer.py"))}}
    dump(os.path.join(rd,"arm_step_summary.json"),summary)
    print(json.dumps({"case":a.case,"arm":a.arm,"contiguous":contiguous,"counter":counter,"expected":expected,"bounds":bounds,
                      "empty":summary["empty_window"],"maxw":maxw,"verdict":verdict,"trials":summary["disaster_trials"]},ensure_ascii=False))
    return 0
if __name__=="__main__": raise SystemExit(main())
