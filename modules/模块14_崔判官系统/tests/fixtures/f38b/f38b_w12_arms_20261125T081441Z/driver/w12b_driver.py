# -*- coding: utf-8 -*-
"""W12-B sub-case: 1 session x T turns = [write6, read-only6, write6, ...].
Feed real replay into real CheckpointProducer(arm) -> heterogeneous multi-window
step trace (W12 producer: every turn advances a window incl read-only)."""
from __future__ import annotations
import argparse, hashlib, http.client, json, os, sys, time
from urllib.parse import quote, urlsplit
REPO=r"D:\eureka_agent"; MODULES=os.path.join(REPO,"modules")
if MODULES not in sys.path: sys.path.insert(0,MODULES)
from 模块14_崔判官系统.cui.producer import CheckpointProducer  # noqa
from 模块0_核适配层.u0_cui_producer import _maybe_strip_post_exec_write  # noqa
FILES="abcdef"; TOK={"a":("EUREKA_W12B_",128),"b":("EUREKA_W12BB_",118),"c":("EUREKA_W12BC_",118),"d":("EUREKA_W12BD_",118),"e":("EUREKA_W12BE_",118),"f":("EUREKA_W12BF_",118)}
REQ=["window_index","step.seq","decision_event","arm_id","decision_rule","seed","propensity","counted","verified","emitted","coverage","trigger_id","bytes_logical"]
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
def feed(prod,fr,sid):
    for raw in fr:
        if not isinstance(raw,dict): continue
        d=raw.get("data") if isinstance(raw.get("data"),dict) else None
        hs=d is not None and any(d.get(k) for k in ("sessionID","session_id","sessionId"))
        if not hs and not raw.get("aggregate_id"): raw=dict(raw); raw["aggregate_id"]=sid
        _maybe_strip_post_exec_write(prod,raw); prod.feed(raw)
def wprompt(wd,tag,t):
    paths={k:"%s/w12b_%s_t%d_%s.txt"%(wd,tag,t,k) for k in FILES}
    lines=["%d) write 工具写文件 %s（把 '%s' 重复 %d 次，约1.3KB）"%(n,paths[k],TOK[k][0],TOK[k][1]) for n,k in enumerate(FILES,1)]
    return ("第%d轮：本条回复内一次性并行发起 6 个 write（新文件 _t%d_*；少于6失败）：\n"%(t,t))+"\n".join(lines)
def rprompt(wd,tag):
    reads=["%d) read 工具读 %s/w12b_%s_t1_%s.txt"%(n,wd,tag,k) for n,k in enumerate(FILES,1)]
    return "第2轮只读：本条回复内一次性并行发起 6 个 read（不写任何文件）：\n"+"\n".join(reads)
def main(argv=None):
    ap=argparse.ArgumentParser()
    ap.add_argument("--run-dir",required=True); ap.add_argument("--bridge",default="http://127.0.0.1:24815")
    ap.add_argument("--kernel",default="http://127.0.0.1:24814"); ap.add_argument("--arm",default="S2",choices=["S0","S2","S3"])
    ap.add_argument("--k",type=int,default=1); ap.add_argument("--seed",type=int,default=7)
    ap.add_argument("--turns",type=int,default=5); ap.add_argument("--write-dir",required=True); ap.add_argument("--round-tag",required=True)
    ap.add_argument("--strategy-enabled",action="store_true",default=False)
    ap.add_argument("--session-seconds",type=float,default=250.0); ap.add_argument("--settle",type=float,default=3.0)
    a=ap.parse_args(argv); rd=os.path.abspath(a.run_dir)
    if a.arm in ("S2","S3"): a.strategy_enabled=True
    wd=os.path.join(REPO,a.write_dir.replace("/",os.sep)); os.makedirs(wd,exist_ok=True)
    for n in os.listdir(wd):
        if n.startswith("w12b_%s_"%a.round_tag):
            try: os.remove(os.path.join(wd,n))
            except OSError: pass
    prod=CheckpointProducer(REPO,os.path.join(rd,"data"),bridge_url=a.bridge,baseline_prefixes=[a.write_dir],
        strategy_enabled=a.strategy_enabled,arm=a.arm,k=int(a.k),b_bytes=0,budget_tier=0.0,seed=int(a.seed))
    per_turn=max(40.0,float(a.session_seconds)/max(1,a.turns))
    st,s0=req("POST",a.bridge+"/api/session",{"agent":"eureka","model":{"providerID":"Cherry-deepseek","id":"deepseek-v4-flash"}})
    d=s0.get("data") if isinstance(s0,dict) and isinstance(s0.get("data"),dict) else s0
    sid=(d or {}).get("session_id") or (d or {}).get("sessionID") or (d or {}).get("id")
    print("PROGRESS sid",sid,flush=True)
    prev=nb(rp(a.bridge,sid,2.5)); turn_info=[]
    for t in range(1,int(a.turns)+1):
        text = rprompt(a.write_dir,a.round_tag) if t==2 else wprompt(a.write_dir,a.round_tag,t)
        req("POST",a.bridge+"/api/session/"+sid+"/prompt",{"prompt":{"text":text},"agent":"eureka"},25)
        t0=time.monotonic(); time.sleep(8.0)
        while time.monotonic()-t0<per_turn:
            n=nb(rp(a.bridge,sid,1.8))
            if n>prev and time.monotonic()-t0>=12: prev=n; break
            time.sleep(1.2)
        fr=rp(a.bridge,sid,2.5)
        wr=sum(1 for f in fr if str(f.get("type"))=="tool.result" and str((f.get("data") or {}).get("name"))=="write" and (f.get("data") or {}).get("ok"))
        rdc=sum(1 for f in fr if str(f.get("type"))=="tool.result" and str((f.get("data") or {}).get("name"))=="read")
        turn_info.append({"turn":t,"write_turn":t!=2,"writes_so_far":wr,"reads_so_far":rdc})
        print("PROGRESS turn",t,"write_turn",t!=2,"writes_so_far",wr,"reads_so_far",rdc,flush=True)
    time.sleep(max(0.0,float(a.settle)))
    fr=rp(a.bridge,sid,10.0); feed(prod,fr,sid)
    snap=prod.snapshot(); pubs=snap.get("published") or []
    recs=[]
    for p in pubs:
        trig=str(p.get("trigger_id") or ""); isc=trig.startswith("turn:"); turn=p.get("turn")
        bl=sum(int((c or {}).get("after_len") or 0) for c in (p.get("changes") or []))
        r={"window_index":(turn if isc else (int(turn)+1)) if isinstance(turn,int) else turn,
           "step.seq":p.get("seq"),"decision_event":"window_close" if isc else "tool_event",
           "arm_id":p.get("arm_id"),"decision_rule":p.get("decision_rule"),"seed":p.get("seed"),
           "propensity":p.get("propensity"),"counted":bool(p.get("verified")),"verified":bool(p.get("verified")),
           "emitted":True,"coverage":p.get("coverage"),"trigger_id":trig,"bytes_logical":int(bl),
           "session_id":p.get("session_id"),"paths":[c.get("path") for c in (p.get("changes") or [])]}
        r["_missing"]=[k for k in REQ if k not in r]; recs.append(r)
    with open(os.path.join(rd,"step_trace.jsonl"),"w",encoding="utf-8") as fh:
        for r in recs: fh.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n")
    wi=sorted({r["window_index"] for r in recs})
    perw={}
    for r in recs:
        k=("%s|%s"%(r["session_id"],r["window_index"])); perw[k]=perw.get(k,0)+1
    read_only_windows=len(wi)-len({r["window_index"] for r in recs if r["decision_event"] in ("tool_event",)} )  # rough
    trials=sum(1 for r in recs if r["decision_event"]=="tool_event")
    s3p=sorted({r["propensity"] for r in recs if r["arm_id"]=="S3" and r["propensity"] is not None})
    summary={"schema_version":"w12b-1.0.0","arm":a.arm,"k":a.k,"seed":a.seed,"turns":a.turns,"sid":sid,
             "windows":len(wi),"window_index_set":wi,"disaster_trials":trials,"step_records":len(recs),
             "decision_rules":sorted({r["decision_rule"] for r in recs}),"propensity_values":s3p,
             "checkpoints_per_window":perw,"turn_info":turn_info,
             "has_read_only_turn":any(not x["write_turn"] for x in turn_info),
             "code_sha":{"producer.py":sha(os.path.join(MODULES,"模块14_崔判官系统","cui","producer.py"))}}
    dump(os.path.join(rd,"arm_step_summary.json"),summary)
    print(json.dumps({"arm":a.arm,"k":a.k,"windows":len(wi),"wi_set":wi,"trials":trials,"records":len(recs),"rules":summary["decision_rules"],"prop":s3p,"read_only_turn":summary["has_read_only_turn"]},ensure_ascii=False))
    return 0
if __name__=="__main__": raise SystemExit(main())
